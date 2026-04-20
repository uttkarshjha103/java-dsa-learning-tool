"""Tests for optimized cache strategy."""

import pytest
import json
from unittest.mock import AsyncMock, MagicMock
from app.services.optimized_cache_strategy import OptimizedCacheStrategy


@pytest.mark.asyncio
async def test_cache_key_generation():
    """Test cache key generation."""
    redis_mock = AsyncMock()
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Short identifier
    key1 = cache._generate_cache_key("url", "https://example.com")
    assert key1 == "url:https://example.com"
    
    # Long identifier (should be hashed)
    long_url = "https://example.com/" + "a" * 200
    key2 = cache._generate_cache_key("url", long_url)
    assert key2.startswith("url:")
    assert len(key2) < len(long_url)


@pytest.mark.asyncio
async def test_get_cache():
    """Test getting value from cache."""
    redis_mock = AsyncMock()
    redis_mock.get = AsyncMock(return_value=json.dumps({"result": "success"}))
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Get value
    result = await cache.get("test_key")
    
    assert result == {"result": "success"}
    redis_mock.get.assert_called_once_with("test_key")


@pytest.mark.asyncio
async def test_get_cache_miss():
    """Test cache miss."""
    redis_mock = AsyncMock()
    redis_mock.get = AsyncMock(return_value=None)
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Get value
    result = await cache.get("test_key")
    
    assert result is None


@pytest.mark.asyncio
async def test_set_cache():
    """Test setting value in cache."""
    redis_mock = AsyncMock()
    redis_mock.setex = AsyncMock()
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Set value
    success = await cache.set("test_key", {"data": "test"}, tier="medium")
    
    assert success is True
    redis_mock.setex.assert_called_once()
    
    # Verify TTL
    call_args = redis_mock.setex.call_args
    assert call_args[0][0] == "test_key"
    assert call_args[0][1] == cache.TTL_MEDIUM


@pytest.mark.asyncio
async def test_set_cache_with_custom_ttl():
    """Test setting cache with custom TTL."""
    redis_mock = AsyncMock()
    redis_mock.setex = AsyncMock()
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Set value with custom TTL
    success = await cache.set("test_key", {"data": "test"}, ttl=600)
    
    assert success is True
    
    # Verify custom TTL was used
    call_args = redis_mock.setex.call_args
    assert call_args[0][1] == 600


@pytest.mark.asyncio
async def test_batch_get():
    """Test batch get operation."""
    redis_mock = AsyncMock()
    redis_mock.mget = AsyncMock(return_value=[
        json.dumps({"key1": "value1"}),
        None,
        json.dumps({"key3": "value3"}),
    ])
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Batch get
    result = await cache.mget(["key1", "key2", "key3"])
    
    assert len(result) == 2
    assert "key1" in result
    assert "key3" in result
    assert "key2" not in result


@pytest.mark.asyncio
async def test_batch_set():
    """Test batch set operation."""
    redis_mock = AsyncMock()
    
    # Mock pipeline
    mock_pipeline = AsyncMock()
    mock_pipeline.setex = MagicMock()
    mock_pipeline.execute = AsyncMock()
    redis_mock.pipeline = MagicMock(return_value=mock_pipeline)
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Batch set
    items = {
        "key1": {"data": "value1"},
        "key2": {"data": "value2"},
    }
    success = await cache.mset(items, tier="long")
    
    assert success is True
    assert mock_pipeline.setex.call_count == 2
    mock_pipeline.execute.assert_called_once()


@pytest.mark.asyncio
async def test_delete_cache():
    """Test deleting from cache."""
    redis_mock = AsyncMock()
    redis_mock.delete = AsyncMock()
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Delete
    success = await cache.delete("test_key")
    
    assert success is True
    redis_mock.delete.assert_called_once_with("test_key")


@pytest.mark.asyncio
async def test_cache_url_analysis():
    """Test caching URL analysis with tier selection."""
    redis_mock = AsyncMock()
    redis_mock.setex = AsyncMock()
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Cache phishing result (should use long tier)
    phishing_result = {"verdict": "PHISHING", "confidence": 0.95}
    await cache.cache_url_analysis("https://evil.com", phishing_result)
    
    # Verify long TTL was used
    call_args = redis_mock.setex.call_args
    assert call_args[0][1] == cache.TTL_LONG
    
    # Cache legitimate result (should use medium tier)
    redis_mock.setex.reset_mock()
    legitimate_result = {"verdict": "LEGITIMATE", "confidence": 0.90}
    await cache.cache_url_analysis("https://google.com", legitimate_result)
    
    call_args = redis_mock.setex.call_args
    assert call_args[0][1] == cache.TTL_MEDIUM


@pytest.mark.asyncio
async def test_cache_domain_reputation():
    """Test caching domain reputation."""
    redis_mock = AsyncMock()
    redis_mock.setex = AsyncMock()
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Cache domain reputation
    reputation = {"score": 85, "is_phishing": False}
    await cache.cache_domain_reputation("example.com", reputation)
    
    # Verify long TTL was used (domain reputation is stable)
    call_args = redis_mock.setex.call_args
    assert call_args[0][1] == cache.TTL_LONG


@pytest.mark.asyncio
async def test_get_cache_stats():
    """Test getting cache statistics."""
    redis_mock = AsyncMock()
    redis_mock.info = AsyncMock(return_value={
        "keyspace_hits": 1000,
        "keyspace_misses": 200,
        "total_commands_processed": 5000,
        "evicted_keys": 10,
        "expired_keys": 50,
    })
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Get stats
    stats = await cache.get_cache_stats()
    
    assert stats["keyspace_hits"] == 1000
    assert stats["keyspace_misses"] == 200
    assert stats["hit_rate"] == pytest.approx(0.833, 0.01)  # 1000/(1000+200)


@pytest.mark.asyncio
async def test_optimize_memory():
    """Test memory optimization."""
    redis_mock = AsyncMock()
    redis_mock.info = AsyncMock(return_value={
        "used_memory": 850 * 1024 * 1024,  # 850 MB
        "maxmemory": 1000 * 1024 * 1024,  # 1000 MB
    })
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Get memory report
    report = await cache.optimize_memory()
    
    assert report["used_memory_mb"] == pytest.approx(850, 0.1)
    assert report["max_memory_mb"] == pytest.approx(1000, 0.1)
    assert report["memory_usage_percent"] == pytest.approx(85, 0.1)
    assert "recommendation" in report  # Should recommend action at >80% usage
