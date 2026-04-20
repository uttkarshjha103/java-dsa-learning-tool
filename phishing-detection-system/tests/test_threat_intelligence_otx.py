"""Tests for Threat Intelligence Service with OTX integration."""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.threat_intelligence_service import (
    ThreatIntelligenceService,
    ThreatMatch,
)
from app.services.otx_client import (
    OTXClient,
    OTXIndicator,
    OTXPulse,
    OTXQueryResult,
)
from app.services.misp_client import MISPClient


@pytest.fixture
def otx_client():
    """Create OTX client instance for testing."""
    return OTXClient(api_key="test-api-key")


@pytest.fixture
def threat_intel_service(otx_client):
    """Create threat intelligence service with OTX client."""
    return ThreatIntelligenceService(otx_client=otx_client)


@pytest.mark.asyncio
async def test_threat_intel_service_initialization(otx_client):
    """Test threat intelligence service initialization."""
    service = ThreatIntelligenceService(otx_client=otx_client)
    assert service.otx_client is not None
    assert service.misp_client is None


@pytest.mark.asyncio
async def test_query_indicator_with_otx(threat_intel_service):
    """Test querying indicator with OTX."""
    pulse = OTXPulse(
        pulse_id="test-pulse",
        name="Test Pulse",
        description="Test Description",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test Author",
        tags=["phishing"],
        indicators=[
            OTXIndicator(
                type="domain",
                value="phishing.com",
                timestamp=datetime.now()
            )
        ]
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
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.return_value = otx_result
        
        matches = await threat_intel_service.query_indicator("phishing.com", include_misp=False, include_local=False, aggregate=False)
        
        assert len(matches) == 1
        assert matches[0]["source"] == "OTX"
        assert matches[0]["indicator"] == "phishing.com"
        assert matches[0]["confidence"] == 0.8


@pytest.mark.asyncio
async def test_query_domain_with_otx(threat_intel_service):
    """Test querying domain with OTX."""
    otx_result = OTXQueryResult(
        indicator="example.com",
        indicator_type="domain",
        found=False,
        confidence=0.0,
        pulses=[],
        reputation=None,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.return_value = otx_result
        
        matches = await threat_intel_service.query_domain("example.com")
        
        assert len(matches) == 0


@pytest.mark.asyncio
async def test_query_url_with_otx(threat_intel_service):
    """Test querying URL with OTX."""
    otx_result = OTXQueryResult(
        indicator="https://malicious.com",
        indicator_type="url",
        found=False,
        confidence=0.0,
        pulses=[],
        reputation=None,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.return_value = otx_result
        
        matches = await threat_intel_service.query_url("https://malicious.com")
        
        assert len(matches) == 0


@pytest.mark.asyncio
async def test_query_ip_with_otx(threat_intel_service):
    """Test querying IP with OTX."""
    otx_result = OTXQueryResult(
        indicator="192.168.1.1",
        indicator_type="IPv4",
        found=False,
        confidence=0.0,
        pulses=[],
        reputation=None,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.return_value = otx_result
        
        matches = await threat_intel_service.query_ip("192.168.1.1")
        
        assert len(matches) == 0


@pytest.mark.asyncio
async def test_query_multiple_indicators_with_otx(threat_intel_service):
    """Test querying multiple indicators with OTX."""
    otx_result = OTXQueryResult(
        indicator="test",
        indicator_type="domain",
        found=False,
        confidence=0.0,
        pulses=[],
        reputation=None,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.return_value = otx_result
        
        indicators = ["example.com", "test.com", "192.168.1.1"]
        results = await threat_intel_service.query_multiple(indicators, include_misp=False, include_local=False)
        
        assert len(results) == 3
        assert all(isinstance(v, list) for v in results.values())


@pytest.mark.asyncio
async def test_query_otx_with_threat_level_detection(threat_intel_service):
    """Test OTX query with threat level detection."""
    pulse_malware = OTXPulse(
        pulse_id="malware-pulse",
        name="Malware Pulse",
        description="Malware",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test",
        tags=["malware", "botnet"],
        indicators=[]
    )
    
    pulse_phishing = OTXPulse(
        pulse_id="phishing-pulse",
        name="Phishing Pulse",
        description="Phishing",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test",
        tags=["phishing"],
        indicators=[]
    )
    
    otx_result_malware = OTXQueryResult(
        indicator="malware.com",
        indicator_type="domain",
        found=True,
        confidence=0.9,
        pulses=[pulse_malware],
        reputation=10,
        last_updated=datetime.now()
    )
    
    otx_result_phishing = OTXQueryResult(
        indicator="phishing.com",
        indicator_type="domain",
        found=True,
        confidence=0.7,
        pulses=[pulse_phishing],
        reputation=5,
        last_updated=datetime.now()
    )
    
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.side_effect = [otx_result_malware, otx_result_phishing]
        
        matches_malware = await threat_intel_service.query_indicator("malware.com", include_misp=False, include_local=False, aggregate=False)
        matches_phishing = await threat_intel_service.query_indicator("phishing.com", include_misp=False, include_local=False, aggregate=False)
        
        assert matches_malware[0]["threat_level"] == "high"
        assert matches_phishing[0]["threat_level"] == "medium"


@pytest.mark.asyncio
async def test_sync_otx_feed(threat_intel_service):
    """Test syncing OTX threat feed."""
    pulses = [
        OTXPulse(
            pulse_id="pulse1",
            name="Pulse 1",
            description="Test",
            created=datetime.now(),
            modified=datetime.now(),
            author_name="Author",
            tags=["phishing"],
            indicators=[
                OTXIndicator(
                    type="domain",
                    value="phishing1.com",
                    timestamp=datetime.now()
                )
            ]
        ),
        OTXPulse(
            pulse_id="pulse2",
            name="Pulse 2",
            description="Test",
            created=datetime.now(),
            modified=datetime.now(),
            author_name="Author",
            tags=["malware"],
            indicators=[
                OTXIndicator(
                    type="domain",
                    value="malware1.com",
                    timestamp=datetime.now()
                ),
                OTXIndicator(
                    type="domain",
                    value="malware2.com",
                    timestamp=datetime.now()
                )
            ]
        )
    ]
    
    with patch.object(threat_intel_service.otx_client, 'get_pulses_by_tag', new_callable=AsyncMock) as mock_get_pulses:
        # Return different pulses for each tag call
        mock_get_pulses.side_effect = [pulses, [], [], []]  # phishing, malware, botnet, ransomware
        
        result = await threat_intel_service.sync_threat_feeds()
        
        assert "OTX" in result["sources"]
        assert result["sources"]["OTX"]["status"] == "success"
        # First call returns 2 pulses with 3 total indicators
        assert result["sources"]["OTX"]["indicators_synced"] == 3


@pytest.mark.asyncio
async def test_sync_otx_feed_error_handling(threat_intel_service):
    """Test OTX feed sync error handling."""
    with patch.object(threat_intel_service.otx_client, 'get_pulses_by_tag', new_callable=AsyncMock) as mock_get_pulses:
        # All tag queries fail
        mock_get_pulses.side_effect = Exception("API Error")
        
        result = await threat_intel_service.sync_threat_feeds()
        
        assert "OTX" in result["sources"]
        # The sync continues even if individual tags fail, so status is still success
        assert result["sources"]["OTX"]["status"] == "success"
        assert result["sources"]["OTX"]["indicators_synced"] == 0


@pytest.mark.asyncio
async def test_query_otx_error_handling(threat_intel_service):
    """Test OTX query error handling."""
    with patch.object(threat_intel_service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.side_effect = Exception("API Error")
        
        matches = await threat_intel_service.query_indicator("example.com", include_misp=False, include_local=False)
        
        assert len(matches) == 0


@pytest.mark.asyncio
async def test_threat_intel_service_close(threat_intel_service):
    """Test closing threat intelligence service."""
    with patch.object(threat_intel_service.otx_client, 'close', new_callable=AsyncMock) as mock_close:
        await threat_intel_service.close()
        mock_close.assert_called_once()


@pytest.mark.asyncio
async def test_query_indicator_aggregates_sources(otx_client):
    """Test that query_indicator aggregates results from multiple sources."""
    misp_client = MagicMock(spec=MISPClient)
    service = ThreatIntelligenceService(misp_client=misp_client, otx_client=otx_client)
    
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
    
    with patch.object(service.otx_client, 'query_indicator', new_callable=AsyncMock) as mock_otx:
        with patch.object(service, '_query_misp', new_callable=AsyncMock) as mock_misp:
            mock_otx.return_value = otx_result
            mock_misp.return_value = []
            
            matches = await service.query_indicator("phishing.com", include_misp=True, include_otx=True, include_local=False, aggregate=False)
            
            assert len(matches) == 1
            assert matches[0]["source"] == "OTX"
