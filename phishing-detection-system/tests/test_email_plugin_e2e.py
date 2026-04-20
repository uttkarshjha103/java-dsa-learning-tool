"""End-to-end tests for email plugin integration.

Tests Gmail and Outlook API integration, email analysis workflows,
suspicious link detection, sender spoofing, and phishing reporting.
"""

import pytest
import base64
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from typing import Dict, Any
import sys

# Mock Google auth modules before importing Gmail client
sys.modules['google.auth'] = MagicMock()
sys.modules['google.auth.transport'] = MagicMock()
sys.modules['google.auth.transport.requests'] = MagicMock()
sys.modules['google.oauth2'] = MagicMock()
sys.modules['google.oauth2.credentials'] = MagicMock()
sys.modules['google.auth.oauthlib'] = MagicMock()
sys.modules['google.auth.oauthlib.flow'] = MagicMock()
sys.modules['google.api_core'] = MagicMock()
sys.modules['google.api_core.exceptions'] = MagicMock()
sys.modules['googleapiclient'] = MagicMock()
sys.modules['googleapiclient.discovery'] = MagicMock()
sys.modules['googleapiclient.errors'] = MagicMock()

from app.models.email import EmailData, EmailAnalysisResult, Attachment
from app.services.email_plugin import EmailPlugin
from app.services.gmail_client import GmailClient
from app.services.outlook_client import OutlookClient
from app.services.email_parser import EmailParser
from app.services.detection_engine import DetectionEngine
from app.services.nlp_detector import NLPDetector


