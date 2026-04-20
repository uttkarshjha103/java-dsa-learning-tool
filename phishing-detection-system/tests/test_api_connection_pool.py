"""Tests for API connection pool."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.api_connection_pool import APIConnectionPool, GeminiAPIPool, MISPAPIPool, OTXAPIPool


@pytest.mark.asyncio
async def test_connection_pool_creation():
    """Test connection pool creation."""
    pool = APIConnectionPool(
        max_connections=50,
        max_connections_per_host=20,
        timeout_seconds=30,
    )
    
    assert pool.max_connections == 50
    assert pool.max_connections_per_host == 20
    assert pool.timeout_seconds == 30
    assert pool.session is None


@pytest.mark.asyncio
async def test_get_session():
    """Test getting HTTP session."""
    pool = APIConnectionPool()
    
    # Get session
    session = await pool.get_session()
    
    assert session is not None
    assert not session.closed
    
    # Get same session again
    session2 = await pool.get_session()
    assert session2 is session
    
    # Cleanup
    await pool.close()


@pytest.mark.asyncio
async def test_close_session():
    """Test closing HTTP session."""
    pool = APIConnectionPool()
    
    # Create session
    session = await pool.get_session()
    assert not session.closed
    
    # Close pool
    await pool.close()
    assert session.closed


@pytest.mark.asyncio
async def test_get_request():
    """Test GET request with connection pool."""
    pool = APIConnectionPool()
    
    # Mock session
    mock_response = AsyncMock()
    mock_response.status = 200
    mock_response.json = AsyncMock(return_value={"result": "success"})
    mock_response.headers = {"Content-Type": "application/json"}
    mock_response.__aenter__ = AsyncMock(return_value=mock_response)
    mock_response.__aexit__ = AsyncMock(return_value=None)
    
    with patch.object(pool, 'get_session') as mock_get_session:
        mock_session = AsyncMock()
        mock_session.get = MagicMock(return_value=mock_response)
        mock_get_session.return_value = mock_session
        
        # Make request
        result = await pool.get("https://example.com/api")
        
        # Verify
        assert result["status"] == 200
        assert result["data"] == {"result": "success"}


@pytest.mark.asyncio
async def test_post_request():
    """Test POST request with connection pool."""
    pool = APIConnectionPool()
    
    # Mock session
    mock_response = AsyncMock()
    mock_response.status = 201
    mock_response.json = AsyncMock(return_value={"created": True})
    mock_response.headers = {"Content-Type": "application/json"}
    mock_response.__aenter__ = AsyncMock(return_value=mock_response)
    mock_response.__aexit__ = AsyncMock(return_value=None)
    
    with patch.object(pool, 'get_session') as mock_get_session:
        mock_session = AsyncMock()
        mock_session.post = MagicMock(return_value=mock_response)
        mock_get_session.return_value = mock_session
        
        # Make request
        result = await pool.post(
            "https://example.com/api",
            json={"data": "test"}
        )
        
        # Verify
        assert result["status"] == 201
        assert result["data"] == {"created": True}


@pytest.mark.asyncio
async def test_gemini_api_pool():
    """Test Gemini API pool."""
    connection_pool = APIConnectionPool()
    gemini_pool = GeminiAPIPool("test-api-key", connection_pool)
    
    # Mock pool.post
    with patch.object(connection_pool, 'post') as mock_post:
        mock_post.return_value = {
            "status": 200,
            "data": {"candidates": [{"content": {"parts": [{"text": "response"}]}}]}
        }
        
        # Generate content
        result = await gemini_pool.generate_content("test prompt")
        
        # Verify
        assert result["status"] == 200
        mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_misp_api_pool():
    """Test MISP API pool."""
    connection_pool = APIConnectionPool()
    misp_pool = MISPAPIPool("https://misp.example.com", "test-api-key", connection_pool)
    
    # Mock pool.post
    with patch.object(connection_pool, 'post') as mock_post:
        mock_post.return_value = {
            "status": 200,
            "data": {"response": {"Attribute": []}}
        }
        
        # Search attributes
        result = await misp_pool.search_attributes("example.com")
        
        # Verify
        assert result["status"] == 200
        mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_otx_api_pool():
    """Test OTX API pool."""
    connection_pool = APIConnectionPool()
    otx_pool = OTXAPIPool("test-api-key", connection_pool)
    
    # Mock pool.get
    with patch.object(connection_pool, 'get') as mock_get:
        mock_get.return_value = {
            "status": 200,
            "data": {"pulse_info": {"count": 0}}
        }
        
        # Get indicator
        result = await otx_pool.get_indicator("domain", "example.com")
        
        # Verify
        assert result["status"] == 200
        mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_request_timeout():
    """Test request timeout handling."""
    pool = APIConnectionPool(timeout_seconds=1)
    
    # Mock session with timeout
    with patch.object(pool, 'get_session') as mock_get_session:
        mock_session = AsyncMock()
        
        async def timeout_request(*args, **kwargs):
            import asyncio
            raise asyncio.TimeoutError()
        
        mock_response = AsyncMock()
        mock_response.__aenter__ = timeout_request
        mock_session.get = MagicMock(return_value=mock_response)
        mock_get_session.return_value = mock_session
        
        # Make request
        result = await pool.get("https://example.com/api")
        
        # Verify timeout handling
        assert "error" in result
        assert result["status"] == 408
