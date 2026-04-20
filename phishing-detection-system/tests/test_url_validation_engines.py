"""
Unit tests for URL validation engines.
Covers SSL/TLS validation, redirect chain detection, and WHOIS domain age checking.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timedelta
import ssl


# SSL Validator Tests
class TestSSLValidator:
    """Unit tests for SSL/TLS certificate validation."""

    @pytest.fixture
    def ssl_validator(self):
        """Create SSL validator."""
        from app.services.ssl_validator import SSLValidator
        return SSLValidator()

    @pytest.mark.asyncio
    async def test_validate_valid_ssl(self, ssl_validator):
        """Test validation of valid SSL certificate."""
        with patch('app.services.ssl_validator.ssl') as mock_ssl:
            mock_context = Mock()
            mock_socket = Mock()
            mock_socket.getpeercert = Mock(return_value={
                'subject': ((('commonName', 'example.com'),),),
                'notAfter': 'Dec 31 23:59:59 2025 GMT',
                'issuer': ((('organizationName', 'Let\'s Encrypt'),),)
            })
            mock_ssl.create_default_context.return_value = mock_context
            
            with patch('socket.create_connection', return_value=mock_socket):
                result = await ssl_validator.validate_ssl("https://example.com")
                
                assert result.is_valid is True
                assert result.risk_score == 0

    @pytest.mark.asyncio
    async def test_validate_expired_certificate(self, ssl_validator):
        """Test validation of expired SSL certificate."""
        with patch('app.services.ssl_validator.ssl') as mock_ssl:
            mock_context = Mock()
            mock_socket = Mock()
            mock_socket.getpeercert = Mock(return_value={
                'subject': ((('commonName', 'example.com'),),),
                'notAfter': 'Dec 31 23:59:59 2020 GMT',  # Expired
                'issuer': ((('organizationName', 'Let\'s Encrypt'),),)
            })
            mock_ssl.create_default_context.return_value = mock_context
            
            with patch('socket.create_connection', return_value=mock_socket):
                result = await ssl_validator.validate_ssl("https://example.com")
                
                assert result.is_valid is False
                assert result.risk_score > 0
                assert "expired" in [ind.lower() for ind in result.indicators]

    @pytest.mark.asyncio
    async def test_validate_self_signed_certificate(self, ssl_validator):
        """Test validation of self-signed certificate."""
        with patch('app.services.ssl_validator.ssl') as mock_ssl:
            mock_context = Mock()
            mock_socket = Mock()
            mock_socket.getpeercert = Mock(return_value={
                'subject': ((('commonName', 'example.com'),),),
                'notAfter': 'Dec 31 23:59:59 2025 GMT',
                'issuer': ((('commonName', 'example.com'),),)  # Self-signed
            })
            mock_ssl.create_default_context.return_value = mock_context
            
            with patch('socket.create_connection', return_value=mock_socket):
                result = await ssl_validator.validate_ssl("https://example.com")
                
                assert "self-signed" in [ind.lower() for ind in result.indicators] or \
                       result.risk_score > 0

    @pytest.mark.asyncio
    async def test_validate_no_ssl(self, ssl_validator):
        """Test validation of HTTP (no SSL) URL."""
        result = await ssl_validator.validate_ssl("http://example.com")
        
        assert result.is_valid is False
        assert result.risk_score > 0
        assert "no ssl" in [ind.lower() for ind in result.indicators] or \
               "http" in [ind.lower() for ind in result.indicators]

    @pytest.mark.asyncio
    async def test_validate_ssl_connection_error(self, ssl_validator):
        """Test handling of SSL connection errors."""
        with patch('socket.create_connection', side_effect=Exception("Connection failed")):
            result = await ssl_validator.validate_ssl("https://invalid-domain.com")
            
            assert result.is_valid is False
            assert result.risk_score > 0

    @pytest.mark.asyncio
    async def test_validate_certificate_mismatch(self, ssl_validator):
        """Test validation of certificate with domain mismatch."""
        with patch('app.services.ssl_validator.ssl') as mock_ssl:
            mock_context = Mock()
            mock_socket = Mock()
            mock_socket.getpeercert = Mock(return_value={
                'subject': ((('commonName', 'different-domain.com'),),),
                'notAfter': 'Dec 31 23:59:59 2025 GMT',
                'issuer': ((('organizationName', 'Let\'s Encrypt'),),)
            })
            mock_ssl.create_default_context.return_value = mock_context
            
            with patch('socket.create_connection', return_value=mock_socket):
                result = await ssl_validator.validate_ssl("https://example.com")
                
                # Should detect mismatch
                assert result.risk_score > 0 or \
                       any("mismatch" in ind.lower() for ind in result.indicators)

    @pytest.mark.asyncio
    async def test_check_certificate_expiry(self, ssl_validator):
        """Test certificate expiry date checking."""
        cert_info = {
            'notAfter': 'Dec 31 23:59:59 2025 GMT'
        }
        
        is_expired = ssl_validator._is_certificate_expired(cert_info)
        
        assert is_expired is False

    @pytest.mark.asyncio
    async def test_extract_certificate_info(self, ssl_validator):
        """Test extraction of certificate information."""
        cert = {
            'subject': ((('commonName', 'example.com'),),),
            'issuer': ((('organizationName', 'Let\'s Encrypt'),),),
            'notAfter': 'Dec 31 23:59:59 2025 GMT',
            'notBefore': 'Jan 1 00:00:00 2024 GMT'
        }
        
        info = ssl_validator._extract_cert_info(cert)
        
        assert 'common_name' in info or 'subject' in info
        assert 'issuer' in info


# Redirect Detector Tests
class TestRedirectDetector:
    """Unit tests for redirect chain detection."""

    @pytest.fixture
    def redirect_detector(self):
        """Create redirect detector."""
        from app.services.redirect_detector import RedirectDetector
        return RedirectDetector()

    @pytest.mark.asyncio
    async def test_detect_no_redirects(self, redirect_detector):
        """Test detection when no redirects occur."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.url = "https://example.com"
            mock_response.history = []
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await redirect_detector.detect_redirects("https://example.com")
            
            assert result.redirect_count == 0
            assert result.risk_score == 0

    @pytest.mark.asyncio
    async def test_detect_single_redirect(self, redirect_detector):
        """Test detection of single redirect."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_redirect = Mock()
            mock_redirect.url = "https://redirect.com"
            mock_redirect.status_code = 301
            
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.url = "https://final.com"
            mock_response.history = [mock_redirect]
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await redirect_detector.detect_redirects("https://example.com")
            
            assert result.redirect_count == 1
            assert result.risk_score > 0

    @pytest.mark.asyncio
    async def test_detect_multiple_redirects(self, redirect_detector):
        """Test detection of multiple redirects (suspicious)."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_redirect1 = Mock()
            mock_redirect1.url = "https://redirect1.com"
            mock_redirect1.status_code = 301
            
            mock_redirect2 = Mock()
            mock_redirect2.url = "https://redirect2.com"
            mock_redirect2.status_code = 302
            
            mock_redirect3 = Mock()
            mock_redirect3.url = "https://redirect3.com"
            mock_redirect3.status_code = 307
            
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.url = "https://final.com"
            mock_response.history = [mock_redirect1, mock_redirect2, mock_redirect3]
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await redirect_detector.detect_redirects("https://example.com")
            
            assert result.redirect_count == 3
            assert result.risk_score > 30  # High risk for multiple redirects
            assert "multiple_redirects" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_cross_domain_redirect(self, redirect_detector):
        """Test detection of cross-domain redirects."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_redirect = Mock()
            mock_redirect.url = "https://different-domain.com"
            mock_redirect.status_code = 301
            
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.url = "https://another-domain.com"
            mock_response.history = [mock_redirect]
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await redirect_detector.detect_redirects("https://example.com")
            
            assert "cross_domain_redirect" in result.indicators or result.risk_score > 0

    @pytest.mark.asyncio
    async def test_detect_url_shortener(self, redirect_detector):
        """Test detection of URL shorteners."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_redirect = Mock()
            mock_redirect.url = "https://bit.ly/abc123"
            mock_redirect.status_code = 301
            
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.url = "https://final-destination.com"
            mock_response.history = [mock_redirect]
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await redirect_detector.detect_redirects("https://bit.ly/abc123")
            
            assert "url_shortener" in result.indicators or result.redirect_count > 0

    @pytest.mark.asyncio
    async def test_detect_redirect_timeout(self, redirect_detector):
        """Test handling of redirect detection timeout."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=TimeoutError("Request timeout")
            )
            
            result = await redirect_detector.detect_redirects("https://slow-site.com")
            
            assert result.risk_score >= 0
            assert "timeout" in result.indicators or "error" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_redirect_error(self, redirect_detector):
        """Test handling of redirect detection errors."""
        with patch('app.services.redirect_detector.httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=Exception("Connection error")
            )
            
            result = await redirect_detector.detect_redirects("https://invalid.com")
            
            assert result.risk_score >= 0


# WHOIS Checker Tests
class TestWHOISChecker:
    """Unit tests for WHOIS domain age checking."""

    @pytest.fixture
    def whois_checker(self):
        """Create WHOIS checker."""
        from app.services.whois_checker import WHOISChecker
        return WHOISChecker()

    @pytest.mark.asyncio
    async def test_check_old_domain(self, whois_checker):
        """Test checking of old, established domain."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': datetime.now() - timedelta(days=3650),  # 10 years old
                'expiration_date': datetime.now() + timedelta(days=365),
                'registrar': 'GoDaddy'
            }
            
            result = await whois_checker.check_domain_age("example.com")
            
            assert result.age_days > 3000
            assert result.risk_score == 0  # Old domains are low risk

    @pytest.mark.asyncio
    async def test_check_new_domain(self, whois_checker):
        """Test checking of newly registered domain."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': datetime.now() - timedelta(days=15),  # 15 days old
                'expiration_date': datetime.now() + timedelta(days=365),
                'registrar': 'GoDaddy'
            }
            
            result = await whois_checker.check_domain_age("new-domain.com")
            
            assert result.age_days < 30
            assert result.risk_score > 20  # New domains are higher risk
            assert "new_domain" in result.indicators

    @pytest.mark.asyncio
    async def test_check_very_new_domain(self, whois_checker):
        """Test checking of very recently registered domain."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': datetime.now() - timedelta(days=3),  # 3 days old
                'expiration_date': datetime.now() + timedelta(days=365),
                'registrar': 'GoDaddy'
            }
            
            result = await whois_checker.check_domain_age("very-new.com")
            
            assert result.age_days < 7
            assert result.risk_score > 30  # Very new domains are high risk

    @pytest.mark.asyncio
    async def test_check_domain_with_list_creation_date(self, whois_checker):
        """Test checking domain with multiple creation dates."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': [
                    datetime.now() - timedelta(days=3650),
                    datetime.now() - timedelta(days=3600)
                ],
                'expiration_date': datetime.now() + timedelta(days=365),
                'registrar': 'GoDaddy'
            }
            
            result = await whois_checker.check_domain_age("example.com")
            
            assert result.age_days > 0

    @pytest.mark.asyncio
    async def test_check_domain_whois_error(self, whois_checker):
        """Test handling of WHOIS lookup errors."""
        with patch('app.services.whois_checker.whois.whois', side_effect=Exception("WHOIS error")):
            result = await whois_checker.check_domain_age("invalid-domain.com")
            
            assert result.age_days == 0
            assert result.risk_score >= 0

    @pytest.mark.asyncio
    async def test_check_domain_no_creation_date(self, whois_checker):
        """Test handling of domain with no creation date."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': None,
                'registrar': 'Unknown'
            }
            
            result = await whois_checker.check_domain_age("unknown-age.com")
            
            assert result.age_days == 0

    @pytest.mark.asyncio
    async def test_check_expiring_soon_domain(self, whois_checker):
        """Test checking domain expiring soon."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': datetime.now() - timedelta(days=365),
                'expiration_date': datetime.now() + timedelta(days=10),  # Expiring soon
                'registrar': 'GoDaddy'
            }
            
            result = await whois_checker.check_domain_age("expiring-domain.com")
            
            assert "expiring_soon" in result.indicators or result.risk_score > 0

    @pytest.mark.asyncio
    async def test_get_registrar_info(self, whois_checker):
        """Test extraction of registrar information."""
        with patch('app.services.whois_checker.whois.whois') as mock_whois:
            mock_whois.return_value = {
                'creation_date': datetime.now() - timedelta(days=365),
                'registrar': 'GoDaddy',
                'registrant_country': 'US'
            }
            
            result = await whois_checker.check_domain_age("example.com")
            
            assert hasattr(result, 'registrar') or 'registrar' in result.indicators


# Integration Tests for URL Validation Pipeline
class TestURLValidationPipeline:
    """Integration tests for complete URL validation pipeline."""

    @pytest.mark.asyncio
    async def test_full_url_validation_phishing(self):
        """Test full validation pipeline for phishing URL."""
        from app.services.url_analyzer import URLAnalyzer
        
        url_analyzer = URLAnalyzer()
        
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            # Mock all validators to return high risk
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=80, indicators=["known_phishing"], risk_score=80
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                is_valid=False, risk_score=50, indicators=["no_ssl"]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                redirect_count=3, risk_score=40, indicators=["multiple_redirects"]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                age_days=5, risk_score=30, indicators=["new_domain"]
            ))
            
            result = await url_analyzer.analyze_url("http://192.168.1.1/phishing")
            
            assert result.is_suspicious is True
            assert result.risk_score > 50

    @pytest.mark.asyncio
    async def test_full_url_validation_legitimate(self):
        """Test full validation pipeline for legitimate URL."""
        from app.services.url_analyzer import URLAnalyzer
        
        url_analyzer = URLAnalyzer()
        
        with patch('app.services.url_analyzer.get_domain_reputation_scorer') as mock_scorer, \
             patch('app.services.url_analyzer.get_ssl_validator') as mock_ssl, \
             patch('app.services.url_analyzer.get_redirect_detector') as mock_redirect, \
             patch('app.services.url_analyzer.get_whois_checker') as mock_whois:
            
            # Mock all validators to return low risk
            mock_scorer.return_value.score_domain = AsyncMock(return_value=Mock(
                score=10, indicators=[], risk_score=10
            ))
            mock_ssl.return_value.validate_ssl = AsyncMock(return_value=Mock(
                is_valid=True, risk_score=0, indicators=[]
            ))
            mock_redirect.return_value.detect_redirects = AsyncMock(return_value=Mock(
                redirect_count=0, risk_score=0, indicators=[]
            ))
            mock_whois.return_value.check_domain_age = AsyncMock(return_value=Mock(
                age_days=3650, risk_score=0, indicators=[]
            ))
            
            result = await url_analyzer.analyze_url("https://google.com")
            
            assert result.is_suspicious is False
            assert result.risk_score < 40


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
