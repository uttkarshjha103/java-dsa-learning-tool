"""AlienVault OTX (Open Threat Exchange) API client for threat intelligence queries."""

import logging
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class OTXIndicatorType(str, Enum):
    """Types of indicators that can be queried from OTX."""
    DOMAIN = "domain"
    URL = "url"
    IP = "IPv4"
    EMAIL = "email"
    HASH = "file"
    HOSTNAME = "hostname"


class OTXIndicator(BaseModel):
    """Represents a threat indicator from OTX."""
    type: str
    value: str
    timestamp: datetime
    source: str = "OTX"
    pulse_id: Optional[str] = None
    pulse_name: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    reputation: Optional[int] = None


class OTXPulse(BaseModel):
    """Represents an OTX pulse (threat feed)."""
    pulse_id: str
    name: str
    description: str
    created: datetime
    modified: datetime
    author_name: str
    tags: List[str] = Field(default_factory=list)
    indicators: List[OTXIndicator] = Field(default_factory=list)
    revision: int = 0
    public: bool = True


class OTXQueryResult(BaseModel):
    """Result of an OTX query."""
    indicator: str
    indicator_type: str
    found: bool
    confidence: float  # 0-1
    pulses: List[OTXPulse] = Field(default_factory=list)
    reputation: Optional[int] = None
    last_updated: datetime
    source: str = "OTX"


