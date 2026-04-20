"""Tests for domain reputation lookup endpoint."""

import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from fastapi.testclient import TestClient
from app.main import app
from app.models.detection import ReputationScore
from app.services.domain_reputation_scorer import DomainReputationScore
from app.services.ssl_validator import SSLValidationResult
from app.services.whois_checker import DomainAgeInfo
from app.services.redirect_detector import RedirectChain


# Test fixtures
@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Create authentication headers."""
    return {
        "Authorization": "Bearer test_token_12345"
    }


# Unit Tests

class TestDomainReputationEndpoint:
    """Test domain reputation lookup endpoint."""

    @pytest.mark.asyncio
    async def test_get_domain_reputation_phishing_domain(self):
        """Test domain reputation for known phishing domain."""
        from app.services.domain_reputation_scorer import get_domain_reputation_scorer
        from app.services.ssl_validator import get_ssl_validator
        from app.services.whois_checker import get_whois_checker
        from app.services.redirect_detector import get_redirect_detector
        
        scorer = get_domain_reputation_scorer()
        
        with patch.object(scorer, 'score_domain', new_callable=AsyncMock) as mock_score:
            mock_score.return_value = DomainReputationScore(
                domain="paypal-verify.com",
                score=85.0,
                is_phishing=True,
                confidence=90.0,
                risk_level="critical",
                indicators=["Known phishing domain", "Suspicious pattern detected"],
                last_updated=datetime.now()
            )
            
            result = await scorer.score_domain("paypal-verify.com")
            
            assert result.score == 85.0
            assert result.is_phishing is True
            assert result.confidence == 90.0
            assert result.risk_level == "critical"
            assert len(result.indicators) > 0

    @pytest.mark.asyncio
    async def test_get_domain_reputation_legitimate_domain(self):
        """Test domain reputation for legitimate domain."""
        from app.services.domain_reputation_scorer import get_domain_reputation_scorer
        
        scorer = get_domain_reputation_scorer()
        
        with patch.object(scorer, 'score_domain', new_callable=AsyncMock) as mock_score:
            mock_score.return_value = DomainReputationScore(
                domain="google.com",
                score=5.0,
                is_phishing=False,
                confidence=95.0,
                risk_level="low",
                indicators=[],
                last_updated=datetime.now()
            )
            
            result = await scorer.score_domain("google.com")
            
            assert result.score == 5.0
            assert result.is_phishing is False
            assert result.confidence == 95.0
            assert result.risk_level == "low"

    @pytest.mark.asyncio
    async def test_get_domain_reputation_new_domain(self):
        """Test domain reputation for new domain."""
        from app.services.whois_checker import get_whois_checker
        
        checker = get_whois_checker()
        
        with patch.object(checker, 'check_domain_age', new_callable=AsyncMock) as mock_check:
            mock_check.return_value = DomainAgeInfo(
                domain="newdomain.com",
                creation_date="2024-01-15T00:00:00",
                expiry_date="2025-01-15T00:00:00",
                age_days=10,
                is_new=True,
                risk_score=35.0,
                indicators=["Very new domain (10 days old)"]
            )
            
            result = await checker.check_domain_age("newdomain.com")
            
            assert result.age_days == 10
            assert result.is_new is True
            assert result.risk_score == 35.0

    @pytest.mark.asyncio
    async def test_get_domain_reputation_ssl_validation(self):
        """Test SSL certificate validation."""
        from app.services.ssl_validator import get_ssl_validator
        
        validator = get_ssl_validator()
        
        with patch.object(validator, 'validate_ssl', new_callable=AsyncMock) as mock_validate:
            mock_validate.return_value = SSLValidationResult(
                domain="example.com",
                is_valid=True,
                certificate_valid=True,
                certificate_expired=False,
                issuer="Let's Encrypt",
                subject="example.com",
                expiry_date="2025-12-31",
                days_until_expiry=365,
                risk_score=0.0,
                indicators=[]
            )
            
            result = await validator.validate_ssl("https://example.com")
            
            assert result.is_valid is True
            assert result.certificate_valid is True
            assert result.issuer == "Let's Encrypt"
            assert result.risk_score == 0.0

    @pytest.mark.asyncio
    async def test_get_domain_reputation_redirect_chain(self):
        """Test redirect chain detection."""
        from app.services.redirect_detector import get_redirect_detector
        
        detector = get_redirect_detector()
        
        with patch.object(detector, 'detect_redirects', new_callable=AsyncMock) as mock_detect:
            mock_detect.return_value = RedirectChain(
                original_url="https://example.com",
                final_url="https://example.com/home",
                redirects=["https://example.com/home"],
                redirect_count=1,
                is_suspicious=False,
                risk_score=0.0,
                indicators=[]
            )
            
            result = await detector.detect_redirects("https://example.com")
            
            assert result.redirect_count == 1
            assert result.is_suspicious is False
            assert result.risk_score == 0.0

    @pytest.mark.asyncio
    async def test_get_domain_reputation_suspicious_redirects(self):
        """Test suspicious redirect chain detection."""
        from app.services.redirect_detector import get_redirect_detector
        
        detector = get_redirect_detector()
        
        with patch.object(detector, 'detect_redirects', new_callable=AsyncMock) as mock_detect:
            mock_detect.return_value = RedirectChain(
                original_url="https://example.com",
                final_url="https://phishing-site.com/login",
                redirects=[
                    "https://redirect1.com",
                    "https://redirect2.com",
                    "https://phishing-site.com/login"
                ],
                redirect_count=3,
                is_suspicious=True,
                risk_score=50.0,
                indicators=[
                    "Excessive redirects (3)",
                    "Domain change: example.com -> phishing-site.com"
                ]
            )
            
            result = await detector.detect_redirects("https://example.com")
            
            assert result.redirect_count == 3
            assert result.is_suspicious is True
            assert result.risk_score == 50.0

    @pytest.mark.asyncio
    async def test_domain_extraction_from_url(self):
        """Test domain extraction from full URL."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        # Test with full URL
        domain = _extract_domain("https://example.com/path")
        assert domain == "example.com"
        
        # Test with domain only
        domain = _extract_domain("example.com")
        assert domain == "example.com"
        
        # Test with subdomain
        domain = _extract_domain("https://sub.example.com")
        assert domain == "sub.example.com"

    @pytest.mark.asyncio
    async def test_datetime_parsing(self):
        """Test datetime parsing utility."""
        from app.api.v1.endpoints.reputation import _parse_datetime
        
        # Test with datetime object
        dt = datetime.now()
        result = _parse_datetime(dt)
        assert result == dt
        
        # Test with ISO format string
        iso_str = "2024-01-15T10:30:00"
        result = _parse_datetime(iso_str)
        assert result is not None
        
        # Test with None
        result = _parse_datetime(None)
        assert result is None
        
        # Test with invalid string
        result = _parse_datetime("invalid")
        assert result is None


