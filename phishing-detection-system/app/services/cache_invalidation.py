"""Cache invalidation strategies."""

import logging
from enum import Enum
from typing import List, Optional

from redis.asyncio import Redis

from app.services.cache_keys import CacheKeyGenerator

logger = logging.getLogger(__name__)


class InvalidationStrategy(str, Enum):
    """Cache invalidation strategies."""

    TTL = "ttl"  # Time-based expiration
    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    MANUAL = "manual"  # Manual invalidation
    PATTERN = "pattern"  # Pattern-based invalidation


class CacheInvalidationManager:
    """Manages cache invalidation strategies."""

    def __init__(self, redis_client: Redis):
        """Initialize cache invalidation manager.

        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client

    async def invalidate_by_domain(self, domain: str) -> int:
        """Invalidate all cache entries for a domain.

        Args:
            domain: Domain name

        Returns:
            Number of keys deleted
        """
        try:
            pattern = CacheKeyGenerator.pattern_for_domain(domain)
            keys = await self.redis.keys(pattern)

            if not keys:
                logger.debug(f"No cache entries found for domain: {domain}")
                return 0

            deleted = await self.redis.delete(*keys)
            logger.info(f"Invalidated {deleted} cache entries for domain: {domain}")
            return deleted

        except Exception as e:
            logger.error(f"Error invalidating cache for domain {domain}: {e}")
            return 0

    async def invalidate_by_prefix(self, prefix: str) -> int:
        """Invalidate all cache entries with a specific prefix.

        Args:
            prefix: Cache key prefix

        Returns:
            Number of keys deleted
        """
        try:
            pattern = CacheKeyGenerator.pattern_for_prefix(prefix)
            keys = await self.redis.keys(pattern)

            if not keys:
                logger.debug(f"No cache entries found with prefix: {prefix}")
                return 0

            deleted = await self.redis.delete(*keys)
            logger.info(f"Invalidated {deleted} cache entries with prefix: {prefix}")
            return deleted

        except Exception as e:
            logger.error(f"Error invalidating cache with prefix {prefix}: {e}")
            return 0

    async def invalidate_url_analysis(self, url: str) -> bool:
        """Invalidate URL analysis cache.

        Args:
            url: URL to invalidate

        Returns:
            True if successful, False otherwise
        """
        try:
            key = CacheKeyGenerator.url_analysis(url)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated URL analysis cache: {url[:50]}...")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating URL analysis cache: {e}")
            return False

    async def invalidate_email_analysis(self, message_id: str) -> bool:
        """Invalidate email analysis cache.

        Args:
            message_id: Email message ID

        Returns:
            True if successful, False otherwise
        """
        try:
            key = CacheKeyGenerator.email_analysis(message_id)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated email analysis cache: {message_id}")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating email analysis cache: {e}")
            return False

    async def invalidate_sms_analysis(self, sms_content: str) -> bool:
        """Invalidate SMS analysis cache.

        Args:
            sms_content: SMS message content

        Returns:
            True if successful, False otherwise
        """
        try:
            key = CacheKeyGenerator.sms_analysis(sms_content)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated SMS analysis cache")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating SMS analysis cache: {e}")
            return False

    async def invalidate_threat_indicator(
        self,
        indicator: str,
        indicator_type: str,
    ) -> bool:
        """Invalidate threat indicator cache.

        Args:
            indicator: Indicator value
            indicator_type: Type of indicator

        Returns:
            True if successful, False otherwise
        """
        try:
            key = CacheKeyGenerator.threat_indicator(indicator, indicator_type)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated threat indicator cache: {indicator_type}")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating threat indicator cache: {e}")
            return False

    async def invalidate_campaign(self, campaign_id: str) -> bool:
        """Invalidate campaign cache.

        Args:
            campaign_id: Campaign ID

        Returns:
            True if successful, False otherwise
        """
        try:
            key = CacheKeyGenerator.campaign(campaign_id)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated campaign cache: {campaign_id}")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating campaign cache: {e}")
            return False

    async def invalidate_domain_cluster(self, cluster_id: str) -> bool:
        """Invalidate domain cluster cache.

        Args:
            cluster_id: Cluster ID

        Returns:
            True if successful, False otherwise
        """
        try:
            key = CacheKeyGenerator.domain_cluster(cluster_id)
            result = await self.redis.delete(key)
            logger.debug(f"Invalidated domain cluster cache: {cluster_id}")
            return result > 0

        except Exception as e:
            logger.error(f"Error invalidating domain cluster cache: {e}")
            return False

    async def invalidate_all_analysis_results(self) -> int:
        """Invalidate all analysis results cache.

        Returns:
            Number of keys deleted
        """
        try:
            prefixes = [
                CacheKeyGenerator.URL_ANALYSIS,
                CacheKeyGenerator.EMAIL_ANALYSIS,
                CacheKeyGenerator.SMS_ANALYSIS,
            ]

            total_deleted = 0
            for prefix in prefixes:
                deleted = await self.invalidate_by_prefix(prefix)
                total_deleted += deleted

            logger.info(f"Invalidated all analysis results cache ({total_deleted} entries)")
            return total_deleted

        except Exception as e:
            logger.error(f"Error invalidating all analysis results: {e}")
            return 0

    async def invalidate_all_threat_indicators(self) -> int:
        """Invalidate all threat indicator cache.

        Returns:
            Number of keys deleted
        """
        try:
            deleted = await self.invalidate_by_prefix(CacheKeyGenerator.THREAT_INDICATOR)
            logger.info(f"Invalidated all threat indicators cache ({deleted} entries)")
            return deleted

        except Exception as e:
            logger.error(f"Error invalidating all threat indicators: {e}")
            return 0

    async def invalidate_all_campaigns(self) -> int:
        """Invalidate all campaign cache.

        Returns:
            Number of keys deleted
        """
        try:
            deleted = await self.invalidate_by_prefix(CacheKeyGenerator.CAMPAIGN)
            logger.info(f"Invalidated all campaigns cache ({deleted} entries)")
            return deleted

        except Exception as e:
            logger.error(f"Error invalidating all campaigns: {e}")
            return 0

    async def invalidate_all_domain_clusters(self) -> int:
        """Invalidate all domain cluster cache.

        Returns:
            Number of keys deleted
        """
        try:
            deleted = await self.invalidate_by_prefix(CacheKeyGenerator.DOMAIN_CLUSTER)
            logger.info(f"Invalidated all domain clusters cache ({deleted} entries)")
            return deleted

        except Exception as e:
            logger.error(f"Error invalidating all domain clusters: {e}")
            return 0

    async def invalidate_all(self) -> int:
        """Invalidate all cache entries.

        Returns:
            Number of keys deleted
        """
        try:
            await self.redis.flushdb()
            logger.warning("Invalidated all cache entries")
            return 0  # flushdb doesn't return count

        except Exception as e:
            logger.error(f"Error invalidating all cache: {e}")
            return 0

    async def set_expiration(self, key: str, ttl_seconds: int) -> bool:
        """Set expiration time for a cache key.

        Args:
            key: Cache key
            ttl_seconds: Time-to-live in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            result = await self.redis.expire(key, ttl_seconds)
            logger.debug(f"Set expiration for key: {key} (TTL: {ttl_seconds}s)")
            return result > 0

        except Exception as e:
            logger.error(f"Error setting expiration: {e}")
            return False

    async def get_expiration(self, key: str) -> int:
        """Get remaining expiration time for a cache key.

        Args:
            key: Cache key

        Returns:
            Remaining TTL in seconds, -1 if no expiry, -2 if not found
        """
        try:
            ttl = await self.redis.ttl(key)
            return ttl

        except Exception as e:
            logger.error(f"Error getting expiration: {e}")
            return -2

    async def extend_expiration(self, key: str, additional_seconds: int) -> bool:
        """Extend expiration time for a cache key.

        Args:
            key: Cache key
            additional_seconds: Additional seconds to add to TTL

        Returns:
            True if successful, False otherwise
        """
        try:
            current_ttl = await self.redis.ttl(key)

            if current_ttl == -2:  # Key doesn't exist
                logger.warning(f"Key not found: {key}")
                return False

            if current_ttl == -1:  # No expiration set
                new_ttl = additional_seconds
            else:
                new_ttl = current_ttl + additional_seconds

            result = await self.redis.expire(key, new_ttl)
            logger.debug(f"Extended expiration for key: {key} (new TTL: {new_ttl}s)")
            return result > 0

        except Exception as e:
            logger.error(f"Error extending expiration: {e}")
            return False
