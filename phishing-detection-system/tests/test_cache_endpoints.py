"""Tests for cache management and retrieval endpoints."""

import json
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch

from app.models.user import TokenData
from app.services.analysis_results_cache import AnalysisResultsCache

# Test data
MOCK_SCAN_ID = "550e8400-e29b-41d4-a716-446655440000"
MOCK_URL = "https://example.com"
MOCK_ANALYSIS_RESULT = {
    "scan_id": MOCK_SCAN_ID,
    "url": MOCK_URL,
    "verdict": "PHISHING",
    "confidence": 0.95,
    "risk_score": 85.0,
    "recommended_action": "BLOCK - High confidence phishing detected",
    "timestamp": datetime.now().isoformat(),
    "analysis_time_ms": 45
}


@pytest.fixture
def mock_redis():
    """Create a mock Redis client."""
    redis = AsyncMock()
    redis.get = AsyncMock()
    redis.set = AsyncMock()
    redis.delete = AsyncMock()
    redis.keys = AsyncMock()
    redis.ttl = AsyncMock(return_value=86400)
    redis.incr = AsyncMock(return_value=1)
    redis.expire = AsyncMock()
    redis.info = AsyncMock(return_value={"used_memory_human": "10MB"})
    return redis


class TestAnalysisResultsCacheService:
    """Tests for AnalysisResultsCache service."""

    @pytest.mark.asyncio
    async def test_cache_url_analysis_result(self, mock_redis):
        """Test caching URL analysis result."""
        cache = AnalysisResultsCache(mock_redis)
        
        result = await cache.set_url_analysis(
            MOCK_URL,
            MOCK_ANALYSIS_RESULT
        )
        
        assert result is True
        mock_redis.setex.assert_called_once()

    @pytest.mark.asyncio
    async def test_retrieve_cached_url_analysis(self, mock_redis):
        """Test retrieving cached URL analysis."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.get.return_value = json.dumps(MOCK_ANALYSIS_RESULT).encode()
        
        result = await cache.get_url_analysis(MOCK_URL)
        
        assert result is not None
        assert result["verdict"] == "PHISHING"
        assert result["confidence"] == 0.95

    @pytest.mark.asyncio
    async def test_cache_miss_returns_none(self, mock_redis):
        """Test that cache miss returns None."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.get.return_value = None
        
        result = await cache.get_url_analysis(MOCK_URL)
        
        assert result is None

    @pytest.mark.asyncio
    async def test_invalidate_url_cache(self, mock_redis):
        """Test invalidating URL cache."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.delete.return_value = 1
        
        result = await cache.invalidate_url(MOCK_URL)
        
        assert result is True
        mock_redis.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_clear_all_cache(self, mock_redis):
        """Test clearing all cache."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.keys.side_effect = [
            [b"analysis:url:abc123", b"analysis:url:def456"],
            [b"analysis:email:ghi789"],
            [b"analysis:sms:jkl012"]
        ]
        mock_redis.delete.return_value = 5
        
        result = await cache.clear_all()
        
        assert result is True

    @pytest.mark.asyncio
    async def test_get_cache_statistics(self, mock_redis):
        """Test getting cache statistics."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.keys.side_effect = [
            [b"analysis:url:abc123", b"analysis:url:def456"],
            [b"analysis:email:ghi789"],
            [b"analysis:sms:jkl012"]
        ]
        
        stats = await cache.get_cache_stats()
        
        assert "total_entries" in stats
        assert "by_type" in stats
        assert stats["by_type"]["url"] == 2
        assert stats["by_type"]["email"] == 1
        assert stats["by_type"]["sms"] == 1

    @pytest.mark.asyncio
    async def test_cache_email_analysis(self, mock_redis):
        """Test caching email analysis result."""
        cache = AnalysisResultsCache(mock_redis)
        message_id = "msg_12345"
        
        result = await cache.set_email_analysis(
            message_id,
            MOCK_ANALYSIS_RESULT
        )
        
        assert result is True
        mock_redis.setex.assert_called_once()

    @pytest.mark.asyncio
    async def test_cache_sms_analysis(self, mock_redis):
        """Test caching SMS analysis result."""
        cache = AnalysisResultsCache(mock_redis)
        sms_hash = "sms_hash_12345"
        
        result = await cache.set_sms_analysis(
            sms_hash,
            MOCK_ANALYSIS_RESULT
        )
        
        assert result is True
        mock_redis.setex.assert_called_once()

    @pytest.mark.asyncio
    async def test_cache_with_custom_ttl(self, mock_redis):
        """Test caching with custom TTL."""
        cache = AnalysisResultsCache(mock_redis)
        custom_ttl = 3600  # 1 hour
        
        result = await cache.set_url_analysis(
            MOCK_URL,
            MOCK_ANALYSIS_RESULT,
            ttl=custom_ttl
        )
        
        assert result is True
        # Verify setex was called with custom TTL
        call_args = mock_redis.setex.call_args
        assert call_args[0][1] == custom_ttl

    @pytest.mark.asyncio
    async def test_cache_invalid_data_returns_false(self, mock_redis):
        """Test that caching invalid data returns False."""
        cache = AnalysisResultsCache(mock_redis)
        
        # Try to cache non-dict data
        result = await cache.set_url_analysis(
            MOCK_URL,
            "not a dict"
        )
        
        assert result is False

    @pytest.mark.asyncio
    async def test_cache_key_generation_for_long_urls(self, mock_redis):
        """Test cache key generation for long URLs."""
        cache = AnalysisResultsCache(mock_redis)
        long_url = "https://example.com/" + "a" * 1000
        
        key = cache._get_url_cache_key(long_url)
        
        # Key should be reasonable length (hashed)
        assert len(key) < 100
        assert "analysis:url:" in key

    @pytest.mark.asyncio
    async def test_retrieve_email_analysis(self, mock_redis):
        """Test retrieving cached email analysis."""
        cache = AnalysisResultsCache(mock_redis)
        message_id = "msg_12345"
        mock_redis.get.return_value = json.dumps(MOCK_ANALYSIS_RESULT).encode()
        
        result = await cache.get_email_analysis(message_id)
        
        assert result is not None
        assert result["verdict"] == "PHISHING"

    @pytest.mark.asyncio
    async def test_retrieve_sms_analysis(self, mock_redis):
        """Test retrieving cached SMS analysis."""
        cache = AnalysisResultsCache(mock_redis)
        sms_hash = "sms_hash_12345"
        mock_redis.get.return_value = json.dumps(MOCK_ANALYSIS_RESULT).encode()
        
        result = await cache.get_sms_analysis(sms_hash)
        
        assert result is not None
        assert result["verdict"] == "PHISHING"

    @pytest.mark.asyncio
    async def test_invalidate_email_cache(self, mock_redis):
        """Test invalidating email cache."""
        cache = AnalysisResultsCache(mock_redis)
        message_id = "msg_12345"
        mock_redis.delete.return_value = 1
        
        result = await cache.invalidate_email(message_id)
        
        assert result is True

    @pytest.mark.asyncio
    async def test_invalidate_sms_cache(self, mock_redis):
        """Test invalidating SMS cache."""
        cache = AnalysisResultsCache(mock_redis)
        sms_hash = "sms_hash_12345"
        mock_redis.delete.return_value = 1
        
        result = await cache.invalidate_sms(sms_hash)
        
        assert result is True

    @pytest.mark.asyncio
    async def test_cache_error_handling(self, mock_redis):
        """Test cache error handling."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.get.side_effect = Exception("Redis connection error")
        
        result = await cache.get_url_analysis(MOCK_URL)
        
        # Should return None on error
        assert result is None

    @pytest.mark.asyncio
    async def test_cache_with_different_verdicts(self, mock_redis):
        """Test caching results with different verdicts."""
        cache = AnalysisResultsCache(mock_redis)
        
        for verdict in ["PHISHING", "LEGITIMATE", "SUSPICIOUS"]:
            result_data = MOCK_ANALYSIS_RESULT.copy()
            result_data["verdict"] = verdict
            
            result = await cache.set_url_analysis(
                f"{MOCK_URL}?verdict={verdict}",
                result_data
            )
            
            assert result is True

    @pytest.mark.asyncio
    async def test_cache_with_edge_case_confidence_values(self, mock_redis):
        """Test caching with edge case confidence values."""
        cache = AnalysisResultsCache(mock_redis)
        
        edge_cases = [
            {"confidence": 0.0, "risk_score": 0.0},
            {"confidence": 1.0, "risk_score": 100.0},
            {"confidence": 0.5, "risk_score": 50.0},
        ]
        
        for i, case in enumerate(edge_cases):
            result_data = MOCK_ANALYSIS_RESULT.copy()
            result_data.update(case)
            
            result = await cache.set_url_analysis(
                f"{MOCK_URL}?case={i}",
                result_data
            )
            
            assert result is True

    @pytest.mark.asyncio
    async def test_cache_statistics_with_empty_cache(self, mock_redis):
        """Test cache statistics when cache is empty."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.keys.side_effect = [[], [], []]
        
        stats = await cache.get_cache_stats()
        
        assert stats["total_entries"] == 0
        assert stats["by_type"]["url"] == 0
        assert stats["by_type"]["email"] == 0
        assert stats["by_type"]["sms"] == 0

    @pytest.mark.asyncio
    async def test_cache_clear_with_no_entries(self, mock_redis):
        """Test clearing cache when no entries exist."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.keys.side_effect = [[], [], []]
        
        result = await cache.clear_all()
        
        assert result is True

    @pytest.mark.asyncio
    async def test_cache_invalidate_nonexistent_entry(self, mock_redis):
        """Test invalidating non-existent cache entry."""
        cache = AnalysisResultsCache(mock_redis)
        mock_redis.delete.return_value = 0
        
        result = await cache.invalidate_url("nonexistent.com")
        
        assert result is False

    @pytest.mark.asyncio
    async def test_cache_key_consistency(self, mock_redis):
        """Test that cache keys are consistent."""
        cache = AnalysisResultsCache(mock_redis)
        
        key1 = cache._get_url_cache_key(MOCK_URL)
        key2 = cache._get_url_cache_key(MOCK_URL)
        
        assert key1 == key2

    @pytest.mark.asyncio
    async def test_cache_different_types_have_different_keys(self, mock_redis):
        """Test that different cache types have different keys."""
        cache = AnalysisResultsCache(mock_redis)
        
        url_key = cache._get_url_cache_key(MOCK_URL)
        email_key = cache._get_email_cache_key("msg_123")
        sms_key = cache._get_sms_cache_key("sms_hash")
        
        assert url_key != email_key
        assert email_key != sms_key
        assert url_key != sms_key
        assert "url" in url_key
        assert "email" in email_key
        assert "sms" in sms_key
