"""DDoS protection and WAF (Web Application Firewall) rules."""

import logging
import re
from datetime import datetime, timedelta
from typing import Optional, Tuple

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


class WAFRules:
    """Web Application Firewall rules for detecting malicious requests."""
    
    # Suspicious user agents
    SUSPICIOUS_USER_AGENTS = [
        r'sqlmap',
        r'nikto',
        r'nmap',
        r'masscan',
        r'metasploit',
        r'burp',
        r'acunetix',
        r'nessus',
        r'openvas',
        r'w3af',
    ]
    
    # Suspicious request patterns
    SUSPICIOUS_PATTERNS = [
        r'\.\.[/\\]',  # Path traversal
        r'<script',  # XSS
        r'javascript:',  # XSS
        r'onerror=',  # XSS
        r'onload=',  # XSS
        r'eval\(',  # Code injection
        r'exec\(',  # Code injection
        r'union.*select',  # SQL injection
        r'drop.*table',  # SQL injection
        r"'.*or.*'.*=.*'",  # SQL injection pattern
        r'\$where',  # NoSQL injection
        r'\$ne',  # NoSQL injection
    ]
    
    @staticmethod
    def check_user_agent(user_agent: str) -> Tuple[bool, Optional[str]]:
        """Check if user agent is suspicious.
        
        Args:
            user_agent: User agent string
            
        Returns:
            Tuple of (is_suspicious, reason)
        """
        if not user_agent:
            return True, "Missing user agent"
        
        user_agent_lower = user_agent.lower()
        
        for pattern in WAFRules.SUSPICIOUS_USER_AGENTS:
            if re.search(pattern, user_agent_lower):
                return True, f"Suspicious user agent: {pattern}"
        
        return False, None
    
    @staticmethod
    def check_request_path(path: str) -> Tuple[bool, Optional[str]]:
        """Check if request path contains suspicious patterns.
        
        Args:
            path: Request path
            
        Returns:
            Tuple of (is_suspicious, reason)
        """
        path_lower = path.lower()
        
        for pattern in WAFRules.SUSPICIOUS_PATTERNS:
            if re.search(pattern, path_lower):
                return True, f"Suspicious pattern in path: {pattern}"
        
        return False, None
    
    @staticmethod
    def check_request_headers(headers: dict) -> Tuple[bool, Optional[str]]:
        """Check if request headers are suspicious.
        
        Args:
            headers: Request headers
            
        Returns:
            Tuple of (is_suspicious, reason)
        """
        # Check for missing required headers
        if "host" not in headers:
            return True, "Missing Host header"
        
        # Check for excessively long headers (potential buffer overflow)
        for key, value in headers.items():
            if len(value) > 8192:  # 8KB limit
                return True, f"Header {key} exceeds size limit"
        
        # Check for suspicious header values
        for key, value in headers.items():
            value_lower = value.lower()
            for pattern in WAFRules.SUSPICIOUS_PATTERNS:
                if re.search(pattern, value_lower):
                    return True, f"Suspicious pattern in header {key}"
        
        return False, None
    
    @staticmethod
    def check_request_size(content_length: Optional[int]) -> Tuple[bool, Optional[str]]:
        """Check if request size is within limits.
        
        Args:
            content_length: Content length in bytes
            
        Returns:
            Tuple of (is_suspicious, reason)
        """
        if content_length is None:
            return False, None
        
        # 10MB limit for requests
        max_size = 10 * 1024 * 1024
        if content_length > max_size:
            return True, f"Request size {content_length} exceeds limit {max_size}"
        
        return False, None


