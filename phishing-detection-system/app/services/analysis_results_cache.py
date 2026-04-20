"""Analysis results caching service."""

import hashlib
import json
import logging
from typing import Any, Optional

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class AnalysisResultsCache:
    """Service for caching analysis results."""

    # Cache key prefixes
    URL_CACHE_PREFIX = "analysis:url"
    EMAIL_CACHE_PREFIX = "analysis:email"
    SMS_CACHE_PREFIX = "analysis:sms"

    # Default TTL: 24 hours
    DEFAULT_TTL = 24 * 3600

    def __init__(self, redis_client: Redis, ttl_seconds: int = DEFAULT_TTL):
        """Initialize analysis results cache.

        Args:
            redis_client: Redis client instance
            ttl_seconds: Time-to-live for cached entries in seconds
        """
        self.redis = redis_client
        self.ttl = ttl_seconds

    def _get_url_cache_key(self, url: str) -> str:
        """Generate cache key for URL analysis.

        Args:
            url: URL to analyze

        Returns:
            Cache key string
        """
        # Use hash to handle long URLs
        url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
        return f"{self.URL_CACHE_PREFIX}:{url_hash}"

    def _get_email_cache_key(self, message_id: str) -> str:
        """Generate cache key for email analysis.

        Args:
            message_id: Email message ID

        Returns:
            Cache key string
        """
        return f"{self.EMAIL_CACHE_PREFIX}:{message_id}"

    def _get_sms_cache_key(self, sms_hash: str) -> str:
        """Generate cache key for SMS analysis.

        Args:
            sms_hash: Hash of SMS content

        Returns:
            Cache key string
        """
        return f"{self.SMS_CACHE_PREFIX}:{sms_hash}"

    async def get_url_analysis(self, url: str) -> Optional[dict]:
        """Get cached URL analysis result.

        Args:
            url: URL to lookup

        Returns:
            Cached analysis result or None if not found
        """
        try:
            key = self._get_url_cache_key(url)
            value = await self.redis.get(key)

            if value:
                data = json.loads(value)
                logger.debug(f"Cache hit for URL analysis: {url[:50]}...")
                return data

            logger.debug(f"Cache miss for URL analysis: {url[:50]}...")
            return None

        except Exception as e:
            logger.error(f"Error getting URL analysis from cache: {e}")
            return None

    async def set_url_analysis(
        self,
        url: str,
        analysis_result: dict,
        ttl: Optional[int] = None,
    ) -> bool:
        """Cache URL analysis result.

        Args:
            url: URL analyzed
            analysis_result: Analysis result dictionary
            ttl: Optional custom TTL in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_url_cache_key(url)
            ttl = ttl or self.ttl

            if not isinstance(analysis_result, dict):
                logger.error("Analysis result must be a dictionary")
                return False

            await self.redis.setex(
                key,
                ttl,
                json.dumps(analysis_result),
            )

            logger.debug(f"Cached URL analysis: {url[:50]}... (TTL: {ttl}s)")
            return True

        except Exception as e:
            logger.error(f"Error caching URL analysis: {e}")
            return False

    async def get_email_analysis(self, message_id: str) -> Optional[dict]:
        """Get cached email analysis result.

        Args:
            message_id: Email message ID

        Returns:
            Cached analysis result or None if not found
        """
        try:
            key = self._get_email_cache_key(message_id)
            value = await self.redis.get(key)

            if value:
                data = json.loads(value)
                logger.debug(f"Cache hit for email analysis: {message_id}")
                return data

            logger.debug(f"Cache miss for email analysis: {message_id}")
            return None

        except Exception as e:
            logger.error(f"Error getting email analysis from cache: {e}")
            return None

    async def set_email_analysis(
        self,
        message_id: str,
        analysis_result: dict,
        ttl: Optional[int] = None,
    ) -> bool:
        """Cache email analysis result.

        Args:
            message_id: Email message ID
            analysis_result: Analysis result dictionary
            ttl: Optional custom TTL in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_email_cache_key(message_id)
            ttl = ttl or self.ttl

            if not isinstance(analysis_result, dict):
                logger.error("Analysis result must be a dictionary")
                return False

            await self.redis.setex(
                key,
                ttl,
                json.dumps(analysis_result),
            )

            logger.debug(f"Cached email analysis: {message_id} (TTL: {ttl}s)")
            return True

        except Exception as e:
            logger.error(f"Error caching email analysis: {e}")
            return False

    async def get_sms_analysis(self, sms_hash: str) -> Optional[dict]:
        """Get cached SMS analysis result.

        Args:
            sms_hash: Hash of SMS content

        Returns:
            Cached analysis result or None if not found
        """
        try:
            key = self._get_sms_cache_key(sms_hash)
            value = await self.redis.get(key)

            if value:
                data = json.loads(value)
                logger.debug(f"Cache hit for SMS analysis: {sms_hash}")
                return data

            logger.debug(f"Cache miss for SMS analysis: {sms_hash}")
            return None

        except Exception as e:
            logger.error(f"Error getting SMS analysis from cache: {e}")
            return None

    async def set_sms_analysis(
        self,
        sms_hash: str,
        analysis_result: dict,
        ttl: Optional[int] = None,
    ) -> bool:
        """Cache SMS analysis result.

        Args:
            sms_hash: Hash of SMS content
            analysis_result: Analysis result dictionary
            ttl: Optional custom TTL in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_sms_cache_key(sms_hash)
            ttl = ttl or self.ttl

            if not isinstance(analysis_result, dict):
                logger.error("Analysis result must be a dictionary")
                return False

            await self.redis.setex(
                key,
                ttl,
                json.dumps(analysis_result),
            )

            logger.debug(f"Cached SMS analysis: {sms_hash} (TTL: {ttl}s)")
            return True

        except Exception as e:
            logger.error(f"Error caching SMS analysis: {e}")
            return False

    async def invalidate_url(self, url: str) -> bool:
        """Invalidate cached URL analysis.

        Args:
            url: URL to invalidate

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_url_cache_key(url)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated URL analysis cache: {url[:50]}...")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating URL analysis cache: {e}")
            return False

    async def invalidate_email(self, message_id: str) -> bool:
        """Invalidate cached email analysis.

        Args:
            message_id: Email message ID

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_email_cache_key(message_id)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated email analysis cache: {message_id}")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating email analysis cache: {e}")
            return False

    async def invalidate_sms(self, sms_hash: str) -> bool:
        """Invalidate cached SMS analysis.

        Args:
            sms_hash: Hash of SMS content

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_sms_cache_key(sms_hash)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated SMS analysis cache: {sms_hash}")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating SMS analysis cache: {e}")
            return False

    async def clear_all(self) -> bool:
        """Clear all analysis results cache.

        Returns:
            True if successful, False otherwise
        """
        try:
            patterns = [
                f"{self.URL_CACHE_PREFIX}:*",
                f"{self.EMAIL_CACHE_PREFIX}:*",
                f"{self.SMS_CACHE_PREFIX}:*",
            ]

            total_deleted = 0
            for pattern in patterns:
                keys = await self.redis.keys(pattern)
                if keys:
                    deleted = await self.redis.delete(*keys)
                    total_deleted += deleted

            logger.info(f"Cleared all analysis results cache ({total_deleted} entries)")
            return True

        except Exception as e:
            logger.error(f"Error clearing analysis results cache: {e}")
            return False

    async def get_cache_stats(self) -> dict:
        """Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        try:
            patterns = {
                "url": f"{self.URL_CACHE_PREFIX}:*",
                "email": f"{self.EMAIL_CACHE_PREFIX}:*",
                "sms": f"{self.SMS_CACHE_PREFIX}:*",
            }

            stats = {
                "default_ttl": self.ttl,
                "by_type": {},
            }

            for analysis_type, pattern in patterns.items():
                keys = await self.redis.keys(pattern)
                stats["by_type"][analysis_type] = len(keys)

            stats["total_entries"] = sum(stats["by_type"].values())
            return stats

        except Exception as e:
            logger.error(f"Error getting cache statistics: {e}")
            return {"error": str(e)}
