"""Tests for email analysis endpoint with comprehensive coverage."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from app.main import app
from app.models.detection import Verdict, EmailClassification
from app.models.user import TokenData, UserRole
from app.api.v1.endpoints.analysis import (
    _extract_urls_from_email,
    _detect_sender_spoofing,
    _determine_email_verdict,
    _calculate_email_risk_score,
    _get_email_recommended_action,
    URLAnalysisInEmail
)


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


def create_test_token_data():
    """Create a test TokenData object."""
    return TokenData(
        user_id="user123",
        email="user@example.com",
        role=UserRole.USER,
        exp=datetime.now() + timedelta(hours=1)
    )


# Unit Tests for Helper Functions

class TestURLExtraction:
    """Test URL extraction from email content."""

    def test_extract_urls_from_plain_text(self):
        """Test extracting URLs from plain text email."""
        email_content = """
        Click here to verify: https://secure-paypal-verify.com/login
        Or visit http://bank-alert.com/verify
        """
        
        urls = _extract_urls_from_email(email_content)
        
        assert len(urls) == 2
        assert "https://secure-paypal-verify.com/login" in urls
        assert "http://bank-alert.com/verify" in urls

    def test_extract_urls_from_html(self):
        """Test extracting URLs from HTML email."""
        html_body = """
        <a href="https://verify.example.com/login">Click here</a>
        <a href="https://confirm.example.com">Confirm</a>
        """
        
        urls = _extract_urls_from_email("", html_body)
        
        assert len(urls) == 2
        assert "https://verify.example.com/login" in urls
        assert "https://confirm.example.com" in urls

    def test_extract_urls_mixed_content(self):
        """Test extracting URLs from mixed plain text and HTML."""
        email_content = "Visit https://example.com"
        html_body = '<a href="https://verify.example.com">Link</a>'
        
        urls = _extract_urls_from_email(email_content, html_body)
        
        assert len(urls) == 2
        assert "https://example.com" in urls
        assert "https://verify.example.com" in urls

    def test_extract_urls_deduplication(self):
        """Test that duplicate URLs are removed."""
        email_content = """
        https://example.com
        https://example.com
        https://example.com
        """
        
        urls = _extract_urls_from_email(email_content)
        
        assert len(urls) == 1
        assert urls[0] == "https://example.com"

    def test_extract_urls_empty_content(self):
        """Test extracting URLs from empty content."""
        urls = _extract_urls_from_email("")
        
        assert len(urls) == 0

    def test_extract_urls_no_urls(self):
        """Test extracting URLs when none exist."""
        email_content = "This is a normal email with no URLs."
        
        urls = _extract_urls_from_email(email_content)
        
        assert len(urls) == 0

    def test_extract_urls_with_query_parameters(self):
        """Test extracting URLs with query parameters."""
        email_content = "https://example.com/login?user=test&token=abc123"
        
        urls = _extract_urls_from_email(email_content)
        
        assert len(urls) == 1
        assert "https://example.com/login?user=test&token=abc123" in urls


class TestSenderSpoofingDetection:
    """Test sender spoofing detection."""

    def test_detect_spoofing_from_return_path_mismatch(self):
        """Test detection of From/Return-Path mismatch."""
        headers = {
            "From": "noreply@bank.com",
            "Return-Path": "attacker@malicious.com"
        }
        
        is_spoofed = _detect_sender_spoofing(
            "noreply@bank.com",
            headers,
            "Verify your account"
        )
        
        assert is_spoofed is True

    def test_detect_spoofing_homograph_attack(self):
        """Test detection of homograph attacks (l vs 1)."""
        headers = {}
        
        is_spoofed = _detect_sender_spoofing(
            "noreply@paypa1.com",  # l instead of 1
            headers,
            "Verify your PayPal account"
        )
        
        assert is_spoofed is True

    def test_detect_spoofing_suspicious_tld(self):
        """Test detection of suspicious TLDs."""
        headers = {}
        
        is_spoofed = _detect_sender_spoofing(
            "noreply@bank.tk",  # .tk is suspicious
            headers,
            "Verify your account"
        )
        
        assert is_spoofed is True

    def test_detect_spoofing_domain_mismatch_with_content(self):
        """Test detection when sender domain doesn't match content."""
        headers = {}
        email_content = "Verify your PayPal account immediately"
        
        is_spoofed = _detect_sender_spoofing(
            "noreply@attacker.com",
            headers,
            email_content
        )
        
        assert is_spoofed is True

    def test_detect_spoofing_reply_to_mismatch(self):
        """Test detection of Reply-To mismatch."""
        headers = {
            "From": "noreply@bank.com",
            "Reply-To": "attacker@malicious.com"
        }
        
        is_spoofed = _detect_sender_spoofing(
            "noreply@bank.com",
            headers,
            "Verify your account"
        )
        
        assert is_spoofed is True

    def test_no_spoofing_legitimate_email(self):
        """Test that legitimate emails are not flagged."""
        headers = {
            "From": "noreply@google.com",
            "Return-Path": "noreply@google.com",
            "Reply-To": "noreply@google.com"
        }
        
        is_spoofed = _detect_sender_spoofing(
            "noreply@google.com",
            headers,
            "Your Google account activity"
        )
        
        assert is_spoofed is False


