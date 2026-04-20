"""Configuration module for database and external services."""

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase
from redis.asyncio import Redis

from app.core.redis_manager import RedisConnectionManager

logger = logging.getLogger(__name__)

# Global instances
_mongodb_manager: Optional["MongoDBConnectionManager"] = None  # noqa: F821
_redis_manager: Optional[RedisConnectionManager] = None
_redis_client: Optional[Redis] = None


def set_mongodb_manager(manager: "MongoDBConnectionManager") -> None:  # noqa: F821
    """Set MongoDB connection manager.
    
    Args:
        manager: MongoDBConnectionManager instance
    """
    global _mongodb_manager
    _mongodb_manager = manager


def set_redis_manager(manager: RedisConnectionManager) -> None:
    """Set Redis connection manager.
    
    Args:
        manager: RedisConnectionManager instance
    """
    global _redis_manager
    _redis_manager = manager


async def connect_to_redis(url: str) -> Redis:
    """Connect to Redis using connection manager.
    
    Args:
        url: Redis connection URL
        
    Returns:
        Redis client instance
    """
    global _redis_manager, _redis_client
    
    manager = RedisConnectionManager(url)
    _redis_client = await manager.connect()
    _redis_manager = manager
    
    return _redis_client


async def close_redis_connection() -> None:
    """Close Redis connection."""
    global _redis_manager, _redis_client
    
    if _redis_manager:
        await _redis_manager.disconnect()
        _redis_manager = None
        _redis_client = None


def get_mongodb() -> Optional["MongoDBConnectionManager"]:  # noqa: F821
    """Get MongoDB connection manager.
    
    Returns:
        MongoDBConnectionManager instance or None if not connected
    """
    return _mongodb_manager


def get_mongodb_db() -> AsyncIOMotorDatabase:
    """Get MongoDB database instance.
    
    Returns:
        AsyncIOMotorDatabase instance
        
    Raises:
        RuntimeError: If MongoDB not connected
    """
    if _mongodb_manager is None:
        raise RuntimeError("MongoDB not connected")
    return _mongodb_manager.get_database()


def get_redis() -> Redis:
    """Get Redis client instance.
    
    Returns:
        Redis client instance
        
    Raises:
        RuntimeError: If Redis not connected
    """
    if _redis_client is None:
        raise RuntimeError("Redis not connected")
    return _redis_client


def get_redis_manager() -> RedisConnectionManager:
    """Get Redis connection manager.
    
    Returns:
        RedisConnectionManager instance
        
    Raises:
        RuntimeError: If Redis not connected
    """
    if _redis_manager is None:
        raise RuntimeError("Redis not connected")
    return _redis_manager