class OTXClient:
    """
    Client for querying AlienVault OTX API for threat intelligence.
    
    Supports querying for indicators (domains, URLs, IPs, emails, hashes)
    and retrieving threat intelligence data from OTX pulses.
    """

    def __init__(self, api_key: str, timeout: int = 30):
        """
        Initialize OTX client.
        
        Args:
            api_key: AlienVault OTX API key
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.timeout = timeout
        self.base_url = "https://otx.alienvault.com/api/v1"
        self.session: Optional[httpx.AsyncClient] = None
        self._cache: Dict[str, tuple[OTXQueryResult, datetime]] = {}
        self._cache_ttl = timedelta(hours=24)

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = httpx.AsyncClient(
            headers={"X-OTX-API-KEY": self.api_key},
            timeout=self.timeout,
            verify=True
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.aclose()

    async def _ensure_session(self):
        """Ensure session is initialized."""
        if not self.session:
            self.session = httpx.AsyncClient(
                headers={"X-OTX-API-KEY": self.api_key},
                timeout=self.timeout,
                verify=True
            )

    async def query_indicator(
        self,
        indicator: str,
        indicator_type: Optional[OTXIndicatorType] = None,
        use_cache: bool = True
    ) -> OTXQueryResult:
        """
        Query OTX for a specific indicator.
        
        Args:
            indicator: The indicator value to search for (domain, URL, IP, etc.)
            indicator_type: Type of indicator (auto-detected if not provided)
            use_cache: Whether to use cached results
            
        Returns:
            OTXQueryResult with threat intelligence data
        """
        try:
            # Check cache
            if use_cache and indicator in self._cache:
                result, timestamp = self._cache[indicator]
                if datetime.now() - timestamp < self._cache_ttl:
                    logger.debug(f"Cache hit for indicator: {indicator}")
                    return result

            await self._ensure_session()

            # Auto-detect indicator type if not provided
            if not indicator_type:
                indicator_type = self._detect_indicator_type(indicator)

            # Query OTX API
            pulses, reputation = await self._search_pulses(indicator, indicator_type)

            # Build result
            result = OTXQueryResult(
                indicator=indicator,
                indicator_type=indicator_type.value,
                found=len(pulses) > 0,
                confidence=self._calculate_confidence(pulses),
                pulses=pulses,
                reputation=reputation,
                last_updated=datetime.now()
            )

            # Cache result
            self._cache[indicator] = (result, datetime.now())

            logger.info(f"OTX query for {indicator}: found={result.found}, confidence={result.confidence}")
            return result

        except Exception as e:
            logger.error(f"Error querying OTX for indicator {indicator}: {e}")
            return OTXQueryResult(
                indicator=indicator,
                indicator_type=indicator_type.value if indicator_type else "unknown",
                found=False,
                confidence=0.0,
                pulses=[],
                reputation=None,
                last_updated=datetime.now()
            )

    async def query_domain(self, domain: str, use_cache: bool = True) -> OTXQueryResult:
        """Query OTX for a domain."""
        return await self.query_indicator(domain, OTXIndicatorType.DOMAIN, use_cache)

    async def query_url(self, url: str, use_cache: bool = True) -> OTXQueryResult:
        """Query OTX for a URL."""
        return await self.query_indicator(url, OTXIndicatorType.URL, use_cache)

    async def query_ip(self, ip: str, use_cache: bool = True) -> OTXQueryResult:
        """Query OTX for an IP address."""
        return await self.query_indicator(ip, OTXIndicatorType.IP, use_cache)

    async def query_email(self, email: str, use_cache: bool = True) -> OTXQueryResult:
        """Query OTX for an email address."""
        return await self.query_indicator(email, OTXIndicatorType.EMAIL, use_cache)

    async def query_hash(self, hash_value: str, use_cache: bool = True) -> OTXQueryResult:
        """Query OTX for a file hash."""
        return await self.query_indicator(hash_value, OTXIndicatorType.HASH, use_cache)

    async def query_multiple(
        self,
        indicators: List[str],
        use_cache: bool = True
    ) -> List[OTXQueryResult]:
        """
        Query OTX for multiple indicators in parallel.
        
        Args:
            indicators: List of indicators to query
            use_cache: Whether to use cached results
            
        Returns:
            List of OTXQueryResult objects
        """
        tasks = [
            self.query_indicator(indicator, use_cache=use_cache)
            for indicator in indicators
        ]
        return await asyncio.gather(*tasks, return_exceptions=False)

    async def get_pulses_by_tag(self, tag: str, limit: int = 10) -> List[OTXPulse]:
        """
        Get OTX pulses by tag.
        
        Args:
            tag: Tag to search for
            limit: Maximum number of pulses to return
            
        Returns:
            List of OTXPulse objects
        """
        try:
            await self._ensure_session()

            url = f"{self.base_url}/pulses/search"
            params = {
                "q": f"tags:{tag}",
                "limit": limit
            }

            response = await self.session.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            pulses = []

            if "results" in data:
                for pulse_data in data["results"]:
                    pulse = self._parse_pulse(pulse_data)
                    pulses.append(pulse)

            logger.info(f"Retrieved {len(pulses)} pulses for tag: {tag}")
            return pulses

        except Exception as e:
            logger.error(f"Error retrieving pulses for tag {tag}: {e}")
            return []

    async def get_pulse_details(self, pulse_id: str) -> Optional[OTXPulse]:
        """
        Get detailed information about a specific pulse.
        
        Args:
            pulse_id: OTX pulse ID
            
        Returns:
            OTXPulse object or None if not found
        """
        try:
            await self._ensure_session()

            url = f"{self.base_url}/pulses/{pulse_id}"
            response = await self.session.get(url)
            response.raise_for_status()

            pulse_data = response.json()
            pulse = self._parse_pulse(pulse_data)

            logger.info(f"Retrieved pulse details: {pulse_id}")
            return pulse

        except Exception as e:
            logger.error(f"Error retrieving pulse details for {pulse_id}: {e}")
            return None

    async def _search_pulses(
        self,
        indicator: str,
        indicator_type: OTXIndicatorType
    ) -> tuple[List[OTXPulse], Optional[int]]:
        """
        Search OTX pulses for a specific indicator.
        
        Args:
            indicator: The indicator value
            indicator_type: Type of indicator
            
        Returns:
            Tuple of (list of OTXPulse objects, reputation score)
        """
        try:
            await self._ensure_session()

            # Build search URL based on indicator type
            if indicator_type == OTXIndicatorType.DOMAIN:
                url = f"{self.base_url}/indicators/domain/{indicator}/general"
            elif indicator_type == OTXIndicatorType.URL:
                url = f"{self.base_url}/indicators/url/{indicator}/general"
            elif indicator_type == OTXIndicatorType.IP:
                url = f"{self.base_url}/indicators/ip/{indicator}/general"
            elif indicator_type == OTXIndicatorType.EMAIL:
                url = f"{self.base_url}/indicators/email/{indicator}/general"
            elif indicator_type == OTXIndicatorType.HASH:
                url = f"{self.base_url}/indicators/file/{indicator}/general"
            else:
                return [], None

            # Execute search
            response = await self.session.get(url)
            response.raise_for_status()

            data = response.json()

            # Parse response
            pulses = []
            reputation = data.get("reputation", None)

            if "pulse_info" in data and "pulses" in data["pulse_info"]:
                for pulse_data in data["pulse_info"]["pulses"]:
                    pulse = self._parse_pulse(pulse_data)
                    pulses.append(pulse)

            return pulses, reputation

        except httpx.HTTPError as e:
            logger.error(f"HTTP error querying OTX: {e}")
            return [], None
        except Exception as e:
            logger.error(f"Error searching OTX pulses: {e}")
            return [], None

    def _parse_pulse(self, pulse_data: Dict[str, Any]) -> OTXPulse:
        """Parse OTX pulse data into OTXPulse object."""
        try:
            indicators = []
            if "indicators" in pulse_data:
                for ind_data in pulse_data["indicators"]:
                    indicator = OTXIndicator(
                        type=ind_data.get("type", "unknown"),
                        value=ind_data.get("indicator", ""),
                        timestamp=datetime.fromisoformat(
                            ind_data.get("created", datetime.now().isoformat())
                        ),
                        pulse_id=pulse_data.get("id"),
                        pulse_name=pulse_data.get("name"),
                        tags=pulse_data.get("tags", []),
                        reputation=ind_data.get("reputation")
                    )
                    indicators.append(indicator)

            return OTXPulse(
                pulse_id=pulse_data.get("id", ""),
                name=pulse_data.get("name", ""),
                description=pulse_data.get("description", ""),
                created=datetime.fromisoformat(
                    pulse_data.get("created", datetime.now().isoformat())
                ),
                modified=datetime.fromisoformat(
                    pulse_data.get("modified", datetime.now().isoformat())
                ),
                author_name=pulse_data.get("author_name", ""),
                tags=pulse_data.get("tags", []),
                indicators=indicators,
                revision=pulse_data.get("revision", 0),
                public=pulse_data.get("public", True)
            )
        except Exception as e:
            logger.error(f"Error parsing OTX pulse: {e}")
            return OTXPulse(
                pulse_id="",
                name="",
                description="",
                created=datetime.now(),
                modified=datetime.now(),
                author_name="",
                tags=[],
                indicators=[],
                revision=0,
                public=True
            )

    def _detect_indicator_type(self, indicator: str) -> OTXIndicatorType:
        """Auto-detect indicator type from value."""
        indicator_lower = indicator.lower()

        # Check for URL
        if indicator_lower.startswith(("http://", "https://", "ftp://")):
            return OTXIndicatorType.URL

        # Check for email
        if "@" in indicator and "." in indicator:
            return OTXIndicatorType.EMAIL

        # Check for IP address
        if self._is_ip_address(indicator):
            return OTXIndicatorType.IP

        # Check for hash (MD5, SHA1, SHA256)
        if len(indicator) in [32, 40, 64] and all(c in "0123456789abcdefABCDEF" for c in indicator):
            return OTXIndicatorType.HASH

        # Default to domain
        return OTXIndicatorType.DOMAIN

    @staticmethod
    def _is_ip_address(value: str) -> bool:
        """Check if value is an IP address."""
        parts = value.split(".")
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(part) <= 255 for part in parts)
        except ValueError:
            return False

    def _calculate_confidence(self, pulses: List[OTXPulse]) -> float:
        """
        Calculate confidence score based on OTX pulses.
        
        Args:
            pulses: List of OTX pulses
            
        Returns:
            Confidence score (0-1)
        """
        if not pulses:
            return 0.0

        # Base confidence on number of pulses
        confidence = min(1.0, len(pulses) * 0.15)

        # Increase confidence based on pulse details
        for pulse in pulses:
            if pulse.indicators:
                confidence += 0.1
            if pulse.tags:
                confidence += 0.05

        return min(1.0, confidence)

    def clear_cache(self):
        """Clear the query cache."""
        self._cache.clear()
        logger.info("OTX query cache cleared")

    async def close(self):
        """Close the HTTP session."""
        if self.session:
            await self.session.aclose()


# Global instance
_otx_client: Optional[OTXClient] = None


async def get_otx_client(api_key: str) -> OTXClient:
    """
    Get or create OTX client instance.
    
    Args:
        api_key: OTX API key
        
    Returns:
        OTXClient instance
    """
    global _otx_client
    if _otx_client is None:
        _otx_client = OTXClient(api_key)
    return _otx_client