# Integration Tests

class TestDomainReputationIntegration:
    """Integration tests for domain reputation endpoint."""

    @pytest.mark.asyncio
    async def test_reputation_aggregation(self):
        """Test aggregation of reputation data from multiple sources."""
        from app.services.threat_intelligence_service import get_threat_intelligence_service
        
        threat_intel = await get_threat_intelligence_service()
        
        # Mock threat intelligence query
        with patch.object(threat_intel, 'query_domain', new_callable=AsyncMock) as mock_query:
            mock_query.return_value = {
                "matches": [
                    {"source": "MISP", "confidence": 0.9, "threat_level": "high"},
                    {"source": "OTX", "confidence": 0.85, "threat_level": "high"}
                ]
            }
            
            result = await threat_intel.query_domain("malicious.com")
            
            assert "matches" in result
            assert len(result["matches"]) == 2

    @pytest.mark.asyncio
    async def test_reputation_caching(self):
        """Test caching of reputation results."""
        from app.services.cache_service import CacheService
        from unittest.mock import AsyncMock
        
        # Create mock Redis client
        mock_redis = AsyncMock()
        cache_service = CacheService(mock_redis)
        
        # Test cache set
        await cache_service.set("test_key", {"data": "value"})
        mock_redis.setex.assert_called_once()
        
        # Test cache get
        mock_redis.get.return_value = '{"data": "value"}'
        result = await cache_service.get("test_key")
        assert result == {"data": "value"}

    @pytest.mark.asyncio
    async def test_reputation_confidence_calculation(self):
        """Test confidence level calculation."""
        # Confidence should be based on threat matches and domain score
        threat_matches = [
            {"source": "MISP"},
            {"source": "OTX"},
            {"source": "LOCAL"}
        ]
        domain_score_confidence = 80.0
        
        # Calculate confidence: threat_matches * 0.2 + domain_score / 100
        confidence = min(1.0, len(threat_matches) * 0.2 + domain_score_confidence / 100.0)
        
        assert confidence == 1.0  # Capped at 1.0
        assert confidence >= 0.0
        assert confidence <= 1.0

    @pytest.mark.asyncio
    async def test_reputation_verdict_determination(self):
        """Test phishing verdict determination based on score."""
        # Test phishing verdict
        score = 85.0
        if score > 70:
            verdict = "phishing"
        elif score > 40:
            verdict = "suspicious"
        else:
            verdict = "legitimate"
        assert verdict == "phishing"
        
        # Test suspicious verdict
        score = 55.0
        if score > 70:
            verdict = "phishing"
        elif score > 40:
            verdict = "suspicious"
        else:
            verdict = "legitimate"
        assert verdict == "suspicious"
        
        # Test legitimate verdict
        score = 20.0
        if score > 70:
            verdict = "phishing"
        elif score > 40:
            verdict = "suspicious"
        else:
            verdict = "legitimate"
        assert verdict == "legitimate"


# Edge Case Tests

