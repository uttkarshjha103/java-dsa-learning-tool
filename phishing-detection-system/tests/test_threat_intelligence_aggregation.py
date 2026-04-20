"""Tests for Threat Intelligence Aggregation Logic."""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.threat_intelligence_service import (
    ThreatIntelligenceService,
    ThreatMatch,
    AggregatedThreatResult,
    AggregationStrategy,
    ThreatLevel,
)
from app.services.otx_client import (
    OTXClient,
    OTXIndicator,
    OTXPulse,
    OTXQueryResult,
)
from app.services.misp_client import MISPClient, MISPEvent, MISPIndicator, MISPQueryResult


@pytest.fixture
def misp_client():
    """Create MISP client instance for testing."""
    return MagicMock(spec=MISPClient)


@pytest.fixture
def otx_client():
    """Create OTX client instance for testing."""
    return OTXClient(api_key="test-api-key")


@pytest.fixture
def threat_intel_service(misp_client, otx_client):
    """Create threat intelligence service with both clients."""
    return ThreatIntelligenceService(misp_client=misp_client, otx_client=otx_client)


class TestThreatMatchDeduplication:
    """Tests for threat match deduplication."""

    def test_deduplicate_identical_matches(self, threat_intel_service):
        """Test deduplication of identical matches from same source."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("OTX", "phishing.com", 0.7, "high"),
        ]
        
        deduplicated = threat_intel_service._deduplicate_matches(matches)
        
        assert len(deduplicated) == 1
        assert deduplicated[0]["confidence"] == 0.8  # Keeps highest confidence

    def test_deduplicate_different_sources(self, threat_intel_service):
        """Test that matches from different sources are not deduplicated."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.7, "high"),
        ]
        
        deduplicated = threat_intel_service._deduplicate_matches(matches)
        
        assert len(deduplicated) == 2

    def test_deduplicate_different_threat_levels(self, threat_intel_service):
        """Test that matches with different threat levels are not deduplicated."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("OTX", "phishing.com", 0.7, "medium"),
        ]
        
        deduplicated = threat_intel_service._deduplicate_matches(matches)
        
        assert len(deduplicated) == 2

    def test_deduplicate_empty_list(self, threat_intel_service):
        """Test deduplication of empty list."""
        deduplicated = threat_intel_service._deduplicate_matches([])
        assert len(deduplicated) == 0


class TestConfidenceNormalization:
    """Tests for confidence score normalization."""

    def test_normalize_valid_scores(self, threat_intel_service):
        """Test normalization of valid confidence scores."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.5, "medium"),
        ]
        
        normalized = threat_intel_service._normalize_confidence_scores(matches)
        
        assert all(0 <= m["confidence"] <= 1 for m in normalized)

    def test_normalize_out_of_range_scores(self, threat_intel_service):
        """Test normalization of out-of-range confidence scores."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 1.5, "high"),
            ThreatMatch("MISP", "phishing.com", -0.5, "medium"),
        ]
        
        normalized = threat_intel_service._normalize_confidence_scores(matches)
        
        assert normalized[0]["confidence"] == 1.0
        assert normalized[1]["confidence"] == 0.0

    def test_normalize_boundary_values(self, threat_intel_service):
        """Test normalization of boundary values."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.0, "high"),
            ThreatMatch("MISP", "phishing.com", 1.0, "medium"),
        ]
        
        normalized = threat_intel_service._normalize_confidence_scores(matches)
        
        assert normalized[0]["confidence"] == 0.0
        assert normalized[1]["confidence"] == 1.0


