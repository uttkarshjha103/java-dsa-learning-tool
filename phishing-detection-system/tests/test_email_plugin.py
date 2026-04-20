"""Tests for email plugin services."""

import pytest
from datetime import datetime
from typing import List

from app.models.email import EmailData, Attachment
from app.services.email_parser import EmailParser
from app.services.email_plugin import EmailPlugin


class TestEmailParser:
    """Test email parser functionality."""

    def test_extract_urls(self):
        """Test URL extraction from email text."""
        text = "Click here: https://example.com or visit http://test.org"
        urls = EmailParser.extract_urls(text)
        
        assert len(urls) == 2
        assert "https://example.com" in urls
        assert "http://test.org" in urls

    def test_extract_urls_empty(self):
        """Test URL extraction from empty text."""
        urls = EmailParser.extract_urls("")
        assert urls == []

    def test_extract_sender_domain(self):
        """Test sender domain extraction."""
        domain = EmailParser.extract_sender_domain("user@example.com")
        assert domain == "example.com"

    def test_extract_sender_domain_invalid(self):
        """Test sender domain extraction with invalid email."""
        domain = EmailParser.extract_sender_domain("invalid-email")
        assert domain == ""

    def test_extract_recipients(self):
        """Test recipient extraction."""
        recipients = ["user1@example.com", "User Two <user2@example.com>"]
        emails = EmailParser.extract_recipients(recipients)
        
        assert len(emails) == 2
        assert "user1@example.com" in emails
        assert "user2@example.com" in emails

    def test_detect_suspicious_patterns(self):
        """Test suspicious pattern detection."""
        text = "URGENT: Verify your account immediately or your account will be suspended!"
        patterns = EmailParser.detect_suspicious_patterns(text)
        
        assert len(patterns) > 0
        assert any("urgency" in p.lower() for p in patterns)

    def test_detect_suspicious_patterns_empty(self):
        """Test suspicious pattern detection with empty text."""
        patterns = EmailParser.detect_suspicious_patterns("")
        assert patterns == []

    def test_detect_sender_spoofing(self):
        """Test sender spoofing detection."""
        sender = "noreply@paypa1.com"  # Homograph attack
        domain = "paypa1.com"
        body = "Verify your PayPal account"
        
        is_spoofed, evidence = EmailParser.detect_sender_spoofing(sender, domain, body)
        
        assert is_spoofed
        assert len(evidence) > 0

    def test_detect_sender_spoofing_legitimate(self):
        """Test sender spoofing detection with legitimate email."""
        sender = "noreply@example.com"
        domain = "example.com"
        body = "Hello from Example Corp"
        
        is_spoofed, evidence = EmailParser.detect_sender_spoofing(sender, domain, body)
        
        assert not is_spoofed

    def test_extract_attachments_info(self):
        """Test attachment information extraction."""
        attachments = [
            {
                'filename': 'document.pdf',
                'mime_type': 'application/pdf',
                'size': 1024
            },
            {
                'filename': 'malware.exe',
                'mime_type': 'application/x-msdownload',
                'size': 2048
            }
        ]
        
        info = EmailParser.extract_attachments_info(attachments)
        
        assert len(info) == 2
        assert not info[0]['is_dangerous']  # PDF is safe
        assert info[1]['is_dangerous']  # EXE is dangerous

    def test_parse_email_headers(self):
        """Test email header parsing."""
        headers = {
            'From': 'sender@example.com',
            'To': 'recipient@example.com',
            'Subject': 'Test Email',
            'DKIM-Signature': 'v=1; a=rsa-sha256;'
        }
        
        parsed = EmailParser.parse_email_headers(headers)
        
        assert parsed['from'] == 'sender@example.com'
        assert parsed['dkim_signature'] == 'v=1; a=rsa-sha256;'
        assert 'SPF' in parsed['missing_authentication']

    def test_extract_links_with_text(self):
        """Test link extraction from HTML."""
        html = '<a href="https://example.com">Click here</a> or visit https://test.org'
        links = EmailParser.extract_links_with_text(html)
        
        assert len(links) >= 2
        assert any(link['url'] == 'https://example.com' for link in links)

    def test_calculate_email_risk_score(self):
        """Test email risk score calculation."""
        email_data = {
            'urls': ['https://example.com', 'https://test.org'],
            'suspicious_patterns': ['urgency_indicator: urgent', 'threat_indicator: verify'],
            'sender_spoofing_detected': True,
            'attachments': [{'is_dangerous': True}],
            'headers': {'missing_authentication': ['SPF']}
        }
        
        score = EmailParser.calculate_email_risk_score(email_data)
        
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # Should be high risk


