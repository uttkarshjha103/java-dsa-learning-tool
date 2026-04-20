"""Simple tests for phishing report validation functions."""

import pytest
from app.api.v1.endpoints.reports import (
    _validate_url,
    _validate_email,
    _validate_domain,
    _validate_sms,
    _validate_report_data,
    PhishingReportRequest,
)
from app.models.feedback import ReportType


class TestURLValidation:
    """Test URL validation."""
    
    def test_valid_https_url(self):
        """Test valid HTTPS URL."""
        is_valid, errors = _validate_url("https://example.com")
        assert is_valid
        assert len(errors) == 0
    
    def test_valid_http_url(self):
        """Test valid HTTP URL."""
        is_valid, errors = _validate_url("http://example.com/path")
        assert is_valid
        assert len(errors) == 0
    
    def test_empty_url(self):
        """Test empty URL."""
        is_valid, errors = _validate_url("")
        assert not is_valid
        assert len(errors) > 0
    
    def test_url_without_scheme(self):
        """Test URL without scheme."""
        is_valid, errors = _validate_url("example.com")
        assert not is_valid
        assert len(errors) > 0
    
    def test_url_too_long(self):
        """Test URL exceeding max length."""
        is_valid, errors = _validate_url("https://" + "a" * 2050)
        assert not is_valid
        assert len(errors) > 0


class TestEmailValidation:
    """Test email validation."""
    
    def test_valid_email(self):
        """Test valid email."""
        is_valid, errors = _validate_email("user@example.com")
        assert is_valid
        assert len(errors) == 0
    
    def test_email_with_subdomain(self):
        """Test email with subdomain."""
        is_valid, errors = _validate_email("user@mail.example.com")
        assert is_valid
        assert len(errors) == 0
    
    def test_empty_email(self):
        """Test empty email."""
        is_valid, errors = _validate_email("")
        assert not is_valid
        assert len(errors) > 0
    
    def test_email_without_at(self):
        """Test email without @."""
        is_valid, errors = _validate_email("userexample.com")
        assert not is_valid
        assert len(errors) > 0
    
    def test_email_without_domain(self):
        """Test email without domain."""
        is_valid, errors = _validate_email("user@")
        assert not is_valid
        assert len(errors) > 0


class TestDomainValidation:
    """Test domain validation."""
    
    def test_valid_domain(self):
        """Test valid domain."""
        is_valid, errors = _validate_domain("example.com")
        assert is_valid
        assert len(errors) == 0
    
    def test_domain_with_subdomain(self):
        """Test domain with subdomain."""
        is_valid, errors = _validate_domain("mail.example.com")
        assert is_valid
        assert len(errors) == 0
    
    def test_domain_with_https(self):
        """Test domain with HTTPS prefix."""
        is_valid, errors = _validate_domain("https://example.com")
        assert is_valid
        assert len(errors) == 0
    
    def test_empty_domain(self):
        """Test empty domain."""
        is_valid, errors = _validate_domain("")
        assert not is_valid
        assert len(errors) > 0
    
    def test_domain_without_dot(self):
        """Test domain without dot."""
        is_valid, errors = _validate_domain("localhost")
        assert not is_valid
        assert len(errors) > 0


class TestSMSValidation:
    """Test SMS validation."""
    
    def test_valid_sms(self):
        """Test valid SMS."""
        is_valid, errors = _validate_sms("Click here to verify your account")
        assert is_valid
        assert len(errors) == 0
    
    def test_empty_sms(self):
        """Test empty SMS."""
        is_valid, errors = _validate_sms("")
        assert not is_valid
        assert len(errors) > 0
    
    def test_sms_too_long(self):
        """Test SMS exceeding max length."""
        is_valid, errors = _validate_sms("a" * 1601)
        assert not is_valid
        assert len(errors) > 0


class TestReportValidation:
    """Test report data validation."""
    
    def test_valid_url_report(self):
        """Test valid URL report."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="phishing"
        )
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_valid_email_report(self):
        """Test valid email report."""
        report = PhishingReportRequest(
            report_type=ReportType.EMAIL,
            content="phishing@example.com",
            user_feedback="phishing"
        )
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_valid_domain_report(self):
        """Test valid domain report."""
        report = PhishingReportRequest(
            report_type=ReportType.DOMAIN,
            content="example.com",
            user_feedback="phishing"
        )
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_valid_sms_report(self):
        """Test valid SMS report."""
        report = PhishingReportRequest(
            report_type=ReportType.SMS,
            content="Click here to verify",
            user_feedback="phishing"
        )
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_invalid_feedback(self):
        """Test invalid feedback."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="invalid"
        )
        result = _validate_report_data(report)
        assert not result.is_valid
        assert len(result.errors) > 0
    
    def test_legitimate_feedback(self):
        """Test legitimate feedback."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="legitimate"
        )
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_unsure_feedback(self):
        """Test unsure feedback."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            user_feedback="unsure"
        )
        result = _validate_report_data(report)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_invalid_url_in_report(self):
        """Test invalid URL in report."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="not-a-url",
            user_feedback="phishing"
        )
        result = _validate_report_data(report)
        assert not result.is_valid
        assert len(result.errors) > 0
    
    def test_long_description_warning(self):
        """Test long description generates warning."""
        report = PhishingReportRequest(
            report_type=ReportType.URL,
            content="https://example.com",
            description="a" * 5001,
            user_feedback="phishing"
        )
        result = _validate_report_data(report)
        assert result.is_valid  # Still valid
        assert len(result.warnings) > 0