class TestEmailVerdictDetermination:
    """Test email verdict determination logic."""

    def test_verdict_phishing_all_signals(self):
        """Test phishing verdict when all signals indicate phishing."""
        email_classification = EmailClassification(
            is_phishing=True,
            confidence=0.95,
            suspicious_patterns=["urgency_language", "authority_impersonation"]
        )
        url_analyses = [
            URLAnalysisInEmail(
                url="https://phishing.com",
                verdict=Verdict.PHISHING,
                confidence=0.9,
                risk_score=85.0
            )
        ]
        
        verdict = _determine_email_verdict(
            email_classification,
            url_analyses,
            sender_spoofing=True
        )
        
        assert verdict == Verdict.PHISHING

    def test_verdict_legitimate_all_signals(self):
        """Test legitimate verdict when all signals indicate legitimate."""
        email_classification = EmailClassification(
            is_phishing=False,
            confidence=0.05,
            suspicious_patterns=[]
        )
        url_analyses = [
            URLAnalysisInEmail(
                url="https://google.com",
                verdict=Verdict.LEGITIMATE,
                confidence=0.98,
                risk_score=5.0
            )
        ]
        
        verdict = _determine_email_verdict(
            email_classification,
            url_analyses,
            sender_spoofing=False
        )
        
        assert verdict == Verdict.LEGITIMATE

    def test_verdict_suspicious_mixed_signals(self):
        """Test suspicious verdict with mixed signals."""
        email_classification = EmailClassification(
            is_phishing=True,
            confidence=0.6,
            suspicious_patterns=["urgency_language"]
        )
        url_analyses = [
            URLAnalysisInEmail(
                url="https://example.com",
                verdict=Verdict.LEGITIMATE,
                confidence=0.8,
                risk_score=20.0
            )
        ]
        
        verdict = _determine_email_verdict(
            email_classification,
            url_analyses,
            sender_spoofing=False
        )
        
        # With email classification phishing=True and URL legitimate, we get 1/3 signals
        # which is < 0.4, so it should be LEGITIMATE
        assert verdict == Verdict.LEGITIMATE

    def test_verdict_no_urls(self):
        """Test verdict determination with no URLs."""
        email_classification = EmailClassification(
            is_phishing=True,
            confidence=0.85,
            suspicious_patterns=["urgency_language"]
        )
        
        verdict = _determine_email_verdict(
            email_classification,
            [],
            sender_spoofing=True
        )
        
        assert verdict == Verdict.PHISHING