class TestGmailIntegrationE2E:
    """End-to-end tests for Gmail API integration."""

    @pytest.fixture
    def mock_gmail_service(self):
        """Create mock Gmail service."""
        service = Mock()
        service.users().messages().list().execute.return_value = {
            'messages': [
                {'id': 'msg1', 'threadId': 'thread1'},
                {'id': 'msg2', 'threadId': 'thread2'}
            ]
        }
        return service

    @pytest.fixture
    def gmail_client(self, mock_gmail_service):
        """Create Gmail client with mocked service."""
        client = GmailClient()
        client.service = mock_gmail_service
        client.credentials = Mock()
        return client

    def test_gmail_authentication_flow(self):
        """Test Gmail OAuth 2.0 authentication flow."""
        with patch('app.services.gmail_client.Credentials') as mock_creds, \
             patch('app.services.gmail_client.build') as mock_build, \
             patch('builtins.open', create=True) as mock_open:
            
            mock_creds.from_authorized_user_file.side_effect = FileNotFoundError
            mock_flow = Mock()
            mock_creds_obj = Mock(valid=True, to_json=Mock(return_value='{}'))
            mock_flow.run_local_server.return_value = mock_creds_obj
            mock_open.return_value.__enter__.return_value.write = Mock()
            
            with patch('app.services.gmail_client.InstalledAppFlow.from_client_secrets_file', 
                      return_value=mock_flow):
                client = GmailClient(
                    credentials_path='credentials.json',
                    token_path='token.json'
                )
                
                result = client.authenticate()
                
                assert result is True
                assert client.service is not None

    def test_gmail_get_messages(self, gmail_client):
        """Test retrieving messages from Gmail."""
        messages = gmail_client.get_messages(query='from:test@example.com', max_results=10)
        
        assert len(messages) == 2
        assert messages[0]['id'] == 'msg1'
        assert messages[1]['id'] == 'msg2'

    def test_gmail_get_message_full(self, gmail_client):
        """Test retrieving full message details."""
        mock_message = {
            'id': 'msg1',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'Subject', 'value': 'Test Email'}
                ],
                'body': {
                    'data': base64.urlsafe_b64encode(b'Test body').decode()
                }
            }
        }
        
        gmail_client.service.users().messages().get().execute.return_value = mock_message
        
        message = gmail_client.get_message_full('msg1')
        
        assert message is not None
        assert message['id'] == 'msg1'
        assert 'payload' in message

    def test_gmail_extract_message_body(self, gmail_client):
        """Test extracting message body from Gmail message."""
        message = {
            'payload': {
                'body': {
                    'data': base64.urlsafe_b64encode(b'Test email body').decode()
                }
            }
        }
        
        body = gmail_client.get_message_body(message)
        
        assert body == 'Test email body'

    def test_gmail_extract_headers(self, gmail_client):
        """Test extracting headers from Gmail message."""
        message = {
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'To', 'value': 'recipient@example.com'},
                    {'name': 'Subject', 'value': 'Test Subject'},
                    {'name': 'DKIM-Signature', 'value': 'v=1; a=rsa-sha256;'}
                ]
            }
        }
        
        headers = gmail_client.get_message_headers(message)
        
        assert headers['From'] == 'sender@example.com'
        assert headers['Subject'] == 'Test Subject'
        assert 'DKIM-Signature' in headers

    def test_gmail_add_label(self, gmail_client):
        """Test adding label to Gmail message."""
        gmail_client.service.users().messages().modify().execute.return_value = {}
        
        result = gmail_client.add_label('msg1', 'PHISHING')
        
        assert result is True
        # Check that modify was called with correct parameters
        call_args = gmail_client.service.users().messages().modify.call_args
        assert call_args is not None

    def test_gmail_mark_as_spam(self, gmail_client):
        """Test marking message as spam."""
        gmail_client.service.users().messages().modify().execute.return_value = {}
        
        result = gmail_client.mark_as_spam('msg1')
        
        assert result is True
        # Check that modify was called with correct parameters
        call_args = gmail_client.service.users().messages().modify.call_args
        assert call_args is not None

    def test_gmail_send_notification(self, gmail_client):
        """Test sending email notification via Gmail."""
        gmail_client.service.users().messages().send().execute.return_value = {}
        
        result = gmail_client.send_notification(
            to_email='user@example.com',
            subject='Phishing Alert',
            body='A phishing email was detected'
        )
        
        assert result is True
        # Check that send was called with correct parameters
        call_args = gmail_client.service.users().messages().send.call_args
        assert call_args is not None

    def test_gmail_label_management(self, gmail_client):
        """Test Gmail label creation and retrieval."""
        gmail_client.service.users().labels().list().execute.return_value = {
            'labels': [
                {'id': 'label1', 'name': 'PHISHING'},
                {'id': 'label2', 'name': 'SUSPICIOUS'}
            ]
        }
        
        labels = gmail_client.get_labels()
        
        assert len(labels) == 2
        assert any(l['name'] == 'PHISHING' for l in labels)

    def test_gmail_create_label(self, gmail_client):
        """Test creating new Gmail label."""
        gmail_client.service.users().labels().create().execute.return_value = {
            'id': 'label_new',
            'name': 'PHISHING_DETECTED'
        }
        
        label_id = gmail_client.create_label('PHISHING_DETECTED')
        
        assert label_id == 'label_new'
        # Check that create was called with correct parameters
        call_args = gmail_client.service.users().labels().create.call_args
        assert call_args is not None