class TestConflictResolution:
    """Tests for conflict resolution between sources."""

    def test_resolve_no_conflict(self, threat_intel_service):
        """Test resolution when sources agree."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.7, "high"),
        ]
        
        resolved = threat_intel_service._resolve_conflicts(matches)
        
        assert len(resolved) == 2
        assert all("conflict" not in m.get("details", {}) for m in resolved)

    def test_resolve_conflict_different_levels(self, threat_intel_service):
        """Test resolution when sources disagree on threat level."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.7, "medium"),
        ]
        
        resolved = threat_intel_service._resolve_conflicts(matches)
        
        assert len(resolved) == 2
        # One should be marked as conflicting
        conflicts = [m for m in resolved if m.get("details", {}).get("conflict")]
        assert len(conflicts) == 1

    def test_resolve_single_match(self, threat_intel_service):
        """Test resolution with single match (no conflict possible)."""
        matches = [ThreatMatch("OTX", "phishing.com", 0.8, "high")]
        
        resolved = threat_intel_service._resolve_conflicts(matches)
        
        assert len(resolved) == 1
        assert "conflict" not in resolved[0].get("details", {})


class TestConfidenceAggregation:
    """Tests for confidence score aggregation."""

    def test_aggregate_confidence_average(self, threat_intel_service):
        """Test average aggregation strategy."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
        ]
        
        confidence = threat_intel_service._calculate_aggregated_confidence(
            matches, AggregationStrategy.AVERAGE
        )
        
        assert confidence == 0.7  # (0.8 + 0.6) / 2

    def test_aggregate_confidence_weighted(self, threat_intel_service):
        """Test weighted aggregation strategy."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
        ]
        
        confidence = threat_intel_service._calculate_aggregated_confidence(
            matches, AggregationStrategy.WEIGHTED
        )
        
        # OTX weight: 0.35, MISP weight: 0.4
        # (0.8 * 0.35 + 0.6 * 0.4) / (0.35 + 0.4)
        expected = (0.8 * 0.35 + 0.6 * 0.4) / (0.35 + 0.4)
        assert abs(confidence - expected) < 0.01

    def test_aggregate_confidence_max(self, threat_intel_service):
        """Test max aggregation strategy."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
        ]
        
        confidence = threat_intel_service._calculate_aggregated_confidence(
            matches, AggregationStrategy.MAX
        )
        
        assert confidence == 0.8

    def test_aggregate_confidence_min(self, threat_intel_service):
        """Test min aggregation strategy."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
        ]
        
        confidence = threat_intel_service._calculate_aggregated_confidence(
            matches, AggregationStrategy.MIN
        )
        
        assert confidence == 0.6

    def test_aggregate_confidence_empty(self, threat_intel_service):
        """Test aggregation with empty matches."""
        confidence = threat_intel_service._calculate_aggregated_confidence(
            [], AggregationStrategy.AVERAGE
        )
        
        assert confidence == 0.0


class TestThreatLevelAggregation:
    """Tests for threat level aggregation."""

    def test_aggregate_threat_level_single(self, threat_intel_service):
        """Test threat level aggregation with single source."""
        matches = [ThreatMatch("OTX", "phishing.com", 0.8, "high")]
        
        level = threat_intel_service._calculate_aggregated_threat_level(matches)
        
        assert level == "high"

    def test_aggregate_threat_level_multiple_same(self, threat_intel_service):
        """Test threat level aggregation when sources agree."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.7, "high"),
        ]
        
        level = threat_intel_service._calculate_aggregated_threat_level(matches)
        
        assert level == "high"

    def test_aggregate_threat_level_multiple_different(self, threat_intel_service):
        """Test threat level aggregation when sources disagree (conservative)."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.7, "medium"),
            ThreatMatch("LOCAL", "phishing.com", 0.6, "low"),
        ]
        
        level = threat_intel_service._calculate_aggregated_threat_level(matches)
        
        # Should take highest level
        assert level == "high"

    def test_aggregate_threat_level_empty(self, threat_intel_service):
        """Test threat level aggregation with empty matches."""
        level = threat_intel_service._calculate_aggregated_threat_level([])
        
        assert level == ThreatLevel.UNKNOWN.value


