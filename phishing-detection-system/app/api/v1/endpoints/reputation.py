"""Domain reputation endpoints."""

import logging
import time
from typing import Optional
from datetime import datetime
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Depends, Query, Path, status
from pydantic import BaseModel, Field

from app.models.detection import ReputationScore
from app.core.auth_middleware import get_current_user
from app.models.user import TokenData
from app.services.threat_intelligence_service import get_threat_intelligence_service
from app.services.threat_database_manager import ThreatDatabaseManager
from app.services.domain_reputation_scorer import get_domain_reputation_scorer
from app.services.ssl_validator import get_ssl_validator
from app.services.whois_checker import get_whois_checker
from app.services.redirect_detector import get_redirect_detector
from app.services.cache_service import CacheService
from app.core.config import get_redis
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/reputation", tags=["reputation"])


class DomainReputationRequest(BaseModel):
    """Request model for domain reputation lookup."""
    domain: str = Field(..., description="Domain to check", min_length=1)
    include_history: bool = Field(False, description="Include historical data")


async def get_cache_service() -> Optional[CacheService]:
    """Get cache service instance."""
    try:
        redis_client = get_redis()
        if redis_client:
            return CacheService(redis_client)
    except Exception as e:
        logger.warning(f"Could not initialize cache service: {e}")
    return None


def _extract_domain(url_or_domain: str) -> str:
    """Extract domain from URL or return domain as-is."""
    if url_or_domain.startswith(('http://', 'https://')):
        parsed = urlparse(url_or_domain)
        return parsed.netloc or parsed.path.split('/')[0]
    return url_or_domain


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime value from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except (ValueError, TypeError):
            return None
    return None


@router.get("/{domain}", response_model=ReputationScore, status_code=status.HTTP_200_OK)
async def get_domain_reputation(
    domain: str = Path(..., description="Domain to check"),
    include_history: bool = Query(False, description="Include historical data"),
    current_user: TokenData = Depends(get_current_user)
) -> ReputationScore:
    """
    Get comprehensive domain reputation information.
    
    This endpoint provides fast domain reputation lookups by querying:
    - Threat intelligence databases (MISP, OTX)
    - Local threat database
    - Domain registration details (WHOIS)
    - SSL/TLS certificate status
    - Redirect chain analysis
    
    **Path Parameters:**
    - `domain`: Domain to check (e.g., "example.com" or "https://example.com")
    
    **Query Parameters:**
    - `include_history`: Include historical reputation data (default: false)
    
    **Response:**
    - `domain`: Domain analyzed
    - `score`: Reputation score (0-100, higher = more suspicious)
    - `phishing_verdict`: phishing/legitimate/suspicious
    - `threat_count`: Number of threat sources that flagged this domain
    - `threat_sources`: List of threat intelligence sources
    - `domain_age_days`: Age of domain in days
    - `ssl_valid`: Whether SSL certificate is valid
    - `redirect_chain_count`: Number of redirects detected
    - `confidence_level`: Confidence in the verdict (0-1)
    - `last_updated`: Timestamp of last analysis
    - `analysis_indicators`: List of risk indicators found
    
    **Example:**
    ```
    GET /api/v1/reputation/example.com
    GET /api/v1/reputation/example.com?include_history=true
    ```
    """
    start_time = time.time()
    
    try:
        # Extract domain if URL provided
        domain = _extract_domain(domain)
        
        if not domain:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid domain format"
            )
        
        # Try to get from cache
        cache_service = await get_cache_service()
        cache_key = f"domain_reputation:{domain}"
        
        if cache_service:
            try:
                cached_result = await cache_service.get(cache_key)
                if cached_result:
                    logger.debug(f"Cache hit for domain: {domain}")
                    return ReputationScore(**cached_result)
            except Exception as e:
                logger.warning(f"Cache retrieval error: {e}")
        
        # Query threat intelligence in parallel
        threat_intel_service = await get_threat_intelligence_service()
        threat_matches = []
        threat_sources = set()
        
        try:
            result = await threat_intel_service.query_domain(domain)
            if isinstance(result, dict) and "matches" in result:
                threat_matches = result.get("matches", [])
            elif isinstance(result, list):
                threat_matches = result
            
            for match in threat_matches:
                if isinstance(match, dict):
                    threat_sources.add(match.get("source", "unknown"))
        except Exception as e:
            logger.warning(f"Error querying threat intelligence for {domain}: {e}")
        
        # Get domain reputation score
        scorer = get_domain_reputation_scorer()
        domain_score = await scorer.score_domain(domain)
        
        # Get domain age info
        whois_checker = get_whois_checker()
        domain_age_info = await whois_checker.check_domain_age(domain)
        
        # Get SSL validation
        ssl_validator = get_ssl_validator()
        ssl_result = await ssl_validator.validate_ssl(f"https://{domain}")
        
        # Get redirect chain
        redirect_detector = get_redirect_detector()
        redirect_chain = await redirect_detector.detect_redirects(f"https://{domain}")
        
        # Aggregate indicators
        indicators = []
        indicators.extend(domain_score.indicators)
        indicators.extend(domain_age_info.indicators)
        indicators.extend(ssl_result.indicators)
        indicators.extend(redirect_chain.indicators)
        
        # Calculate final confidence
        confidence = min(1.0, len(threat_matches) * 0.2 + domain_score.confidence / 100.0)
        
        # Determine phishing verdict
        if domain_score.score > 70:
            phishing_verdict = "phishing"
        elif domain_score.score > 40:
            phishing_verdict = "suspicious"
        else:
            phishing_verdict = "legitimate"
        
        # Parse dates safely
        creation_date = _parse_datetime(domain_age_info.creation_date)
        expiry_date = _parse_datetime(domain_age_info.expiry_date)
        ssl_expiry = _parse_datetime(ssl_result.expiry_date)
        
        # Build response
        reputation = ReputationScore(
            domain=domain,
            score=domain_score.score,
            phishing_verdict=phishing_verdict,
            threat_count=len(threat_matches),
            threat_sources=list(threat_sources),
            domain_age_days=domain_age_info.age_days,
            domain_creation_date=creation_date,
            domain_expiry_date=expiry_date,
            ssl_valid=ssl_result.is_valid,
            ssl_issuer=ssl_result.issuer,
            ssl_expiry_date=ssl_expiry,
            redirect_chain_count=redirect_chain.redirect_count,
            redirect_chain=redirect_chain.redirects,
            confidence_level=confidence,
            last_updated=datetime.now(),
            analysis_indicators=indicators
        )
        
        # Cache result
        if cache_service:
            try:
                await cache_service.set(cache_key, reputation.dict(), ttl=settings.CACHE_TTL_HOURS * 3600)
            except Exception as e:
                logger.warning(f"Cache set error: {e}")
        
        analysis_time_ms = int((time.time() - start_time) * 1000)
        logger.info(f"Domain reputation lookup for {domain} completed in {analysis_time_ms}ms")
        
        return reputation
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting domain reputation for {domain}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error analyzing domain: {str(e)}"
        )
