"""Middleware for rate limiting, request validation, and security."""

import json
import logging
from typing import Callable, Optional

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.rate_limiter import RateLimiter, DuplicateRequestDetector
from app.core.request_validator import InputSanitizer
from config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for API rate limiting."""
    
    # Per-endpoint rate limits (requests per minute)
    ENDPOINT_LIMITS = {
        "/api/v1/analyze/url": 100,
        "/api/v1/analyze/email": 50,
        "/api/v1/analyze/sms": 50,
        "/api/v1/reputation": 200,
        "/api/v1/report": 20,
        "/api/v1/feedback": 100,
    }
    
    def __init__(self, app, redis_client=None):
        """Initialize rate limit middleware.
        
        Args:
            app: FastAPI application
            redis_client: Redis client instance
        """
        super().__init__(app)
        self.redis_client = redis_client
        self.rate_limiter = None
        self.default_limit = settings.RATE_LIMIT_REQUESTS
        self.default_period = settings.RATE_LIMIT_PERIOD

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through rate limiting.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip rate limiting for health checks and docs
        if request.url.path in ["/", "/health", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request)
        
        # Initialize rate limiter if needed
        if self.rate_limiter is None and self.redis_client:
            self.rate_limiter = RateLimiter(self.redis_client)
        
        # Skip if rate limiter not available
        if not self.rate_limiter:
            return await call_next(request)
        
        # Get identifier (user ID or IP)
        identifier = self._get_identifier(request)
        
        # Get endpoint-specific limit
        limit = self.ENDPOINT_LIMITS.get(request.url.path, self.default_limit)
        
        # Check rate limit
        is_allowed, rate_info = await self.rate_limiter.is_allowed(
            identifier=identifier,
            limit=limit,
            period_seconds=self.default_period,
            endpoint=request.url.path,
        )
        
        if not is_allowed:
            logger.warning(f"Rate limit exceeded for {identifier} on {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                    "limit": rate_info["limit"],
                    "remaining": rate_info["remaining"],
                    "reset_at": rate_info["reset_at"],
                },
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(rate_info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(rate_info["remaining"])
        response.headers["X-RateLimit-Reset"] = rate_info["reset_at"]
        
        return response
    
    def _get_identifier(self, request: Request) -> str:
        """Get request identifier (user ID or IP).
        
        Args:
            request: HTTP request
            
        Returns:
            Identifier string
        """
        # Try to get user ID from token
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return f"user:{auth_header[7:20]}"  # Use first 20 chars of token
        
        # Try to get from API key
        api_key = request.headers.get("X-API-Key", "")
        if api_key:
            return f"key:{api_key[:20]}"
        
        # Fall back to IP address
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"


class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Middleware for request validation and sanitization."""
    
    def __init__(self, app):
        """Initialize request validation middleware.
        
        Args:
            app: FastAPI application
        """
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through validation.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip validation for GET requests and non-API endpoints
        if request.method == "GET" or not request.url.path.startswith("/api/"):
            return await call_next(request)
        
        # Check request size
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size_mb = int(content_length) / (1024 * 1024)
                if size_mb > 10:  # 10MB limit
                    logger.warning(f"Request exceeds size limit: {size_mb}MB")
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request body too large (max 10MB)"},
                    )
            except ValueError:
                pass
        
        # Process request
        response = await call_next(request)
        
        return response


class DuplicateRequestMiddleware(BaseHTTPMiddleware):
    """Middleware for duplicate request detection."""
    
    def __init__(self, app, redis_client=None):
        """Initialize duplicate request middleware.
        
        Args:
            app: FastAPI application
            redis_client: Redis client instance
        """
        super().__init__(app)
        self.redis_client = redis_client
        self.detector = None

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through duplicate detection.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip duplicate detection for GET requests
        if request.method == "GET":
            return await call_next(request)
        
        # Initialize detector if needed
        if self.detector is None and self.redis_client:
            self.detector = DuplicateRequestDetector(self.redis_client)
        
        # Skip if detector not available
        if not self.detector:
            return await call_next(request)
        
        # Get user ID
        user_id = self._get_user_id(request)
        
        # Read request body
        body = await request.body()
        body_str = body.decode() if body else None
        
        # Check for duplicate
        is_duplicate = await self.detector.is_duplicate(
            user_id=user_id,
            method=request.method,
            path=request.url.path,
            body=body_str,
            ttl_seconds=60,
        )
        
        if is_duplicate:
            logger.warning(f"Duplicate request detected for {user_id} on {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={"detail": "Duplicate request detected"},
            )
        
        # Process request
        response = await call_next(request)
        
        return response
    
    def _get_user_id(self, request: Request) -> str:
        """Get user ID from request.
        
        Args:
            request: HTTP request
            
        Returns:
            User ID string
        """
        # Try to get from token
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return f"user:{auth_header[7:20]}"
        
        # Try to get from API key
        api_key = request.headers.get("X-API-Key", "")
        if api_key:
            return f"key:{api_key[:20]}"
        
        # Fall back to IP
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"


class InputSanitizationMiddleware(BaseHTTPMiddleware):
    """Middleware for input sanitization."""
    
    def __init__(self, app):
        """Initialize input sanitization middleware.
        
        Args:
            app: FastAPI application
        """
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through sanitization.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip sanitization for GET requests
        if request.method == "GET":
            return await call_next(request)
        
        # Read and sanitize body
        body = await request.body()
        if body:
            try:
                data = json.loads(body)
                sanitized_data = InputSanitizer.sanitize_dict(data)
                
                # Create new request with sanitized body
                async def receive():
                    return {
                        "type": "http.request",
                        "body": json.dumps(sanitized_data).encode(),
                    }
                
                request._receive = receive
            except json.JSONDecodeError:
                # If not JSON, skip sanitization
                pass
        
        # Process request
        response = await call_next(request)
        
        return response
