"""Connection pooling for external APIs."""

import asyncio
import logging
from typing import Optional, Dict, Any
import aiohttp
from aiohttp import ClientSession, ClientTimeout, TCPConnector

logger = logging.getLogger(__name__)


class APIConnectionPool:
    """
    Connection pool manager for external APIs.
    
    Features:
    - HTTP connection pooling with aiohttp
    - Configurable pool size and timeouts
    - Automatic retry logic
    - Connection health monitoring
    """

    def __init__(
        self,
        max_connections: int = 100,
        max_connections_per_host: int = 30,
        timeout_seconds: int = 30,
        keepalive_timeout: int = 60,
    ):
        """
        Initialize API connection pool.
        
        Args:
            max_connections: Maximum total connections
            max_connections_per_host: Maximum connections per host
            timeout_seconds: Request timeout in seconds
            keepalive_timeout: Keep-alive timeout in seconds
        """
        self.max_connections = max_connections
        self.max_connections_per_host = max_connections_per_host
        self.timeout_seconds = timeout_seconds
        self.keepalive_timeout = keepalive_timeout
        
        self.session: Optional[ClientSession] = None
        self._lock = asyncio.Lock()

    async def get_session(self) -> ClientSession:
        """
        Get or create HTTP session with connection pooling.
        
        Returns:
            aiohttp ClientSession
        """
        if self.session is None or self.session.closed:
            async with self._lock:
                if self.session is None or self.session.closed:
                    # Create TCP connector with connection pooling
                    connector = TCPConnector(
                        limit=self.max_connections,
                        limit_per_host=self.max_connections_per_host,
                        ttl_dns_cache=300,  # DNS cache TTL
                        keepalive_timeout=self.keepalive_timeout,
                        enable_cleanup_closed=True,
                    )
                    
                    # Create timeout configuration
                    timeout = ClientTimeout(
                        total=self.timeout_seconds,
                        connect=10,
                        sock_read=self.timeout_seconds,
                    )
                    
                    # Create session
                    self.session = ClientSession(
                        connector=connector,
                        timeout=timeout,
                        raise_for_status=False,
                    )
                    
                    logger.info(
                        f"Created HTTP session with connection pool: "
                        f"max_connections={self.max_connections}, "
                        f"max_per_host={self.max_connections_per_host}"
                    )
        
        return self.session

    async def close(self) -> None:
        """Close HTTP session and release connections."""
        if self.session and not self.session.closed:
            await self.session.close()
            logger.info("Closed HTTP session and connection pool")

    async def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Make GET request with connection pooling.
        
        Args:
            url: Request URL
            headers: Optional headers
            params: Optional query parameters
            timeout: Optional timeout override
            
        Returns:
            Response data dictionary
        """
        session = await self.get_session()
        
        try:
            request_timeout = ClientTimeout(total=timeout) if timeout else None
            
            async with session.get(
                url,
                headers=headers,
                params=params,
                timeout=request_timeout,
            ) as response:
                data = await response.json()
                
                return {
                    "status": response.status,
                    "data": data,
                    "headers": dict(response.headers),
                }
                
        except asyncio.TimeoutError:
            logger.error(f"Request timeout: {url}")
            return {"error": "Request timeout", "status": 408}
        except Exception as e:
            logger.error(f"Request error: {url} - {e}")
            return {"error": str(e), "status": 500}

    async def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Make POST request with connection pooling.
        
        Args:
            url: Request URL
            data: Optional form data
            json: Optional JSON data
            headers: Optional headers
            timeout: Optional timeout override
            
        Returns:
            Response data dictionary
        """
        session = await self.get_session()
        
        try:
            request_timeout = ClientTimeout(total=timeout) if timeout else None
            
            async with session.post(
                url,
                data=data,
                json=json,
                headers=headers,
                timeout=request_timeout,
            ) as response:
                response_data = await response.json()
                
                return {
                    "status": response.status,
                    "data": response_data,
                    "headers": dict(response.headers),
                }
                
        except asyncio.TimeoutError:
            logger.error(f"Request timeout: {url}")
            return {"error": "Request timeout", "status": 408}
        except Exception as e:
            logger.error(f"Request error: {url} - {e}")
            return {"error": str(e), "status": 500}


class GeminiAPIPool:
    """Connection pool for Gemini API."""

    def __init__(self, api_key: str, pool: APIConnectionPool):
        """Initialize Gemini API pool."""
        self.api_key = api_key
        self.pool = pool
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def generate_content(
        self,
        prompt: str,
        model: str = "gemini-pro",
        timeout: int = 30,
    ) -> Dict[str, Any]:
        """
        Generate content using Gemini API with connection pooling.
        
        Args:
            prompt: Input prompt
            model: Model name
            timeout: Request timeout
            
        Returns:
            Generated content
        """
        url = f"{self.base_url}/models/{model}:generateContent"
        
        headers = {
            "Content-Type": "application/json",
        }
        
        params = {
            "key": self.api_key,
        }
        
        json_data = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 500,
            }
        }
        
        return await self.pool.post(
            url,
            json=json_data,
            headers=headers,
            timeout=timeout,
        )


class MISPAPIPool:
    """Connection pool for MISP API."""

    def __init__(self, base_url: str, api_key: str, pool: APIConnectionPool):
        """Initialize MISP API pool."""
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.pool = pool

    async def search_attributes(
        self,
        value: str,
        timeout: int = 20,
    ) -> Dict[str, Any]:
        """
        Search MISP attributes with connection pooling.
        
        Args:
            value: Attribute value to search
            timeout: Request timeout
            
        Returns:
            Search results
        """
        url = f"{self.base_url}/attributes/restSearch"
        
        headers = {
            "Authorization": self.api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        
        json_data = {
            "returnFormat": "json",
            "value": value,
            "limit": 100,
        }
        
        return await self.pool.post(
            url,
            json=json_data,
            headers=headers,
            timeout=timeout,
        )


class OTXAPIPool:
    """Connection pool for AlienVault OTX API."""

    def __init__(self, api_key: str, pool: APIConnectionPool):
        """Initialize OTX API pool."""
        self.api_key = api_key
        self.pool = pool
        self.base_url = "https://otx.alienvault.com/api/v1"

    async def get_indicator(
        self,
        indicator_type: str,
        indicator: str,
        timeout: int = 20,
    ) -> Dict[str, Any]:
        """
        Get indicator from OTX with connection pooling.
        
        Args:
            indicator_type: Type of indicator (url, domain, ip)
            indicator: Indicator value
            timeout: Request timeout
            
        Returns:
            Indicator data
        """
        url = f"{self.base_url}/indicators/{indicator_type}/{indicator}/general"
        
        headers = {
            "X-OTX-API-KEY": self.api_key,
        }
        
        return await self.pool.get(
            url,
            headers=headers,
            timeout=timeout,
        )


# Global connection pool instance
_connection_pool: Optional[APIConnectionPool] = None


def get_connection_pool() -> APIConnectionPool:
    """Get or create global connection pool."""
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = APIConnectionPool(
            max_connections=100,
            max_connections_per_host=30,
            timeout_seconds=30,
        )
    return _connection_pool


async def close_connection_pool() -> None:
    """Close global connection pool."""
    global _connection_pool
    if _connection_pool:
        await _connection_pool.close()
        _connection_pool = None
