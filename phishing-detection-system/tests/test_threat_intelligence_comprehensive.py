"""
Comprehensive unit tests for Threat Intelligence Service.
Target: >90% code coverage for threat intelligence components.

Tests cover:
- Threat Intelligence Service (aggregation, deduplication, conflict resolution)
- MISP Client
- OTX Client  
- Threat Database Manager
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from app.services.threat_intelligence_service import (
    ThreatIntelligenceService,
    ThreatMatch,
    AggregatedThreatResult,
    ThreatLevel,
    AggregationStrategy
)


class TestThreatIntelligenceService:
    """Comprehensive test suite for Threat Intelligence Service."""

    @pytest.fixture
    def mock_misp_client(self):
        """Create mock MISP client."""
        client = AsyncMock()
        client.query_indicator = AsyncMock(return_value=MagicMock(
            found=True,
            confidence=0.8,
            events=[MagicMock(
                event_id="123",
                uuid="uuid-123",
                info="Phishing campaign",
                tags=["phishing"],
                indicators=["domain1.com"],
                threat_level_id=1
            )]
        ))
        return client

    @pytest.fixture
    def mock_otx_client(self):
        """Create mock OTX client."""
        client = AsyncMock()
        client.query_indicator = AsyncMock(return_value=MagicMock(
            found=True,
            confidence=0.7,
            reputation=-50,
            pulses=[MagicMock(
                pulse_id="pulse-123",
                name="Phishing Pulse",
                description="Phishing domains",
                tags=["phishing", "malware"],
                indicators=["domain1.com"],
                author_name="analyst"
            )]
        ))
        client.get_pulses_by_tag = AsyncMock(return_value=[])
        return client

    @pytest.fixture
    def mock_redis_manager(self):
        """Create mock Redis manager."""
        manager = MagicMock()
        manager.is_connected = True
        client = AsyncMock()
        client.get = AsyncMock(return_value=None)
        client.setex = AsyncMock(return_value=True)
        manager.get_client = MagicMock(return_value=client)
        return manager

    @pytest.fixture
    def service(self, mock_misp_client, mock_otx_client, mock_redis_manager):
        """Create threat intelligence service instance."""
        return ThreatIntelligenceService(
            misp_client=mock_misp_client,
            otx_client=mock_otx_client,
            redis_manager=mock_redis_manager
        )

    @pytest.mark.asyncio
    async def test_query_indicator_all_sources(self, service):
        """Test querying indicator from all sources."""
        result = await service.query_indicator(
            "malicious.com",
            indicator_type="domain",
            include_misp=True,
            include_otx=True,
            include_local=True,
            aggregate=True
        )
        
        assert isinstance(result, AggregatedThreatResult)
        assert result["indicator"] == "malicious.com"
        assert result["aggregated_confidence"] > 0
        assert len(result["matches"]) > 0

    @pytest.mark.asyncio
    async def test_query_indicator_no_aggregation(self, service):
        """Test querying without aggregation."""
        result = await service.query_indicator(
            "malicious.com",
            aggregate=False
        )
        
        assert isinstance(result, list)
        assert all(isinstance(m, ThreatMatch) for m in result)

    @pytest.mark.asyncio
    async def test_query_indicator_misp_only(self, service):
        """Test querying MISP only."""
        result = await service.query_indicator(
            "malicious.com",
            include_misp=True,
            include_otx=False,
            include_local=False,
            aggregate=False
        )
        
        assert isinstance(result, list)
        # Should only have MISP results
        assert all(m["source"] == "MISP" for m in result if result)

    @pytest.mark.asyncio
    async def test_query_indicator_otx_only(self, service):
        """Test querying OTX only."""
        result = await service.query_indicator(
            "malicious.com",
            include_misp=False,
            include_otx=True,
            include_local=False,
            aggregate=False
        )
        
        assert isinstance(result, list)
        # Should only have OTX results
        assert all(m["source"] == "OTX" for m in result if result)

    @pytest.mark.asyncio
    async def test_query_domain(self, service):
        """Test domain-specific query."""
        result = await service.query_domain("malicious.com")
        
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_query_url(self, service):
        """Test URL-specific query."""
        result = await service.query_url("https://malicious.com/phish")
        
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_query_ip(self, service):
        """Test IP-specific query."""
        result = await service.query_ip("192.168.1.1")
        
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_query_email(self, service):
        """Test email-specific query."""
        result = await service.query_email("phishing@evil.com")
        
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_query_hash(self, service):
        """Test hash-specific query."""
        result = await service.query_hash("abc123def456")
        
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_query_multiple_indicators(self, service):
        """Test querying multiple indicators."""
        indicators = ["malicious1.com", "malicious2.com", "malicious3.com"]
        
        results = await service.query_multiple(indicators)
        
        assert isinstance(results, dict)
        assert len(results) == len(indicators)
        assert all(ind in results for ind in indicators)

    @pytest.mark.asyncio
    async def test_store_threat_indicator(self, service):
        """Test storing threat indicator."""
        result = await service.store_threat_indicator(
            indicator="malicious.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.9,
            source="manual",
            details={"reason": "phishing"},
            ttl_hours=24
        )
        
        assert result is True

    @pytest.mark.asyncio
    async def test_store_threat_indicator_no_redis(self):
        """Test storing when Redis is not connected."""
        service = ThreatIntelligenceService(redis_manager=None)
        
        result = await service.store_threat_indicator(
            indicator="malicious.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.9,
            source="manual"
        )
        
        assert result is False

    @pytest.mark.asyncio
    async def test_sync_threat_feeds(self, service):
        """Test threat feed synchronization."""
        result = await service.sync_threat_feeds()
        
        assert isinstance(result, dict)
        assert "timestamp" in result
        assert "sources" in result
        assert "total_indicators" in result

    @pytest.mark.asyncio
    async def test_deduplicate_matches(self, service):
        """Test deduplication of threat matches."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("MISP", "malicious.com", 0.9, "high"),  # Duplicate
            ThreatMatch("OTX", "malicious.com", 0.7, "medium")
        ]
        
        deduplicated = service._deduplicate_matches(matches)
        
        # Should keep highest confidence from MISP
        assert len(deduplicated) == 2
        misp_matches = [m for m in deduplicated if m["source"] == "MISP"]
        assert len(misp_matches) == 1
        assert misp_matches[0]["confidence"] == 0.9

    @pytest.mark.asyncio
    async def test_normalize_confidence_scores(self, service):
        """Test confidence score normalization."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 1.5, "high"),  # Out of range
            ThreatMatch("OTX", "malicious.com", -0.2, "medium"),  # Out of range
            ThreatMatch("LOCAL", "malicious.com", 0.5, "low")  # Valid
        ]
        
        normalized = service._normalize_confidence_scores(matches)
        
        assert all(0 <= m["confidence"] <= 1 for m in normalized)
        assert normalized[0]["confidence"] == 1.0  # Capped at 1
        assert normalized[1]["confidence"] == 0.0  # Floored at 0
        assert normalized[2]["confidence"] == 0.5  # Unchanged

    @pytest.mark.asyncio
    async def test_resolve_conflicts(self, service):
        """Test conflict resolution when sources disagree."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.7, "low"),  # Conflict
            ThreatMatch("LOCAL", "malicious.com", 0.6, "medium")  # Conflict
        ]
        
        resolved = service._resolve_conflicts(matches)
        
        # Should flag conflicts
        assert any(m.get("details", {}).get("conflict") for m in resolved)

    @pytest.mark.asyncio
    async def test_calculate_aggregated_confidence_average(self, service):
        """Test confidence aggregation with AVERAGE strategy."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.6, "medium")
        ]
        
        confidence = service._calculate_aggregated_confidence(
            matches,
            AggregationStrategy.AVERAGE
        )
        
        assert confidence == 0.7  # (0.8 + 0.6) / 2

    @pytest.mark.asyncio
    async def test_calculate_aggregated_confidence_weighted(self, service):
        """Test confidence aggregation with WEIGHTED strategy."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.6, "medium")
        ]
        
        confidence = service._calculate_aggregated_confidence(
            matches,
            AggregationStrategy.WEIGHTED
        )
        
        # Should use source weights
        assert 0 < confidence <= 1

    @pytest.mark.asyncio
    async def test_calculate_aggregated_confidence_max(self, service):
        """Test confidence aggregation with MAX strategy."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.6, "medium")
        ]
        
        confidence = service._calculate_aggregated_confidence(
            matches,
            AggregationStrategy.MAX
        )
        
        assert confidence == 0.8  # Maximum

    @pytest.mark.asyncio
    async def test_calculate_aggregated_confidence_min(self, service):
        """Test confidence aggregation with MIN strategy."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.6, "medium")
        ]
        
        confidence = service._calculate_aggregated_confidence(
            matches,
            AggregationStrategy.MIN
        )
        
        assert confidence == 0.6  # Minimum

    @pytest.mark.asyncio
    async def test_calculate_aggregated_threat_level(self, service):
        """Test threat level aggregation."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.7, "medium"),
            ThreatMatch("LOCAL", "malicious.com", 0.6, "low")
        ]
        
        threat_level = service._calculate_aggregated_threat_level(matches)
        
        # Should take highest threat level
        assert threat_level == "high"

    @pytest.mark.asyncio
    async def test_prioritize_matches(self, service):
        """Test match prioritization."""
        matches = [
            ThreatMatch("LOCAL", "malicious.com", 0.5, "low"),
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("OTX", "malicious.com", 0.7, "medium")
        ]
        
        prioritized = service._prioritize_matches(matches)
        
        # Should be sorted by threat level, then confidence
        assert prioritized[0]["threat_level"] == "high"
        assert prioritized[0]["confidence"] == 0.8

    @pytest.mark.asyncio
    async def test_calculate_aggregation_stats(self, service):
        """Test aggregation statistics calculation."""
        original = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("MISP", "malicious.com", 0.9, "high"),  # Duplicate
            ThreatMatch("OTX", "malicious.com", 0.7, "medium")
        ]
        
        aggregated = [
            ThreatMatch("MISP", "malicious.com", 0.9, "high"),
            ThreatMatch("OTX", "malicious.com", 0.7, "medium")
        ]
        
        stats = service._calculate_aggregation_stats(original, aggregated)
        
        assert stats["total_matches_before"] == 3
        assert stats["total_matches_after"] == 2
        assert stats["deduplication_ratio"] > 0
        assert stats["sources_count"] == 2
        assert "MISP" in stats["sources"]
        assert "OTX" in stats["sources"]

    @pytest.mark.asyncio
    async def test_aggregate_threat_matches_empty(self, service):
        """Test aggregation with empty matches."""
        result = service._aggregate_threat_matches("malicious.com", [])
        
        assert isinstance(result, AggregatedThreatResult)
        assert result["aggregated_confidence"] == 0.0
        assert result["aggregated_threat_level"] == ThreatLevel.UNKNOWN.value
        assert len(result["matches"]) == 0

    @pytest.mark.asyncio
    async def test_aggregate_threat_matches_full_pipeline(self, service):
        """Test full aggregation pipeline."""
        matches = [
            ThreatMatch("MISP", "malicious.com", 0.8, "high"),
            ThreatMatch("MISP", "malicious.com", 0.9, "high"),  # Duplicate
            ThreatMatch("OTX", "malicious.com", 0.7, "medium"),
            ThreatMatch("LOCAL", "malicious.com", 0.6, "low")
        ]
        
        result = service._aggregate_threat_matches(
            "malicious.com",
            matches,
            AggregationStrategy.WEIGHTED
        )
        
        assert isinstance(result, AggregatedThreatResult)
        assert result["indicator"] == "malicious.com"
        assert result["aggregated_confidence"] > 0
        assert result["aggregated_threat_level"] == "high"
        assert len(result["matches"]) < len(matches)  # Deduplicated
        assert "aggregation_stats" in result

    @pytest.mark.asyncio
    async def test_query_local_database_cached(self, service, mock_redis_manager):
        """Test querying local database with cached data."""
        import json
        cached_data = json.dumps({
            "source": "LOCAL",
            "indicator": "cached.com",
            "confidence": 0.8,
            "threat_level": "high"
        })
        
        mock_redis_manager.get_client().get = AsyncMock(return_value=cached_data)
        
        matches = await service._query_local_database("cached.com")
        
        assert len(matches) == 1
        assert matches[0]["source"] == "LOCAL"

    @pytest.mark.asyncio
    async def test_query_local_database_not_connected(self):
        """Test querying local database when not connected."""
        service = ThreatIntelligenceService(redis_manager=None)
        
        matches = await service._query_local_database("test.com")
        
        assert matches == []

    @pytest.mark.asyncio
    async def test_get_threat_level_mapping(self, service):
        """Test threat level ID to string mapping."""
        assert service._get_threat_level(1) == "high"
        assert service._get_threat_level(2) == "medium"
        assert service._get_threat_level(3) == "low"
        assert service._get_threat_level(4) == "undefined"
        assert service._get_threat_level(999) == "unknown"

    @pytest.mark.asyncio
    async def test_map_indicator_type(self, service):
        """Test indicator type mapping."""
        from app.services.misp_client import IndicatorType
        
        assert service._map_indicator_type("domain") == IndicatorType.DOMAIN
        assert service._map_indicator_type("url") == IndicatorType.URL
        assert service._map_indicator_type("ip") == IndicatorType.IP
        assert service._map_indicator_type("email") == IndicatorType.EMAIL
        assert service._map_indicator_type("hash") == IndicatorType.HASH
        assert service._map_indicator_type("unknown") is None
        assert service._map_indicator_type(None) is None

    @pytest.mark.asyncio
    async def test_close_connections(self, service, mock_misp_client, mock_otx_client):
        """Test closing connections."""
        await service.close()
        
        mock_misp_client.close.assert_called_once()
        mock_otx_client.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_threat_match_initialization(self):
        """Test ThreatMatch initialization."""
        match = ThreatMatch(
            source="MISP",
            indicator="malicious.com",
            confidence=0.8,
            threat_level="high",
            details={"key": "value"}
        )
        
        assert match["source"] == "MISP"
        assert match["indicator"] == "malicious.com"
        assert match["confidence"] == 0.8
        assert match["threat_level"] == "high"
        assert match["details"]["key"] == "value"
        assert "timestamp" in match

    @pytest.mark.asyncio
    async def test_aggregated_result_initialization(self):
        """Test AggregatedThreatResult initialization."""
        matches = [ThreatMatch("MISP", "malicious.com", 0.8, "high")]
        
        result = AggregatedThreatResult(
            indicator="malicious.com",
            aggregated_confidence=0.8,
            aggregated_threat_level="high",
            matches=matches,
            aggregation_stats={"sources_count": 1}
        )
        
        assert result["indicator"] == "malicious.com"
        assert result["aggregated_confidence"] == 0.8
        assert result["aggregated_threat_level"] == "high"
        assert len(result["matches"]) == 1
        assert result["is_threat"] is True  # confidence > 0.5
        assert "timestamp" in result

    @pytest.mark.asyncio
    async def test_aggregated_result_not_threat(self):
        """Test AggregatedThreatResult with low confidence."""
        result = AggregatedThreatResult(
            indicator="safe.com",
            aggregated_confidence=0.3,
            aggregated_threat_level="low",
            matches=[],
            aggregation_stats={}
        )
        
        assert result["is_threat"] is False  # confidence <= 0.5

    @pytest.mark.asyncio
    async def test_query_misp_error_handling(self, service, mock_misp_client):
        """Test MISP query error handling."""
        mock_misp_client.query_indicator.side_effect = Exception("MISP error")
        
        matches = await service._query_misp("test.com")
        
        assert matches == []

    @pytest.mark.asyncio
    async def test_query_otx_error_handling(self, service, mock_otx_client):
        """Test OTX query error handling."""
        mock_otx_client.query_indicator.side_effect = Exception("OTX error")
        
        matches = await service._query_otx("test.com")
        
        assert matches == []

    @pytest.mark.asyncio
    async def test_sync_misp_feed(self, service):
        """Test MISP feed synchronization."""
        result = await service._sync_misp_feed()
        
        assert isinstance(result, dict)
        assert "status" in result
        assert "indicators_synced" in result

    @pytest.mark.asyncio
    async def test_sync_otx_feed(self, service, mock_otx_client):
        """Test OTX feed synchronization."""
        # Mock pulse data
        mock_pulse = MagicMock()
        mock_pulse.pulse_id = "pulse-123"
        mock_pulse.name = "Phishing Pulse"
        mock_pulse.tags = ["phishing"]
        mock_pulse.indicators = [
            MagicMock(indicator="malicious.com", type="domain")
        ]
        mock_otx_client.get_pulses_by_tag = AsyncMock(return_value=[mock_pulse])
        
        result = await service._sync_otx_feed()
        
        assert isinstance(result, dict)
        assert result["status"] == "success"
        assert result["indicators_synced"] >= 0
