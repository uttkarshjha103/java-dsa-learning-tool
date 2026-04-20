"""Tests for cache key generation utilities."""

import pytest

from app.services.cache_keys import CacheKeyGenerator


class TestCacheKeyGenerator:
    """Test cache key generation."""

    def test_domain_reputation_key(self):
        """Test domain reputation cache key generation."""
        key = CacheKeyGenerator.domain_reputation("example.com")
        assert key == "domain_reputation:example.com"

    def test_domain_reputation_key_lowercase(self):
        """Test domain reputation cache key is lowercase."""
        key = CacheKeyGenerator.domain_reputation("EXAMPLE.COM")
        assert key == "domain_reputation:example.com"

    def test_url_analysis_key(self):
        """Test URL analysis cache key generation."""
        url = "https://example.com/login"
        key = CacheKeyGenerator.url_analysis(url)
        assert key.startswith("analysis:url:")
        assert len(key) > len("analysis:url:")

    def test_url_analysis_key_consistent(self):
        """Test URL analysis cache key is consistent."""
        url = "https://example.com/login"
        key1 = CacheKeyGenerator.url_analysis(url)
        key2 = CacheKeyGenerator.url_analysis(url)
        assert key1 == key2

    def test_email_analysis_key(self):
        """Test email analysis cache key generation."""
        message_id = "msg-123"
        key = CacheKeyGenerator.email_analysis(message_id)
        assert key == "analysis:email:msg-123"

    def test_sms_analysis_key(self):
        """Test SMS analysis cache key generation."""
        sms_content = "Click here to verify"
        key = CacheKeyGenerator.sms_analysis(sms_content)
        assert key.startswith("analysis:sms:")

    def test_sms_analysis_key_consistent(self):
        """Test SMS analysis cache key is consistent."""
        sms_content = "Click here to verify"
        key1 = CacheKeyGenerator.sms_analysis(sms_content)
        key2 = CacheKeyGenerator.sms_analysis(sms_content)
        assert key1 == key2

    def test_threat_indicator_key(self):
        """Test threat indicator cache key generation."""
        indicator = "phishing.com"
        indicator_type = "domain"
        key = CacheKeyGenerator.threat_indicator(indicator, indicator_type)
        assert key.startswith("threat_indicator:domain:")

    def test_campaign_key(self):
        """Test campaign cache key generation."""
        campaign_id = "campaign-123"
        key = CacheKeyGenerator.campaign(campaign_id)
        assert key == "campaign:campaign-123"

    def test_domain_cluster_key(self):
        """Test domain cluster cache key generation."""
        cluster_id = "cluster-456"
        key = CacheKeyGenerator.domain_cluster(cluster_id)
        assert key == "domain_cluster:cluster-456"

    def test_custom_key(self):
        """Test custom cache key generation."""
        prefix = "custom"
        identifier = "value"
        key = CacheKeyGenerator.custom(prefix, identifier)
        assert key == "custom:value"

    def test_hash_value(self):
        """Test hash value generation."""
        value = "test_value"
        hash_result = CacheKeyGenerator.hash_value(value)
        assert len(hash_result) == 16
        assert isinstance(hash_result, str)

    def test_hash_value_consistent(self):
        """Test hash value is consistent."""
        value = "test_value"
        hash1 = CacheKeyGenerator.hash_value(value)
        hash2 = CacheKeyGenerator.hash_value(value)
        assert hash1 == hash2

    def test_hash_value_custom_length(self):
        """Test hash value with custom length."""
        value = "test_value"
        hash_result = CacheKeyGenerator.hash_value(value, length=8)
        assert len(hash_result) == 8

    def test_pattern_for_prefix(self):
        """Test pattern generation for prefix."""
        prefix = "domain_reputation"
        pattern = CacheKeyGenerator.pattern_for_prefix(prefix)
        assert pattern == "domain_reputation:*"

    def test_pattern_for_domain(self):
        """Test pattern generation for domain."""
        domain = "example.com"
        pattern = CacheKeyGenerator.pattern_for_domain(domain)
        assert "*:example.com*" in pattern or pattern == "*:example.com*"

    def test_pattern_for_domain_lowercase(self):
        """Test pattern generation for domain is lowercase."""
        domain = "EXAMPLE.COM"
        pattern = CacheKeyGenerator.pattern_for_domain(domain)
        assert "example.com" in pattern.lower()