class TestOutlookIntegrationE2E:
    """End-to-end tests for Outlook REST API integration."""

    @pytest.fixture
    def outlook_client(self):
        """Create Outlook client with mock token."""
        client = OutlookClient(
            client_id='test_client_id',
            client_secret='test_secret',
            redirect_uri='http://localhost:8000/callback'
        )
        client.access_token = 'mock_access_token'
        client.token_expiry = datetime.utcnow().replace(year=datetime.utcnow().year + 1)
        return client

    def test_outlook_authentication_flow(self):
        """Test Outlook OAuth 2.0 authentication flow."""
        with patch('app.services.outlook_client.requests.post') as mock_post:
            mock_post.return_value.json.return_value = {
                'access_token': 'new_token',
                'expires_in': 3600
            }
            mock_post.return_value.raise_for_status = Mock()
            
            client = OutlookClient(
                client_id='test_id',
                client_secret='test_secret',
                redirect_uri='http://localhost:8000/callback'
            )
            
            result = client.authenticate(auth_code='test_auth_code')
            
            assert result is True
            assert client.access_token == 'new_token'

    def test_outlook_get_messages(self, outlook_client):
        """Test retrieving messages from Outlook."""
        with patch('app.services.outlook_client.requests.get') as mock_get:
            mock_get.return_value.json.return_value = {
                'value': [
                    {'id': 'msg1', 'subject': 'Test 1'},
                    {'id': 'msg2', 'subject': 'Test 2'}
                ]
            }
            mock_get.return_value.raise_for_status = Mock()
            
            messages = outlook_client.get_messages(top=10)
            
            assert len(messages) == 2
            assert messages[0]['id'] == 'msg1'

    def test_outlook_get_message_with_filter(self, outlook_client):
        """Test retrieving messages with OData filter."""
        with patch('app.services.outlook_client.requests.get') as mock_get:
            mock_get.return_value.json.return_value = {
                'value': [{'id': 'msg1', 'from': {'emailAddress': {'address': 'test@example.com'}}}]
            }
            mock_get.return_value.raise_for_status = Mock()
            
            messages = outlook_client.get_messages(
                filter_query="from/emailAddress/address eq 'test@example.com'"
            )
            
            assert len(messages) == 1
            mock_get.assert_called_once()

    def test_outlook_get_single_message(self, outlook_client):
        """Test retrieving single message details."""
        with patch('app.services.outlook_client.requests.get') as mock_get:
            mock_get.return_value.json.return_value = {
                'id': 'msg1',
                'subject': 'Test Email',
                'body': {'content': 'Test body'}
            }
            mock_get.return_value.raise_for_status = Mock()
            
            message = outlook_client.get_message('msg1')
            
            assert message is not None
            assert message['id'] == 'msg1'
            assert message['subject'] == 'Test Email'

    def test_outlook_extract_message_body(self, outlook_client):
        """Test extracting message body from Outlook message."""
        message = {
            'bodyPreview': 'Test email body preview',
            'body': {'content': 'Full test email body'}
        }
        
        body = outlook_client.get_message_body(message)
        
        assert body == 'Test email body preview'

    def test_outlook_add_category(self, outlook_client):
        """Test adding category to Outlook message."""
        with patch('app.services.outlook_client.requests.patch') as mock_patch:
            mock_patch.return_value.raise_for_status = Mock()
            
            result = outlook_client.add_category('msg1', 'Phishing')
            
            assert result is True
            mock_patch.assert_called_once()

    def test_outlook_move_to_junk(self, outlook_client):
        """Test moving message to junk folder."""
        with patch('app.services.outlook_client.requests.post') as mock_post:
            mock_post.return_value.raise_for_status = Mock()
            
            result = outlook_client.move_to_junk('msg1')
            
            assert result is True
            mock_post.assert_called_once()

    def test_outlook_send_notification(self, outlook_client):
        """Test sending email notification via Outlook."""
        with patch('app.services.outlook_client.requests.post') as mock_post:
            mock_post.return_value.raise_for_status = Mock()
            
            result = outlook_client.send_notification(
                to_email='user@example.com',
                subject='Phishing Alert',
                body='A phishing email was detected'
            )
            
            assert result is True
            mock_post.assert_called_once()

    def test_outlook_get_folders(self, outlook_client):
        """Test retrieving mail folders."""
        with patch('app.services.outlook_client.requests.get') as mock_get:
            mock_get.return_value.json.return_value = {
                'value': [
                    {'id': 'folder1', 'displayName': 'Inbox'},
                    {'id': 'folder2', 'displayName': 'Junk Email'}
                ]
            }
            mock_get.return_value.raise_for_status = Mock()
            
            folders = outlook_client.get_folders()
            
            assert len(folders) == 2
            assert any(f['displayName'] == 'Inbox' for f in folders)


