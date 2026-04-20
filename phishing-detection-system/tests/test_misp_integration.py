"""Tests for MISP API integration and threat intelligence service."""

import pytest
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.misp_client import (
    MISPClient, MISPIndicator, MISPEvent, MISPQueryResult, IndicatorType
)
from app.services.threat_intelligence_service import (
    ThreatIntelligenceService, ThreatMatch
)


class TestMISPClient:
    """Tests for MISP client."""

    @pytest.fixture
    def misp_client(self):
        """Create MISP client instance."""
        return MISPClient(
            misp_url="https://misp.example.com",
            api_key="test-api-key",
            timeout=30
        )

    @pytest.mark.asyncio
    async def test_misp_client_initialization(self, misp_client):
        """Test MISP client initialization."""
        assert misp_client.misp_url == "https://misp.example.com"
        assert misp_client.api_key == "test-api-key"
        assert misp_client.timeout == 30
        assert misp_client._cache == {}

    @pytest.mark.asyncio
    async def test_detect_indicator_type_domain(self, misp_client):
        """Test domain indicator type detection."""
        result = misp_client._detect_indicator_type("example.com")
        assert result == IndicatorType.DOMAIN

    @pytest.mark.asyncio
    async def test_detect_indicator_type_url(self, misp_client):
        """Test URL indicator type detection."""
        result = misp_client._detect_indicator_type("https://example.com/path")
        assert result == IndicatorType.URL

    @pytest.mark.asyncio
    async def test_detect_indicator_type_email(self, misp_client):
        """Test email indicator type detection."""
        result = misp_client._detect_indicator_type("user@example.com")
        assert result == IndicatorType.EMAIL

    @pytest.mark.asyncio
    async def test_detect_indicator_type_ip(self, misp_client):
        """Test IP address indicator type detection."""
        result = misp_client._detect_indicator_type("192.168.1.1")
        assert result == IndicatorType.IP

    @pytest.mark.asyncio
    async def test_detect_indicator_type_hash_md5(self, misp_client):
        """Test MD5 hash indicator type detection."""
        result = misp_client._detect_indicator_type("5d41402abc4b2a76b9719d911017c592")
        assert result == IndicatorType.HASH

    @pytest.mark.asyncio
    async def test_detect_indicator_type_hash_sha256(self, misp_client):
        """Test SHA256 hash indicator type detection."""
        result = misp_client._detect_indicator_type(
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        )
        assert result == IndicatorType.HASH

    @pytest.mark.asyncio
    async def test_is_ip_address_valid(self, misp_client):
        """Test valid IP address detection."""
        assert misp_client._is_ip_address("192.168.1.1") is True
        assert misp_client._is_ip_address("10.0.0.1") is True
        assert misp_client._is_ip_address("255.255.255.255") is True

    @pytest.mark.asyncio
    async def test_is_ip_address_invalid(self, misp_client):
        """Test invalid IP address detection."""
        assert misp_client._is_ip_address("256.1.1.1") is False
        assert misp_client._is_ip_address("example.com") is False
        assert misp_client._is_ip_address("192.168.1") is False

    @pytest.mark.asyncio
    async def test_calculate_confidence_no_events(self, misp_client):
        """Test confidence calculation with no events."""
        confidence = misp_client._calculate_confidence([])
        assert confidence == 0.0

    @pytest.mark.asyncio
    async def test_calculate_confidence_single_event(self, misp_client):
        """Test confidence calculation with single event."""
        event = MISPEvent(
            event_id=1,
            uuid="test-uuid",
            timestamp=datetime.now(),
            distribution=0,
            threat_level_id=1,
            analysis=0,
            info="Test event"
        )
        confidence = misp_client._calculate_confidence([event])
        assert 0.0 < confidence <= 1.0

    @pytest.mark.asyncio
    async def test_calculate_confidence_multiple_events(self, misp_client):
        """Test confidence calculation with multiple events."""
        events = [
            MISPEvent(
                event_id=i,
                uuid=f"uuid-{i}",
                timestamp=datetime.now(),
                distribution=0,
                threat_level_id=1,
                analysis=0,
                info=f"Event {i}"
            )
            for i in range(3)
        ]
        confidence = misp_client._calculate_confidence(events)
        assert 0.0 < confidence <= 1.0

    @pytest.mark.asyncio
    async def test_parse_event_valid(self, misp_client):
        """Test parsing valid MISP event."""
        event_data = {
            "id": "123",
            "uuid": "test-uuid",
            "timestamp": datetime.now().isoformat(),
            "distribution": "0",
            "threat_level_id": "1",
            "analysis": "0",
            "info": "Test event",
            "Attribute": [
                {
                    "type": "domain",
                    "value": "example.com",
                    "timestamp": datetime.now().isoformat(),
                    "distribution": "0",
                    "threat_level_id": "1",
                    "analysis": "0",
                    "to_ids": True
                }
            ],
            "Tag": [
                {"name": "phishing"},
                {"name": "malware"}
            ]
        }

        event = misp_client._parse_event(event_data)
        assert event.event_id == 123
        assert event.uuid == "test-uuid"
        assert event.info == "Test event"
        assert len(event.indicators) == 1
        assert len(event.tags) == 2

    @pytest.mark.asyncio
    async def test_parse_event_empty(self, misp_client):
        """Test parsing empty MISP event."""
        event_data = {}
        event = misp_client._parse_event(event_data)
        assert event.event_id == 0
        assert event.uuid == ""
        assert len(event.indicators) == 0

    @pytest.mark.asyncio
    async def test_query_indicator_cache_hit(self, misp_client):
        """Test query indicator with cache hit."""
        # Pre-populate cache
        cached_result = MISPQueryResult(
            indicator="example.com",
            indicator_type="domain",
            found=True,
            confidence=0.8,
            events=[],
            last_updated=datetime.now()
        )
        misp_client._cache["example.com"] = (cached_result, datetime.now())

        # Query should return cached result
        result = await misp_client.query_indicator("example.com", use_cache=True)
        assert result.indicator == "example.com"
        assert result.confidence == 0.8

    @pytest.mark.asyncio
    async def test_query_indicator_cache_expired(self, misp_client):
        """Test query indicator with expired cache."""
        # Pre-populate cache with old timestamp
        cached_result = MISPQueryResult(
            indicator="example.com",
            indicator_type="domain",
            found=True,
            confidence=0.8,
            events=[],
            last_updated=datetime.now()
        )
        old_timestamp = datetime.now() - timedelta(days=2)
        misp_client._cache["example.com"] = (cached_result, old_timestamp)

        # Mock the session
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        # Query should bypass cache and make new request
        result = await misp_client.query_indicator("example.com", use_cache=True)
        assert result.indicator == "example.com"

    @pytest.mark.asyncio
    async def test_query_domain(self, misp_client):
        """Test query domain method."""
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        result = await misp_client.query_domain("example.com")
        assert result.indicator == "example.com"
        assert result.indicator_type == "domain"

    @pytest.mark.asyncio
    async def test_query_url(self, misp_client):
        """Test query URL method."""
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        result = await misp_client.query_url("https://example.com/phishing")
        assert result.indicator == "https://example.com/phishing"
        assert result.indicator_type == "url"

    @pytest.mark.asyncio
    async def test_query_ip(self, misp_client):
        """Test query IP method."""
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        result = await misp_client.query_ip("192.168.1.1")
        assert result.indicator == "192.168.1.1"
        assert result.indicator_type == "ip-dst"

    @pytest.mark.asyncio
    async def test_query_email(self, misp_client):
        """Test query email method."""
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        result = await misp_client.query_email("attacker@example.com")
        assert result.indicator == "attacker@example.com"
        assert result.indicator_type == "email-src"

    @pytest.mark.asyncio
    async def test_query_hash(self, misp_client):
        """Test query hash method."""
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        result = await misp_client.query_hash("5d41402abc4b2a76b9719d911017c592")
        assert result.indicator == "5d41402abc4b2a76b9719d911017c592"
        assert result.indicator_type == "md5"

    @pytest.mark.asyncio
    async def test_query_multiple(self, misp_client):
        """Test query multiple indicators."""
        misp_client.session = AsyncMock()
        misp_client.session.get = AsyncMock(return_value=MagicMock(
            json=lambda: {"response": []},
            raise_for_status=lambda: None
        ))

        indicators = ["example.com", "192.168.1.1", "user@example.com"]
        results = await misp_client.query_multiple(indicators)
        assert len(results) == 3
        assert all(isinstance(r, MISPQueryResult) for r in results)

    @pytest.mark.asyncio
    async def test_clear_cache(self, misp_client):
        """Test cache clearing."""
        # Add item to cache
        cached_result = MISPQueryResult(
            indicator="example.com",
            indicator_type="domain",
            found=True,
            confidence=0.8,
            events=[],
            last_updated=datetime.now()
        )
        misp_client._cache["example.com"] = (cached_result, datetime.now())
        assert len(misp_client._cache) > 0

        # Clear cache
        misp_client.clear_cache()
        assert len(misp_client._cache) == 0


