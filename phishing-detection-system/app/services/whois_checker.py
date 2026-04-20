import logging
from typing import Optional
from datetime import datetime, timedelta
from pydantic import BaseModel

try:
    import whois
except ImportError:
    whois = None

logger = logging.getLogger(__name__)


class DomainAgeInfo(BaseModel):
    domain: str
    creation_date: Optional[str]
    expiry_date: Optional[str]
    age_days: Optional[int]
    is_new: bool
    risk_score: float  # 0-100
    indicators: list[str]


class WhoisChecker:
    """Service for WHOIS domain age checking"""

    def __init__(self):
        self.cache = {}
        self.new_domain_threshold = 30  # days

    async def check_domain_age(self, domain: str) -> DomainAgeInfo:
        """
        Check domain age using WHOIS
        
        Args:
            domain: Domain to check
            
        Returns:
            DomainAgeInfo with domain age analysis
        """
        try:
            # Check cache
            if domain in self.cache:
                cached = self.cache[domain]
                if datetime.now() - cached["timestamp"] < timedelta(hours=24):
                    return cached["info"]

            indicators = []
            risk_score = 0
            creation_date = None
            expiry_date = None
            age_days = None

            try:
                w = whois.whois(domain)

                # Extract creation date
                if w.creation_date:
                    creation_date = w.creation_date
                    if isinstance(creation_date, list):
                        creation_date = creation_date[0]
                    
                    age_days = (datetime.now() - creation_date).days
                    creation_date_str = creation_date.isoformat()

                    # Assess risk based on age
                    if age_days < self.new_domain_threshold:
                        indicators.append(f"Very new domain ({age_days} days old)")
                        risk_score += 35
                    elif age_days < 90:
                        indicators.append(f"New domain ({age_days} days old)")
                        risk_score += 15
                    elif age_days < 365:
                        indicators.append(f"Relatively new domain ({age_days} days old)")
                        risk_score += 5
                else:
                    indicators.append("Creation date not available")
                    risk_score += 10

                # Extract expiry date
                if w.expiration_date:
                    expiry_date = w.expiration_date
                    if isinstance(expiry_date, list):
                        expiry_date = expiry_date[0]
                    
                    expiry_date_str = expiry_date.isoformat()
                    days_until_expiry = (expiry_date - datetime.now()).days

                    if days_until_expiry < 30:
                        indicators.append(f"Domain expires soon ({days_until_expiry} days)")
                        risk_score += 20
                else:
                    indicators.append("Expiry date not available")

            except whois.parser.PywhoisError as e:
                logger.debug(f"WHOIS lookup failed for {domain}: {e}")
                indicators.append("WHOIS lookup failed")
                risk_score += 5
                creation_date_str = None
                expiry_date_str = None

            result = DomainAgeInfo(
                domain=domain,
                creation_date=creation_date_str,
                expiry_date=expiry_date_str,
                age_days=age_days,
                is_new=age_days is not None and age_days < self.new_domain_threshold,
                risk_score=min(100, risk_score),
                indicators=indicators
            )

            # Cache result
            self.cache[domain] = {"info": result, "timestamp": datetime.now()}
            return result

        except Exception as e:
            logger.error(f"Error checking domain age for {domain}: {e}")
            return DomainAgeInfo(
                domain=domain,
                creation_date=None,
                expiry_date=None,
                age_days=None,
                is_new=False,
                risk_score=0,
                indicators=[f"Error: {str(e)}"]
            )


# Global instance
_checker: Optional[WhoisChecker] = None


def get_whois_checker() -> WhoisChecker:
    """Get or create WHOIS checker instance"""
    global _checker
    if _checker is None:
        _checker = WhoisChecker()
    return _checker