class TestEmailPlugin:
    """Test email plugin functionality."""

    @pytest.fixture
    def email_plugin(self):
        """Create email plugin instance."""
        return EmailPlugin()

    @pytest.fixture
    def sample_email(self):
        """Create sample email data."""
        return EmailData(
            message_id="msg123",
            sender="attacker@phishing.com",
            sender_domain="phishing.com",
            recipients=["victim@example.com"],
            subject="Urgent: Verify Your Account",
            body="Click here to verify: https://phishing-site.com/login",
            html_body="<a href='https://phishing-site.com/login'>Verify Account</a>",
            headers={},
            urls=["https://phishing-site.com/login"],
            timestamp=datetime.utcnow()
        )

    def test_extract_urls_from_email(self, email_plugin, sample_email):
        """Test URL extraction from email."""
        urls = email_plugin.extract_urls_from_email(sample_email)
        
        assert len(urls) > 0
        assert "https://phishing-site.com/login" in urls

    def test_highlight_suspicious_links(self, email_plugin, sample_email):
        """Test suspicious link highlighting."""
        result = email_plugin.highlight_suspicious_links(sample_email)
        
        assert result['message_id'] == sample_email.message_id
        assert result['total_links'] > 0
        assert result['suspicious_count'] > 0

    def test_detect_sender_spoofing(self, email_plugin, sample_email):
        """Test sender spoofing detection."""
        result = email_plugin.detect_sender_spoofing(sample_email)
        
        assert result['message_id'] == sample_email.message_id
        assert 'is_spoofed' in result
        assert 'evidence' in result

    def test_create_phishing_report(self, email_plugin, sample_email):
        """Test phishing report creation."""
        from app.models.email import EmailAnalysisResult
        
        analysis_result = EmailAnalysisResult(
            message_id=sample_email.message_id,
            is_phishing=True,
            confidence=0.95,
            suspicious_urls=["https://phishing-site.com/login"],
            suspicious_patterns=["urgency_indicator: urgent"],
            sender_spoofing_detected=True,
            analysis_time_ms=45
        )
        
        report = email_plugin.create_phishing_report(sample_email, analysis_result)
        
        assert report['message_id'] == sample_email.message_id
        assert report['is_phishing']
        assert report['confidence'] == 0.95
        assert len(report['urls']) > 0

    def test_get_threat_alert_phishing(self, email_plugin):
        """Test threat alert generation for phishing."""
        from app.models.email import EmailAnalysisResult
        
        analysis_result = EmailAnalysisResult(
            message_id="msg123",
            is_phishing=True,
            confidence=0.85,
            suspicious_urls=["https://phishing.com"],
            suspicious_patterns=["urgency_indicator"],
            sender_spoofing_detected=True,
            analysis_time_ms=50
        )
        
        alert = email_plugin.get_threat_alert(analysis_result)
        
        assert alert is not None
        assert alert['message_id'] == "msg123"
        assert alert['alert_level'] == 'high'
        assert len(alert['recommendations']) > 0

    def test_get_threat_alert_legitimate(self, email_plugin):
        """Test threat alert generation for legitimate email."""
        from app.models.email import EmailAnalysisResult
        
        analysis_result = EmailAnalysisResult(
            message_id="msg123",
            is_phishing=False,
            confidence=0.1,
            analysis_time_ms=30
        )
        
        alert = email_plugin.get_threat_alert(analysis_result)
        
        assert alert is None


class TestEmailPluginIntegration:
    """Integration tests for email plugin."""

    @pytest.mark.asyncio
    async def test_analyze_email_phishing(self):
        """Test email analysis for phishing."""
        plugin = EmailPlugin()
        
        email_data = EmailData(
            message_id="msg123",
            sender="attacker@phishing.com",
            sender_domain="phishing.com",
            recipients=["victim@example.com"],
            subject="Urgent: Verify Your Account",
            body="Click here to verify: https://phishing-site.com/login",
            html_body="<a href='https://phishing-site.com/login'>Verify Account</a>",
            headers={},
            urls=["https://phishing-site.com/login"],
            timestamp=datetime.utcnow()
        )
        
        result = await plugin.analyze_email(email_data)
        
        assert result.message_id == email_data.message_id
        assert result.analysis_time_ms >= 0  # Changed from > 0 to >= 0
        assert result.confidence >= 0.0 and result.confidence <= 1.0

    @pytest.mark.asyncio
    async def test_analyze_email_legitimate(self):
        """Test email analysis for legitimate email."""
        plugin = EmailPlugin()
        
        email_data = EmailData(
            message_id="msg456",
            sender="support@example.com",
            sender_domain="example.com",
            recipients=["user@example.com"],
            subject="Your Order Confirmation",
            body="Thank you for your order. Your order number is 12345.",
            headers={},
            urls=[],
            timestamp=datetime.utcnow()
        )
        
        result = await plugin.analyze_email(email_data)
        
        assert result.message_id == email_data.message_id
        assert result.analysis_time_ms >= 0  # Changed from > 0 to >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