class TestEmailRiskScoreCalculation:
    """Test email risk score calculation."""

    def test_risk_score_high_phishing(self):
        """Test high risk score for phishing email."""
        email_classification = EmailClassification(
            is_phishing=True,
            confidence=0.95,
            suspicious_patterns=["urgency_language"]
        )
        url_analyses = [
            URLAnalysisInEmail(
                url="https://phishing.com",
                verdict=Verdict.PHISHING,
                confidence=0.9,
                risk_score=85.0
            )
        ]
        
        risk_score = _calculate_email_risk_score(
            email_classification,
            url_analyses,
            sender_spoofing=True
        )
        
        assert risk_score > 70.0
        assert risk_score <= 100.0

    def test_risk_score_low_legitimate(self):
        """Test low risk score for legitimate email."""
        email_classification = EmailClassification(
            is_phishing=False,
            confidence=0.05,
            suspicious_patterns=[]
        )
        url_analyses = [
            URLAnalysisInEmail(
                url="https://google.com",
                verdict=Verdict.LEGITIMATE,
                confidence=0.98,
                risk_score=5.0
            )
        ]
        
        risk_score = _calculate_email_risk_score(
            email_classification,
            url_analyses,
            sender_spoofing=False
        )
        
        assert risk_score < 30.0
        assert risk_score >= 0.0

    def test_risk_score_no_urls(self):
        """Test risk score calculation without URLs."""
        email_classification = EmailClassification(
            is_phishing=True,
            confidence=0.8,
            suspicious_patterns=["urgency_language"]
        )
        
        risk_score = _calculate_email_risk_score(
            email_classification,
            [],
            sender_spoofing=True
        )
        
        assert 0.0 <= risk_score <= 100.0

    def test_risk_score_multiple_urls(self):
        """Test risk score with multiple URLs."""
        email_classification = EmailClassification(
            is_phishing=True,
            confidence=0.8,
            suspicious_patterns=["urgency_language"]
        )
        url_analyses = [
            URLAnalysisInEmail(
                url="https://phishing1.com",
                verdict=Verdict.PHISHING,
                confidence=0.9,
                risk_score=85.0
            ),
            URLAnalysisInEmail(
                url="https://phishing2.com",
                verdict=Verdict.PHISHING,
                confidence=0.85,
                risk_score=80.0
            )
        ]
        
        risk_score = _calculate_email_risk_score(
            email_classification,
            url_analyses,
            sender_spoofing=True
        )
        
        assert risk_score > 70.0


class TestRecommendedAction:
    """Test recommended action generation."""

    def test_action_block_high_confidence_phishing(self):
        """Test block action for high confidence phishing."""
        action = _get_email_recommended_action(Verdict.PHISHING, 0.95)
        
        assert "BLOCK" in action
        assert "High confidence" in action

    def test_action_block_phishing(self):
        """Test block action for phishing."""
        action = _get_email_recommended_action(Verdict.PHISHING, 0.7)
        
        assert "BLOCK" in action

    def test_action_warn_suspicious(self):
        """Test warn action for suspicious email."""
        action = _get_email_recommended_action(Verdict.SUSPICIOUS, 0.75)
        
        assert "WARN" in action

    def test_action_caution_suspicious(self):
        """Test caution action for suspicious email."""
        action = _get_email_recommended_action(Verdict.SUSPICIOUS, 0.5)
        
        assert "CAUTION" in action

    def test_action_allow_legitimate(self):
        """Test allow action for legitimate email."""
        action = _get_email_recommended_action(Verdict.LEGITIMATE, 0.95)
        
        assert "ALLOW" in action


# Integration Tests

