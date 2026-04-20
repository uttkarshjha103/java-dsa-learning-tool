"""CSRF protection middleware and utilities."""

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


class CSRFProtection:
    """CSRF token generation and validation."""
    
    def __init__(self, secret_key: str, token_expiry_hours: int = 24):
        """Initialize CSRF protection.
        
        Args:
            secret_key: Secret key for token generation
            token_expiry_hours: Token expiry time in hours
        """
        self.secret_key = secret_key.encode()
        self.token_expiry_hours = token_expiry_hours
    
    def generate_token(self, session_id: str) -> str:
        """Generate CSRF token for session.
        
        Args:
            session_id: User session identifier
            
        Returns:
            CSRF token string
        """
        # Generate random token
        random_token = secrets.token_urlsafe(32)
        
        # Create timestamp
        timestamp = int(datetime.utcnow().timestamp())
        
        # Create signature
        message = f"{session_id}:{random_token}:{timestamp}".encode()
        signature = hmac.new(self.secret_key, message, hashlib.sha256).hexdigest()
        
        # Combine into token
        token = f"{random_token}.{timestamp}.{signature}"
        
        return token
    
    def validate_token(self, token: str, session_id: str) -> bool:
        """Validate CSRF token.
        
        Args:
            token: CSRF token to validate
            session_id: User session identifier
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Parse token
            parts = token.split('.')
            if len(parts) != 3:
                logger.warning("Invalid CSRF token format")
                return False
            
            random_token, timestamp_str, signature = parts
            timestamp = int(timestamp_str)
            
            # Check expiry
            token_age = datetime.utcnow().timestamp() - timestamp
            if token_age > (self.token_expiry_hours * 3600):
                logger.warning("CSRF token expired")
                return False
            
            # Verify signature
            message = f"{session_id}:{random_token}:{timestamp}".encode()
            expected_signature = hmac.new(self.secret_key, message, hashlib.sha256).hexdigest()
            
            if not hmac.compare_digest(signature, expected_signature):
                logger.warning("CSRF token signature mismatch")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"CSRF token validation error: {e}")
            return False


class CSRFMiddleware(BaseHTTPMiddleware):
    """Middleware for CSRF protection on state-changing endpoints."""
    
    # Methods that require CSRF protection
    PROTECTED_METHODS = ["POST", "PUT", "PATCH", "DELETE"]
    
    # Endpoints exempt from CSRF protection
    EXEMPT_PATHS = [
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/auth/refresh",
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
    ]
    
    def __init__(self, app, secret_key: str):
        """Initialize CSRF middleware.
        
        Args:
            app: FastAPI application
            secret_key: Secret key for token generation
        """
        super().__init__(app)
        self.csrf_protection = CSRFProtection(secret_key)
    
    async def dispatch(self, request: Request, call_next) -> Response:
        """Process request through CSRF protection.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip if method doesn't require protection
        if request.method not in self.PROTECTED_METHODS:
            response = await call_next(request)
            # Add CSRF token to response for GET requests
            if request.method == "GET" and request.url.path.startswith("/api/"):
                session_id = self._get_session_id(request)
                csrf_token = self.csrf_protection.generate_token(session_id)
                response.headers["X-CSRF-Token"] = csrf_token
            return response
        
        # Skip if path is exempt
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)
        
        # Get CSRF token from header
        csrf_token = request.headers.get("X-CSRF-Token")
        if not csrf_token:
            logger.warning(f"Missing CSRF token for {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "CSRF token missing"},
            )
        
        # Get session ID
        session_id = self._get_session_id(request)
        
        # Validate token
        if not self.csrf_protection.validate_token(csrf_token, session_id):
            logger.warning(f"Invalid CSRF token for {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Invalid CSRF token"},
            )
        
        # Process request
        response = await call_next(request)
        
        # Add new CSRF token to response
        new_token = self.csrf_protection.generate_token(session_id)
        response.headers["X-CSRF-Token"] = new_token
        
        return response
    
    def _get_session_id(self, request: Request) -> str:
        """Get session identifier from request.
        
        Args:
            request: HTTP request
            
        Returns:
            Session ID string
        """
        # Try to get from Authorization header
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:40]  # Use first 40 chars of token
        
        # Try to get from API key
        api_key = request.headers.get("X-API-Key", "")
        if api_key:
            return api_key[:40]
        
        # Fall back to IP + User-Agent
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("User-Agent", "unknown")
        return hashlib.sha256(f"{client_ip}:{user_agent}".encode()).hexdigest()[:40]
