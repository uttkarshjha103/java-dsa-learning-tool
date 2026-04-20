"""Tests for database module."""

import pytest
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.core.database import MongoDBConnectionManager
from app.core.migrations import DatabaseInitializer, MigrationManager


@pytest.fixture
async def db_manager():
    """Create database manager for testing."""
    manager = MongoDBConnectionManager(
        url="mongodb://localhost:27017",
        db_name="phishing_detection_test",
    )
    
    try:
        db = await manager.connect()
        yield manager, db
    finally:
        # Clean up test database
        if manager.client:
            await manager.client.drop_database("phishing_detection_test")
            await manager.disconnect()


@pytest.mark.asyncio
async def test_mongodb_connection(db_manager):
    """Test MongoDB connection."""
    manager, db = db_manager
    
    assert manager.client is not None
    assert manager.db is not None
    assert isinstance(db, AsyncIOMotorDatabase)


@pytest.mark.asyncio
async def test_health_check(db_manager):
    """Test database health check."""
    manager, _ = db_manager
    
    is_healthy = await manager.health_check()
    assert is_healthy is True


@pytest.mark.asyncio
async def test_collections_created(db_manager):
    """Test that all collections are created."""
    _, db = db_manager
    
    collections = await db.list_collection_names()
    
    expected_collections = [
        "url_analyses",
        "email_analyses",
        "domain_reputation",
        "user_feedback",
        "threat_indicators",
        "phishing_campaigns",
        "analysis_cache",
    ]
    
    for collection in expected_collections:
        assert collection in collections


@pytest.mark.asyncio
async def test_url_analyses_indexes(db_manager):
    """Test url_analyses collection indexes."""
    _, db = db_manager
    
    collection = db["url_analyses"]
    indexes = await collection.list_indexes().to_list(None)
    index_names = [idx["name"] for idx in indexes]
    
    expected_indexes = [
        "_id_",
        "idx_url",
        "idx_domain",
        "idx_is_phishing",
        "idx_timestamp",
        "idx_risk_score",
        "idx_url_timestamp",
        "idx_domain_timestamp",
    ]
    
    for idx in expected_indexes:
        assert idx in index_names


@pytest.mark.asyncio
async def test_email_analyses_indexes(db_manager):
    """Test email_analyses collection indexes."""
    _, db = db_manager
    
    collection = db["email_analyses"]
    indexes = await collection.list_indexes().to_list(None)
    index_names = [idx["name"] for idx in indexes]
    
    expected_indexes = [
        "_id_",
        "idx_message_id",
        "idx_sender",
        "idx_sender_domain",
        "idx_is_phishing",
        "idx_timestamp",
        "idx_sender_timestamp",
        "idx_sender_domain_timestamp",
    ]
    
    for idx in expected_indexes:
        assert idx in index_names


@pytest.mark.asyncio
async def test_domain_reputation_ttl_index(db_manager):
    """Test domain_reputation TTL index."""
    _, db = db_manager
    
    collection = db["domain_reputation"]
    indexes = await collection.list_indexes().to_list(None)
    
    ttl_index = next((idx for idx in indexes if idx["name"] == "idx_ttl"), None)
    assert ttl_index is not None
    assert ttl_index.get("expireAfterSeconds") == 86400


@pytest.mark.asyncio
async def test_threat_indicators_ttl_index(db_manager):
    """Test threat_indicators TTL index."""
    _, db = db_manager
    
    collection = db["threat_indicators"]
    indexes = await collection.list_indexes().to_list(None)
    
    ttl_index = next((idx for idx in indexes if idx["name"] == "idx_ttl"), None)
    assert ttl_index is not None
    assert ttl_index.get("expireAfterSeconds") == 2592000


@pytest.mark.asyncio
async def test_analysis_cache_ttl_index(db_manager):
    """Test analysis_cache TTL index."""
    _, db = db_manager
    
    collection = db["analysis_cache"]
    indexes = await collection.list_indexes().to_list(None)
    
    ttl_index = next((idx for idx in indexes if idx["name"] == "idx_ttl"), None)
    assert ttl_index is not None
    assert ttl_index.get("expireAfterSeconds") == 86400


@pytest.mark.asyncio
async def test_url_analyses_unique_index(db_manager):
    """Test url_analyses unique index on URL."""
    _, db = db_manager
    
    collection = db["url_analyses"]
    
    # Insert first document
    await collection.insert_one({
        "url": "https://example.com",
        "domain": "example.com",
        "is_phishing": False,
        "confidence": 0.95,
        "risk_score": 5.0,
        "analysis_time_ms": 45,
    })
    
    # Try to insert duplicate URL
    with pytest.raises(DuplicateKeyError):
        await collection.insert_one({
            "url": "https://example.com",
            "domain": "example.com",
            "is_phishing": True,
            "confidence": 0.90,
            "risk_score": 50.0,
            "analysis_time_ms": 40,
        })


