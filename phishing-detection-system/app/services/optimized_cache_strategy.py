"""Optimized Redis caching strategy."""

import logging
import hashlib
import json
from typing import Optional, Any, Dict, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class OptimizedCacheStrategy:
    """
    Optimized caching strategy for Redis.
    
    Features:
    - Multi-tier TTL strategy
    - Cache key optimization
    - Batch operations
    - Cache warming
    - Eviction policy management
    """

    def __init__(self, redis_client):
        """Initialize optimized cache strategy."""
        self.redis = redis_client
        
        # TTL tiers (in seconds)
        self.TTL_SHORT = 300  # 5 minutes - for volatile data
        self.TTL_MEDIUM = 3600  # 1 hour - for semi-stable data
        self.TTL_LONG = 86400  # 24 hours - for stable data
        self.TTL_EXTENDED = 604800  # 7 days - for very stable data

    def _generate_cache_key(self, prefix: str, identifier: str) -> str:
        """
        Generate optimized cache key.
        
        Args:
            prefix: Key prefix (e.g., 'url', 'domain', 'email')
            identifier: Unique identifier
            
        Returns:
            Optimized cache key
        """
        # Hash long identifiers to keep keys short
        if len(identifier) > 100:
            identifier_hash = hashlib.sha256(identifier.encode()).hexdigest()[:16]
            return f"{prefix}:{identifier_hash}"
        return f"{prefix}:{identifier}"

    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None
        """
        try:
            value = await self.redis.get(key)
            if value:
                logger.debug(f"Cache hit: {key}")
                return json.loads(value)
            logger.debug(f"Cache miss: {key}")
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tier: str = "medium"
    ) -> bool:
        """
        Set value in cache with TTL.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Custom TTL in seconds (overrides tier)
            tier: TTL tier (short, medium, long, extended)
            
        Returns:
            True if successful
        """
        try:
            # Determine TTL
            if ttl is None:
                ttl = self._get_ttl_for_tier(tier)
            
            # Serialize value
            serialized = json.dumps(value)
            
            # Set with TTL
            await self.redis.setex(key, ttl, serialized)
            logger.debug(f"Cache set: {key} (TTL: {ttl}s)")
            return True
            
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False

    async def mget(self, keys: List[str]) -> Dict[str, Any]:
        """
        Get multiple values from cache (batch operation).
        
        Args:
            keys: List of cache keys
            
        Returns:
            Dictionary mapping keys to values
        """
        try:
            values = await self.redis.mget(keys)
            result = {}
            
            for key, value in zip(keys, values):
                if value:
                    result[key] = json.loads(value)
            
            hit_rate = len(result) / len(keys) if keys else 0
            logger.debug(f"Batch cache get: {len(keys)} keys, {hit_rate:.2%} hit rate")
            
            return result
            
        except Exception as e:
            logger.error(f"Batch cache get error: {e}")
            return {}

    async def mset(
        self,
        items: Dict[str, Any],
        ttl: Optional[int] = None,
        tier: str = "medium"
    ) -> bool:
        """
        Set multiple values in cache (batch operation).
        
        Args:
            items: Dictionary mapping keys to values
            ttl: Custom TTL in seconds
            tier: TTL tier
            
        Returns:
            True if successful
        """
        try:
            if not items:
                return True
            
            # Determine TTL
            if ttl is None:
                ttl = self._get_ttl_for_tier(tier)
            
            # Use pipeline for batch operations
            pipe = self.redis.pipeline()
            
            for key, value in items.items():
                serialized = json.dumps(value)
                pipe.setex(key, ttl, serialized)
            
            await pipe.execute()
            logger.debug(f"Batch cache set: {len(items)} keys (TTL: {ttl}s)")
            return True
            
        except Exception as e:
            logger.error(f"Batch cache set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """
        Delete key from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if successful
        """
        try:
            await self.redis.delete(key)
            logger.debug(f"Cache delete: {key}")
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """
        Delete keys matching pattern.
        
        Args:
            pattern: Key pattern (e.g., 'url:*')
            
        Returns:
            Number of keys deleted
        """
        try:
            keys = []
            async for key in self.redis.scan_iter(match=pattern):
                keys.append(key)
            
            if keys:
                deleted = await self.redis.delete(*keys)
                logger.info(f"Deleted {deleted} keys matching pattern: {pattern}")
                return deleted
            return 0
            
        except Exception as e:
            logger.error(f"Pattern delete error: {e}")
            return 0

    async def warm_cache(
        self,
        data_loader,
        key_prefix: str,
        tier: str = "long"
    ) -> int:
        """
        Warm cache with frequently accessed data.
        
        Args:
            data_loader: Async function that returns dict of key->value
            key_prefix: Prefix for cache keys
            tier: TTL tier
            
        Returns:
            Number of items cached
        """
        try:
            # Load data
            data = await data_loader()
            
            if not data:
                return 0
            
            # Prepare cache items
            cache_items = {}
            for key, value in data.items():
                cache_key = self._generate_cache_key(key_prefix, key)
                cache_items[cache_key] = value
            
            # Batch set
            await self.mset(cache_items, tier=tier)
            
            logger.info(f"Cache warmed: {len(cache_items)} items with prefix {key_prefix}")
            return len(cache_items)
            
        except Exception as e:
            logger.error(f"Cache warming error: {e}")
            return 0

    async def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        try:
            info = await self.redis.info("stats")
            
            stats = {
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "total_commands": info.get("total_commands_processed", 0),
                "evicted_keys": info.get("evicted_keys", 0),
                "expired_keys": info.get("expired_keys", 0),
            }
            
            # Calculate hit rate
            total_ops = stats["keyspace_hits"] + stats["keyspace_misses"]
            if total_ops > 0:
                stats["hit_rate"] = stats["keyspace_hits"] / total_ops
            else:
                stats["hit_rate"] = 0.0
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}

    async def optimize_memory(self) -> Dict[str, Any]:
        """
        Optimize cache memory usage.
        
        Returns:
            Optimization report
        """
        try:
            # Get memory info
            info = await self.redis.info("memory")
            
            used_memory = info.get("used_memory", 0)
            max_memory = info.get("maxmemory", 0)
            
            report = {
                "used_memory_mb": used_memory / (1024 * 1024),
                "max_memory_mb": max_memory / (1024 * 1024) if max_memory > 0 else "unlimited",
                "memory_usage_percent": (used_memory / max_memory * 100) if max_memory > 0 else 0,
            }
            
            # If memory usage is high, suggest cleanup
            if max_memory > 0 and used_memory / max_memory > 0.8:
                report["recommendation"] = "High memory usage - consider increasing TTL tiers or max memory"
            
            return report
            
        except Exception as e:
            logger.error(f"Error optimizing memory: {e}")
            return {}

    def _get_ttl_for_tier(self, tier: str) -> int:
        """Get TTL for tier."""
        tier_map = {
            "short": self.TTL_SHORT,
            "medium": self.TTL_MEDIUM,
            "long": self.TTL_LONG,
            "extended": self.TTL_EXTENDED,
        }
        return tier_map.get(tier, self.TTL_MEDIUM)

    async def cache_url_analysis(
        self,
        url: str,
        analysis_result: Dict[str, Any]
    ) -> bool:
        """
        Cache URL analysis result with optimized TTL.
        
        Args:
            url: URL analyzed
            analysis_result: Analysis result
            
        Returns:
            True if successful
        """
        key = self._generate_cache_key("url_analysis", url)
        
        # Determine TTL based on verdict
        verdict = analysis_result.get("verdict", "SUSPICIOUS")
        if verdict == "PHISHING":
            tier = "long"  # Cache phishing results longer
        elif verdict == "LEGITIMATE":
            tier = "medium"  # Cache legitimate results medium time
        else:
            tier = "short"  # Cache suspicious results shorter time
        
        return await self.set(key, analysis_result, tier=tier)

    async def cache_domain_reputation(
        self,
        domain: str,
        reputation: Dict[str, Any]
    ) -> bool:
        """
        Cache domain reputation with optimized TTL.
        
        Args:
            domain: Domain name
            reputation: Reputation data
            
        Returns:
            True if successful
        """
        key = self._generate_cache_key("domain_rep", domain)
        
        # Domain reputation is relatively stable
        return await self.set(key, reputation, tier="long")


def get_optimized_cache_strategy(redis_client) -> OptimizedCacheStrategy:
    """Get optimized cache strategy instance."""
    return OptimizedCacheStrategy(redis_client)
