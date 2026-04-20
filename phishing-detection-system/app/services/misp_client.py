"""MISP (Malware Information Sharing Platform) API client for threat intelligence queries."""

import logging
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

import httpx
from pydantic import BaseModel, Field

from app.core.tracing import get_tracer, add_span_attributes, record_exception

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


class IndicatorType(str, Enum):
    """Types of indicators that can be queried from MISP."""
    DOMAIN = "domain"
    URL = "url"
    IP = "ip-dst"
    EMAIL = "email-src"
    HASH = "md5"
    HOSTNAME = "hostname"


class MISPIndicator(BaseModel):
    """Represents a threat indicator from MISP."""
    type: str
    value: str
    timestamp: datetime
    distribution: int = 0
    threat_level_id: int = 0
    analysis: int = 0
    uuid: Optional[str] = None
    event_id: Optional[int] = None
    comment: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    to_ids: bool = True


class MISPEvent(BaseModel):
    """Represents a MISP event containing threat indicators."""
    event_id: int
    uuid: str
    timestamp: datetime
    distribution: int
    threat_level_id: int
    analysis: int
    info: str
    indicators: List[MISPIndicator] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)


class MISPQueryResult(BaseModel):
    """Result of a MISP query."""
    indicator: str
    indicator_type: str
    found: bool
    confidence: float  # 0-1
    events: List[MISPEvent] = Field(default_factory=list)
    last_updated: datetime
    source: str = "MISP"


