"""Tests for batch analysis endpoint - simplified version with proper auth mocking."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from app.main import app
from app.models.detection import Verdict, DetectionResult, URLAnalysisResult
from app.models.user import TokenData, UserRole
from app.core.auth_middleware import get_current_user
from app.api.v1.endpoints.analysis import (
    BatchItemResult,
    _calculate_batch_summary,
)


def create_test_token_data():
    """Create a test TokenData object."""
    return TokenData(
        user_id="user123",
        email="user@example.com",
        role=UserRole.USER,
        exp=datetime.now() + timedelta(hours=1)
    )


@pytest.fixture
def client():
    """Create test client with dependency override."""
    # Override the get_current_user dependency
    app.dependency_overrides[get_current_user] = lambda: create_test_token_data()
    client = TestClient(app)
    yield client
    # Clean up
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers():
    """Create authentication headers."""
    return {"Authorization": "Bearer test_token_12345"}


@pytest.fixture
def mock_orchestrator():
    """Create mock URL analysis orchestrator."""
    mock = AsyncMock()
    mock.analyze_url = AsyncMock(return_value=DetectionResult(
        scan_id="test-scan-123",
        url="https://example.com",
        verdict=Verdict.LEGITIMATE,
        confidence=0.95,
        risk_score=10.0,
        url_analysis=URLAnalysisResult(
            url="https://example.com",
            is_phishing=False,
            confidence=0.95,
            risk_score=10.0,
            analysis_time_ms=35
        ),
        threat_intel_matches=[],
        recommended_action="ALLOW - URL appears legitimate",
        timestamp=datetime.now(),
        analysis_time_ms=35
    ))
    return mock


class TestBatchAnalysisValidation:
    """Tests for batch analysis request validation."""

    def test_batch_analysis_empty_items(self, client, auth_headers):
        """Test batch analysis with empty items list."""
        response = client.post(
            "/api/v1/analyze/batch",
            json={"items": []},
            headers=auth_headers
        )
        
        # Pydantic validation returns 422 for validation errors
        assert response.status_code == 422

    def test_batch_analysis_too_many_items(self, client, auth_headers):
        """Test batch analysis with more than 100 items."""
        items = [
            {"type": "url", "content": f"https://example{i}.com"}
            for i in range(101)
        ]
        
        response = client.post(
            "/api/v1/analyze/batch",
            json={"items": items},
            headers=auth_headers
        )
        
        # Pydantic validation returns 422 for validation errors
        assert response.status_code == 422

    def test_batch_analysis_invalid_item_type(self, client, auth_headers):
        """Test batch analysis with invalid item type."""
        response = client.post(
            "/api/v1/analyze/batch",
            json={
                "items": [
                    {"type": "invalid", "content": "https://example.com"}
                ]
            },
            headers=auth_headers
        )
        
        # Our endpoint validation returns 400 for invalid type
        assert response.status_code == 400
        assert "invalid type" in response.json()["detail"].lower()

    def test_batch_analysis_empty_content(self, client, auth_headers):
        """Test batch analysis with empty content."""
        response = client.post(
            "/api/v1/analyze/batch",
            json={
                "items": [
                    {"type": "url", "content": ""}
                ]
            },
            headers=auth_headers
        )
        
        # Our endpoint validation returns 400 for empty content
        assert response.status_code == 400
        assert "content cannot be empty" in response.json()["detail"].lower()

    def test_batch_analysis_email_missing_sender(self, client, auth_headers):
        """Test batch analysis with email type missing sender."""
        response = client.post(
            "/api/v1/analyze/batch",
            json={
                "items": [
                    {
                        "type": "email",
                        "content": "Click here to verify",
                        "subject": "Verify Account"
                    }
                ]
            },
            headers=auth_headers
        )
        
        # Our endpoint validation returns 400 for missing sender
        assert response.status_code == 400
        assert "sender" in response.json()["detail"].lower()


class TestBatchAnalysisProcessing:
    """Tests for batch analysis processing."""

    @patch("app.api.v1.endpoints.analysis.get_url_analysis_orchestrator")
    def test_batch_analysis_single_url(self, mock_get_orchestrator, client, auth_headers, mock_orchestrator):
        """Test batch analysis with single URL."""
        mock_get_orchestrator.return_value = mock_orchestrator
        
        response = client.post(
            "/api/v1/analyze/batch",
            json={
                "items": [
                    {"type": "url", "content": "https://example.com"}
                ],
                "parallel": False
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "batch_id" in data
        assert len(data["items"]) == 1
        assert data["items"][0]["verdict"] == "LEGITIMATE"
        assert data["items"][0]["confidence"] == 0.95
        assert data["summary"]["total_items"] == 1
        assert data["summary"]["legitimate_count"] == 1

    @patch("app.api.v1.endpoints.analysis.get_url_analysis_orchestrator")
    def test_batch_analysis_multiple_urls(self, mock_get_orchestrator, client, auth_headers, mock_orchestrator):
        """Test batch analysis with multiple URLs."""
        mock_get_orchestrator.return_value = mock_orchestrator
        
        response = client.post(
            "/api/v1/analyze/batch",
            json={
                "items": [
                    {"type": "url", "content": "https://example.com"},
                    {"type": "url", "content": "https://google.com"},
                    {"type": "url", "content": "https://amazon.com"}
                ],
                "parallel": True
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data["items"]) == 3
        assert data["summary"]["total_items"] == 3
        assert data["summary"]["successful_items"] == 3

    @patch("app.api.v1.endpoints.analysis.get_url_analysis_orchestrator")
    def test_batch_analysis_response_structure(self, mock_get_orchestrator, client, auth_headers, mock_orchestrator):
        """Test batch analysis response structure."""
        mock_get_orchestrator.return_value = mock_orchestrator
        
        response = client.post(
            "/api/v1/analyze/batch",
            json={
                "items": [
                    {"type": "url", "content": "https://example.com"}
                ]
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check top-level structure
        assert "batch_id" in data
        assert "items" in data
        assert "summary" in data
        assert "total_batch_time_ms" in data
        assert "timestamp" in data
        
        # Check items structure
        assert len(data["items"]) > 0
        item = data["items"][0]
        assert "item_index" in item
        assert "item_type" in item
        assert "content" in item
        assert "scan_id" in item
        assert "verdict" in item
        assert "confidence" in item
        assert "risk_score" in item
        assert "analysis_time_ms" in item
        assert "error" in item
        
        # Check summary structure
        summary = data["summary"]
        assert "total_items" in summary
        assert "successful_items" in summary
        assert "failed_items" in summary
        assert "phishing_count" in summary
        assert "legitimate_count" in summary
        assert "suspicious_count" in summary
        assert "average_confidence" in summary
        assert "average_risk_score" in summary
        assert "average_analysis_time_ms" in summary
        assert "highest_risk_score" in summary
        assert "lowest_risk_score" in summary


class TestBatchAnalysisSummary:
    """Tests for batch summary calculation."""

    def test_calculate_batch_summary_all_legitimate(self):
        """Test summary calculation with all legitimate results."""
        results = [
            BatchItemResult(
                item_index=0,
                item_type="url",
                content="https://example.com",
                scan_id="scan-1",
                verdict=Verdict.LEGITIMATE,
                confidence=0.95,
                risk_score=10.0,
                analysis_time_ms=35,
                error=None
            ),
            BatchItemResult(
                item_index=1,
                item_type="url",
                content="https://google.com",
                scan_id="scan-2",
                verdict=Verdict.LEGITIMATE,
                confidence=0.98,
                risk_score=5.0,
                analysis_time_ms=32,
                error=None
            )
        ]
        
        summary = _calculate_batch_summary(results)
        
        assert summary.total_items == 2
        assert summary.successful_items == 2
        assert summary.failed_items == 0
        assert summary.legitimate_count == 2
        assert summary.phishing_count == 0
        assert summary.suspicious_count == 0
        assert summary.average_confidence == 0.965
        assert summary.average_risk_score == 7.5
        assert summary.highest_risk_score == 10.0
        assert summary.lowest_risk_score == 5.0

    def test_calculate_batch_summary_all_phishing(self):
        """Test summary calculation with all phishing results."""
        results = [
            BatchItemResult(
                item_index=0,
                item_type="url",
                content="https://phishing1.com",
                scan_id="scan-1",
                verdict=Verdict.PHISHING,
                confidence=0.92,
                risk_score=85.0,
                analysis_time_ms=40,
                error=None
            ),
            BatchItemResult(
                item_index=1,
                item_type="url",
                content="https://phishing2.com",
                scan_id="scan-2",
                verdict=Verdict.PHISHING,
                confidence=0.88,
                risk_score=80.0,
                analysis_time_ms=38,
                error=None
            )
        ]
        
        summary = _calculate_batch_summary(results)
        
        assert summary.total_items == 2
        assert summary.phishing_count == 2
        assert summary.legitimate_count == 0
        assert summary.average_confidence == 0.90
        assert summary.average_risk_score == 82.5

    def test_calculate_batch_summary_mixed_verdicts(self):
        """Test summary calculation with mixed verdicts."""
        results = [
            BatchItemResult(
                item_index=0,
                item_type="url",
                content="https://phishing.com",
                scan_id="scan-1",
                verdict=Verdict.PHISHING,
                confidence=0.92,
                risk_score=85.0,
                analysis_time_ms=40,
                error=None
            ),
            BatchItemResult(
                item_index=1,
                item_type="url",
                content="https://example.com",
                scan_id="scan-2",
                verdict=Verdict.LEGITIMATE,
                confidence=0.95,
                risk_score=10.0,
                analysis_time_ms=35,
                error=None
            ),
            BatchItemResult(
                item_index=2,
                item_type="url",
                content="https://suspicious.com",
                scan_id="scan-3",
                verdict=Verdict.SUSPICIOUS,
                confidence=0.65,
                risk_score=50.0,
                analysis_time_ms=38,
                error=None
            )
        ]
        
        summary = _calculate_batch_summary(results)
        
        assert summary.total_items == 3
        assert summary.phishing_count == 1
        assert summary.legitimate_count == 1
        assert summary.suspicious_count == 1

    def test_calculate_batch_summary_with_errors(self):
        """Test summary calculation with some failed items."""
        results = [
            BatchItemResult(
                item_index=0,
                item_type="url",
                content="https://example.com",
                scan_id="scan-1",
                verdict=Verdict.LEGITIMATE,
                confidence=0.95,
                risk_score=10.0,
                analysis_time_ms=35,
                error=None
            ),
            BatchItemResult(
                item_index=1,
                item_type="url",
                content="https://invalid.com",
                scan_id="scan-2",
                verdict=Verdict.SUSPICIOUS,
                confidence=0.0,
                risk_score=0.0,
                analysis_time_ms=50,
                error="Invalid URL format"
            )
        ]
        
        summary = _calculate_batch_summary(results)
        
        assert summary.total_items == 2
        assert summary.successful_items == 1
        assert summary.failed_items == 1
        assert summary.legitimate_count == 1
        assert summary.phishing_count == 0

    def test_calculate_batch_summary_empty_results(self):
        """Test summary calculation with empty results."""
        results = []
        
        summary = _calculate_batch_summary(results)
        
        assert summary.total_items == 0
        assert summary.successful_items == 0
        assert summary.failed_items == 0
        assert summary.average_confidence == 0.0
        assert summary.average_risk_score == 0.0
