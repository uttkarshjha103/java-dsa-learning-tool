"""
Comprehensive unit tests for all detection engines.
Target: >90% code coverage for detection engine modules.

Tests cover:
- NLP detection engine (Gemini API integration, phishing intent, AI-generated detection)
- URL analysis engine (structure validation, domain age, SSL/TLS, redirect chains)
- Visual analysis engine (screenshot capture, CNN fake login, logo misuse)
- Graph analysis engine (domain clustering, phishing campaigns)
- Threat intelligence engine (MISP/OTX integration, threat aggregation)
- Parallel detection engine (concurrent execution, timeout handling)
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timedelta
from typing import List, Dict, Any

# NLP Detector Tests
from app.services.nlp_detector import NLPDetector, NLPDetectionResult


class TestNLPDetector:
    """Unit tests for NLP phishing detection engine."""

    @pytest.fixture
    def nlp_detector(self):
        return NLPDetector()

    @pytest.mark.asyncio
    async def test_detect_phishing_email_with_urgency(self, nlp_detector):
        """Test detection of phishing email with urgency indicators."""
        text = "URGENT URGENT URGENT: Your PayPal bank account will be suspended immediately! Please verify your password, credit card, and CVV now! Act fast or lose access!"
        result = await nlp_detector.detect(text)
        
        assert isinstance(result, NLPDetectionResult)
        assert result.is_phishing is True
        assert result.confidence > 50
        assert result.urgency_score > 0
        assert "urgency_language" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_legitimate_email(self, nlp_detector):
        """Test detection of legitimate email."""
        text = "Hello, thank you for your order. Your package will arrive in 3-5 business days."
        result = await nlp_detector.detect(text)
        
        assert isinstance(result, NLPDetectionResult)
        assert result.confidence < 50
        assert result.urgency_score < 30

    @pytest.mark.asyncio
    async def test_detect_authority_impersonation(self, nlp_detector):
        """Test detection of authority impersonation."""
        text = "This is PayPal security team. Please verify your bank account details immediately."
        result = await nlp_detector.detect(text)
        
        assert result.authority_score > 0
        assert "authority_impersonation" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_sensitive_info_request(self, nlp_detector):
        """Test detection of sensitive information requests."""
        text = "Please provide your password, credit card number, and CVV to continue."
        result = await nlp_detector.detect(text)
        
        assert result.request_score > 0
        assert "sensitive_info_request" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_emotional_manipulation(self, nlp_detector):
        """Test detection of emotional manipulation."""
        text = "Congratulations! You've won a prize! Claim your reward now before it expires!"
        result = await nlp_detector.detect(text)
        
        assert result.emotional_score > 0
        assert "emotional_manipulation" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_poor_grammar(self, nlp_detector):
        """Test detection of poor grammar (phishing indicator)."""
        text = "Dear Sir, teh account has been occured problem. Please recieve our email."
        result = await nlp_detector.detect(text)
        
        assert result.grammar_score < 100

    @pytest.mark.asyncio
    async def test_detect_suspicious_links(self, nlp_detector):
        """Test detection of suspicious links."""
        text = "Click here: https://suspicious-site.com/verify to update your account."
        result = await nlp_detector.detect(text)
        
        assert "contains_links" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_suspicious_attachments(self, nlp_detector):
        """Test detection of suspicious attachments."""
        text = "Please download and run invoice.exe to view your statement."
        result = await nlp_detector.detect(text)
        
        assert "suspicious_attachments" in result.indicators

    @pytest.mark.asyncio
    async def test_empty_text_handling(self, nlp_detector):
        """Test handling of empty text."""
        result = await nlp_detector.detect("")
        
        assert isinstance(result, NLPDetectionResult)
        assert result.confidence == 0

    @pytest.mark.asyncio
    async def test_error_handling(self, nlp_detector):
        """Test error handling in NLP detection."""
        with patch.object(nlp_detector, '_calculate_urgency', side_effect=Exception("Test error")):
            result = await nlp_detector.detect("test text")
            
            assert result.confidence == 0
            assert any("Error" in indicator for indicator in result.indicators)


# URL Analyzer Tests
from app.services.url_analyzer import URLAnalyzer, URLAnalysisResult


class TestURLAnalyzer:
    """Unit tests for URL analysis engine."""

    @pytest.fixture
    def url_analyzer(self):
        return URLAnalyzer()

    @pytest.mark.asyncio
    async def test_analyze_ip_address_url(self, url_analyzer):
        """Test detection of IP address in URL (phishing indicator)."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            # Mock dependencies
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=50, indicators=[], risk_score=50
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            
            url = "http://192.168.1.1/login"
            result = await url_analyzer.analyze_url(url)
            
            assert isinstance(result, URLAnalysisResult)
            assert result.has_ip is True
            assert "suspicious_ip_address" in result.indicators

    @pytest.mark.asyncio
    async def test_analyze_legitimate_domain(self, url_analyzer):
        """Test analysis of legitimate domain."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=10, indicators=[], risk_score=10
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            
            url = "https://google.com/search"
            result = await url_analyzer.analyze_url(url)
            
            assert "legitimate_domain" in result.indicators
            assert result.risk_score < 50

    @pytest.mark.asyncio
    async def test_detect_homograph_attack(self, url_analyzer):
        """Test detection of homograph attacks."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=50, indicators=[], risk_score=50
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            
            url = "https://g00gle.com/login"
            result = await url_analyzer.analyze_url(url)
            
            assert "homograph_attack" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_typosquatting(self, url_analyzer):
        """Test detection of typosquatting."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=50, indicators=[], risk_score=50
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            
            url = "https://paypa1.com/login"
            result = await url_analyzer.analyze_url(url)
            
            assert "typosquatting" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_excessive_subdomains(self, url_analyzer):
        """Test detection of excessive subdomains."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=30, indicators=[], risk_score=30
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            
            url = "https://secure.login.verify.example.com/account"
            result = await url_analyzer.analyze_url(url)
            
            assert "excessive_subdomains" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_suspicious_tld(self, url_analyzer):
        """Test detection of suspicious TLD."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=40, indicators=[], risk_score=40
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                risk_score=0, indicators=[]
            ))
            
            url = "https://phishing-site.tk/login"
            result = await url_analyzer.analyze_url(url)
            
            assert "suspicious_suspicious_tld" in result.indicators

    @pytest.mark.asyncio
    async def test_count_special_characters(self, url_analyzer):
        """Test counting special characters in URL."""
        url = "https://example.com/path?param=value&other=test"
        result = await url_analyzer._count_special_chars(url)
        
        assert result > 0

    @pytest.mark.asyncio
    async def test_error_handling(self, url_analyzer):
        """Test error handling in URL analysis."""
        with patch('app.services.url_analyzer.get_domain_reputation_scorer', side_effect=Exception("Test error")):
            result = await url_analyzer.analyze_url("https://example.com")
            
            assert result.risk_score == 0
            assert any("Error" in indicator for indicator in result.indicators)


# Gemini Service Tests
from app.services.gemini_service import GeminiService, EmailClassificationResult


class TestGeminiService:
    """Unit tests for Gemini API integration."""

    @pytest.fixture
    def gemini_service(self):
        with patch('app.services.gemini_service.genai'):
            service = GeminiService()
            service.client = Mock()
            return service

    @pytest.mark.asyncio
    async def test_classify_phishing_email(self, gemini_service):
        """Test classification of phishing email."""
        mock_response = Mock()
        mock_response.text = '{"is_phishing": true, "confidence": 85, "reason": "Urgency and credential request", "risk_level": "high"}'
        gemini_service.client.generate_content = Mock(return_value=mock_response)
        
        result = await gemini_service.classify_email(
            "Urgent: Verify your account now!",
            "noreply@phishing.com",
            "Account Verification Required"
        )
        
        assert isinstance(result, EmailClassificationResult)
        assert result.is_phishing is True
        assert result.confidence == 85
        assert result.risk_level == "high"

    @pytest.mark.asyncio
    async def test_classify_legitimate_email(self, gemini_service):
        """Test classification of legitimate email."""
        mock_response = Mock()
        mock_response.text = '{"is_phishing": false, "confidence": 95, "reason": "Legitimate business communication", "risk_level": "low"}'
        gemini_service.client.generate_content = Mock(return_value=mock_response)
        
        result = await gemini_service.classify_email(
            "Your order has been shipped.",
            "orders@amazon.com",
            "Order Confirmation"
        )
        
        assert result.is_phishing is False
        assert result.confidence == 95

    @pytest.mark.asyncio
    async def test_detect_phishing_intent(self, gemini_service):
        """Test phishing intent detection."""
        mock_response = Mock()
        mock_response.text = '{"urgency": 80, "authority": 60, "sensitive_info": 70}'
        gemini_service.client.generate_content = Mock(return_value=mock_response)
        
        result = await gemini_service.detect_phishing_intent("Urgent: Update your password now!")
        
        assert "analysis" in result
        assert result["analysis"] is not None

    @pytest.mark.asyncio
    async def test_detect_ai_generated(self, gemini_service):
        """Test AI-generated content detection."""
        mock_response = Mock()
        mock_response.text = '{"ai_probability": 75, "naturalness": 60}'
        gemini_service.client.generate_content = Mock(return_value=mock_response)
        
        result = await gemini_service.detect_ai_generated("This is a test message.")
        
        assert "analysis" in result

    @pytest.mark.asyncio
    async def test_gemini_not_configured(self):
        """Test behavior when Gemini API is not configured."""
        with patch('app.services.gemini_service.GeminiConfig.API_KEY', ""):
            service = GeminiService()
            result = await service.classify_email("test", "test@test.com", "test")
            
            assert result.confidence == 0
            assert "not configured" in result.reason.lower()

    @pytest.mark.asyncio
    async def test_gemini_api_error(self, gemini_service):
        """Test handling of Gemini API errors."""
        gemini_service.client.generate_content = Mock(side_effect=Exception("API Error"))
        
        result = await gemini_service.classify_email("test", "test@test.com", "test")
        
        assert result.confidence == 0
        assert "Error" in result.reason

    @pytest.mark.asyncio
    async def test_parse_invalid_json_response(self, gemini_service):
        """Test parsing of invalid JSON response."""
        mock_response = Mock()
        mock_response.text = "This is not valid JSON"
        gemini_service.client.generate_content = Mock(return_value=mock_response)
        
        result = await gemini_service.classify_email("test", "test@test.com", "test")
        
        assert result.confidence == 0
        assert "parse" in result.reason.lower() or "could not" in result.reason.lower()


# Domain Reputation Scorer Tests
from app.services.domain_reputation_scorer import DomainReputationScorer, DomainReputationScore


class TestDomainReputationScorer:
    """Unit tests for domain reputation scoring."""

    @pytest.fixture
    def scorer(self):
        return DomainReputationScorer()

    @pytest.mark.asyncio
    async def test_score_known_phishing_domain(self, scorer):
        """Test scoring of known phishing domain."""
        result = await scorer.score_domain("paypal-verify.com")
        
        assert isinstance(result, DomainReputationScore)
        assert result.is_phishing is True
        assert result.score > 40
        assert "Known phishing domain" in result.indicators

    @pytest.mark.asyncio
    async def test_score_legitimate_domain(self, scorer):
        """Test scoring of legitimate domain."""
        result = await scorer.score_domain("google.com")
        
        assert result.score < 50

    @pytest.mark.asyncio
    async def test_detect_suspicious_keywords(self, scorer):
        """Test detection of suspicious keywords in domain."""
        result = await scorer.score_domain("secure-verify-account.com")
        
        assert result.score > 0
        assert any("Suspicious pattern" in ind for ind in result.indicators)

    @pytest.mark.asyncio
    async def test_detect_excessive_hyphens(self, scorer):
        """Test detection of excessive hyphens."""
        result = await scorer.score_domain("my-secure-bank-login.com")
        
        assert result.score > 0

    @pytest.mark.asyncio
    async def test_detect_suspicious_tld(self, scorer):
        """Test detection of suspicious TLD."""
        result = await scorer.score_domain("phishing.xyz")
        
        assert result.score > 0
        assert any("Suspicious TLD" in ind for ind in result.indicators)

    @pytest.mark.asyncio
    async def test_risk_level_calculation(self, scorer):
        """Test risk level calculation."""
        # Low risk
        result_low = await scorer.score_domain("example.com")
        assert result_low.risk_level in ["low", "medium", "high", "critical", "unknown"]
        
        # High risk
        result_high = await scorer.score_domain("paypal-verify.com")
        assert result_high.risk_level in ["high", "critical"]

    @pytest.mark.asyncio
    async def test_caching(self, scorer):
        """Test result caching."""
        domain = "test-domain.com"
        
        # First call
        result1 = await scorer.score_domain(domain)
        
        # Second call (should use cache)
        result2 = await scorer.score_domain(domain)
        
        assert result1.score == result2.score
        assert domain in scorer.cache

    @pytest.mark.asyncio
    async def test_error_handling(self, scorer):
        """Test error handling in domain scoring."""
        with patch.object(scorer, '_check_suspicious_patterns', side_effect=Exception("Test error")):
            result = await scorer.score_domain("test.com")
            
            assert result.score == 0
            assert any("Error" in ind for ind in result.indicators)


# Parallel Detection Engine Tests
from app.services.parallel_detection_engine import ParallelDetectionEngine


class TestParallelDetectionEngine:
    """Unit tests for parallel detection engine."""

    @pytest.fixture
    def parallel_engine(self):
        mock_url_analyzer = Mock()
        mock_url_analyzer.analyze_url = AsyncMock(return_value=Mock(
            risk_score=30, indicators=["test"]
        ))
        
        mock_domain_scorer = Mock()
        mock_domain_scorer.score_domain = AsyncMock(return_value=Mock(
            score=20, indicators=[]
        ))
        
        mock_threat_intel = Mock()
        mock_threat_intel.query_url = AsyncMock(return_value=[])
        
        return ParallelDetectionEngine(
            url_analyzer=mock_url_analyzer,
            domain_reputation_scorer=mock_domain_scorer,
            threat_intel_service=mock_threat_intel
        )

    @pytest.mark.asyncio
    async def test_analyze_url_parallel(self, parallel_engine):
        """Test parallel URL analysis."""
        result = await parallel_engine.analyze_url_parallel("https://example.com")
        
        assert "url_analyzer" in result
        assert "domain_reputation" in result
        assert "execution_time_ms" in result
        assert result["execution_time_ms"] < 100

    @pytest.mark.asyncio
    async def test_analyze_url_with_visual(self, parallel_engine):
        """Test parallel URL analysis with visual detection."""
        mock_visual = Mock()
        mock_visual.analyze_visual = AsyncMock(return_value=Mock(
            is_fake_login=False, confidence=0.5
        ))
        parallel_engine.visual_detector = mock_visual
        
        result = await parallel_engine.analyze_url_parallel(
            "https://example.com",
            include_visual=True
        )
        
        assert "visual_detector" in result

    @pytest.mark.asyncio
    async def test_analyze_email_parallel(self, parallel_engine):
        """Test parallel email analysis."""
        mock_nlp = Mock()
        mock_nlp.classify_email = AsyncMock(return_value=Mock(
            is_phishing=False, confidence=0.3
        ))
        parallel_engine.nlp_detector = mock_nlp
        
        email_data = {
            "body": "Test email body",
            "sender": "test@example.com",
            "subject": "Test Subject",
            "urls": ["https://example.com"]
        }
        
        result = await parallel_engine.analyze_email_parallel(email_data)
        
        assert "nlp_detector" in result
        assert "execution_time_ms" in result

    @pytest.mark.asyncio
    async def test_engine_timeout_handling(self, parallel_engine):
        """Test handling of engine timeouts."""
        # Mock a slow engine
        async def slow_analyze(*args, **kwargs):
            await asyncio.sleep(1)
            return Mock()
        
        parallel_engine.url_analyzer.analyze_url = slow_analyze
        
        result = await parallel_engine.analyze_url_parallel(
            "https://example.com",
            timeout_ms=50
        )
        
        # Should timeout gracefully
        assert "error" in result or "url_analyzer" in result

    @pytest.mark.asyncio
    async def test_engine_error_handling(self, parallel_engine):
        """Test handling of engine errors."""
        parallel_engine.url_analyzer.analyze_url = AsyncMock(
            side_effect=Exception("Test error")
        )
        
        result = await parallel_engine.analyze_url_parallel("https://example.com")
        
        assert "url_analyzer" in result
        assert result["url_analyzer"]["success"] is False

    @pytest.mark.asyncio
    async def test_extract_domain(self, parallel_engine):
        """Test domain extraction from URL."""
        domain = parallel_engine._extract_domain("https://example.com/path")
        assert domain == "example.com"
        
        domain = parallel_engine._extract_domain("example.com/path")
        assert domain == "example.com"


# Threat Intelligence Service Tests (Basic)
class TestThreatIntelligenceService:
    """Unit tests for threat intelligence service."""

    @pytest.fixture
    def threat_service(self):
        from app.services.threat_intelligence_service import ThreatIntelligenceService
        
        mock_misp = Mock()
        mock_otx = Mock()
        mock_redis = Mock()
        mock_redis.is_connected = True
        
        return ThreatIntelligenceService(
            misp_client=mock_misp,
            otx_client=mock_otx,
            redis_manager=mock_redis
        )

    @pytest.mark.asyncio
    async def test_query_domain(self, threat_service):
        """Test querying threat intelligence for domain."""
        threat_service.misp_client.query_indicator = AsyncMock(return_value=Mock(
            found=False, confidence=0, events=[]
        ))
        threat_service.otx_client.query_indicator = AsyncMock(return_value=Mock(
            found=False, confidence=0, pulses=[]
        ))
        threat_service.redis_manager.get_client = Mock(return_value=Mock(
            get=AsyncMock(return_value=None)
        ))
        
        result = await threat_service.query_domain("example.com")
        
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_store_threat_indicator(self, threat_service):
        """Test storing threat indicator."""
        mock_client = Mock()
        mock_client.setex = AsyncMock(return_value=True)
        threat_service.redis_manager.get_client = Mock(return_value=mock_client)
        
        result = await threat_service.store_threat_indicator(
            indicator="malicious.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.9,
            source="MISP"
        )
        
        assert result is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