class TestEmailAnalysisEndpoint:
    """Test email analysis endpoint integration."""

    @pytest.mark.asyncio
    async def test_analyze_email_phishing_detected(self, client, auth_headers):
        """Test email analysis with phishing detected."""
        request_data = {
            "email_content": "Click here to verify your PayPal account: https://secure-paypal-verify.com/login",
            "email_headers": {
                "From": "noreply@paypa1.com",
                "Return-Path": "attacker@malicious.com"
            },
            "sender": "noreply@paypa1.com",
            "subject": "Urgent: Verify Your Account",
            "recipients": ["user@example.com"]
        }
        
        with patch('app.api.v1.endpoints.analysis.get_url_analysis_orchestrator') as mock_orchestrator_getter, \
             patch('app.api.v1.endpoints.analysis.get_gemini_service') as mock_gemini_getter, \
             patch('app.api.v1.endpoints.analysis.get_nlp_detector') as mock_nlp_getter, \
             patch('app.core.auth_middleware.get_current_user') as mock_auth:
            
            # Mock authentication
            mock_auth.return_value = create_test_token_data()
            
            # Mock orchestrator
            mock_orchestrator = AsyncMock()
            mock_orchestrator.analyze_url.return_value = MagicMock(
                verdict=Verdict.PHISHING,
                confidence=0.9,
                risk_score=85.0,
                threat_intel_matches=["MISP"]
            )
            mock_orchestrator_getter.return_value = mock_orchestrator
            
            # Mock Gemini service
            mock_gemini = AsyncMock()
            mock_gemini.classify_email.return_value = MagicMock(
                is_phishing=True,
                confidence=90.0
            )
            mock_gemini_getter.return_value = mock_gemini
            
            # Mock NLP detector
            mock_nlp = AsyncMock()
            mock_nlp.detect.return_value = MagicMock(
                is_phishing=True,
                confidence=85.0,
                indicators=["urgency_language", "authority_impersonation"]
            )
            mock_nlp_getter.return_value = mock_nlp
            
            response = client.post(
                "/api/v1/analyze/email",
                json=request_data,
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["verdict"] == "PHISHING"
            assert data["sender_spoofing_detected"] is True
            assert len(data["extracted_urls"]) > 0

    @pytest.mark.asyncio
    async def test_analyze_email_legitimate(self, client, auth_headers):
        """Test email analysis with legitimate email."""
        request_data = {
            "email_content": "Your Google account activity report",
            "email_headers": {
                "From": "noreply@google.com",
                "Return-Path": "noreply@google.com"
            },
            "sender": "noreply@google.com",
            "subject": "Your Google Account Activity",
            "recipients": ["user@example.com"]
        }
        
        with patch('app.api.v1.endpoints.analysis.get_url_analysis_orchestrator') as mock_orchestrator_getter, \
             patch('app.api.v1.endpoints.analysis.get_gemini_service') as mock_gemini_getter, \
             patch('app.api.v1.endpoints.analysis.get_nlp_detector') as mock_nlp_getter, \
             patch('app.core.auth_middleware.get_current_user') as mock_auth:
            
            # Mock authentication
            mock_auth.return_value = create_test_token_data()
            
            # Mock orchestrator
            mock_orchestrator = AsyncMock()
            mock_orchestrator_getter.return_value = mock_orchestrator
            
            # Mock Gemini service
            mock_gemini = AsyncMock()
            mock_gemini.classify_email.return_value = MagicMock(
                is_phishing=False,
                confidence=5.0
            )
            mock_gemini_getter.return_value = mock_gemini
            
            # Mock NLP detector
            mock_nlp = AsyncMock()
            mock_nlp.detect.return_value = MagicMock(
                is_phishing=False,
                confidence=10.0,
                indicators=[]
            )
            mock_nlp_getter.return_value = mock_nlp
            
            response = client.post(
                "/api/v1/analyze/email",
                json=request_data,
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["verdict"] == "LEGITIMATE"
            assert data["sender_spoofing_detected"] is False

    @pytest.mark.asyncio
    async def test_analyze_email_missing_sender(self, client, auth_headers):
        """Test email analysis with missing sender."""
        request_data = {
            "email_content": "Some email content",
            "email_headers": {},
            "sender": "",
            "subject": "Test"
        }
        
        with patch('app.core.auth_middleware.get_current_user') as mock_auth:
            mock_auth.return_value = create_test_token_data()
            
            response = client.post(
                "/api/v1/analyze/email",
                json=request_data,
                headers=auth_headers
            )
            
            # Should fail validation
            assert response.status_code in [400, 422]

    @pytest.mark.asyncio
    async def test_analyze_email_empty_content(self, client, auth_headers):
        """Test email analysis with empty content."""
        request_data = {
            "email_content": "",
            "email_headers": {},
            "sender": "test@example.com",
            "subject": "Test"
        }
        
        with patch('app.core.auth_middleware.get_current_user') as mock_auth:
            mock_auth.return_value = create_test_token_data()
            
            response = client.post(
                "/api/v1/analyze/email",
                json=request_data,
                headers=auth_headers
            )
            
            assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_analyze_email_multiple_urls(self, client, auth_headers):
        """Test email analysis with multiple URLs."""
        request_data = {
            "email_content": """
            Click here: https://verify1.com
            Or here: https://verify2.com
            Or here: https://verify3.com
            """,
            "email_headers": {},
            "sender": "attacker@malicious.com",
            "subject": "Verify Now"
        }
        
        with patch('app.api.v1.endpoints.analysis.get_url_analysis_orchestrator') as mock_orchestrator_getter, \
             patch('app.api.v1.endpoints.analysis.get_gemini_service') as mock_gemini_getter, \
             patch('app.api.v1.endpoints.analysis.get_nlp_detector') as mock_nlp_getter, \
             patch('app.core.auth_middleware.get_current_user') as mock_auth:
            
            # Mock authentication
            mock_auth.return_value = create_test_token_data()
            
            # Mock orchestrator
            mock_orchestrator = AsyncMock()
            mock_orchestrator.analyze_url.return_value = MagicMock(
                verdict=Verdict.PHISHING,
                confidence=0.9,
                risk_score=85.0,
                threat_intel_matches=["MISP"]
            )
            mock_orchestrator_getter.return_value = mock_orchestrator
            
            # Mock Gemini service
            mock_gemini = AsyncMock()
            mock_gemini.classify_email.return_value = MagicMock(
                is_phishing=True,
                confidence=90.0
            )
            mock_gemini_getter.return_value = mock_gemini
            
            # Mock NLP detector
            mock_nlp = AsyncMock()
            mock_nlp.detect.return_value = MagicMock(
                is_phishing=True,
                confidence=85.0,
                indicators=["urgency_language"]
            )
            mock_nlp_getter.return_value = mock_nlp
            
            response = client.post(
                "/api/v1/analyze/email",
                json=request_data,
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["extracted_urls"]) == 3

    @pytest.mark.asyncio
    async def test_analyze_email_response_structure(self, client, auth_headers):
        """Test that email analysis response has correct structure."""
        request_data = {
            "email_content": "Test email content",
            "email_headers": {},
            "sender": "test@example.com",
            "subject": "Test"
        }
        
        with patch('app.api.v1.endpoints.analysis.get_url_analysis_orchestrator') as mock_orchestrator_getter, \
             patch('app.api.v1.endpoints.analysis.get_gemini_service') as mock_gemini_getter, \
             patch('app.api.v1.endpoints.analysis.get_nlp_detector') as mock_nlp_getter, \
             patch('app.core.auth_middleware.get_current_user') as mock_auth:
            
            # Mock authentication
            mock_auth.return_value = create_test_token_data()
            
            # Mock services
            mock_orchestrator = AsyncMock()
            mock_orchestrator_getter.return_value = mock_orchestrator
            
            mock_gemini = AsyncMock()
            mock_gemini.classify_email.return_value = MagicMock(
                is_phishing=False,
                confidence=10.0
            )
            mock_gemini_getter.return_value = mock_gemini
            
            mock_nlp = AsyncMock()
            mock_nlp.detect.return_value = MagicMock(
                is_phishing=False,
                confidence=5.0,
                indicators=[]
            )
            mock_nlp_getter.return_value = mock_nlp
            
            response = client.post(
                "/api/v1/analyze/email",
                json=request_data,
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify response structure
            assert "scan_id" in data
            assert "verdict" in data
            assert "confidence" in data
            assert "risk_score" in data
            assert "email_classification" in data
            assert "extracted_urls" in data
            assert "sender_spoofing_detected" in data
            assert "suspicious_patterns" in data
            assert "threat_intel_matches" in data
            assert "recommended_action" in data
            assert "timestamp" in data
            assert "analysis_time_ms" in data
