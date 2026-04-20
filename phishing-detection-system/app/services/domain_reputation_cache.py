"""Domain reputation caching service."""

import json
import logging
from typing import Any, Optional

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class DomainReputationCache:
    """Service for caching domain reputation scores."""

    # Cache key prefix
    CACHE_PREFIX = "domain_reputation"

    # Default TTL: 24 hours
    DEFAULT_TTL = 24 * 3600

    def __init__(self, redis_client: Redis, ttl_seconds: int = DEFAULT_TTL):
        """Initialize domain reputation cache.

        Args:
            redis_client: Redis client instance
            ttl_seconds: Time-to-live for cached entries in seconds
        """
        self.redis = redis_client
        self.ttl = ttl_seconds

    def _get_cache_key(self, domain: str) -> str:
        """Generate cache key for domain.

        Args:
            domain: Domain name

        Returns:
            Cache key string
        """
        return f"{self.CACHE_PREFIX}:{domain.lower()}"

    async def get(self, domain: str) -> Optional[dict]:
        """Get domain reputation from cache.

        Args:
            domain: Domain name

        Returns:
            Cached reputation data or None if not found
        """
        try:
            key = self._get_cache_key(domain)
            value = await self.redis.get(key)

            if value:
                data = json.loads(value)
                logger.debug(f"Cache hit for domain: {domain}")
                return data

            logger.debug(f"Cache miss for domain: {domain}")
            return None

        except Exception as e:
            logger.error(f"Error getting domain reputation from cache: {e}")
            return None

    async def set(
        self,
        domain: str,
        reputation_data: dict,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set domain reputation in cache.

        Args:
            domain: Domain name
            reputation_data: Reputation data dictionary
            ttl: Optional custom TTL in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_cache_key(domain)
            ttl = ttl or self.ttl

            # Validate reputation data
            if not isinstance(reputation_data, dict):
                logger.error("Reputation data must be a dictionary")
                return False

            # Store with TTL
            await self.redis.setex(
                key,
                ttl,
                json.dumps(reputation_data),
            )

            logger.debug(f"Cached domain reputation: {domain} (TTL: {ttl}s)")
            return True

        except Exception as e:
            logger.error(f"Error setting domain reputation in cache: {e}")
            return False

    async def delete(self, domain: str) -> bool:
        """Delete domain reputation from cache.

        Args:
            domain: Domain name

        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_cache_key(domain)
            result = await self.redis.delete(key)
            logger.debug(f"Deleted domain reputation from cache: {domain}")
            return result > 0

        except Exception as e:
            logger.error(f"Error deleting domain reputation from cache: {e}")
            return False

    async def exists(self, domain: str) -> bool:
        """Check if domain reputation exists in cache.

        Args:
            domain: Domain name

        Returns:
            True if exists, False otherwise
        """
        try:
            key = self._get_cache_key(domain)
            result = await self.redis.exists(key)
            return result > 0

        except Exception as e:
            logger.error(f"Error checking domain reputation cache: {e}")
            return False

    async def get_ttl(self, domain: str) -> int:
        """Get remaining TTL for cached domain reputation.

        Args:
            domain: Domain name

        Returns:
            Remaining TTL in seconds, -1 if no expiry, -2 if not found
        """
        try:
            key = self._get_cache_key(domain)
            ttl = await self.redis.ttl(key)
            return ttl

        except Exception as e:
            logger.error(f"Error getting domain reputation TTL: {e}")
            return -2

    async def invalidate_domain(self, domain: str) -> bool:
        """Invalidate (delete) domain reputation cache.

        Args:
            domain: Domain name

        Returns:
            True if successful, False otherwise
        """
        return await self.delete(domain)

    async def invalidate_pattern(self, pattern: str = "*") -> int:
        """Invalidate cache entries matching pattern.

        Args:
            pattern: Pattern to match (e.g., "*phishing*")

        Returns:
            Number of keys deleted
        """
        try:
            key_pattern = f"{self.CACHE_PREFIX}:{pattern}"
            keys = await self.redis.keys(key_pattern)

            if not keys:
                logger.debug(f"No keys found matching pattern: {pattern}")
                return 0

            deleted = await self.redis.delete(*keys)
            logger.info(f"Invalidated {deleted} domain reputation cache entries")
            return deleted

        except Exception as e:
            logger.error(f"Error invalidating domain reputation cache: {e}")
            return 0

    async def clear_all(self) -> bool:
        """Clear all domain reputation cache entries.

        Returns:
            True if successful, False otherwise
        """
        try:
            deleted = await self.invalidate_pattern("*")
            logger.info(f"Cleared all domain reputation cache ({deleted} entries)")
            return True

        except Exception as e:
            logger.error(f"Error clearing domain reputation cache: {e}")
            return False

    async def get_cache_stats(self) -> dict:
        """Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        try:
            key_pattern = f"{self.CACHE_PREFIX}:*"
            keys = await self.redis.keys(key_pattern)

            stats = {
                "total_entries": len(keys),
                "cache_prefix": self.CACHE_PREFIX,
                "default_ttl": self.ttl,
            }

            return stats

        except Exception as e:
            logger.error(f"Error getting cache statistics: {e}")
            return {"error": str(e)}

    async def batch_get(self, domains: list) -> dict:
        """Get multiple domain reputations from cache.

        Args:
            domains: List of domain names

        Returns:
            Dictionary mapping domains to cached reputation data
        """
        try:
            results = {}

            for domain in domains:
                reputation = await self.get(domain)
                if reputation:
                    results[domain] = reputation

            logger.debug(f"Batch get: {len(results)}/{len(domains)} cache hits")
            return results

        except Exception as e:
            logger.error(f"Error in batch get: {e}")
            return {}

    async def batch_set(
        self,
        reputation_data: dict,
        ttl: Optional[int] = None,
    ) -> int:
        """Set multiple domain reputations in cache.

        Args:
            reputation_data: Dictionary mapping domains to reputation data
            ttl: Optional custom TTL in seconds

        Returns:
            Number of entries successfully cached
        """
        try:
            count = 0
            ttl = ttl or self.ttl

            for domain, data in reputation_data.items():
                if await self.set(domain, data, ttl):
                    count += 1

            logger.debug(f"Batch set: {count}/{len(reputation_data)} entries cached")
            return count

        except Exception as e:
            logger.error(f"Error in batch set: {e}")
            return 0
