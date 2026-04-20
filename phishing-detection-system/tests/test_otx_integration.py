"""Tests for OTX (AlienVault Open Threat Exchange) integration."""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.otx_client import (
    OTXClient,
    OTXIndicatorType,
    OTXIndicator,
    OTXPulse,
    OTXQueryResult,
)


@pytest.fixture
def otx_client():
    """Create OTX client instance for testing."""
    return OTXClient(api_key="test-api-key")


@pytest.mark.asyncio
async def test_otx_client_initialization():
    """Test OTX client initialization."""
    client = OTXClient(api_key="test-key")
    assert client.api_key == "test-key"
    assert client.base_url == "https://otx.alienvault.com/api/v1"
    assert client.timeout == 30


@pytest.mark.asyncio
async def test_otx_client_context_manager(otx_client):
    """Test OTX client as async context manager."""
    async with otx_client as client:
        assert client.session is not None


@pytest.mark.asyncio
async def test_detect_indicator_type_domain(otx_client):
    """Test indicator type detection for domain."""
    indicator_type = otx_client._detect_indicator_type("example.com")
    assert indicator_type == OTXIndicatorType.DOMAIN


@pytest.mark.asyncio
async def test_detect_indicator_type_url(otx_client):
    """Test indicator type detection for URL."""
    indicator_type = otx_client._detect_indicator_type("https://example.com/path")
    assert indicator_type == OTXIndicatorType.URL


@pytest.mark.asyncio
async def test_detect_indicator_type_email(otx_client):
    """Test indicator type detection for email."""
    indicator_type = otx_client._detect_indicator_type("user@example.com")
    assert indicator_type == OTXIndicatorType.EMAIL


@pytest.mark.asyncio
async def test_detect_indicator_type_ip(otx_client):
    """Test indicator type detection for IP address."""
    indicator_type = otx_client._detect_indicator_type("192.168.1.1")
    assert indicator_type == OTXIndicatorType.IP


@pytest.mark.asyncio
async def test_detect_indicator_type_hash(otx_client):
    """Test indicator type detection for hash."""
    # MD5 hash
    indicator_type = otx_client._detect_indicator_type("5d41402abc4b2a76b9719d911017c592")
    assert indicator_type == OTXIndicatorType.HASH


@pytest.mark.asyncio
async def test_is_ip_address_valid(otx_client):
    """Test IP address validation."""
    assert OTXClient._is_ip_address("192.168.1.1") is True
    assert OTXClient._is_ip_address("10.0.0.1") is True
    assert OTXClient._is_ip_address("255.255.255.255") is True


@pytest.mark.asyncio
async def test_is_ip_address_invalid(otx_client):
    """Test IP address validation with invalid addresses."""
    assert OTXClient._is_ip_address("256.1.1.1") is False
    assert OTXClient._is_ip_address("example.com") is False
    assert OTXClient._is_ip_address("192.168.1") is False


@pytest.mark.asyncio
async def test_calculate_confidence_no_pulses(otx_client):
    """Test confidence calculation with no pulses."""
    confidence = otx_client._calculate_confidence([])
    assert confidence == 0.0


@pytest.mark.asyncio
async def test_calculate_confidence_with_pulses(otx_client):
    """Test confidence calculation with pulses."""
    pulse1 = OTXPulse(
        pulse_id="1",
        name="Test Pulse 1",
        description="Test",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test Author",
        tags=["malware"],
        indicators=[
            OTXIndicator(
                type="domain",
                value="malware.com",
                timestamp=datetime.now()
            )
        ]
    )
    pulse2 = OTXPulse(
        pulse_id="2",
        name="Test Pulse 2",
        description="Test",
        created=datetime.now(),
        modified=datetime.now(),
        author_name="Test Author",
        tags=["phishing"],
        indicators=[]
    )
    
    confidence = otx_client._calculate_confidence([pulse1, pulse2])
    assert 0.0 < confidence <= 1.0


@pytest.mark.asyncio
async def test_parse_pulse_valid_data(otx_client):
    """Test parsing valid OTX pulse data."""
    pulse_data = {
        "id": "test-pulse-id",
        "name": "Test Pulse",
        "description": "Test Description",
        "created": datetime.now().isoformat(),
        "modified": datetime.now().isoformat(),
        "author_name": "Test Author",
        "tags": ["malware", "phishing"],
        "indicators": [
            {
                "type": "domain",
                "indicator": "malware.com",
                "created": datetime.now().isoformat(),
                "reputation": 5
            }
        ],
        "revision": 1,
        "public": True
    }
    
    pulse = otx_client._parse_pulse(pulse_data)
    assert pulse.pulse_id == "test-pulse-id"
    assert pulse.name == "Test Pulse"
    assert len(pulse.indicators) == 1
    assert pulse.indicators[0].value == "malware.com"


