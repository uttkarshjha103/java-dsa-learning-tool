"""Tests for phishing report submission endpoint."""

import pytest
import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.models.feedback import ReportType
from app.api.v1.endpoints.reports import (
    _validate_url,
    _validate_email,
    _validate_domain,
    _validate_sms,
    _validate_report_data,
    PhishingReportRequest,
    ValidationResult,
)


client = TestClient(app)


class TestPhishingReportValidation:
    """Test validation functions for phishing reports."""
    
    def test_validate_url_valid(self):
        """Test validation of valid URLs."""
        valid_urls = [
            "https://example.com",
            "http://example.com/path",
            "https://subdomain.example.com:8080/path?query=value",
            "https://192.168.1.1",
        ]
        
        for url in valid_urls:
            is_valid, errors = _validate_url(url)
            assert is_valid, f"URL {url} should be valid, but got errors: {errors}"
            assert len(errors) == 0
    
    def test_validate_url_invalid(self):
        """Test validation of invalid URLs."""
        invalid_urls = [
            "",  # Empty
            "not-a-url",  # No scheme
            "http://",  # No domain
            "a" * 2049,  # Too long
        ]
        
        for url in invalid_urls:
            is_valid, errors = _validate_url(url)
            assert not is_valid, f"URL {url} should be invalid"
            assert len(errors) > 0
    
    def test_validate_email_valid(self):
        """Test validation of valid email addresses."""
        valid_emails = [
            "user@example.com",
            "test.user@example.co.uk",
            "user+tag@example.com",
            "123@example.com",
        ]
        
        for email in valid_emails:
            is_valid, errors = _validate_email(email)
            assert is_valid, f"Email {email} should be valid, but got errors: {errors}"
            assert len(errors) == 0
    
    def test_validate_email_invalid(self):
        """Test validation of invalid email addresses."""
        invalid_emails = [
            "",  # Empty
            "not-an-email",  # No @
            "user@",  # No domain
            "@example.com",  # No local part
            "a" * 255,  # Too long
        ]
        
        for email in invalid_emails:
            is_valid, errors = _validate_email(email)
            assert not is_valid, f"Email {email} should be invalid"
            assert len(errors) > 0
    
    def test_validate_domain_valid(self):
        """Test validation of valid domains."""
        valid_domains = [
            "example.com",
            "subdomain.example.com",
            "example.co.uk",
            "https://example.com",
            "http://example.com",
        ]
        
        for domain in valid_domains:
            is_valid, errors = _validate_domain(domain)
            assert is_valid, f"Domain {domain} should be valid, but got errors: {errors}"
            assert len(errors) == 0
    
    def test_validate_domain_invalid(self):
        """Test validation of invalid domains."""
        invalid_domains = [
            "",  # Empty
            "nodot",  # No dot
            "a" * 254,  # Too long
        ]
        
        for domain in invalid_domains:
            is_valid, errors = _validate_domain(domain)
            assert not is_valid, f"Domain {domain} should be invalid"
            assert len(errors) > 0
    
    def test_validate_sms_valid(self):
        """Test validation of valid SMS content."""
        valid_sms = [
            "Click here to verify your account",
            "Your code is 123456",
            "a" * 1600,  # Max length
        ]
        
        for sms in valid_sms:
            is_valid, errors = _validate_sms(sms)
            assert is_valid, f"SMS should be valid, but got errors: {errors}"
            assert len(errors) == 0
    
    def test_validate_sms_invalid(self):
        """Test validation of invalid SMS content."""
        invalid_sms = [
            "",  # Empty
            "a" * 1601,  # Too long
        ]
        
        for sms in invalid_sms:
            is_valid, errors = _validate_sms(sms)
            assert not is_valid, f"SMS should be invalid"
            assert len(errors) > 0
    
    def test_validate_report_data_url_phishing(self):
        """Test validation of URL phishing report."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://fake-paypal.com",
            description="Fake PayPal login",
            user_feedback="phishing"
        )
        
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_report_data_email_phishing(self):
        """Test validation of email phishing report."""
        report = PhishingReportRequest(
            report_type=ReportType.EMAIL,
            content="phishing@example.com",
            description="Phishing email",
            user_feedback="phishing"
        )
        
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_report_data_domain_phishing(self):
        """Test validation of domain phishing report."""
        report = PhishingReportRequest(
            report_type=ReportType.DOMAIN,
            content="malicious-domain.com",
            description="Malicious domain",
            user_feedback="phishing"
        )
        
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_report_data_sms_phishing(self):
        """Test validation of SMS phishing report."""
        report = PhishingReportRequest(
            report_type=ReportType.SMS,
            content="Click here to verify your account",
            description="Phishing SMS",
            user_feedback="phishing"
        )
        
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_report_data_invalid_feedback(self):
        """Test validation with invalid user feedback."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="invalid_feedback"
        )
        
        result = _validate_report_data(report)
        assert not result.is_valid
        assert len(result.errors) > 0
        assert any("user feedback" in error.lower() for error in result.errors)
    
    def test_validate_report_data_invalid_url(self):
        """Test validation with invalid URL."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="not-a-url",
            user_feedback="phishing"
        )
        
        result = _validate_report_data(report)
        assert not result.is_valid
        assert len(result.errors) > 0
    
    def test_validate_report_data_long_description_warning(self):
        """Test validation with long description generates warning."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            description="a" * 5001,  # Exceeds recommended length
            user_feedback="phishing"
        )
        
        result = _validate_report_data(report)
        assert result.is_valid  # Still valid, just warning
        assert len(result.warnings) > 0


