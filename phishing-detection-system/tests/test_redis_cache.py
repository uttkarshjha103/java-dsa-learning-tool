"""Tests for Redis caching layer."""

import json

import pytest
from redis.asyncio import Redis

from app.core.redis_manager import RedisConnectionManager
from app.services.analysis_results_cache import AnalysisResultsCache
from app.services.cache_invalidation import CacheInvalidationManager
from app.services.cache_keys import CacheKeyGenerator
from app.services.domain_reputation_cache import DomainReputationCache


@pytest.fixture
async def redis_manager():
    """Create Redis connection manager for testing."""
    manager = RedisConnectionManager(
        url="redis://localhost:6379/1",  # Use DB 1 for testing
        max_connections=10,
    )

    try:
        client = await manager.connect()
        yield manager, client
    finally:
        # Clean up
        if manager.is_connected:
            await manager.flush_db()
            await manager.disconnect()


@pytest.mark.asyncio
async def test_redis_connection(redis_manager):
    """Test Redis connection."""
    manager, client = redis_manager

    assert manager.is_connected is True
    assert client is not None


@pytest.mark.asyncio
async def test_redis_health_check(redis_manager):
    """Test Redis health check."""
    manager, _ = redis_manager

    is_healthy = await manager.health_check()
    assert is_healthy is True


@pytest.mark.asyncio
async def test_redis_get_client(redis_manager):
    """Test getting Redis client."""
    manager, _ = redis_manager

    client = manager.get_client()
    assert client is not None


@pytest.mark.asyncio
async def test_redis_get_info(redis_manager):
    """Test getting Redis server info."""
    manager, _ = redis_manager

    info = await manager.get_info()
    assert isinstance(info, dict)
    assert "redis_version" in info


@pytest.mark.asyncio
async def test_domain_reputation_cache_set_get(redis_manager):
    """Test domain reputation cache set and get."""
    _, client = redis_manager
    cache = DomainReputationCache(client)

    domain = "example.com"
    reputation_data = {
        "domain": domain,
        "score": 95,
        "is_phishing": False,
        "threat_count": 0,
    }

    # Set cache
    result = await cache.set(domain, reputation_data)
    assert result is True

    # Get cache
    cached = await cache.get(domain)
    assert cached is not None
    assert cached["domain"] == domain
    assert cached["score"] == 95


@pytest.mark.asyncio
async def test_domain_reputation_cache_miss(redis_manager):
    """Test domain reputation cache miss."""
    _, client = redis_manager
    cache = DomainReputationCache(client)

    cached = await cache.get("nonexistent.com")
    assert cached is None


@pytest.mark.asyncio
async def test_domain_reputation_cache_delete(redis_manager):
    """Test domain reputation cache delete."""
    _, client = redis_manager
    cache = DomainReputationCache(client)

    domain = "example.com"
    reputation_data = {"domain": domain, "score": 95}

    # Set and delete
    await cache.set(domain, reputation_data)
    result = await cache.delete(domain)
    assert result is True

    # Verify deleted
    cached = await cache.get(domain)
    assert cached is None


@pytest.mark.asyncio
async def test_domain_reputation_cache_exists(redis_manager):
    """Test domain reputation cache exists check."""
    _, client = redis_manager
    cache = DomainReputationCache(client)

    domain = "example.com"
    reputation_data = {"domain": domain, "score": 95}

    # Set and check
    await cache.set(domain, reputation_data)
    exists = await cache.exists(domain)
    assert exists is True

    # Delete and check
    await cache.delete(domain)
    exists = await cache.exists(domain)
    assert exists is False


@pytest.mark.asyncio
async def test_domain_reputation_cache_ttl(redis_manager):
    """Test domain reputation cache TTL."""
    _, client = redis_manager
    cache = DomainReputationCache(client, ttl_seconds=10)

    domain = "example.com"
    reputation_data = {"domain": domain, "score": 95}

    await cache.set(domain, reputation_data)
    ttl = await cache.get_ttl(domain)

    # TTL should be close to 10 seconds
    assert ttl > 0
    assert ttl <= 10


