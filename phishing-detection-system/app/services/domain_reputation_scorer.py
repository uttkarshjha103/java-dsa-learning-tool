import logging
from typing import Optional
from datetime import datetime, timedelta
from pydantic import BaseModel

try:
    import whois
except ImportError:
    whois = None

logger = logging.getLogger(__name__)


class DomainReputationScore(BaseModel):
    domain: str
    score: float  # 0-100 (0=safe, 100=phishing)
    is_phishing: bool
    confidence: float  # 0-100
    risk_level: str  # low, medium, high, critical
    indicators: list[str]
    last_updated: datetime


class DomainReputationScorer:
    """Service for domain reputation scoring"""

    # Known phishing domains (in production, use threat intelligence feeds)
    KNOWN_PHISHING_DOMAINS = {
        "paypal-verify.com", "amazon-account.com", "apple-id-verify.com",
        "microsoft-verify.com", "google-verify.com", "bank-verify.com"
    }

    # Legitimate domain patterns
    LEGITIMATE_TLDS = {
        ".com", ".org", ".net", ".edu", ".gov", ".co.uk", ".de", ".fr",
        ".jp", ".cn", ".in", ".au", ".ca", ".us", ".io", ".app"
    }

    def __init__(self):
        self.cache = {}

    async def score_domain(self, domain: str) -> DomainReputationScore:
        """
        Score domain reputation for phishing likelihood
        
        Args:
            domain: Domain to score
            
        Returns:
            DomainReputationScore with reputation analysis
        """
        try:
            # Check cache
            if domain in self.cache:
                cached = self.cache[domain]
                if datetime.now() - cached["timestamp"] < timedelta(hours=24):
                    return cached["score"]

            indicators = []
            score = 0

            # Check against known phishing domains
            if domain.lower() in self.KNOWN_PHISHING_DOMAINS:
                indicators.append("Known phishing domain")
                score += 40

            # Check domain age
            age_score = await self._check_domain_age(domain)
            if age_score > 0:
                indicators.append(f"Domain age risk: {age_score}")
                score += age_score

            # Check for suspicious patterns
            pattern_score = self._check_suspicious_patterns(domain)
            if pattern_score > 0:
                indicators.append(f"Suspicious pattern detected: {pattern_score}")
                score += pattern_score

            # Check TLD legitimacy
            tld_score = self._check_tld_legitimacy(domain)
            if tld_score > 0:
                indicators.append(f"Suspicious TLD: {tld_score}")
                score += tld_score

            # Normalize score to 0-100
            score = min(100, score)

            result = DomainReputationScore(
                domain=domain,
                score=score,
                is_phishing=score > 50,
                confidence=min(100, len(indicators) * 20),
                risk_level=self._get_risk_level(score),
                indicators=indicators,
                last_updated=datetime.now()
            )

            # Cache result
            self.cache[domain] = {"score": result, "timestamp": datetime.now()}

            return result
        except Exception as e:
            logger.error(f"Error scoring domain {domain}: {e}")
            return DomainReputationScore(
                domain=domain,
                score=0,
                is_phishing=False,
                confidence=0,
                risk_level="unknown",
                indicators=[f"Error: {str(e)}"],
                last_updated=datetime.now()
            )

    async def _check_domain_age(self, domain: str) -> float:
        """Check domain age and return risk score"""
        try:
            w = whois.whois(domain)
            if w.creation_date:
                creation_date = w.creation_date
                if isinstance(creation_date, list):
                    creation_date = creation_date[0]
                
                age_days = (datetime.now() - creation_date).days
                
                # New domains (< 30 days) are higher risk
                if age_days < 30:
                    return 30
                elif age_days < 90:
                    return 15
                elif age_days < 365:
                    return 5
                return 0
        except Exception as e:
            logger.debug(f"Could not check domain age for {domain}: {e}")
            return 0

    def _check_suspicious_patterns(self, domain: str) -> float:
        """Check for suspicious domain patterns"""
        score = 0

        # Check for homograph attacks (similar looking characters)
        if any(char in domain for char in ['0', 'l', 'O', 'I']):
            score += 10

        # Check for excessive hyphens
        if domain.count('-') > 2:
            score += 10

        # Check for subdomain abuse
        if domain.count('.') > 2:
            score += 5

        # Check for suspicious keywords
        suspicious_keywords = ['verify', 'confirm', 'update', 'secure', 'account', 'login']
        if any(keyword in domain.lower() for keyword in suspicious_keywords):
            score += 15

        return min(30, score)

    def _check_tld_legitimacy(self, domain: str) -> float:
        """Check if TLD is legitimate"""
        for tld in self.LEGITIMATE_TLDS:
            if domain.lower().endswith(tld):
                return 0

        # Suspicious TLD
        return 20

    def _get_risk_level(self, score: float) -> str:
        """Get risk level from score"""
        if score < 25:
            return "low"
        elif score < 50:
            return "medium"
        elif score < 75:
            return "high"
        else:
            return "critical"


# Global instance
_scorer: Optional[DomainReputationScorer] = None


def get_domain_reputation_scorer() -> DomainReputationScorer:
    """Get or create domain reputation scorer instance"""
    global _scorer
    if _scorer is None:
        _scorer = DomainReputationScorer()
    return _scorer