@pytest.mark.asyncio
async def test_email_analyses_unique_index(db_manager):
    """Test email_analyses unique index on message_id."""
    _, db = db_manager
    
    collection = db["email_analyses"]
    
    # Insert first document
    await collection.insert_one({
        "message_id": "msg-123",
        "sender": "sender@example.com",
        "sender_domain": "example.com",
        "is_phishing": False,
        "confidence": 0.95,
        "analysis_time_ms": 120,
    })
    
    # Try to insert duplicate message_id
    with pytest.raises(DuplicateKeyError):
        await collection.insert_one({
            "message_id": "msg-123",
            "sender": "sender@example.com",
            "sender_domain": "example.com",
            "is_phishing": True,
            "confidence": 0.90,
            "analysis_time_ms": 100,
        })


@pytest.mark.asyncio
async def test_user_feedback_unique_index(db_manager):
    """Test user_feedback unique index on scan_id and user_id."""
    _, db = db_manager
    
    collection = db["user_feedback"]
    
    # Insert first document
    await collection.insert_one({
        "scan_id": "scan-123",
        "user_id": "user-456",
        "user_verdict": True,
        "confidence": 0.9,
    })
    
    # Try to insert duplicate scan_id and user_id
    with pytest.raises(DuplicateKeyError):
        await collection.insert_one({
            "scan_id": "scan-123",
            "user_id": "user-456",
            "user_verdict": False,
            "confidence": 0.8,
        })


@pytest.mark.asyncio
async def test_migration_manager(db_manager):
    """Test migration manager."""
    _, db = db_manager
    
    migration_manager = MigrationManager(db)
    await migration_manager.initialize()
    
    # Check migrations collection exists
    collections = await db.list_collection_names()
    assert "schema_migrations" in collections


@pytest.mark.asyncio
async def test_migration_version_tracking(db_manager):
    """Test migration version tracking."""
    _, db = db_manager
    
    migration_manager = MigrationManager(db)
    await migration_manager.initialize()
    
    # Get initial version
    version = await migration_manager.get_current_version()
    assert version == 0
    
    # Record a migration
    await migration_manager.record_migration(1, "test_migration", "Test migration")
    
    # Check version updated
    version = await migration_manager.get_current_version()
    assert version == 1


@pytest.mark.asyncio
async def test_database_initializer(db_manager):
    """Test database initializer."""
    _, db = db_manager
    
    initializer = DatabaseInitializer(db)
    await initializer.initialize_threat_feeds()
    
    # Check threat_feed_sync collection exists
    collections = await db.list_collection_names()
    assert "threat_feed_sync" in collections
    
    # Check feeds were initialized
    collection = db["threat_feed_sync"]
    feeds = await collection.find().to_list(None)
    assert len(feeds) >= 2


@pytest.mark.asyncio
async def test_sample_data_initialization(db_manager):
    """Test sample data initialization."""
    _, db = db_manager
    
    initializer = DatabaseInitializer(db)
    await initializer.initialize_sample_data()
    
    # Check sample domains were added
    collection = db["domain_reputation"]
    domains = await collection.find().to_list(None)
    assert len(domains) >= 4
    
    # Check specific domain
    google = await collection.find_one({"domain": "google.com"})
    assert google is not None
    assert google["is_phishing"] is False
    assert google["score"] == 95


@pytest.mark.asyncio
async def test_get_database(db_manager):
    """Test get_database method."""
    manager, _ = db_manager
    
    db = manager.get_database()
    assert isinstance(db, AsyncIOMotorDatabase)


@pytest.mark.asyncio
async def test_get_database_not_connected():
    """Test get_database raises error when not connected."""
    manager = MongoDBConnectionManager(
        url="mongodb://localhost:27017",
        db_name="phishing_detection_test",
    )
    
    with pytest.raises(RuntimeError, match="Database not connected"):
        manager.get_database()


@pytest.mark.asyncio
async def test_disconnect(db_manager):
    """Test disconnect method."""
    manager, _ = db_manager
    
    await manager.disconnect()
    assert manager.client is None or manager.client._closed


@pytest.mark.asyncio
async def test_connection_pool_configuration(db_manager):
    """Test connection pool configuration."""
    manager, _ = db_manager
    
    # Verify pool size configuration
    assert manager.max_pool_size == 50
    assert manager.min_pool_size == 10


@pytest.mark.asyncio
async def test_custom_pool_size():
    """Test custom connection pool size."""
    manager = MongoDBConnectionManager(
        url="mongodb://localhost:27017",
        db_name="phishing_detection_test",
        max_pool_size=100,
        min_pool_size=20,
    )
    
    assert manager.max_pool_size == 100
    assert manager.min_pool_size == 20
    
    await manager.disconnect()