@pytest.mark.asyncio
async def test_domain_reputation_batch_operations(redis_manager):
    """Test domain reputation batch operations."""
    _, client = redis_manager
    cache = DomainReputationCache(client)

    domains_data = {
        "google.com": {"score": 95, "is_phishing": False},
        "phishing.com": {"score": 10, "is_phishing": True},
        "suspicious.com": {"score": 50, "is_phishing": False},
    }

    # Batch set
    count = await cache.batch_set(domains_data)
    assert count == 3

    # Batch get
    results = await cache.batch_get(list(domains_data.keys()))
    assert len(results) == 3
    assert results["google.com"]["score"] == 95


@pytest.mark.asyncio
async def test_url_analysis_cache_set_get(redis_manager):
    """Test URL analysis cache set and get."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client)

    url = "https://example.com/login"
    analysis_result = {
        "url": url,
        "is_phishing": False,
        "confidence": 0.95,
        "risk_score": 5.0,
    }

    # Set cache
    result = await cache.set_url_analysis(url, analysis_result)
    assert result is True

    # Get cache
    cached = await cache.get_url_analysis(url)
    assert cached is not None
    assert cached["is_phishing"] is False
    assert cached["confidence"] == 0.95


@pytest.mark.asyncio
async def test_email_analysis_cache_set_get(redis_manager):
    """Test email analysis cache set and get."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client)

    message_id = "msg-123"
    analysis_result = {
        "message_id": message_id,
        "is_phishing": True,
        "confidence": 0.92,
    }

    # Set cache
    result = await cache.set_email_analysis(message_id, analysis_result)
    assert result is True

    # Get cache
    cached = await cache.get_email_analysis(message_id)
    assert cached is not None
    assert cached["is_phishing"] is True


@pytest.mark.asyncio
async def test_sms_analysis_cache_set_get(redis_manager):
    """Test SMS analysis cache set and get."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client)

    sms_content = "Click here to verify your account"
    sms_hash = CacheKeyGenerator.hash_value(sms_content)
    analysis_result = {
        "sms_hash": sms_hash,
        "is_phishing": True,
        "confidence": 0.88,
    }

    # Set cache
    result = await cache.set_sms_analysis(sms_hash, analysis_result)
    assert result is True

    # Get cache
    cached = await cache.get_sms_analysis(sms_hash)
    assert cached is not None
    assert cached["is_phishing"] is True


@pytest.mark.asyncio
async def test_analysis_cache_invalidate_url(redis_manager):
    """Test URL analysis cache invalidation."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client)

    url = "https://example.com/login"
    analysis_result = {"url": url, "is_phishing": False}

    await cache.set_url_analysis(url, analysis_result)
    result = await cache.invalidate_url(url)
    assert result is True

    cached = await cache.get_url_analysis(url)
    assert cached is None


@pytest.mark.asyncio
async def test_analysis_cache_clear_all(redis_manager):
    """Test clearing all analysis cache."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client)

    # Set multiple entries
    await cache.set_url_analysis("https://example.com", {"is_phishing": False})
    await cache.set_email_analysis("msg-123", {"is_phishing": True})

    # Clear all
    result = await cache.clear_all()
    assert result is True

    # Verify cleared
    url_cached = await cache.get_url_analysis("https://example.com")
    email_cached = await cache.get_email_analysis("msg-123")
    assert url_cached is None
    assert email_cached is None


@pytest.mark.asyncio
async def test_analysis_cache_stats(redis_manager):
    """Test analysis cache statistics."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client)

    # Set multiple entries
    await cache.set_url_analysis("https://example.com", {"is_phishing": False})
    await cache.set_email_analysis("msg-123", {"is_phishing": True})

    stats = await cache.get_cache_stats()
    assert stats["total_entries"] == 2
    assert stats["by_type"]["url"] == 1
    assert stats["by_type"]["email"] == 1


@pytest.mark.asyncio
async def test_cache_key_generator_domain_reputation(redis_manager):
    """Test cache key generation for domain reputation."""
    key = CacheKeyGenerator.domain_reputation("example.com")
    assert key == "domain_reputation:example.com"


@pytest.mark.asyncio
async def test_cache_key_generator_url_analysis(redis_manager):
    """Test cache key generation for URL analysis."""
    url = "https://example.com/login"
    key = CacheKeyGenerator.url_analysis(url)
    assert key.startswith("analysis:url:")


@pytest.mark.asyncio
async def test_cache_key_generator_email_analysis(redis_manager):
    """Test cache key generation for email analysis."""
    message_id = "msg-123"
    key = CacheKeyGenerator.email_analysis(message_id)
    assert key == "analysis:email:msg-123"