class TestThreatIntelligenceService:
    """Tests for threat intelligence service."""

    @pytest.fixture
    def threat_intel_service(self):
        """Create threat intelligence service instance."""
        return ThreatIntelligenceService(misp_client=None)

    @pytest.mark.asyncio
    async def test_threat_match_creation(self):
        """Test ThreatMatch object creation."""
        match = ThreatMatch(
            source="MISP",
            indicator="example.com",
            confidence=0.8,
            threat_level="high",
            details={"event_id": 123}
        )
        assert match["source"] == "MISP"
        assert match["indicator"] == "example.com"
        assert match["confidence"] == 0.8
        assert match["threat_level"] == "high"
        assert "timestamp" in match

    @pytest.mark.asyncio
    async def test_map_indicator_type_domain(self, threat_intel_service):
        """Test indicator type mapping for domain."""
        result = threat_intel_service._map_indicator_type("domain")
        assert result == IndicatorType.DOMAIN

    @pytest.mark.asyncio
    async def test_map_indicator_type_url(self, threat_intel_service):
        """Test indicator type mapping for URL."""
        result = threat_intel_service._map_indicator_type("url")
        assert result == IndicatorType.URL

    @pytest.mark.asyncio
    async def test_map_indicator_type_ip(self, threat_intel_service):
        """Test indicator type mapping for IP."""
        result = threat_intel_service._map_indicator_type("ip")
        assert result == IndicatorType.IP

    @pytest.mark.asyncio
    async def test_map_indicator_type_email(self, threat_intel_service):
        """Test indicator type mapping for email."""
        result = threat_intel_service._map_indicator_type("email")
        assert result == IndicatorType.EMAIL

    @pytest.mark.asyncio
    async def test_map_indicator_type_hash(self, threat_intel_service):
        """Test indicator type mapping for hash."""
        result = threat_intel_service._map_indicator_type("hash")
        assert result == IndicatorType.HASH

    @pytest.mark.asyncio
    async def test_map_indicator_type_none(self, threat_intel_service):
        """Test indicator type mapping for None."""
        result = threat_intel_service._map_indicator_type(None)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_threat_level_high(self, threat_intel_service):
        """Test threat level mapping for high."""
        result = threat_intel_service._get_threat_level(1)
        assert result == "high"

    @pytest.mark.asyncio
    async def test_get_threat_level_medium(self, threat_intel_service):
        """Test threat level mapping for medium."""
        result = threat_intel_service._get_threat_level(2)
        assert result == "medium"

    @pytest.mark.asyncio
    async def test_get_threat_level_low(self, threat_intel_service):
        """Test threat level mapping for low."""
        result = threat_intel_service._get_threat_level(3)
        assert result == "low"

    @pytest.mark.asyncio
    async def test_get_threat_level_undefined(self, threat_intel_service):
        """Test threat level mapping for undefined."""
        result = threat_intel_service._get_threat_level(4)
        assert result == "undefined"

    @pytest.mark.asyncio
    async def test_get_threat_level_unknown(self, threat_intel_service):
        """Test threat level mapping for unknown."""
        result = threat_intel_service._get_threat_level(99)
        assert result == "unknown"

    @pytest.mark.asyncio
    async def test_query_indicator_no_sources(self, threat_intel_service):
        """Test query indicator with no sources enabled."""
        matches = await threat_intel_service.query_indicator(
            "example.com",
            include_misp=False,
            include_local=False
        )
        assert matches == []

    @pytest.mark.asyncio
    async def test_query_domain(self, threat_intel_service):
        """Test query domain method."""
        matches = await threat_intel_service.query_domain("example.com")
        assert isinstance(matches, list)

    @pytest.mark.asyncio
    async def test_query_url(self, threat_intel_service):
        """Test query URL method."""
        matches = await threat_intel_service.query_url("https://example.com/phishing")
        assert isinstance(matches, list)

    @pytest.mark.asyncio
    async def test_query_ip(self, threat_intel_service):
        """Test query IP method."""
        matches = await threat_intel_service.query_ip("192.168.1.1")
        assert isinstance(matches, list)

    @pytest.mark.asyncio
    async def test_query_email(self, threat_intel_service):
        """Test query email method."""
        matches = await threat_intel_service.query_email("attacker@example.com")
        assert isinstance(matches, list)

    @pytest.mark.asyncio
    async def test_query_hash(self, threat_intel_service):
        """Test query hash method."""
        matches = await threat_intel_service.query_hash("5d41402abc4b2a76b9719d911017c592")
        assert isinstance(matches, list)

    @pytest.mark.asyncio
    async def test_query_multiple(self, threat_intel_service):
        """Test query multiple indicators."""
        indicators = ["example.com", "192.168.1.1", "user@example.com"]
        results = await threat_intel_service.query_multiple(indicators)
        assert isinstance(results, dict)
        assert len(results) == 3
        assert all(isinstance(v, list) for v in results.values())

    @pytest.mark.asyncio
    async def test_sync_threat_feeds(self, threat_intel_service):
        """Test threat feed synchronization."""
        result = await threat_intel_service.sync_threat_feeds()
        assert "timestamp" in result
        assert "sources" in result
        assert "total_indicators" in result
        assert "errors" in result


class TestMISPIntegration:
    """Integration tests for MISP."""

    @pytest.mark.asyncio
    async def test_misp_client_context_manager(self):
        """Test MISP client as context manager."""
        async with MISPClient(
            misp_url="https://misp.example.com",
            api_key="test-key"
        ) as client:
            assert client.session is not None

    @pytest.mark.asyncio
    async def test_threat_intelligence_service_with_misp(self):
        """Test threat intelligence service with MISP client."""
        misp_client = MISPClient(
            misp_url="https://misp.example.com",
            api_key="test-key"
        )
        service = ThreatIntelligenceService(misp_client=misp_client)
        assert service.misp_client is not None