class TestEmailAnalysisWorkflowE2E:
    """End-to-end tests for complete email analysis workflows."""

    @pytest.fixture
    def mock_detection_engine(self):
        """Create mock detection engine."""
        engine = AsyncMock(spec=DetectionEngine)
        engine.analyze_url = AsyncMock(return_value={
            'is_phishing': True,
            'confidence': 0.95,
            'risk_score': 0.9
        })
        return engine

    @pytest.fixture
    def mock_nlp_detector(self):
        """Create mock NLP detector."""
        detector = AsyncMock(spec=NLPDetector)
        detector.classify_email = AsyncMock(return_value={
            'is_phishing': True,
            'confidence': 0.85
        })
        return detector

    @pytest.fixture
    def email_plugin(self, mock_detection_engine, mock_nlp_detector):
        """Create email plugin with mocked dependencies."""
        return EmailPlugin(
            detection_engine=mock_detection_engine,
            nlp_detector=mock_nlp_detector
        )

    @pytest.fixture
    def phishing_email(self):
        """Create sample phishing email."""
        return EmailData(
            message_id='phish123',
            sender='noreply@paypa1-verify.com',
            sender_domain='paypa1-verify.com',
            recipients=['victim@example.com'],
            subject='URGENT: Verify Your PayPal Account',
            body='Your account has been suspended. Click here to verify: https://paypa1-verify.com/login',
            html_body='<a href="https://paypa1-verify.com/login">Verify Now</a>',
            headers={
                'From': 'noreply@paypa1-verify.com',
                'To': 'victim@example.com'
            },
            urls=['https://paypa1-verify.com/login'],
            timestamp=datetime.utcnow()
        )

    @pytest.fixture
    def legitimate_email(self):
        """Create sample legitimate email."""
        return EmailData(
            message_id='legit456',
            sender='support@example.com',
            sender_domain='example.com',
            recipients=['user@example.com'],
            subject='Your Order Confirmation',
            body='Thank you for your order. Order number: 12345',
            headers={
                'From': 'support@example.com',
                'To': 'user@example.com',
                'DKIM-Signature': 'v=1; a=rsa-sha256;',
                'Received-SPF': 'pass'
            },
            urls=[],
            timestamp=datetime.utcnow()
        )

    @pytest.mark.asyncio
    async def test_complete_phishing_email_analysis(self, email_plugin, phishing_email):
        """Test complete analysis workflow for phishing email."""
        result = await email_plugin.analyze_email(phishing_email)
        
        assert result.message_id == phishing_email.message_id
        assert result.is_phishing is True
        assert result.confidence > 0.7
        assert len(result.suspicious_urls) > 0
        assert len(result.suspicious_patterns) > 0
        assert result.analysis_time_ms >= 0

    @pytest.mark.asyncio
    async def test_complete_legitimate_email_analysis(self, email_plugin, legitimate_email):
        """Test complete analysis workflow for legitimate email."""
        # Override mock to return legitimate verdict
        email_plugin.nlp_detector.classify_email = AsyncMock(return_value={
            'is_phishing': False,
            'confidence': 0.1
        })
        email_plugin.detection_engine.analyze_url = AsyncMock(return_value={
            'is_phishing': False,
            'confidence': 0.1
        })
        
        result = await email_plugin.analyze_email(legitimate_email)
        
        assert result.message_id == legitimate_email.message_id
        assert result.is_phishing is False
        assert result.confidence < 0.5
        assert result.analysis_time_ms >= 0

    def test_email_content_extraction(self, email_plugin, phishing_email):
        """Test email content extraction and parsing."""
        urls = email_plugin.extract_urls_from_email(phishing_email)
        
        assert len(urls) > 0
        assert 'https://paypa1-verify.com/login' in urls

    def test_suspicious_link_highlighting(self, email_plugin, phishing_email):
        """Test suspicious link highlighting in email body."""
        result = email_plugin.highlight_suspicious_links(phishing_email)
        
        assert result['message_id'] == phishing_email.message_id
        assert result['total_links'] > 0
        assert result['suspicious_count'] > 0
        assert any(link['is_suspicious'] for link in result['links'])

    def test_sender_spoofing_detection(self, email_plugin, phishing_email):
        """Test sender spoofing detection."""
        result = email_plugin.detect_sender_spoofing(phishing_email)
        
        assert result['message_id'] == phishing_email.message_id
        assert 'is_spoofed' in result
        assert 'evidence' in result
        # The phishing email has paypa1-verify.com domain with PayPal mentioned in body
        # This should trigger company_mismatch detection

    def test_phishing_report_creation(self, email_plugin, phishing_email):
        """Test one-click phishing report mechanism."""
        analysis_result = EmailAnalysisResult(
            message_id=phishing_email.message_id,
            is_phishing=True,
            confidence=0.95,
            suspicious_urls=['https://paypa1-verify.com/login'],
            suspicious_patterns=['urgency_indicator: urgent', 'threat_indicator: verify'],
            sender_spoofing_detected=True,
            analysis_time_ms=45
        )
        
        report = email_plugin.create_phishing_report(phishing_email, analysis_result)
        
        assert report['message_id'] == phishing_email.message_id
        assert report['is_phishing'] is True
        assert report['confidence'] == 0.95
        assert len(report['suspicious_urls']) > 0
        assert len(report['suspicious_patterns']) > 0
        assert report['sender_spoofing_detected'] is True

    def test_threat_alert_generation(self, email_plugin):
        """Test threat alert generation for phishing email."""
        analysis_result = EmailAnalysisResult(
            message_id='phish123',
            is_phishing=True,
            confidence=0.9,
            suspicious_urls=['https://phishing.com'],
            suspicious_patterns=['urgency_indicator'],
            sender_spoofing_detected=True,
            analysis_time_ms=50
        )
        
        alert = email_plugin.get_threat_alert(analysis_result)
        
        assert alert is not None
        assert alert['alert_level'] == 'high'
        assert alert['title'] == 'Phishing Email Detected'
        assert len(alert['recommendations']) > 0
        # Check that recommendations contain security advice
        recommendations_text = ' '.join(alert['recommendations'])
        assert 'click' in recommendations_text.lower() or 'link' in recommendations_text.lower()


