"""Integration tests for phishing report submission endpoint."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.api.v1.endpoints.reports import (
    _extract_indicator_from_report,
    _update_threat_database,
    _get_recommended_next_steps,
    PhishingReportRequest,
    ThreatDatabaseUpdateStatus,
    ValidationResult,
)
from app.models.feedback import ReportType


class TestIndicatorExtraction:
    """Test indicator extraction from reports."""
    
    @pytest.mark.asyncio
    async def test_extract_url_indicator(self):
        """Test extracting URL indicator."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        indicator, indicator_type = await _extract_indicator_from_report(report)
        assert indicator == "https://example.com"
        assert indicator_type == "url"
    
    @pytest.mark.asyncio
    async def test_extract_email_indicator(self):
        """Test extracting email indicator."""
        report = PhishingReportRequest(
            report_type=ReportType.EMAIL,
            content="phishing@example.com",
            user_feedback="phishing"
        )
        indicator, indicator_type = await _extract_indicator_from_report(report)
        assert indicator == "phishing@example.com"
        assert indicator_type == "email"
    
    @pytest.mark.asyncio
    async def test_extract_domain_indicator(self):
        """Test extracting domain indicator."""
        report = PhishingReportRequest(
            report_type=ReportType.DOMAIN,
            content="example.com",
            user_feedback="phishing"
        )
        indicator, indicator_type = await _extract_indicator_from_report(report)
        assert indicator == "example.com"
        assert indicator_type == "domain"
    
    @pytest.mark.asyncio
    async def test_extract_sms_indicator(self):
        """Test extracting SMS indicator."""
        report = PhishingReportRequest(
            report_type=ReportType.SMS,
            content="Click here to verify",
            user_feedback="phishing"
        )
        indicator, indicator_type = await _extract_indicator_from_report(report)
        assert indicator == "Click here to verify"
        assert indicator_type == "sms"


