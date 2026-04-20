import logging
from typing import Optional
from pydantic import BaseModel
from urllib.parse import urlparse

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)


class RedirectChain(BaseModel):
    original_url: str
    final_url: str
    redirects: list[str]
    redirect_count: int
    is_suspicious: bool
    risk_score: float  # 0-100
    indicators: list[str]


class RedirectDetector:
    """Service for detecting suspicious redirect chains"""

    def __init__(self):
        self.cache = {}
        self.max_redirects = 5
        self.timeout = 10

    async def detect_redirects(self, url: str) -> RedirectChain:
        """
        Detect redirect chains in URL
        
        Args:
            url: URL to check for redirects
            
        Returns:
            RedirectChain with redirect analysis
        """
        try:
            # Check cache
            if url in self.cache:
                return self.cache[url]

            redirects = []
            current_url = url
            risk_score = 0
            indicators = []

            async with httpx.AsyncClient(follow_redirects=False, timeout=self.timeout) as client:
                for i in range(self.max_redirects):
                    try:
                        response = await client.get(current_url, allow_redirects=False)

                        # Check for redirect status codes
                        if response.status_code in [301, 302, 303, 307, 308]:
                            location = response.headers.get('location')
                            if location:
                                redirects.append(location)
                                current_url = location

                                # Check for suspicious redirect patterns
                                if self._is_suspicious_redirect(url, location):
                                    indicators.append(f"Suspicious redirect to {location}")
                                    risk_score += 15
                            else:
                                break
                        else:
                            break
                    except Exception as e:
                        logger.debug(f"Error following redirect: {e}")
                        break

            # Analyze redirect chain
            if len(redirects) > 0:
                # Multiple redirects are suspicious
                if len(redirects) > 2:
                    indicators.append(f"Excessive redirects ({len(redirects)})")
                    risk_score += 20

                # Check for domain changes
                original_domain = urlparse(url).netloc
                final_domain = urlparse(current_url).netloc

                if original_domain != final_domain:
                    indicators.append(f"Domain change: {original_domain} -> {final_domain}")
                    risk_score += 25

                # Check for protocol downgrade
                if url.startswith('https') and current_url.startswith('http'):
                    indicators.append("Protocol downgrade (HTTPS -> HTTP)")
                    risk_score += 30

            result = RedirectChain(
                original_url=url,
                final_url=current_url,
                redirects=redirects,
                redirect_count=len(redirects),
                is_suspicious=risk_score > 30,
                risk_score=min(100, risk_score),
                indicators=indicators
            )

            # Cache result
            self.cache[url] = result
            return result

        except Exception as e:
            logger.error(f"Error detecting redirects for {url}: {e}")
            return RedirectChain(
                original_url=url,
                final_url=url,
                redirects=[],
                redirect_count=0,
                is_suspicious=False,
                risk_score=0,
                indicators=[f"Error: {str(e)}"]
            )

    def _is_suspicious_redirect(self, original: str, redirect_to: str) -> bool:
        """Check if redirect is suspicious"""
        original_domain = urlparse(original).netloc
        redirect_domain = urlparse(redirect_to).netloc

        # Different domain is suspicious
        if original_domain != redirect_domain:
            return True

        # Redirect to IP address is suspicious
        if self._is_ip_address(redirect_domain):
            return True

        # Redirect with suspicious parameters
        if any(param in redirect_to.lower() for param in ['phish', 'verify', 'confirm', 'update']):
            return True

        return False

    def _is_ip_address(self, domain: str) -> bool:
        """Check if domain is an IP address"""
        parts = domain.split('.')
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(part) <= 255 for part in parts)
        except ValueError:
            return False


# Global instance
_detector: Optional[RedirectDetector] = None


def get_redirect_detector() -> RedirectDetector:
    """Get or create redirect detector instance"""
    global _detector
    if _detector is None:
        _detector = RedirectDetector()
    return _detector