class TestMatchPrioritization:
    """Tests for match prioritization and sorting."""

    def test_prioritize_by_threat_level(self, threat_intel_service):
        """Test prioritization by threat level."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.5, "low"),
            ThreatMatch("MISP", "phishing.com", 0.5, "high"),
            ThreatMatch("LOCAL", "phishing.com", 0.5, "medium"),
        ]
        
        prioritized = threat_intel_service._prioritize_matches(matches)
        
        assert prioritized[0]["threat_level"] == "high"
        assert prioritized[1]["threat_level"] == "medium"
        assert prioritized[2]["threat_level"] == "low"

    def test_prioritize_by_confidence(self, threat_intel_service):
        """Test prioritization by confidence when threat level is same."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.5, "high"),
            ThreatMatch("MISP", "phishing.com", 0.9, "high"),
            ThreatMatch("LOCAL", "phishing.com", 0.7, "high"),
        ]
        
        prioritized = threat_intel_service._prioritize_matches(matches)
        
        assert prioritized[0]["confidence"] == 0.9
        assert prioritized[1]["confidence"] == 0.7
        assert prioritized[2]["confidence"] == 0.5

    def test_prioritize_by_source_weight(self, threat_intel_service):
        """Test prioritization by source weight when threat level and confidence are same."""
        matches = [
            ThreatMatch("LOCAL", "phishing.com", 0.8, "high"),
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.8, "high"),
        ]
        
        prioritized = threat_intel_service._prioritize_matches(matches)
        
        # MISP has highest weight (0.4), then OTX (0.35), then LOCAL (0.25)
        assert prioritized[0]["source"] == "MISP"
        assert prioritized[1]["source"] == "OTX"
        assert prioritized[2]["source"] == "LOCAL"


class TestAggregationStatistics:
    """Tests for aggregation statistics calculation."""

    def test_calculate_stats_basic(self, threat_intel_service):
        """Test basic aggregation statistics."""
        original = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("OTX", "phishing.com", 0.7, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
        ]
        aggregated = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
        ]
        
        stats = threat_intel_service._calculate_aggregation_stats(original, aggregated)
        
        assert stats["total_matches_before"] == 3
        assert stats["total_matches_after"] == 2
        assert stats["sources_count"] == 2
        assert "OTX" in stats["sources"]
        assert "MISP" in stats["sources"]

    def test_calculate_stats_deduplication_ratio(self, threat_intel_service):
        """Test deduplication ratio calculation."""
        original = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("OTX", "phishing.com", 0.7, "high"),
        ]
        aggregated = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
        ]
        
        stats = threat_intel_service._calculate_aggregation_stats(original, aggregated)
        
        # 1 - (1 / 2) = 0.5
        assert stats["deduplication_ratio"] == 0.5

    def test_calculate_stats_threat_level_distribution(self, threat_intel_service):
        """Test threat level distribution in statistics."""
        original = []
        aggregated = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "medium"),
            ThreatMatch("LOCAL", "phishing.com", 0.4, "low"),
        ]
        
        stats = threat_intel_service._calculate_aggregation_stats(original, aggregated)
        
        assert stats["threat_level_distribution"]["high"] == 1
        assert stats["threat_level_distribution"]["medium"] == 1
        assert stats["threat_level_distribution"]["low"] == 1

    def test_calculate_stats_confidence_stats(self, threat_intel_service):
        """Test confidence statistics."""
        original = []
        aggregated = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.6, "high"),
            ThreatMatch("LOCAL", "phishing.com", 0.4, "high"),
        ]
        
        stats = threat_intel_service._calculate_aggregation_stats(original, aggregated)
        
        assert stats["confidence_stats"]["min"] == 0.4
        assert stats["confidence_stats"]["max"] == 0.8
        assert stats["confidence_stats"]["average"] == 0.6

    def test_calculate_stats_conflicts(self, threat_intel_service):
        """Test conflict detection in statistics."""
        original = []
        match1 = ThreatMatch("OTX", "phishing.com", 0.8, "high")
        match2 = ThreatMatch("MISP", "phishing.com", 0.6, "medium")
        match2["details"]["conflict"] = True
        aggregated = [match1, match2]
        
        stats = threat_intel_service._calculate_aggregation_stats(original, aggregated)
        
        assert stats["conflicts_detected"] == 1