class TestThreatDatabaseUpdate:
    """Test threat database update functionality."""
    
    @pytest.mark.asyncio
    async def test_update_threat_database_success(self):
        """Test successful threat database update."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db:
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            
            with patch("app.api.v1.endpoints.reports.ThreatDatabaseManager") as mock_threat_db:
                mock_threat_instance = AsyncMock()
                mock_threat_instance.store_indicator = AsyncMock(return_value=True)
                mock_threat_db.return_value = mock_threat_instance
                
                result = await _update_threat_database(report, "test-report-id")
                
                assert result.updated is True
                assert result.indicators_added == 1
                assert result.error is None
    
    @pytest.mark.asyncio
    async def test_update_threat_database_failure(self):
        """Test threat database update failure."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db:
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            
            with patch("app.api.v1.endpoints.reports.ThreatDatabaseManager") as mock_threat_db:
                mock_threat_instance = AsyncMock()
                mock_threat_instance.store_indicator = AsyncMock(return_value=False)
                mock_threat_db.return_value = mock_threat_instance
                
                result = await _update_threat_database(report, "test-report-id")
                
                assert result.updated is False
                assert result.error is not None
    
    @pytest.mark.asyncio
    async def test_update_threat_database_no_connection(self):
        """Test threat database update with no connection."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db:
            mock_db.return_value = None
            
            result = await _update_threat_database(report, "test-report-id")
            
            assert result.updated is False
            assert "unavailable" in result.error.lower()
    
    @pytest.mark.asyncio
    async def test_update_threat_database_phishing_confidence(self):
        """Test that phishing reports have high confidence."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db:
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            
            with patch("app.api.v1.endpoints.reports.ThreatDatabaseManager") as mock_threat_db:
                mock_threat_instance = AsyncMock()
                mock_threat_instance.store_indicator = AsyncMock(return_value=True)
                mock_threat_db.return_value = mock_threat_instance
                
                await _update_threat_database(report, "test-report-id")
                
                # Verify store_indicator was called with high confidence for phishing
                call_args = mock_threat_instance.store_indicator.call_args
                assert call_args is not None
                assert call_args.kwargs["confidence"] == 0.7
    
    @pytest.mark.asyncio
    async def test_update_threat_database_legitimate_confidence(self):
        """Test that legitimate reports have low confidence."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="legitimate"
        )
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db:
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            
            with patch("app.api.v1.endpoints.reports.ThreatDatabaseManager") as mock_threat_db:
                mock_threat_instance = AsyncMock()
                mock_threat_instance.store_indicator = AsyncMock(return_value=True)
                mock_threat_db.return_value = mock_threat_instance
                
                await _update_threat_database(report, "test-report-id")
                
                # Verify store_indicator was called with low confidence for legitimate
                call_args = mock_threat_instance.store_indicator.call_args
                assert call_args is not None
                assert call_args.kwargs["confidence"] == 0.3


class TestRecommendedNextSteps:
    """Test recommended next steps generation."""
    
    def test_recommended_steps_phishing_url(self):
        """Test recommended steps for phishing URL."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        validation = ValidationResult(is_valid=True)
        threat_status = ThreatDatabaseUpdateStatus(updated=True, indicators_added=1)
        
        steps = _get_recommended_next_steps(report, validation, threat_status)
        
        assert len(steps) > 0
        steps_text = " ".join(steps).lower()
        assert any(keyword in steps_text for keyword in ["avoid", "click", "password"])
    
    def test_recommended_steps_phishing_email(self):
        """Test recommended steps for phishing email."""
        report = PhishingReportRequest(
            report_type=ReportType.EMAIL,
            content="phishing@example.com",
            user_feedback="phishing"
        )
        validation = ValidationResult(is_valid=True)
        threat_status = ThreatDatabaseUpdateStatus(updated=True, indicators_added=1)
        
        steps = _get_recommended_next_steps(report, validation, threat_status)
        
        assert len(steps) > 0
        steps_text = " ".join(steps).lower()
        assert any(keyword in steps_text for keyword in ["mark", "spam", "reply"])
    
    def test_recommended_steps_phishing_sms(self):
        """Test recommended steps for phishing SMS."""
        report = PhishingReportRequest(
            report_type=ReportType.SMS,
            content="Click here to verify",
            user_feedback="phishing"
        )
        validation = ValidationResult(is_valid=True)
        threat_status = ThreatDatabaseUpdateStatus(updated=True, indicators_added=1)
        
        steps = _get_recommended_next_steps(report, validation, threat_status)
        
        assert len(steps) > 0
        steps_text = " ".join(steps).lower()
        assert any(keyword in steps_text for keyword in ["block", "reply"])
    
    def test_recommended_steps_invalid_report(self):
        """Test recommended steps for invalid report."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="not-a-url",
            user_feedback="phishing"
        )
        validation = ValidationResult(is_valid=False, errors=["Invalid URL"])
        threat_status = ThreatDatabaseUpdateStatus(updated=False)
        
        steps = _get_recommended_next_steps(report, validation, threat_status)
        
        assert len(steps) > 0
        steps_text = " ".join(steps).lower()
        assert "verify" in steps_text or "resubmit" in steps_text
    
    def test_recommended_steps_legitimate_report(self):
        """Test recommended steps for legitimate report."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="legitimate"
        )
        validation = ValidationResult(is_valid=True)
        threat_status = ThreatDatabaseUpdateStatus(updated=True, indicators_added=1)
        
        steps = _get_recommended_next_steps(report, validation, threat_status)
        
        assert len(steps) > 0
        # Should have general thank you message
        steps_text = " ".join(steps).lower()
        assert "thank" in steps_text or "report" in steps_text
    
    def test_recommended_steps_database_updated(self):
        """Test that steps mention database update when successful."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        validation = ValidationResult(is_valid=True)
        threat_status = ThreatDatabaseUpdateStatus(updated=True, indicators_added=1)
        
        steps = _get_recommended_next_steps(report, validation, threat_status)
        
        steps_text = " ".join(steps).lower()
        assert "database" in steps_text or "protect" in steps_text or "users" in steps_text


class TestReportDataModels:
    """Test report data models."""
    
    def test_phishing_report_request_creation(self):
        """Test creating PhishingReportRequest."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            description="Test report",
            user_feedback="phishing",
            email="user@example.com"
        )
        
        assert report.report_type == ReportType.URL
        assert report.content == "https://example.com"
        assert report.description == "Test report"
        assert report.user_feedback == "phishing"
        assert report.email == "user@example.com"
    
    def test_threat_database_update_status_creation(self):
        """Test creating ThreatDatabaseUpdateStatus."""
        status = ThreatDatabaseUpdateStatus(
            updated=True,
            indicators_added=5,
            indicators_updated=2
        )
        
        assert status.updated is True
        assert status.indicators_added == 5
        assert status.indicators_updated == 2
        assert status.error is None
    
    def test_threat_database_update_status_with_error(self):
        """Test creating ThreatDatabaseUpdateStatus with error."""
        status = ThreatDatabaseUpdateStatus(
            updated=False,
            error="Database connection failed"
        )
        
        assert status.updated is False
        assert status.error == "Database connection failed"
    
    def test_validation_result_creation(self):
        """Test creating ValidationResult."""
        result = ValidationResult(
            is_valid=False,
            errors=["Invalid URL"],
            warnings=["Long description"]
        )
        
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert len(result.warnings) == 1