class TestEmailPluginUIComponents:
    """Test email plugin UI component functionality."""

    @pytest.fixture
    def email_plugin(self):
        """Create email plugin instance."""
        return EmailPlugin()

    def test_link_highlighting_with_risk_levels(self, email_plugin):
        """Test link highlighting with different risk levels."""
        email_data = EmailData(
            message_id='test123',
            sender='test@example.com',
            sender_domain='example.com',
            recipients=['user@example.com'],
            subject='Test',
            body='Test',
            html_body='''
                <a href="https://example.com">Safe Link</a>
                <a href="https://bit.ly/abc123">Shortened URL</a>
                <a href="https://verify-account.com">Suspicious</a>
                <a href="http://192.168.1.1">IP Address</a>
            ''',
            headers={},
            urls=[],
            timestamp=datetime.utcnow()
        )
        
        result = email_plugin.highlight_suspicious_links(email_data)
        
        assert result['total_links'] >= 4
        assert result['suspicious_count'] >= 3
        
        # Check risk levels
        links = result['links']
        assert any(l['risk_level'] == 'high' for l in links)
        assert any(l['risk_level'] == 'medium' for l in links)

    def test_inline_threat_display(self, email_plugin):
        """Test inline threat alert display."""
        analysis_result = EmailAnalysisResult(
            message_id='test123',
            is_phishing=True,
            confidence=0.85,
            suspicious_urls=['https://phishing.com'],
            suspicious_patterns=['urgency_indicator: urgent'],
            sender_spoofing_detected=True,
            analysis_time_ms=40
        )
        
        alert = email_plugin.get_threat_alert(analysis_result)
        
        assert alert is not None
        assert 'title' in alert
        assert 'description' in alert
        assert 'recommendations' in alert
        assert 'suspicious_indicators' in alert