class TestFullAggregation:
    """Tests for full aggregation workflow."""

    def test_aggregate_threat_matches_full_workflow(self, threat_intel_service):
        """Test complete aggregation workflow."""
        matches = [
            ThreatMatch("OTX", "phishing.com", 0.8, "high"),
            ThreatMatch("MISP", "phishing.com", 0.7, "high"),
            ThreatMatch("LOCAL", "phishing.com", 0.6, "medium"),
        ]
        
        result = threat_intel_service._aggregate_threat_matches(
            "phishing.com",
            matches,
            AggregationStrategy.WEIGHTED
        )
        
        assert isinstance(result, AggregatedThreatResult)
        assert result["indicator"] == "phishing.com"
        assert result["aggregated_threat_level"] == "high"
        assert 0 < result["aggregated_confidence"] <= 1
        assert result["is_threat"] is True
        assert "aggregation_stats" in result

    def test_aggregate_threat_matches_empty(self, threat_intel_service):
        """Test aggregation with empty matches."""
        result = threat_intel_service._aggregate_threat_matches(
            "phishing.com",
            [],
            AggregationStrategy.WEIGHTED
        )
        
        assert result["aggregated_confidence"] == 0.0
        assert result["aggregated_threat_level"] == ThreatLevel.UNKNOWN.value
        assert result["is_threat"] is False

    def test_aggregate_threat_matches_single(self, threat_intel_service):
        """Test aggregation with single match."""
        matches = [ThreatMatch("OTX", "phishing.com", 0.8, "high")]
        
        result = threat_intel_service._aggregate_threat_matches(
            "phishing.com",
            matches,
            AggregationStrategy.WEIGHTED
        )
        
        assert abs(result["aggregated_confidence"] - 0.8) < 0.01
        assert result["aggregated_threat_level"] == "high"
        assert result["is_threat"] is True


@pytest.mark.asyncio
async def test_query_indicator_with_aggregation(threat_intel_service):
    """Test query_indicator with aggregation enabled."""
    pulse = OTXPulse(
        pulse_id="test-pulse",
        name="Test Pulse",
        description="Test",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test",
        tags=["phishing"],
        indicators=[]
    )
    
    otx_result = OTXQueryResult(
        indicator="phishing.com",
        indicator_type="domain",
        found=True,
        confidence=0.8,
        pulses=[pulse],
        reputation=5,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_otx:
        with patch.object(threat_intel_service, '_query_misp', new_callable=AsyncMock) as mock_misp:
            mock_otx.return_value = otx_result
            mock_misp.return_value = []
            
            result = await threat_intel_service.query_indicator(
                "phishing.com",
                aggregate=True,
                aggregation_strategy=AggregationStrategy.WEIGHTED
            )
            
            assert isinstance(result, AggregatedThreatResult)
            assert result["indicator"] == "phishing.com"
            assert abs(result["aggregated_confidence"] - 0.8) < 0.01


@pytest.mark.asyncio
async def test_query_indicator_without_aggregation(threat_intel_service):
    """Test query_indicator with aggregation disabled."""
    pulse = OTXPulse(
        pulse_id="test-pulse",
        name="Test Pulse",
        description="Test",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test",
        tags=["phishing"],
        indicators=[]
    )
    
    otx_result = OTXQueryResult(
        indicator="phishing.com",
        indicator_type="domain",
        found=True,
        confidence=0.8,
        pulses=[pulse],
        reputation=5,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_otx:
        with patch.object(threat_intel_service, '_query_misp', new_callable=AsyncMock) as mock_misp:
            mock_otx.return_value = otx_result
            mock_misp.return_value = []
            
            result = await threat_intel_service.query_indicator(
                "phishing.com",
                aggregate=False
            )
            
            assert isinstance(result, list)
            assert len(result) == 1
            assert result[0]["source"] == "OTX"