@pytest.mark.asyncio
async def test_cache_invalidation_by_domain(redis_manager):
    """Test cache invalidation by domain."""
    _, client = redis_manager
    invalidation = CacheInvalidationManager(client)

    # Set some cache entries
    domain = "example.com"
    key1 = CacheKeyGenerator.domain_reputation(domain)
    key2 = CacheKeyGenerator.threat_indicator(domain, "domain")

    await client.set(key1, json.dumps({"score": 95}))
    await client.set(key2, json.dumps({"threat": True}))

    # Invalidate by domain
    deleted = await invalidation.invalidate_by_domain(domain)
    assert deleted == 2


@pytest.mark.asyncio
async def test_cache_invalidation_by_prefix(redis_manager):
    """Test cache invalidation by prefix."""
    _, client = redis_manager
    invalidation = CacheInvalidationManager(client)

    # Set some cache entries
    await client.set("domain_reputation:example.com", json.dumps({"score": 95}))
    await client.set("domain_reputation:phishing.com", json.dumps({"score": 10}))

    # Invalidate by prefix
    deleted = await invalidation.invalidate_by_prefix("domain_reputation")
    assert deleted == 2


@pytest.mark.asyncio
async def test_cache_invalidation_url_analysis(redis_manager):
    """Test URL analysis cache invalidation."""
    _, client = redis_manager
    invalidation = CacheInvalidationManager(client)

    url = "https://example.com"
    key = CacheKeyGenerator.url_analysis(url)
    await client.set(key, json.dumps({"is_phishing": False}))

    result = await invalidation.invalidate_url_analysis(url)
    assert result is True

    exists = await client.exists(key)
    assert exists == 0


@pytest.mark.asyncio
async def test_cache_invalidation_set_expiration(redis_manager):
    """Test setting cache expiration."""
    _, client = redis_manager
    invalidation = CacheInvalidationManager(client)

    key = "test_key"
    await client.set(key, "test_value")

    result = await invalidation.set_expiration(key, 10)
    assert result is True

    ttl = await invalidation.get_expiration(key)
    assert ttl > 0
    assert ttl <= 10


@pytest.mark.asyncio
async def test_cache_invalidation_extend_expiration(redis_manager):
    """Test extending cache expiration."""
    _, client = redis_manager
    invalidation = CacheInvalidationManager(client)

    key = "test_key"
    await client.set(key, "test_value")
    await invalidation.set_expiration(key, 10)

    initial_ttl = await invalidation.get_expiration(key)
    result = await invalidation.extend_expiration(key, 5)
    assert result is True

    new_ttl = await invalidation.get_expiration(key)
    assert new_ttl > initial_ttl


@pytest.mark.asyncio
async def test_redis_disconnect(redis_manager):
    """Test Redis disconnect."""
    manager, _ = redis_manager

    await manager.disconnect()
    assert manager.is_connected is False


@pytest.mark.asyncio
async def test_redis_flush_db(redis_manager):
    """Test Redis database flush."""
    manager, client = redis_manager

    # Set some data
    await client.set("test_key", "test_value")

    # Flush database
    result = await manager.flush_db()
    assert result is True

    # Verify flushed
    value = await client.get("test_key")
    assert value is None


@pytest.mark.asyncio
async def test_domain_reputation_cache_custom_ttl(redis_manager):
    """Test domain reputation cache with custom TTL."""
    _, client = redis_manager
    cache = DomainReputationCache(client, ttl_seconds=5)

    domain = "example.com"
    reputation_data = {"domain": domain, "score": 95}

    # Set with custom TTL
    await cache.set(domain, reputation_data, ttl=3)
    ttl = await cache.get_ttl(domain)

    assert ttl > 0
    assert ttl <= 3


@pytest.mark.asyncio
async def test_analysis_cache_custom_ttl(redis_manager):
    """Test analysis cache with custom TTL."""
    _, client = redis_manager
    cache = AnalysisResultsCache(client, ttl_seconds=5)

    url = "https://example.com"
    analysis_result = {"url": url, "is_phishing": False}

    # Set with custom TTL
    await cache.set_url_analysis(url, analysis_result, ttl=3)

    # Get TTL
    key = CacheKeyGenerator.url_analysis(url)
    ttl = await client.ttl(key)

    assert ttl > 0
    assert ttl <= 3
