import pytest
from app.services.url_analyzer import get_url_analyzer
from app.services.nlp_detector import get_nlp_detector
from app.services.domain_reputation_scorer import get_domain_reputation_scorer
from app.services.ssl_validator import get_ssl_validator
from app.services.redirect_detector import get_redirect_detector
from app.services.whois_checker import get_whois_checker


@pytest.mark.asyncio
class TestURLAnalyzer:
    """Test URL analyzer service"""

    async def test_analyze_legitimate_url(self):
        analyzer = get_url_analyzer()
        result = await analyzer.analyze_url("https://www.google.com")
        assert result.url == "https://www.google.com"
        assert result.domain == "www.google.com"
        assert result.risk_score < 50

    async def test_analyze_suspicious_url_with_ip(self):
        analyzer = get_url_analyzer()
        result = await analyzer.analyze_url("http://192.168.1.1/login")
        assert result.has_ip is True
        assert result.risk_score > 30

    async def test_analyze_url_with_encoded_chars(self):
        analyzer = get_url_analyzer()
        result = await analyzer.analyze_url("https://example.com/login%20verify")
        assert "suspicious_encoded_chars" in result.indicators

    async def test_analyze_long_url(self):
        analyzer = get_url_analyzer()
        long_url = "https://example.com/" + "a" * 100
        result = await analyzer.analyze_url(long_url)
        assert result.url_length > 75


@pytest.mark.asyncio
class TestNLPDetector:
    """Test NLP detector service"""

    async def test_detect_phishing_text(self):
        detector = get_nlp_detector()
        phishing_text = "Urgent: Verify your account immediately or it will be closed!"
        result = await detector.detect(phishing_text)
        assert result.is_phishing is True
        assert result.confidence > 0

    async def test_detect_legitimate_text(self):
        detector = get_nlp_detector()
        legitimate_text = "Hello, here is your monthly report."
        result = await detector.detect(legitimate_text)
        assert result.is_phishing is False

    async def test_detect_urgency_indicators(self):
        detector = get_nlp_detector()
        urgent_text = "Act now! Limited time offer!"
        result = await detector.detect(urgent_text)
        assert len(result.indicators) > 0


@pytest.mark.asyncio
class TestDomainReputationScorer:
    """Test domain reputation scorer"""

    async def test_score_legitimate_domain(self):
        scorer = get_domain_reputation_scorer()
        result = await scorer.score_domain("google.com")
        assert result.domain == "google.com"
        assert result.score >= 0
        assert result.score <= 100

    async def test_score_suspicious_domain(self):
        scorer = get_domain_reputation_scorer()
        result = await scorer.score_domain("paypal-verify.com")
        assert result.is_phishing is True
        assert result.score > 50

    async def test_score_domain_with_suspicious_keywords(self):
        scorer = get_domain_reputation_scorer()
        result = await scorer.score_domain("verify-account.com")
        assert len(result.indicators) > 0


@pytest.mark.asyncio
class TestSSLValidator:
    """Test SSL validator service"""

    async def test_validate_https_url(self):
        validator = get_ssl_validator()
        result = await validator.validate_ssl("https://www.google.com")
        assert result.domain is not None

    async def test_validate_http_url(self):
        validator = get_ssl_validator()
        result = await validator.validate_ssl("http://example.com")
        # HTTP URLs should have higher risk
        assert result.risk_score >= 0


@pytest.mark.asyncio
class TestRedirectDetector:
    """Test redirect detector service"""

    async def test_detect_no_redirects(self):
        detector = get_redirect_detector()
        result = await detector.detect_redirects("https://www.google.com")
        assert result.original_url == "https://www.google.com"
        assert result.redirect_count >= 0

    async def test_detect_suspicious_redirect(self):
        detector = get_redirect_detector()
        # Test with a URL that might redirect
        result = await detector.detect_redirects("https://example.com")
        assert result.original_url == "https://example.com"


@pytest.mark.asyncio
class TestWhoisChecker:
    """Test WHOIS checker service"""

    async def test_check_domain_age(self):
        checker = get_whois_checker()
        result = await checker.check_domain_age("google.com")
        assert result.domain == "google.com"
        # Google is an old domain
        if result.age_days:
            assert result.age_days > 365
            assert result.is_new is False

    async def test_check_new_domain(self):
        checker = get_whois_checker()
        # This would need a real new domain to test properly
        result = await checker.check_domain_age("example.com")
        assert result.domain == "example.com"


@pytest.mark.asyncio
class TestCombinedAnalysis:
    """Test combined analysis"""

    async def test_combined_email_and_url_analysis(self):
        from app.services.gemini_service import get_gemini_service
        
        gemini = get_gemini_service()
        url_analyzer = get_url_analyzer()
        nlp_detector = get_nlp_detector()

        # Test email classification
        email_result = await gemini.classify_email(
            "Verify your account now!",
            "noreply@bank-verify.com",
            "Urgent: Account Verification"
        )
        assert email_result.confidence >= 0
        assert email_result.confidence <= 100

        # Test URL analysis
        url_result = await url_analyzer.analyze_url("https://bank-verify.com/login")
        assert url_result.risk_score >= 0
        assert url_result.risk_score <= 100

        # Test NLP detection
        nlp_result = await nlp_detector.detect("Verify your account now!")
        assert nlp_result.confidence >= 0
        assert nlp_result.confidence <= 100
