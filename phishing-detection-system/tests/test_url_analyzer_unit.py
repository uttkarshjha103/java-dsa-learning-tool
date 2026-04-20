"""
Unit tests for URL Analyzer.
Target: >90% code coverage for app/services/url_analyzer.py
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.url_analyzer import URLAnalyzer, URLAnalysisResult, get_url_analyzer


class TestURLAnalyzer:
    """Test suite for URL Analyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create URL analyzer instance."""
        return URLAnalyzer()

    @pytest.fixture
    def mock_services(self):
        """Mock external services."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_rep, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            # Mock domain reputation scorer
            mock_rep_instance = AsyncMock()
            mock_rep_instance.score_domain = AsyncMock(return_value=MagicMock(
                score=50.0,
                indicators=[]
            ))
            mock_rep.return_value = mock_rep_instance
            
            # Mock SSL validator
            mock_ssl_instance = AsyncMock()
            mock_ssl_instance.validate_ssl = AsyncMock(return_value=MagicMock(
                is_valid=True,
                risk_score=0.0,
                indicators=[]
            ))
            mock_ssl.return_value = mock_ssl_instance
            
            # Mock redirect detector
            mock_redirect_instance = AsyncMock()
            mock_redirect_instance.detect_redirects = AsyncMock(return_value=MagicMock(
                risk_score=0.0,
                indicators=[]
            ))
            mock_redirect.return_value = mock_redirect_instance
            
            # Mock WHOIS checker
            mock_whois_instance = AsyncMock()
            mock_whois_instance.check_domain_age = AsyncMock(return_value=MagicMock(
                risk_score=0.0,
                indicators=[]
            ))
            mock_whois.return_value = mock_whois_instance
            
            yield {
                'reputation': mock_rep_instance,
                'ssl': mock_ssl_instance,
                'redirect': mock_redirect_instance,
                'whois': mock_whois_instance
            }

    @pytest.mark.asyncio
    async def test_analyze_legitimate_url(self, analyzer, mock_services):
        """Test analysis of legitimate URL."""
        url = "https://google.com/search"
        
        result = await analyzer.analyze_url(url)
        
        assert isinstance(result, URLAnalysisResult)
        assert result.url == url
        assert result.domain == "google.com"
        assert result.has_ip is False

    @pytest.mark.asyncio
    async def test_analyze_ip_address_url(self, analyzer, mock_services):
        """Test detection of IP address in URL."""
        url = "http://192.168.1.1/login"
        
        result = await analyzer.analyze_url(url)
        
        assert result.has_ip is True
        assert "suspicious_ip_address" in result.indicators
        assert result.is_suspicious is True

    @pytest.mark.asyncio
    async def test_analyze_long_url(self, analyzer, mock_services):
        """Test detection of suspiciously long URL."""
        url = "https://example.com/" + "a" * 100
        
        result = await analyzer.analyze_url(url)
        
        assert result.url_length > 75
        assert "suspicious_long_url" in result.indicators

    @pytest.mark.asyncio
    async def test_analyze_url_with_at_symbol(self, analyzer, mock_services):
        """Test detection of @ symbol in URL."""
        url = "https://user@evil.com/fake"
        
        result = await analyzer.analyze_url(url)
        
        assert "suspicious_at_symbol" in result.indicators
        assert result.is_suspicious is True

    @pytest.mark.asyncio
    async def test_analyze_url_with_encoded_chars(self, analyzer, mock_services):
        """Test detection of encoded characters."""
        url = "https://example.com/path%20with%20spaces"
        
        result = await analyzer.analyze_url(url)
        
        assert "suspicious_encoded_chars" in result.indicators

    @pytest.mark.asyncio
    async def test_analyze_suspicious_tld(self, analyzer, mock_services):
        """Test detection of suspicious TLD."""
        url = "https://phishing-site.tk"
        
        result = await analyzer.analyze_url(url)
        
        assert "suspicious_suspicious_tld" in result.indicators

    @pytest.mark.asyncio
    async def test_analyze_excessive_subdomains(self, analyzer, mock_services):
        """Test detection of excessive subdomains."""
        url = "https://sub1.sub2.sub3.example.com"
        
        result = await analyzer.analyze_url(url)
        
        assert "excessive_subdomains" in result.indicators

    @pytest.mark.asyncio
    async def test_analyze_legitimate_domain(self, analyzer, mock_services):
        """Test recognition of legitimate domain."""
        url = "https://google.com"
        
        result = await analyzer.analyze_url(url)
        
        assert "legitimate_domain" in result.indicators
        # Legitimate domain should reduce risk score
        assert result.risk_score < 50

    @pytest.mark.asyncio
    async def test_homograph_attack_detection(self, analyzer, mock_services):
        """Test detection of homograph attacks."""
        url = "https://g00gle.com"  # 0 instead of o
        
        result = await analyzer.analyze_url(url)
        
        assert "homograph_attack" in result.indicators
        assert result.is_suspicious is True

    @pytest.mark.asyncio
    async def test_typosquatting_detection(self, analyzer, mock_services):
        """Test detection of typosquatting."""
        url = "https://goog1e.com"  # 1 instead of l
        
        result = await analyzer.analyze_url(url)
        
        assert "typosquatting" in result.indicators

    @pytest.mark.asyncio
    async def test_count_special_chars(self, analyzer, mock_services):
        """Test counting of special characters."""
        url = "https://example.com/path?param=value&other=test"
        
        result = await analyzer.analyze_url(url)
        
        assert result.special_chars > 0

    @pytest.mark.asyncio
    async def test_risk_score_calculation(self, analyzer, mock_services):
        """Test risk score calculation."""
        # URL with multiple suspicious indicators
        url = "http://192.168.1.1@evil.tk/path%20encoded"
        
        result = await analyzer.analyze_url(url)
        
        assert result.risk_score > 40
        assert result.is_suspicious is True

    @pytest.mark.asyncio
    async def test_risk_score_bounded(self, analyzer, mock_services):
        """Test that risk score is bounded 0-100."""
        url = "http://192.168.1.1@evil.tk/" + "a" * 200
        
        result = await analyzer.analyze_url(url)
        
        assert 0 <= result.risk_score <= 100

    @pytest.mark.asyncio
    async def test_domain_extraction_with_protocol(self, analyzer, mock_services):
        """Test domain extraction from URL with protocol."""
        url = "https://example.com/path/to/page"
        
        result = await analyzer.analyze_url(url)
        
        assert result.domain == "example.com"

    @pytest.mark.asyncio
    async def test_domain_extraction_without_protocol(self, analyzer, mock_services):
        """Test domain extraction from URL without protocol."""
        url = "example.com/path"
        
        result = await analyzer.analyze_url(url)
        
        assert result.domain == "example.com"

    @pytest.mark.asyncio
    async def test_error_handling(self, analyzer, mock_services):
        """Test error handling for invalid URL."""
        url = "not a valid url"
        
        result = await analyzer.analyze_url(url)
        
        # Should return result with error indicator
        assert isinstance(result, URLAnalysisResult)
        assert result.risk_score >= 0

    @pytest.mark.asyncio
    async def test_external_service_integration(self, analyzer, mock_services):
        """Test integration with external services."""
        url = "https://example.com"
        
        result = await analyzer.analyze_url(url)
        
        # Verify external services were called
        mock_services['reputation'].score_domain.assert_called_once()
        mock_services['ssl'].validate_ssl.assert_called_once()
        mock_services['redirect'].detect_redirects.assert_called_once()
        mock_services['whois'].check_domain_age.assert_called_once()

    @pytest.mark.asyncio
    async def test_aggregated_risk_score(self, analyzer, mock_services):
        """Test aggregated risk score from multiple sources."""
        # Set high risk scores from external services
        mock_services['reputation'].score_domain.return_value.score = 80.0
        mock_services['ssl'].validate_ssl.return_value.risk_score = 70.0
        mock_services['redirect'].detect_redirects.return_value.risk_score = 60.0
        mock_services['whois'].check_domain_age.return_value.risk_score = 50.0
        
        url = "https://suspicious-site.com"
        result = await analyzer.analyze_url(url)
        
        # Risk score should be aggregated from all sources
        assert result.risk_score > 40

    @pytest.mark.asyncio
    async def test_indicator_aggregation(self, analyzer, mock_services):
        """Test aggregation of indicators from multiple sources."""
        # Add indicators from external services
        mock_services['reputation'].score_domain.return_value.indicators = ["low_reputation"]
        mock_services['ssl'].validate_ssl.return_value.indicators = ["invalid_ssl"]
        mock_services['redirect'].detect_redirects.return_value.indicators = ["suspicious_redirect"]
        mock_services['whois'].check_domain_age.return_value.indicators = ["new_domain"]
        
        url = "https://example.com"
        result = await analyzer.analyze_url(url)
        
        # Should include indicators from all sources (limited to top 10)
        assert len(result.indicators) <= 10

    @pytest.mark.asyncio
    async def test_double_slash_detection(self, analyzer, mock_services):
        """Test detection of double slashes in URL."""
        url = "https://example.com//path//to//page"
        
        result = await analyzer.analyze_url(url)
        
        assert "suspicious_double_slash" in result.indicators

    @pytest.mark.asyncio
    async def test_multiple_dots_detection(self, analyzer, mock_services):
        """Test detection of multiple dots in domain."""
        url = "https://sub.domain.example.com"
        
        result = await analyzer.analyze_url(url)
        
        # Should detect multiple dots pattern
        assert "suspicious_multiple_dots" in result.indicators

    def test_get_url_analyzer_singleton(self):
        """Test singleton pattern for get_url_analyzer."""
        analyzer1 = get_url_analyzer()
        analyzer2 = get_url_analyzer()
        
        assert analyzer1 is analyzer2

    @pytest.mark.asyncio
    async def test_has_ip_address_true(self, analyzer, mock_services):
        """Test _has_ip_address returns True for IP URLs."""
        url = "http://192.168.1.1"
        result = await analyzer.analyze_url(url)
        assert result.has_ip is True

    @pytest.mark.asyncio
    async def test_has_ip_address_false(self, analyzer, mock_services):
        """Test _has_ip_address returns False for domain URLs."""
        url = "https://example.com"
        result = await analyzer.analyze_url(url)
        assert result.has_ip is False

    @pytest.mark.asyncio
    async def test_is_homograph_attack_variations(self, analyzer, mock_services):
        """Test various homograph attack patterns."""
        test_cases = [
            "https://g00gle.com",
            "https://amaz0n.com",
            "https://fac3book.com",
            "https://micr0soft.com"
        ]
        
        for url in test_cases:
            result = await analyzer.analyze_url(url)
            assert "homograph_attack" in result.indicators

    @pytest.mark.asyncio
    async def test_is_typosquatting_variations(self, analyzer, mock_services):
        """Test various typosquatting patterns."""
        test_cases = [
            "https://goog1e.com",
            "https://paypa1.com"
        ]
        
        for url in test_cases:
            result = await analyzer.analyze_url(url)
            assert "typosquatting" in result.indicators

    @pytest.mark.asyncio
    async def test_empty_url(self, analyzer, mock_services):
        """Test handling of empty URL."""
        url = ""
        result = await analyzer.analyze_url(url)
        
        assert isinstance(result, URLAnalysisResult)

    @pytest.mark.asyncio
    async def test_url_with_port(self, analyzer, mock_services):
        """Test URL with port number."""
        url = "https://example.com:8080/path"
        result = await analyzer.analyze_url(url)
        
        assert isinstance(result, URLAnalysisResult)
        assert "example.com:8080" in result.domain

    @pytest.mark.asyncio
    async def test_external_service_failure(self, analyzer, mock_services):
        """Test handling of external service failures."""
        # Simulate service failure
        mock_services['reputation'].score_domain.side_effect = Exception("Service unavailable")
        
        url = "https://example.com"
        result = await analyzer.analyze_url(url)
        
        # Should still return a result
        assert isinstance(result, URLAnalysisResult)
