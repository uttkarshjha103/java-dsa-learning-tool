import re
import logging
from typing import Optional, List
from urllib.parse import urlparse
from pydantic import BaseModel
from app.services.domain_reputation_scorer import get_domain_reputation_scorer
from app.services.ssl_validator import get_ssl_validator
from app.services.redirect_detector import get_redirect_detector
from app.services.whois_checker import get_whois_checker
from app.core.tracing import get_tracer, add_span_attributes, record_exception

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


class URLAnalysisResult(BaseModel):
    url: str
    is_suspicious: bool
    risk_score: float  # 0-100
    indicators: List[str]
    domain: str
    has_ip: bool
    url_length: int
    special_chars: int


class URLAnalyzer:
    """Analyze URLs for phishing indicators"""

    # Suspicious patterns
    SUSPICIOUS_PATTERNS = {
        "ip_address": r"^https?://\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
        "multiple_dots": r"\..*\.",
        "at_symbol": r"@",
        "double_slash": r"//.*//",
        "long_url": r".{75,}",
        "encoded_chars": r"%[0-9a-fA-F]{2}",
        "suspicious_tld": r"\.(tk|ml|ga|cf)$",
    }

    # Common legitimate domains
    LEGITIMATE_DOMAINS = {
        "google.com", "facebook.com", "amazon.com", "microsoft.com",
        "apple.com", "github.com", "stackoverflow.com", "wikipedia.org",
        "youtube.com", "twitter.com", "linkedin.com", "reddit.com"
    }

    def __init__(self):
        self.compiled_patterns = {
            name: re.compile(pattern)
            for name, pattern in self.SUSPICIOUS_PATTERNS.items()
        }

    async def analyze_url(self, url: str) -> URLAnalysisResult:
        """
        Analyze URL for phishing indicators
        
        Args:
            url: URL to analyze
            
        Returns:
            URLAnalysisResult with risk assessment
        """
        with tracer.start_as_current_span("url_analyzer.analyze_url") as span:
            try:
                add_span_attributes(url=url)
                
                parsed = urlparse(url)
                domain = parsed.netloc or parsed.path.split('/')[0]
                
                add_span_attributes(domain=domain)
                
                indicators = self._check_indicators(url, domain)
                risk_score = self._calculate_risk_score(indicators, url)

                # Get additional analysis from specialized services
                domain_scorer = get_domain_reputation_scorer()
                ssl_validator = get_ssl_validator()
                redirect_detector = get_redirect_detector()
                whois_checker = get_whois_checker()

                # Run parallel checks
                domain_rep = await domain_scorer.score_domain(domain)
                ssl_result = await ssl_validator.validate_ssl(url)
                redirect_chain = await redirect_detector.detect_redirects(url)
                domain_age = await whois_checker.check_domain_age(domain)

                # Aggregate risk scores
                risk_score = (
                    risk_score * 0.25 +
                    domain_rep.score * 0.25 +
                    ssl_result.risk_score * 0.2 +
                    redirect_chain.risk_score * 0.15 +
                    domain_age.risk_score * 0.15
                )

                # Combine indicators
                all_indicators = indicators + domain_rep.indicators + ssl_result.indicators + redirect_chain.indicators + domain_age.indicators
                
                add_span_attributes(
                    risk_score=risk_score,
                    is_suspicious=risk_score > 40,
                    indicator_count=len(all_indicators)
                )
                
                return URLAnalysisResult(
                    url=url,
                    is_suspicious=risk_score > 40,
                    risk_score=risk_score,
                    indicators=all_indicators[:10],  # Limit to top 10
                    domain=domain,
                    has_ip=self._has_ip_address(url),
                    url_length=len(url),
                    special_chars=self._count_special_chars(url)
                )
            except Exception as e:
                logger.error(f"Error analyzing URL: {e}")
                record_exception(e)
                return URLAnalysisResult(
                    url=url,
                    is_suspicious=False,
                    risk_score=0,
                    indicators=[f"Error: {str(e)}"],
                    domain="",
                    has_ip=False,
                    url_length=len(url),
                    special_chars=0
                )

    def _check_indicators(self, url: str, domain: str) -> List[str]:
        """Check URL for phishing indicators"""
        indicators = []

        # Check suspicious patterns
        for name, pattern in self.compiled_patterns.items():
            if pattern.search(url):
                indicators.append(f"suspicious_{name}")

        # Check domain reputation
        if domain in self.LEGITIMATE_DOMAINS:
            indicators.append("legitimate_domain")
        elif self._is_homograph_attack(domain):
            indicators.append("homograph_attack")

        # Check for subdomain abuse
        if domain.count('.') > 2:
            indicators.append("excessive_subdomains")

        # Check for typosquatting
        if self._is_typosquatting(domain):
            indicators.append("typosquatting")

        return indicators

    def _calculate_risk_score(self, indicators: List[str], url: str) -> float:
        """Calculate risk score based on indicators"""
        score = 0.0
        
        # Indicator weights
        weights = {
            "suspicious_ip_address": 40,
            "suspicious_at_symbol": 35,
            "suspicious_double_slash": 30,
            "suspicious_long_url": 15,
            "suspicious_encoded_chars": 20,
            "suspicious_suspicious_tld": 25,
            "homograph_attack": 50,
            "typosquatting": 45,
            "excessive_subdomains": 20,
            "legitimate_domain": -20,
        }

        for indicator in indicators:
            score += weights.get(indicator, 10)

        # Normalize to 0-100
        return min(100, max(0, score))

    def _has_ip_address(self, url: str) -> bool:
        """Check if URL contains IP address"""
        return bool(self.compiled_patterns["ip_address"].search(url))

    def _count_special_chars(self, url: str) -> int:
        """Count special characters in URL"""
        return len(re.findall(r"[^a-zA-Z0-9:/.-]", url))

    def _is_homograph_attack(self, domain: str) -> bool:
        """Detect homograph attacks (similar looking domains)"""
        # Check for common homograph patterns
        homograph_patterns = [
            (r"g00gle", "google"),
            (r"amaz0n", "amazon"),
            (r"fac3book", "facebook"),
            (r"micr0soft", "microsoft"),
        ]

        for pattern, legitimate in homograph_patterns:
            if re.search(pattern, domain, re.IGNORECASE):
                return True

        return False

    def _is_typosquatting(self, domain: str) -> bool:
        """Detect typosquatting attempts"""
        # Common typosquatting patterns
        typosquatting_patterns = [
            r"goog1e",
            r"amaz0n",
            r"faceboo[ck]",
            r"microsof[t]",
            r"paypa1",
            r"ebay",
        ]

        for pattern in typosquatting_patterns:
            if re.search(pattern, domain, re.IGNORECASE):
                return True

        return False


# Global instance
_url_analyzer: Optional[URLAnalyzer] = None


def get_url_analyzer() -> URLAnalyzer:
    """Get or create URL analyzer instance"""
    global _url_analyzer
    if _url_analyzer is None:
        _url_analyzer = URLAnalyzer()
    return _url_analyzer