class DDoSProtectionMiddleware(BaseHTTPMiddleware):
    """Middleware for DDoS protection and WAF rules."""
    
    def __init__(
        self,
        app,
        redis_client=None,
        max_requests_per_second: int = 10,
        max_requests_per_minute: int = 100,
        ban_duration_minutes: int = 60,
    ):
        """Initialize DDoS protection middleware.
        
        Args:
            app: FastAPI application
            redis_client: Redis client for tracking
            max_requests_per_second: Max requests per second per IP
            max_requests_per_minute: Max requests per minute per IP
            ban_duration_minutes: Ban duration in minutes
        """
        super().__init__(app)
        self.redis_client = redis_client
        self.max_requests_per_second = max_requests_per_second
        self.max_requests_per_minute = max_requests_per_minute
        self.ban_duration_minutes = ban_duration_minutes
        self.waf_rules = WAFRules()
    
    async def dispatch(self, request: Request, call_next) -> Response:
        """Process request through DDoS protection and WAF.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip for health checks
        if request.url.path in ["/health", "/", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request)
        
        client_ip = self._get_client_ip(request)
        
        # Check if IP is banned
        if self.redis_client:
            is_banned = await self._check_if_banned(client_ip)
            if is_banned:
                logger.warning(f"Blocked request from banned IP: {client_ip}")
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "Access denied"},
                )
        
        # Apply WAF rules
        is_suspicious, reason = self._apply_waf_rules(request)
        if is_suspicious:
            logger.warning(f"WAF blocked request from {client_ip}: {reason}")
            if self.redis_client:
                await self._increment_violation_count(client_ip)
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Request blocked by WAF"},
            )
        
        # Check rate limits
        if self.redis_client:
            is_allowed, reason = await self._check_rate_limits(client_ip)
            if not is_allowed:
                logger.warning(f"Rate limit exceeded for {client_ip}: {reason}")
                # Ban IP if excessive violations
                await self._increment_violation_count(client_ip)
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": reason},
                )
        
        # Process request
        response = await call_next(request)
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address from request.
        
        Args:
            request: HTTP request
            
        Returns:
            Client IP address
        """
        # Check X-Forwarded-For header (for proxies)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        # Check X-Real-IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to direct client IP
        return request.client.host if request.client else "unknown"
    
    def _apply_waf_rules(self, request: Request) -> Tuple[bool, Optional[str]]:
        """Apply WAF rules to request.
        
        Args:
            request: HTTP request
            
        Returns:
            Tuple of (is_blocked, reason)
        """
        # Check user agent
        user_agent = request.headers.get("User-Agent", "")
        is_suspicious, reason = self.waf_rules.check_user_agent(user_agent)
        if is_suspicious:
            return True, reason
        
        # Check request path
        is_suspicious, reason = self.waf_rules.check_request_path(str(request.url.path))
        if is_suspicious:
            return True, reason
        
        # Check headers
        is_suspicious, reason = self.waf_rules.check_request_headers(dict(request.headers))
        if is_suspicious:
            return True, reason
        
        # Check request size
        content_length = request.headers.get("Content-Length")
        if content_length:
            try:
                is_suspicious, reason = self.waf_rules.check_request_size(int(content_length))
                if is_suspicious:
                    return True, reason
            except ValueError:
                return True, "Invalid Content-Length header"
        
        return False, None
    
    async def _check_if_banned(self, client_ip: str) -> bool:
        """Check if IP is banned.
        
        Args:
            client_ip: Client IP address
            
        Returns:
            True if banned, False otherwise
        """
        try:
            ban_key = f"ddos:ban:{client_ip}"
            is_banned = await self.redis_client.get(ban_key)
            return is_banned is not None
        except Exception as e:
            logger.error(f"Error checking ban status: {e}")
            return False
    
    async def _check_rate_limits(self, client_ip: str) -> Tuple[bool, Optional[str]]:
        """Check rate limits for IP.
        
        Args:
            client_ip: Client IP address
            
        Returns:
            Tuple of (is_allowed, reason)
        """
        try:
            # Check requests per second
            second_key = f"ddos:rps:{client_ip}:{int(datetime.utcnow().timestamp())}"
            rps_count = await self.redis_client.incr(second_key)
            await self.redis_client.expire(second_key, 2)  # 2 second TTL
            
            if rps_count > self.max_requests_per_second:
                return False, "Too many requests per second"
            
            # Check requests per minute
            minute_key = f"ddos:rpm:{client_ip}:{int(datetime.utcnow().timestamp() / 60)}"
            rpm_count = await self.redis_client.incr(minute_key)
            await self.redis_client.expire(minute_key, 120)  # 2 minute TTL
            
            if rpm_count > self.max_requests_per_minute:
                return False, "Too many requests per minute"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error checking rate limits: {e}")
            return True, None  # Allow on error
    
    async def _increment_violation_count(self, client_ip: str) -> None:
        """Increment violation count and ban if threshold exceeded.
        
        Args:
            client_ip: Client IP address
        """
        try:
            violation_key = f"ddos:violations:{client_ip}"
            violation_count = await self.redis_client.incr(violation_key)
            await self.redis_client.expire(violation_key, 3600)  # 1 hour TTL
            
            # Ban if more than 10 violations in an hour
            if violation_count > 10:
                ban_key = f"ddos:ban:{client_ip}"
                ban_duration = self.ban_duration_minutes * 60
                await self.redis_client.setex(ban_key, ban_duration, "1")
                logger.warning(f"Banned IP {client_ip} for {self.ban_duration_minutes} minutes")
        
        except Exception as e:
            logger.error(f"Error incrementing violation count: {e}")
