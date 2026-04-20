"""Redis connection manager with connection pooling and health checks."""

import asyncio
import logging
from typing import Any, Optional

from redis.asyncio import ConnectionPool, Redis
from redis.exceptions import ConnectionError, RedisError, TimeoutError

logger = logging.getLogger(__name__)


class RedisConnectionManager:
    """Manages Redis connections with connection pooling and health checks."""

    def __init__(
        self,
        url: str,
        max_connections: int = 50,
        socket_timeout: int = 5,
        socket_connect_timeout: int = 5,
        socket_keepalive: bool = True,
        retry_on_timeout: bool = True,
    ):
        """Initialize Redis connection manager.

        Args:
            url: Redis connection URL (e.g., redis://localhost:6379/0)
            max_connections: Maximum number of connections in pool
            socket_timeout: Socket timeout in seconds
            socket_connect_timeout: Connection timeout in seconds
            socket_keepalive: Enable TCP keepalive
            retry_on_timeout: Retry on timeout errors
        """
        self.url = url
        self.max_connections = max_connections
        self.socket_timeout = socket_timeout
        self.socket_connect_timeout = socket_connect_timeout
        self.socket_keepalive = socket_keepalive
        self.retry_on_timeout = retry_on_timeout

        self.connection_pool: Optional[ConnectionPool] = None
        self.client: Optional[Redis] = None
        self._connected = False

    async def connect(self) -> Redis:
        """Connect to Redis with connection pooling.

        Returns:
            Redis client instance

        Raises:
            ConnectionError: If connection fails
        """
        try:
            logger.info(f"Connecting to Redis: {self.url}")

            # Create connection pool
            self.connection_pool = ConnectionPool.from_url(
                self.url,
                max_connections=self.max_connections,
                socket_timeout=self.socket_timeout,
                socket_connect_timeout=self.socket_connect_timeout,
                socket_keepalive=self.socket_keepalive,
                retry_on_timeout=self.retry_on_timeout,
                decode_responses=True,
            )

            # Create Redis client with connection pool
            self.client = Redis(connection_pool=self.connection_pool)

            # Test connection
            await self.client.ping()
            self._connected = True

            logger.info("Successfully connected to Redis")
            return self.client

        except (ConnectionError, TimeoutError, RedisError) as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self._connected = False
            raise ConnectionError(f"Redis connection failed: {e}") from e

    async def disconnect(self) -> None:
        """Disconnect from Redis and close connection pool.

        Raises:
            RuntimeError: If not connected
        """
        if not self._connected or not self.client:
            logger.warning("Redis not connected, skipping disconnect")
            return

        try:
            logger.info("Disconnecting from Redis")
            await self.client.close()
            self._connected = False
            logger.info("Successfully disconnected from Redis")
        except Exception as e:
            logger.error(f"Error disconnecting from Redis: {e}")
            raise

    async def health_check(self) -> bool:
        """Check Redis connection health.

        Returns:
            True if healthy, False otherwise
        """
        if not self._connected or not self.client:
            logger.warning("Redis not connected")
            return False

        try:
            response = await self.client.ping()
            is_healthy = response is True or response == "PONG"
            if is_healthy:
                logger.debug("Redis health check passed")
            else:
                logger.warning(f"Redis health check failed: {response}")
            return is_healthy
        except Exception as e:
            logger.error(f"Redis health check error: {e}")
            return False

    def get_client(self) -> Redis:
        """Get Redis client instance.

        Returns:
            Redis client instance

        Raises:
            RuntimeError: If not connected
        """
        if not self._connected or not self.client:
            raise RuntimeError("Redis not connected")
        return self.client

    async def get_info(self) -> dict:
        """Get Redis server info.

        Returns:
            Dictionary with Redis server information

        Raises:
            RuntimeError: If not connected
        """
        if not self._connected or not self.client:
            raise RuntimeError("Redis not connected")

        try:
            info = await self.client.info()
            return info
        except Exception as e:
            logger.error(f"Error getting Redis info: {e}")
            raise

    async def flush_all(self) -> bool:
        """Flush all Redis databases (use with caution).

        Returns:
            True if successful, False otherwise
        """
        if not self._connected or not self.client:
            logger.warning("Redis not connected")
            return False

        try:
            logger.warning("Flushing all Redis databases")
            await self.client.flushall()
            return True
        except Exception as e:
            logger.error(f"Error flushing Redis: {e}")
            return False

    async def flush_db(self) -> bool:
        """Flush current Redis database.

        Returns:
            True if successful, False otherwise
        """
        if not self._connected or not self.client:
            logger.warning("Redis not connected")
            return False

        try:
            logger.info("Flushing current Redis database")
            await self.client.flushdb()
            return True
        except Exception as e:
            logger.error(f"Error flushing Redis database: {e}")
            return False

    @property
    def is_connected(self) -> bool:
        """Check if connected to Redis.

        Returns:
            True if connected, False otherwise
        """
        return self._connected