@pytest.mark.asyncio
async def test_parse_pulse_empty_data(otx_client):
    """Test parsing empty OTX pulse data."""
    pulse_data = {}
    
    pulse = otx_client._parse_pulse(pulse_data)
    assert pulse.pulse_id == ""
    assert pulse.name == ""
    assert len(pulse.indicators) == 0


@pytest.mark.asyncio
async def test_clear_cache(otx_client):
    """Test cache clearing."""
    # Add something to cache
    otx_client._cache["test"] = (MagicMock(), datetime.now())
    assert len(otx_client._cache) > 0
    
    # Clear cache
    otx_client.clear_cache()
    assert len(otx_client._cache) == 0


@pytest.mark.asyncio
async def test_query_domain(otx_client):
    """Test querying domain indicator."""
    with patch.object(otx_client, '_search_pulses', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = ([], None)
        
        result = await otx_client.query_domain("example.com")
        
        assert result.indicator == "example.com"
        assert result.indicator_type == "domain"
        assert result.found is False


@pytest.mark.asyncio
async def test_query_url(otx_client):
    """Test querying URL indicator."""
    with patch.object(otx_client, '_search_pulses', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = ([], None)
        
        result = await otx_client.query_url("https://example.com")
        
        assert result.indicator == "https://example.com"
        assert result.indicator_type == "url"


@pytest.mark.asyncio
async def test_query_ip(otx_client):
    """Test querying IP indicator."""
    with patch.object(otx_client, '_search_pulses', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = ([], None)
        
        result = await otx_client.query_ip("192.168.1.1")
        
        assert result.indicator == "192.168.1.1"
        assert result.indicator_type == "IPv4"


@pytest.mark.asyncio
async def test_query_multiple_indicators(otx_client):
    """Test querying multiple indicators."""
    with patch.object(otx_client, 'query_indicator', new_callable=AsyncMock) as mock_query:
        mock_query.return_value = OTXQueryResult(
            indicator="test",
            indicator_type="domain",
            found=False,
            confidence=0.0,
            pulses=[],
            reputation=None,
            last_updated=datetime.now()
        )
        
        indicators = ["example.com", "test.com", "192.168.1.1"]
        results = await otx_client.query_multiple(indicators)
        
        assert len(results) == 3
        assert all(isinstance(r, OTXQueryResult) for r in results)


@pytest.mark.asyncio
async def test_query_indicator_with_cache(otx_client):
    """Test query indicator with caching."""
    # First query
    with patch.object(otx_client, '_search_pulses', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = ([], None)
        
        result1 = await otx_client.query_indicator("example.com", use_cache=True)
        assert mock_search.call_count == 1
        
        # Second query should use cache
        result2 = await otx_client.query_indicator("example.com", use_cache=True)
        assert mock_search.call_count == 1  # Should not increase
        
        assert result1.indicator == result2.indicator


@pytest.mark.asyncio
async def test_query_indicator_without_cache(otx_client):
    """Test query indicator without caching."""
    with patch.object(otx_client, '_search_pulses', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = ([], None)
        
        result1 = await otx_client.query_indicator("example.com", use_cache=False)
        assert mock_search.call_count == 1
        
        result2 = await otx_client.query_indicator("example.com", use_cache=False)
        assert mock_search.call_count == 2  # Should increase


@pytest.mark.asyncio
async def test_close_session(otx_client):
    """Test closing OTX client session."""
    async with otx_client as client:
        assert client.session is not None
    
    # Session should be closed after context exit
    assert otx_client.session is None or otx_client.session.is_closed


@pytest.mark.asyncio
async def test_query_indicator_error_handling(otx_client):
    """Test error handling in query_indicator."""
    with patch.object(otx_client, '_search_pulses', new_callable=AsyncMock) as mock_search:
        mock_search.side_effect = Exception("API Error")
        
        result = await otx_client.query_indicator("example.com")
        
        assert result.found is False
        assert result.confidence == 0.0
        assert len(result.pulses) == 0