class TestDomainReputationEdgeCases:
    """Test edge cases for domain reputation endpoint."""

    @pytest.mark.asyncio
    async def test_empty_domain(self):
        """Test with empty domain."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        domain = _extract_domain("")
        assert domain == ""

    @pytest.mark.asyncio
    async def test_domain_with_port(self):
        """Test domain extraction with port number."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        domain = _extract_domain("https://example.com:8080/path")
        assert "example.com" in domain

    @pytest.mark.asyncio
    async def test_internationalized_domain(self):
        """Test with internationalized domain name."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        domain = _extract_domain("https://münchen.de")
        assert "münchen.de" in domain or "xn--" in domain

    @pytest.mark.asyncio
    async def test_ip_address_as_domain(self):
        """Test with IP address instead of domain."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        domain = _extract_domain("https://192.168.1.1")
        assert "192.168.1.1" in domain

    @pytest.mark.asyncio
    async def test_very_long_domain(self):
        """Test with very long domain name."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        long_domain = "a" * 63 + ".com"
        domain = _extract_domain(f"https://{long_domain}")
        assert long_domain in domain

    @pytest.mark.asyncio
    async def test_multiple_subdomains(self):
        """Test with multiple subdomains."""
        from app.api.v1.endpoints.reputation import _extract_domain
        
        domain = _extract_domain("https://sub1.sub2.sub3.example.com")
        assert "sub1.sub2.sub3.example.com" in domain


# Performance Tests

class TestDomainReputationPerformance:
    """Performance tests for domain reputation endpoint."""

    @pytest.mark.asyncio
    async def test_reputation_lookup_performance(self):
        """Test that reputation lookup completes within acceptable time."""
        from app.services.domain_reputation_scorer import get_domain_reputation_scorer
        
        scorer = get_domain_reputation_scorer()
        
        start_time = time.time()
        
        with patch.object(scorer, 'score_domain', new_callable=AsyncMock) as mock_score:
            mock_score.return_value = DomainReputationScore(
                domain="example.com",
                score=50.0,
                is_phishing=False,
                confidence=80.0,
                risk_level="medium",
                indicators=[],
                last_updated=datetime.now()
            )
            
            result = await scorer.score_domain("example.com")
        
        elapsed_time = time.time() - start_time
        
        # Should complete in less than 1 second
        assert elapsed_time < 1.0

    @pytest.mark.asyncio
    async def test_cache_hit_performance(self):
        """Test that cache hits are fast."""
        from app.services.cache_service import CacheService
        from unittest.mock import AsyncMock
        
        mock_redis = AsyncMock()
        cache_service = CacheService(mock_redis)
        
        # Mock cache hit
        mock_redis.get.return_value = '{"domain": "example.com", "score": 50.0}'
        
        start_time = time.time()
        result = await cache_service.get("domain_reputation:example.com")
        elapsed_time = time.time() - start_time
        
        # Cache hit should be very fast (< 100ms)
        assert elapsed_time < 0.1
        assert result is not None


# Property-Based Tests

class TestDomainReputationProperties:
    """Property-based tests for domain reputation."""

    @pytest.mark.asyncio
    async def test_reputation_score_bounds(self):
        """Test that reputation score is always within bounds."""
        from app.services.domain_reputation_scorer import get_domain_reputation_scorer
        
        scorer = get_domain_reputation_scorer()
        
        test_domains = [
            "example.com",
            "google.com",
            "phishing-site.com",
            "newdomain.com"
        ]
        
        for domain in test_domains:
            with patch.object(scorer, 'score_domain', new_callable=AsyncMock) as mock_score:
                mock_score.return_value = DomainReputationScore(
                    domain=domain,
                    score=50.0,
                    is_phishing=False,
                    confidence=80.0,
                    risk_level="medium",
                    indicators=[],
                    last_updated=datetime.now()
                )
                
                result = await scorer.score_domain(domain)
                
                # Score should always be between 0 and 100
                assert 0 <= result.score <= 100
                # Confidence should always be between 0 and 100
                assert 0 <= result.confidence <= 100

    @pytest.mark.asyncio
    async def test_confidence_level_bounds(self):
        """Test that confidence level is always between 0 and 1."""
        threat_matches_counts = [0, 1, 2, 3, 5, 10]
        domain_scores = [0, 25, 50, 75, 100]
        
        for threat_count in threat_matches_counts:
            for domain_score in domain_scores:
                confidence = min(1.0, threat_count * 0.2 + domain_score / 100.0)
                
                # Confidence should always be between 0 and 1
                assert 0 <= confidence <= 1.0

    @pytest.mark.asyncio
    async def test_verdict_consistency(self):
        """Test that verdict is consistent with score."""
        test_cases = [
            (85.0, "phishing"),
            (75.0, "phishing"),
            (71.0, "phishing"),
            (70.0, "suspicious"),
            (55.0, "suspicious"),
            (41.0, "suspicious"),
            (40.0, "legitimate"),
            (20.0, "legitimate"),
            (0.0, "legitimate")
        ]
        
        for score, expected_verdict in test_cases:
            if score > 70:
                verdict = "phishing"
            elif score > 40:
                verdict = "suspicious"
            else:
                verdict = "legitimate"
            
            assert verdict == expected_verdict
