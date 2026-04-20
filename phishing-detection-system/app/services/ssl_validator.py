import logging
import ssl
import socket
from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class SSLValidationResult(BaseModel):
    domain: str
    is_valid: bool
    certificate_valid: bool
    certificate_expired: bool
    issuer: str
    subject: str
    expiry_date: Optional[str]
    days_until_expiry: Optional[int]
    risk_score: float  # 0-100
    indicators: list[str]


class SSLValidator:
    """Service for SSL/TLS certificate validation"""

    def __init__(self):
        self.cache = {}

    async def validate_ssl(self, url: str) -> SSLValidationResult:
        """
        Validate SSL/TLS certificate for URL
        
        Args:
            url: URL to validate
            
        Returns:
            SSLValidationResult with certificate validation details
        """
        try:
            # Extract domain from URL
            parsed = urlparse(url)
            domain = parsed.netloc or parsed.path.split('/')[0]

            # Check cache
            if domain in self.cache:
                return self.cache[domain]

            indicators = []
            risk_score = 0

            # Get SSL certificate
            cert_info = self._get_certificate_info(domain)

            if not cert_info:
                indicators.append("No SSL certificate found")
                risk_score = 50
                result = SSLValidationResult(
                    domain=domain,
                    is_valid=False,
                    certificate_valid=False,
                    certificate_expired=False,
                    issuer="Unknown",
                    subject="Unknown",
                    expiry_date=None,
                    days_until_expiry=None,
                    risk_score=risk_score,
                    indicators=indicators
                )
            else:
                # Check certificate validity
                is_valid = cert_info.get("is_valid", False)
                is_expired = cert_info.get("is_expired", False)
                issuer = cert_info.get("issuer", "Unknown")
                subject = cert_info.get("subject", "Unknown")
                expiry_date = cert_info.get("expiry_date")
                days_until_expiry = cert_info.get("days_until_expiry")

                if is_expired:
                    indicators.append("Certificate is expired")
                    risk_score += 40

                if not is_valid:
                    indicators.append("Certificate is invalid")
                    risk_score += 30

                # Check for self-signed certificates
                if issuer == subject:
                    indicators.append("Self-signed certificate")
                    risk_score += 20

                # Check certificate issuer reputation
                if not self._is_trusted_issuer(issuer):
                    indicators.append(f"Untrusted issuer: {issuer}")
                    risk_score += 15

                # Check days until expiry
                if days_until_expiry and days_until_expiry < 30:
                    indicators.append(f"Certificate expires soon ({days_until_expiry} days)")
                    risk_score += 10

                result = SSLValidationResult(
                    domain=domain,
                    is_valid=is_valid and not is_expired,
                    certificate_valid=is_valid,
                    certificate_expired=is_expired,
                    issuer=issuer,
                    subject=subject,
                    expiry_date=expiry_date,
                    days_until_expiry=days_until_expiry,
                    risk_score=min(100, risk_score),
                    indicators=indicators
                )

            # Cache result
            self.cache[domain] = result
            return result

        except Exception as e:
            logger.error(f"Error validating SSL for {url}: {e}")
            return SSLValidationResult(
                domain=url,
                is_valid=False,
                certificate_valid=False,
                certificate_expired=False,
                issuer="Unknown",
                subject="Unknown",
                expiry_date=None,
                days_until_expiry=None,
                risk_score=50,
                indicators=[f"Error: {str(e)}"]
            )

    def _get_certificate_info(self, domain: str) -> Optional[dict]:
        """Get SSL certificate information"""
        try:
            context = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()
                    cert_der = ssock.getpeercert(binary_form=True)

                    if not cert:
                        return None

                    # Extract certificate details
                    subject = dict(x[0] for x in cert.get('subject', []))
                    issuer = dict(x[0] for x in cert.get('issuer', []))
                    not_after = cert.get('notAfter')

                    # Parse expiry date
                    expiry_date = None
                    days_until_expiry = None
                    is_expired = False

                    if not_after:
                        expiry_date = not_after
                        try:
                            from email.utils import parsedate_to_datetime
                            expiry_dt = parsedate_to_datetime(not_after)
                            days_until_expiry = (expiry_dt - datetime.now()).days
                            is_expired = days_until_expiry < 0
                        except Exception as e:
                            logger.debug(f"Could not parse expiry date: {e}")

                    return {
                        "is_valid": True,
                        "is_expired": is_expired,
                        "issuer": issuer.get('commonName', 'Unknown'),
                        "subject": subject.get('commonName', 'Unknown'),
                        "expiry_date": expiry_date,
                        "days_until_expiry": days_until_expiry
                    }
        except Exception as e:
            logger.debug(f"Could not get certificate for {domain}: {e}")
            return None

    def _is_trusted_issuer(self, issuer: str) -> bool:
        """Check if certificate issuer is trusted"""
        trusted_issuers = [
            "Let's Encrypt", "DigiCert", "Comodo", "GlobalSign",
            "Sectigo", "GoDaddy", "Namecheap", "Amazon", "Google",
            "Microsoft", "Apple", "Verisign"
        ]
        return any(trusted in issuer for trusted in trusted_issuers)


# Global instance
_validator: Optional[SSLValidator] = None


def get_ssl_validator() -> SSLValidator:
    """Get or create SSL validator instance"""
    global _validator
    if _validator is None:
        _validator = SSLValidator()
    return _validator