class TestPhishingReportEndpoint:
    """Test phishing report submission endpoint."""
    
    @pytest.mark.asyncio
    async def test_submit_report_url_phishing_success(self):
        """Test successful URL phishing report submission."""
        report_data = {
            "report_type": "url",
            "content": "https://fake-paypal.com",
            "description": "Fake PayPal login page",
            "user_feedback": "phishing",
            "email": "reporter@example.com"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            # Mock database
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            
            # Mock authentication
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            
            assert "report_id" in data
            assert data["submission_status"] in ["success", "partial"]
            assert "validation_results" in data
            assert data["validation_results"]["is_valid"] is True
            assert "threat_database_status" in data
            assert "recommended_next_steps" in data
            assert isinstance(data["recommended_next_steps"], list)
            assert len(data["recommended_next_steps"]) > 0
            assert "timestamp" in data
            assert "analysis_time_ms" in data
    
    @pytest.mark.asyncio
    async def test_submit_report_email_phishing_success(self):
        """Test successful email phishing report submission."""
        report_data = {
            "report_type": "email",
            "content": "phishing@malicious.com",
            "description": "Phishing email from fake bank",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["validation_results"]["is_valid"] is True
    
    @pytest.mark.asyncio
    async def test_submit_report_domain_phishing_success(self):
        """Test successful domain phishing report submission."""
        report_data = {
            "report_type": "domain",
            "content": "malicious-domain.com",
            "description": "Domain hosting phishing content",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["validation_results"]["is_valid"] is True
    
    @pytest.mark.asyncio
    async def test_submit_report_sms_phishing_success(self):
        """Test successful SMS phishing report submission."""
        report_data = {
            "report_type": "sms",
            "content": "Click here to verify your account: https://fake-bank.com",
            "description": "Phishing SMS from fake bank",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["validation_results"]["is_valid"] is True
    
    @pytest.mark.asyncio
    async def test_submit_report_legitimate_feedback(self):
        """Test report submission with legitimate feedback."""
        report_data = {
            "report_type": "url",
            "content": "https://example.com",
            "description": "False positive - this is legitimate",
            "user_feedback": "legitimate"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["validation_results"]["is_valid"] is True
    
    @pytest.mark.asyncio
    async def test_submit_report_unsure_feedback(self):
        """Test report submission with unsure feedback."""
        report_data = {
            "report_type": "url",
            "content": "https://example.com",
            "description": "Not sure if this is phishing",
            "user_feedback": "unsure"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["validation_results"]["is_valid"] is True
    
    @pytest.mark.asyncio
    async def test_submit_report_invalid_url(self):
        """Test report submission with invalid URL."""
        report_data = {
            "report_type": "url",
            "content": "not-a-url",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["submission_status"] == "failed"
            assert data["validation_results"]["is_valid"] is False
            assert len(data["validation_results"]["errors"]) > 0
    
    @pytest.mark.asyncio
    async def test_submit_report_invalid_email(self):
        """Test report submission with invalid email."""
        report_data = {
            "report_type": "email",
            "content": "not-an-email",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["submission_status"] == "failed"
            assert data["validation_results"]["is_valid"] is False
    
    @pytest.mark.asyncio
    async def test_submit_report_invalid_feedback(self):
        """Test report submission with invalid feedback."""
        report_data = {
            "report_type": "url",
            "content": "https://example.com",
            "user_feedback": "invalid"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["submission_status"] == "failed"
            assert data["validation_results"]["is_valid"] is False
    
    @pytest.mark.asyncio
    async def test_submit_report_missing_required_fields(self):
        """Test report submission with missing required fields."""
        # Missing report_type
        report_data = {
            "content": "https://example.com",
            "user_feedback": "phishing"
        }
        
        response = client.post(
            "/api/v1/reports/phishing",
            json=report_data
        )
        
        # Should return 422 Unprocessable Entity for missing required field
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_submit_report_response_structure(self):
        """Test that response has correct structure."""
        report_data = {
            "report_type": "url",
            "content": "https://example.com",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            
            # Check all required fields are present
            required_fields = [
                "report_id",
                "submission_status",
                "validation_results",
                "threat_database_status",
                "recommended_next_steps",
                "timestamp",
                "analysis_time_ms"
            ]
            
            for field in required_fields:
                assert field in data, f"Missing required field: {field}"
            
            # Check nested structures
            assert "is_valid" in data["validation_results"]
            assert "errors" in data["validation_results"]
            assert "warnings" in data["validation_results"]
            
            assert "updated" in data["threat_database_status"]
            assert "indicators_added" in data["threat_database_status"]
            assert "indicators_updated" in data["threat_database_status"]
    
    @pytest.mark.asyncio
    async def test_submit_report_recommended_steps_phishing(self):
        """Test that recommended steps are provided for phishing reports."""
        report_data = {
            "report_type": "url",
            "content": "https://fake-paypal.com",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            steps = data["recommended_next_steps"]
            
            # Should have multiple recommended steps
            assert len(steps) > 0
            
            # Should include phishing-specific advice
            steps_text = " ".join(steps).lower()
            assert any(keyword in steps_text for keyword in [
                "avoid", "click", "password", "report", "authentication"
            ])
    
    @pytest.mark.asyncio
    async def test_submit_report_analysis_time(self):
        """Test that analysis time is recorded."""
        report_data = {
            "report_type": "url",
            "content": "https://example.com",
            "user_feedback": "phishing"
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            
            # Analysis time should be recorded and reasonable
            assert data["analysis_time_ms"] >= 0
            assert data["analysis_time_ms"] < 5000  # Should complete in less than 5 seconds


class TestPhishingReportEdgeCases:
    """Test edge cases for phishing report submission."""
    
    def test_validate_url_with_special_characters(self):
        """Test URL validation with special characters."""
        urls = [
            "https://example.com/path?query=value&other=123",
            "https://example.com/path#anchor",
            "https://user:pass@example.com",
        ]
        
        for url in urls:
            is_valid, errors = _validate_url(url)
            assert is_valid, f"URL {url} should be valid"
    
    def test_validate_domain_with_numbers(self):
        """Test domain validation with numbers."""
        domains = [
            "example123.com",
            "123.example.com",
            "ex4mple.com",
        ]
        
        for domain in domains:
            is_valid, errors = _validate_domain(domain)
            assert is_valid, f"Domain {domain} should be valid"
    
    def test_validate_email_with_special_characters(self):
        """Test email validation with special characters."""
        emails = [
            "user+tag@example.com",
            "user.name@example.com",
            "user_name@example.com",
        ]
        
        for email in emails:
            is_valid, errors = _validate_email(email)
            assert is_valid, f"Email {email} should be valid"
    
    @pytest.mark.asyncio
    async def test_submit_report_with_optional_fields(self):
        """Test report submission with optional fields."""
        report_data = {
            "report_type": "url",
            "content": "https://example.com",
            "user_feedback": "phishing"
            # No description or email
        }
        
        with patch("app.api.v1.endpoints.reports.get_mongodb") as mock_db, \
             patch("app.api.v1.endpoints.reports.get_current_user") as mock_auth:
            
            mock_db_manager = AsyncMock()
            mock_db_manager.db = MagicMock()
            mock_db.return_value = mock_db_manager
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/reports/phishing",
                json=report_data
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["validation_results"]["is_valid"] is True