class MISPClient:
    """
    Client for querying MISP API for threat intelligence.
    
    Supports querying for indicators (domains, URLs, IPs, emails, hashes)
    and retrieving threat intelligence data.
    """

    def __init__(self, misp_url: str, api_key: str, timeout: int = 30):
        """
        Initialize MISP client.
        
        Args:
            misp_url: Base URL of MISP instance (e.g., https://misp.example.com)
            api_key: MISP API key for authentication
            timeout: Request timeout in seconds
        """
        self.misp_url = misp_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self.session: Optional[httpx.AsyncClient] = None
        self._cache: Dict[str, tuple[MISPQueryResult, datetime]] = {}
        self._cache_ttl = timedelta(hours=24)

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = httpx.AsyncClient(
            headers={"Authorization": self.api_key},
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
                headers={"Authorization": self.api_key},
                timeout=self.timeout,
                verify=True
            )

    async def query_indicator(
        self,
        indicator: str,
        indicator_type: Optional[IndicatorType] = None,
        use_cache: bool = True
    ) -> MISPQueryResult:
        """
        Query MISP for a specific indicator.
        
        Args:
            indicator: The indicator value to search for (domain, URL, IP, etc.)
            indicator_type: Type of indicator (auto-detected if not provided)
            use_cache: Whether to use cached results
            
        Returns:
            MISPQueryResult with threat intelligence data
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

            # Query MISP API
            events = await self._search_events(indicator, indicator_type)

            # Build result
            result = MISPQueryResult(
                indicator=indicator,
                indicator_type=indicator_type.value,
                found=len(events) > 0,
                confidence=self._calculate_confidence(events),
                events=events,
                last_updated=datetime.now()
            )

            # Cache result
            self._cache[indicator] = (result, datetime.now())

            logger.info(f"MISP query for {indicator}: found={result.found}, confidence={result.confidence}")
            return result

        except Exception as e:
            logger.error(f"Error querying MISP for indicator {indicator}: {e}")
            return MISPQueryResult(
                indicator=indicator,
                indicator_type=indicator_type.value if indicator_type else "unknown",
                found=False,
                confidence=0.0,
                events=[],
                last_updated=datetime.now()
            )

    async def query_domain(self, domain: str, use_cache: bool = True) -> MISPQueryResult:
        """Query MISP for a domain."""
        return await self.query_indicator(domain, IndicatorType.DOMAIN, use_cache)

    async def query_url(self, url: str, use_cache: bool = True) -> MISPQueryResult:
        """Query MISP for a URL."""
        return await self.query_indicator(url, IndicatorType.URL, use_cache)

    async def query_ip(self, ip: str, use_cache: bool = True) -> MISPQueryResult:
        """Query MISP for an IP address."""
        return await self.query_indicator(ip, IndicatorType.IP, use_cache)

    async def query_email(self, email: str, use_cache: bool = True) -> MISPQueryResult:
        """Query MISP for an email address."""
        return await self.query_indicator(email, IndicatorType.EMAIL, use_cache)

    async def query_hash(self, hash_value: str, use_cache: bool = True) -> MISPQueryResult:
        """Query MISP for a file hash."""
        return await self.query_indicator(hash_value, IndicatorType.HASH, use_cache)

    async def query_multiple(
        self,
        indicators: List[str],
        use_cache: bool = True
    ) -> List[MISPQueryResult]:
        """
        Query MISP for multiple indicators in parallel.
        
        Args:
            indicators: List of indicators to query
            use_cache: Whether to use cached results
            
        Returns:
            List of MISPQueryResult objects
        """
        tasks = [
            self.query_indicator(indicator, use_cache=use_cache)
            for indicator in indicators
        ]
        return await asyncio.gather(*tasks, return_exceptions=False)

    async def _search_events(
        self,
        indicator: str,
        indicator_type: IndicatorType
    ) -> List[MISPEvent]:
        """
        Search MISP events for a specific indicator.
        
        Args:
            indicator: The indicator value
            indicator_type: Type of indicator
            
        Returns:
            List of MISPEvent objects
        """
        try:
            # Build search URL
            search_url = f"{self.misp_url}/attributes/search"

            # Prepare search parameters
            params = {
                "value": indicator,
                "type": indicator_type.value,
                "returnFormat": "json"
            }

            # Execute search
            response = await self.session.get(search_url, params=params)
            response.raise_for_status()

            data = response.json()

            # Parse response
            events = []
            if "response" in data and isinstance(data["response"], list):
                for item in data["response"]:
                    if "Event" in item:
                        event_data = item["Event"]
                        event = self._parse_event(event_data)
                        events.append(event)

            return events

        except httpx.HTTPError as e:
            logger.error(f"HTTP error querying MISP: {e}")
            return []
        except Exception as e:
            logger.error(f"Error searching MISP events: {e}")
            return []

    def _parse_event(self, event_data: Dict[str, Any]) -> MISPEvent:
        """Parse MISP event data into MISPEvent object."""
        try:
            indicators = []
            if "Attribute" in event_data:
                for attr in event_data["Attribute"]:
                    indicator = MISPIndicator(
                        type=attr.get("type", "unknown"),
                        value=attr.get("value", ""),
                        timestamp=datetime.fromisoformat(
                            attr.get("timestamp", datetime.now().isoformat())
                        ),
                        distribution=int(attr.get("distribution", 0)),
                        threat_level_id=int(attr.get("threat_level_id", 0)),
                        analysis=int(attr.get("analysis", 0)),
                        uuid=attr.get("uuid"),
                        event_id=int(attr.get("event_id", 0)),
                        comment=attr.get("comment"),
                        to_ids=attr.get("to_ids", True)
                    )
                    indicators.append(indicator)

            tags = []
            if "Tag" in event_data:
                tags = [tag.get("name", "") for tag in event_data["Tag"]]

            return MISPEvent(
                event_id=int(event_data.get("id", 0)),
                uuid=event_data.get("uuid", ""),
                timestamp=datetime.fromisoformat(
                    event_data.get("timestamp", datetime.now().isoformat())
                ),
                distribution=int(event_data.get("distribution", 0)),
                threat_level_id=int(event_data.get("threat_level_id", 0)),
                analysis=int(event_data.get("analysis", 0)),
                info=event_data.get("info", ""),
                indicators=indicators,
                tags=tags
            )
        except Exception as e:
            logger.error(f"Error parsing MISP event: {e}")
            return MISPEvent(
                event_id=0,
                uuid="",
                timestamp=datetime.now(),
                distribution=0,
                threat_level_id=0,
                analysis=0,
                info="",
                indicators=[],
                tags=[]
            )

    def _detect_indicator_type(self, indicator: str) -> IndicatorType:
        """Auto-detect indicator type from value."""
        indicator_lower = indicator.lower()

        # Check for URL
        if indicator_lower.startswith(("http://", "https://", "ftp://")):
            return IndicatorType.URL

        # Check for email
        if "@" in indicator and "." in indicator:
            return IndicatorType.EMAIL

        # Check for IP address
        if self._is_ip_address(indicator):
            return IndicatorType.IP

        # Check for hash (MD5, SHA1, SHA256)
        if len(indicator) in [32, 40, 64] and all(c in "0123456789abcdefABCDEF" for c in indicator):
            return IndicatorType.HASH

        # Default to domain
        return IndicatorType.DOMAIN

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

    def _calculate_confidence(self, events: List[MISPEvent]) -> float:
        """
        Calculate confidence score based on MISP events.
        
        Args:
            events: List of MISP events
            
        Returns:
            Confidence score (0-1)
        """
        if not events:
            return 0.0

        # Base confidence on number of events and threat level
        confidence = min(1.0, len(events) * 0.2)

        # Increase confidence based on threat level
        max_threat_level = max(
            (event.threat_level_id for event in events),
            default=0
        )
        confidence += (max_threat_level / 4) * 0.5

        return min(1.0, confidence)

    def clear_cache(self):
        """Clear the query cache."""
        self._cache.clear()
        logger.info("MISP query cache cleared")

    async def close(self):
        """Close the HTTP session."""
        if self.session:
            await self.session.aclose()


# Global instance
_misp_client: Optional[MISPClient] = None


async def get_misp_client(misp_url: str, api_key: str) -> MISPClient:
    """
    Get or create MISP client instance.
    
    Args:
        misp_url: MISP server URL
        api_key: MISP API key
        
    Returns:
        MISPClient instance
    """
    global _misp_client
    if _misp_client is None:
        _misp_client = MISPClient(misp_url, api_key)
    return _misp_client
