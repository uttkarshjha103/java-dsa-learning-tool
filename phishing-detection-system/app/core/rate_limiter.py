"""Rate limiting middleware for API endpoints."""

import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter using Redis for fast counter tracking."""

    def __init__(self, redis_client: Redis):
        """Initialize rate limiter.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client

    async def is_allowed(
        self,
        identifier: str,
        limit: int,
        period_seconds: int,
        endpoint: Optional[str] = None,
    ) -> tuple[bool, Dict[str, Any]]:
        """Check if request is allowed based on rate limit.
        
        Args:
            identifier: User ID or IP address
            limit: Maximum requests allowed
            period_seconds: Time period in seconds
            endpoint: Optional endpoint name for per-endpoint limits
            
        Returns:
            Tuple of (is_allowed, rate_limit_info)
            rate_limit_info contains: limit, remaining, reset_at
        """
        key = self._get_rate_limit_key(identifier, endpoint)
        
        try:
            # Get current count
            current = await self.redis.get(key)
            if isinstance(current, bytes):
                count = int(current.decode())
            else:
                count = int(current) if current else 0
            
            # Get TTL
            ttl = await self.redis.ttl(key)
            
            if count >= limit:
                # Rate limit exceeded
                reset_at = datetime.utcnow() + timedelta(seconds=ttl if ttl > 0 else period_seconds)
                return False, {
                    "limit": limit,
                    "remaining": 0,
                    "reset_at": reset_at.isoformat(),
                }
            
            # Increment counter
            new_count = await self.redis.incr(key)
            
            # Set expiration on first request
            if new_count == 1:
                await self.redis.expire(key, period_seconds)
            
            # Get updated TTL
            ttl = await self.redis.ttl(key)
            reset_at = datetime.utcnow() + timedelta(seconds=ttl if ttl > 0 else period_seconds)
            
            return True, {
                "limit": limit,
                "remaining": limit - new_count,
                "reset_at": reset_at.isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Rate limiter error: {e}")
            # On error, allow request but log it
            return True, {
                "limit": limit,
                "remaining": limit - 1,
                "reset_at": (datetime.utcnow() + timedelta(seconds=period_seconds)).isoformat(),
            }

    def _get_rate_limit_key(self, identifier: str, endpoint: Optional[str] = None) -> str:
        """Generate rate limit key.
        
        Args:
            identifier: User ID or IP address
            endpoint: Optional endpoint name
            
        Returns:
            Redis key for rate limit counter
        """
        if endpoint:
            return f"rate_limit:{identifier}:{endpoint}"
        return f"rate_limit:{identifier}"


class DuplicateRequestDetector:
    """Detect duplicate requests using request fingerprinting."""

    def __init__(self, redis_client: Redis):
        """Initialize duplicate request detector.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client

    async def is_duplicate(
        self,
        user_id: str,
        method: str,
        path: str,
        body: Optional[str] = None,
        ttl_seconds: int = 60,
    ) -> bool:
        """Check if request is a duplicate.
        
        Args:
            user_id: User ID
            method: HTTP method
            path: Request path
            body: Request body (optional)
            ttl_seconds: Time to live for duplicate detection
            
        Returns:
            True if duplicate, False otherwise
        """
        fingerprint = self._generate_fingerprint(method, path, body)
        key = self._get_duplicate_key(user_id, fingerprint)
        
        try:
            # Check if key exists
            exists = await self.redis.exists(key)
            
            if exists:
                return True
            
            # Set key with TTL
            await self.redis.setex(key, ttl_seconds, "1")
            return False
            
        except Exception as e:
            logger.error(f"Duplicate detection error: {e}")
            # On error, allow request
            return False

    def _generate_fingerprint(
        self,
        method: str,
        path: str,
        body: Optional[str] = None,
    ) -> str:
        """Generate request fingerprint.
        
        Args:
            method: HTTP method
            path: Request path
            body: Request body
            
        Returns:
            SHA256 hash of request fingerprint
        """
        fingerprint_data = f"{method}:{path}"
        if body:
            fingerprint_data += f":{body}"
        
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()

    def _get_duplicate_key(self, user_id: str, fingerprint: str) -> str:
        """Generate duplicate detection key.
        
        Args:
            user_id: User ID
            fingerprint: Request fingerprint
            
        Returns:
            Redis key for duplicate detection
        """
        return f"duplicate:{user_id}:{fingerprint}"