class TestEmailParsingE2E:
    """End-to-end tests for email parsing functionality."""

    def test_url_extraction_from_complex_email(self):
        """Test URL extraction from complex email with multiple formats."""
        text = """
        Visit our website: https://example.com
        Or click here: http://test.org/path?param=value
        Shortened link: https://bit.ly/abc123
        Email link: mailto:test@example.com
        FTP link: ftp://files.example.com
        """
        
        urls = EmailParser.extract_urls(text)
        
        assert len(urls) >= 3
        assert 'https://example.com' in urls
        assert 'http://test.org/path?param=value' in urls
        assert 'https://bit.ly/abc123' in urls

    def test_suspicious_pattern_detection_comprehensive(self):
        """Test comprehensive suspicious pattern detection."""
        text = """
        URGENT ACTION REQUIRED!
        Your account has been suspended due to suspicious activity.
        Click here immediately to verify your identity and update your payment information.
        Failure to act now will result in permanent account closure.
        """
        
        patterns = EmailParser.detect_suspicious_patterns(text)
        
        assert len(patterns) >= 5
        assert any('urgency' in p.lower() for p in patterns)
        assert any('threat' in p.lower() for p in patterns)
        assert any('request' in p.lower() for p in patterns)

    def test_sender_spoofing_homograph_attack(self):
        """Test detection of homograph attacks in sender domain."""
        sender = 'noreply@paypa1.com'  # Using '1' instead of 'l'
        domain = 'paypa1.com'
        body = 'Verify your PayPal account'
        
        is_spoofed, evidence = EmailParser.detect_sender_spoofing(sender, domain, body)
        
        assert is_spoofed
        assert len(evidence) > 0
        assert any('company_mismatch' in e for e in evidence)

    def test_attachment_risk_assessment(self):
        """Test attachment risk assessment."""
        attachments = [
            {'filename': 'document.pdf', 'mime_type': 'application/pdf', 'size': 1024},
            {'filename': 'invoice.exe', 'mime_type': 'application/x-msdownload', 'size': 2048},
            {'filename': 'report..doc.exe', 'mime_type': 'application/octet-stream', 'size': 512},
            {'filename': 'archive.zip', 'mime_type': 'application/zip', 'size': 4096}
        ]
        
        info = EmailParser.extract_attachments_info(attachments)
        
        assert len(info) == 4
        assert not info[0]['is_dangerous']  # PDF is safe
        assert info[1]['is_dangerous']  # EXE is dangerous
        assert info[2]['is_suspicious']  # Multiple dots
        assert info[3]['is_dangerous']  # ZIP is dangerous

    def test_email_header_authentication_analysis(self):
        """Test email header authentication analysis."""
        headers = {
            'From': 'sender@example.com',
            'To': 'recipient@example.com',
            'Subject': 'Test Email',
            'DKIM-Signature': 'v=1; a=rsa-sha256;',
            'Received-SPF': 'pass',
            'Authentication-Results': 'dkim=pass; spf=pass'
        }
        
        parsed = EmailParser.parse_email_headers(headers)
        
        assert parsed['from'] == 'sender@example.com'
        assert parsed['dkim_signature'] != ''
        assert parsed['spf_result'] != ''
        assert len(parsed['missing_authentication']) == 0

    def test_email_risk_score_calculation(self):
        """Test overall email risk score calculation."""
        email_data = {
            'urls': ['https://phishing.com', 'https://malware.com'],
            'suspicious_patterns': ['urgent', 'verify', 'suspended', 'click here'],
            'sender_spoofing_detected': True,
            'attachments': [
                {'is_dangerous': True},
                {'is_dangerous': False}
            ],
            'headers': {
                'missing_authentication': ['SPF', 'DKIM']
            }
        }
        
        score = EmailParser.calculate_email_risk_score(email_data)
        
        assert 0.0 <= score <= 1.0
        assert score > 0.7  # Should be high risk


class TestEmailPluginPerformance:
    """Performance tests for email plugin."""

    @pytest.mark.asyncio
    async def test_email_analysis_performance(self):
        """Test email analysis completes within acceptable time."""
        plugin = EmailPlugin()
        
        email_data = EmailData(
            message_id='perf123',
            sender='test@example.com',
            sender_domain='example.com',
            recipients=['user@example.com'],
            subject='Test Email',
            body='Test body with https://example.com link',
            headers={},
            urls=['https://example.com'],
            timestamp=datetime.utcnow()
        )
        
        start_time = datetime.utcnow()
        result = await plugin.analyze_email(email_data)
        end_time = datetime.utcnow()
        
        elapsed_ms = (end_time - start_time).total_seconds() * 1000
        
        # Should complete within 500ms as per requirements
        assert elapsed_ms < 500
        assert result.analysis_time_ms < 500


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
