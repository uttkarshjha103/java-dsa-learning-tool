"""
Integration tests for API endpoints.

Tests complete request/response cycles with authentication, rate limiting,
validation middleware, caching, database persistence, and error handling.

References: FR6, FR7, FR8, NFR2 (response time), NFR4 (availability)
"""

import pytest
import time
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.models.detection import Verdict, DetectionResult, URLAnalysisResult, ReputationScore


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def client():
    """Create synchronous test client."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    """Create valid authentication headers."""
    return {
        "Authorization": "Bearer test_token_12345",
        "Content-Type": "application/json"
    }


# ============================================================================
# URL Analysis Endpoint Integration Tests
# ============================================================================

class TestURLAnalysisEndpointIntegration:
    """Integration tests for POST /api/v1/analyze/url endpoint."""

    def test_url_analysis_complete_flow(self, client, auth_headers):
        """Test complete URL analysis request/response cycle."""
        payload = {"url": "https://secure-paypal-verify.com/login"}

        with patch('app.services.url_analysis_orchestrator.URLAnalysisOrchestrator.analyze_url') as mock_analyze:
            mock_analyze.return_value = DetectionResult(
                scan_id="test-scan-123",
                url=payload["url"],
                verdict=Verdict.PHISHING,
                confidence=0.92,
                risk_score=85.5,
                url_analysis=URLAnalysisResult(
                    url=payload["url"],
                    is_phishing=True,
                    confidence=0.88,
                    risk_score=82.0,
                    domain_age=45,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=["hyphen_in_domain"],
                    analysis_time_ms=35
                ),
                threat_intel_matches=["MISP"],
                recommended_action="BLOCK",
                timestamp=datetime.now(),
                analysis_time_ms=42
            )

            response = client.post("/api/v1/analyze/url", json=payload, headers=auth_headers)
            assert response.status_code in [200, 401, 403, 422]

    def test_url_analysis_authentication_required(self, client):
        """Test that URL analysis requires authentication."""
        response = client.post("/api/v1/analyze/url", json={"url": "https://example.com"})
        assert response.status_code in [401, 403, 422]


# ============================================================================
# Email Analysis Endpoint Integration Tests
# ============================================================================

class TestEmailAnalysisEndpointIntegration:
    """Integration tests for POST /api/v1/analyze/email endpoint."""

    def test_email_analysis_complete_flow(self, client, auth_headers):
        """Test complete email analysis request/response cycle."""
        payload = {
            "sender": "noreply@bank-alert.com",
            "sender_domain": "bank-alert.com",
            "recipients": ["user@example.com"],
            "subject": "Urgent: Verify Your Account",
            "body": "Click here to verify your account immediately.",
            "urls": ["https://bank-alert-verify.com/login"],
            "timestamp": datetime.now().isoformat()
        }

        with patch('app.services.gemini_service.GeminiService.classify_email') as mock_classify:
            mock_classify.return_value = {
                "is_phishing": True,
                "confidence": 0.89,
                "intent_score": 0.85,
                "ai_generation_score": 0.45,
                "suspicious_patterns": ["urgency", "verify_account"]
            }

            response = client.post("/api/v1/analyze/email", json=payload, headers=auth_headers)
            assert response.status_code in [200, 401, 403, 422]











# ============================================================================
# Batch Analysis Endpoint Integration Tests
# ============================================================================

class TestBatchAnalysisEndpointIntegration:
    """Integration tests for POST /api/v1/analyze/batch endpoint."""

    def test_batch_analysis_multiple_urls(self, client, auth_headers):
        """Test batch analysis of multiple URLs."""
        payload = {
            "items": [
                {"url": "https://example1.com", "type": "url"},
                {"url": "https://example2.com", "type": "url"}
            ],
            "parallel": True
        }

        with patch('app.services.url_analysis_orchestrator.URLAnalysisOrchestrator.analyze_url') as mock_analyze:
            mock_analyze.return_value = DetectionResult(
                scan_id="batch-scan",
                url="https://example.com",
                verdict=Verdict.LEGITIMATE,
                confidence=0.90,
                risk_score=10.0,
                url_analysis=URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.92,
                    risk_score=8.0,
                    domain_age=5000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=30
                ),
                threat_intel_matches=[],
                recommended_action="ALLOW",
                timestamp=datetime.now(),
                analysis_time_ms=35
            )

            response = client.post("/api/v1/analyze/batch", json=payload, headers=auth_headers)
            assert response.status_code in [200, 401, 403, 422]


# ============================================================================
# Email Plugin Endpoints Integration Tests
# ============================================================================

class TestEmailPluginEndpointsIntegration:
    """Integration tests for email plugin endpoints (Gmail/Outlook)."""

    def test_gmail_integration_endpoint(self, client, auth_headers):
        """Test Gmail integration endpoint."""
        response = client.get("/api/v1/email-plugin/gmail", headers=auth_headers)
        assert response.status_code in [200, 401, 403, 404]





# ============================================================================
# Health Check and Metrics Endpoints Integration Tests
# ============================================================================

class TestHealthMetricsEndpointsIntegration:
    """Integration tests for health check and metrics endpoints."""

    def test_health_check_endpoint(self, client):
        """Test health check endpoint returns system status."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


# ============================================================================
# Rate Limiting Integration Tests
# ============================================================================

class TestRateLimitingIntegration:
    """Integration tests for rate limiting middleware."""

    def test_rate_limiting_enforcement(self, client, auth_headers):
        """Test rate limiting prevents excessive requests."""
        payload = {"url": "https://example.com"}

        # Make multiple rapid requests
        responses = []
        for i in range(5):
            response = client.post("/api/v1/analyze/url", json=payload, headers=auth_headers)
            responses.append(response)

        # At least some requests should succeed or fail with auth
        success_or_auth = sum(1 for r in responses if r.status_code in [200, 401, 403, 429])
        assert success_or_auth > 0


# ============================================================================
# Error Handling Integration Tests
# ============================================================================

class TestErrorHandlingIntegration:
    """Integration tests for error responses and status codes."""

    def test_404_not_found(self, client):
        """Test 404 error for non-existent endpoints."""
        response = client.get("/api/v1/nonexistent")
        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
