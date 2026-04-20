"""Database migration and initialization support."""

import logging
from datetime import datetime
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


class MigrationManager:
    """Manages database migrations and schema versioning."""

    MIGRATIONS_COLLECTION = "schema_migrations"

    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize migration manager.
        
        Args:
            db: AsyncIOMotorDatabase instance
        """
        self.db = db

    async def initialize(self) -> None:
        """Initialize migration tracking collection."""
        if self.MIGRATIONS_COLLECTION not in await self.db.list_collection_names():
            await self.db.create_collection(self.MIGRATIONS_COLLECTION)
            logger.info(f"Created {self.MIGRATIONS_COLLECTION} collection")

    async def get_current_version(self) -> int:
        """Get current schema version.
        
        Returns:
            Current schema version number
        """
        migration = await self.db[self.MIGRATIONS_COLLECTION].find_one(
            sort=[("version", -1)]
        )
        return migration["version"] if migration else 0

    async def record_migration(self, version: int, name: str, description: str) -> None:
        """Record a completed migration.
        
        Args:
            version: Migration version number
            name: Migration name
            description: Migration description
        """
        await self.db[self.MIGRATIONS_COLLECTION].insert_one({
            "version": version,
            "name": name,
            "description": description,
            "executed_at": datetime.utcnow(),
        })
        logger.info(f"Recorded migration v{version}: {name}")

    async def run_migrations(self) -> None:
        """Run all pending migrations."""
        await self.initialize()
        current_version = await self.get_current_version()
        
        logger.info(f"Current schema version: {current_version}")

        # Define migrations
        migrations = [
            (1, "initial_schema", "Create initial collections and indexes", self._migration_v1),
            (2, "add_threat_feeds", "Add threat feed tracking", self._migration_v2),
        ]

        for version, name, description, migration_func in migrations:
            if version > current_version:
                try:
                    logger.info(f"Running migration v{version}: {name}")
                    await migration_func()
                    await self.record_migration(version, name, description)
                    logger.info(f"Migration v{version} completed successfully")
                except Exception as e:
                    logger.error(f"Migration v{version} failed: {e}")
                    raise

    async def _migration_v1(self) -> None:
        """Migration v1: Create initial collections and indexes."""
        # Collections are already created by MongoDBConnectionManager
        # This migration is a placeholder for future schema changes
        logger.info("Migration v1: Initial schema already created by MongoDBConnectionManager")

    async def _migration_v2(self) -> None:
        """Migration v2: Add threat feed tracking collection."""
        collection_name = "threat_feed_sync"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

            # Create indexes
            from pymongo import ASCENDING, DESCENDING, IndexModel
            
            indexes = [
                IndexModel([("feed_source", ASCENDING)], name="idx_feed_source", unique=True),
                IndexModel([("last_sync", DESCENDING)], name="idx_last_sync"),
                IndexModel([("status", ASCENDING)], name="idx_status"),
            ]
            
            collection = self.db[collection_name]
            await collection.create_indexes(indexes)
            logger.info(f"Created indexes for {collection_name}")


class DatabaseInitializer:
    """Initializes database with sample data and configuration."""

    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize database initializer.
        
        Args:
            db: AsyncIOMotorDatabase instance
        """
        self.db = db

    async def initialize_threat_feeds(self) -> None:
        """Initialize threat feed tracking."""
        collection = self.db["threat_feed_sync"]
        
        feeds = [
            {
                "feed_source": "misp",
                "url": "https://misp.example.com",
                "last_sync": None,
                "status": "pending",
                "sync_interval_hours": 6,
            },
            {
                "feed_source": "otx",
                "url": "https://otx.alienvault.com",
                "last_sync": None,
                "status": "pending",
                "sync_interval_hours": 6,
            },
        ]

        for feed in feeds:
            await collection.update_one(
                {"feed_source": feed["feed_source"]},
                {"$set": feed},
                upsert=True,
            )
        
        logger.info("Initialized threat feed tracking")

    async def initialize_sample_data(self) -> None:
        """Initialize sample data for testing."""
        # Add sample legitimate domains
        legitimate_domains = [
            {"domain": "google.com", "is_phishing": False, "score": 95},
            {"domain": "microsoft.com", "is_phishing": False, "score": 95},
            {"domain": "github.com", "is_phishing": False, "score": 90},
            {"domain": "amazon.com", "is_phishing": False, "score": 95},
        ]

        collection = self.db["domain_reputation"]
        for domain_data in legitimate_domains:
            await collection.update_one(
                {"domain": domain_data["domain"]},
                {
                    "$set": {
                        **domain_data,
                        "last_updated": datetime.utcnow(),
                        "threat_count": 0,
                        "sources": ["initial_seed"],
                    }
                },
                upsert=True,
            )

        logger.info("Initialized sample data")

    async def full_initialization(self) -> None:
        """Run full database initialization."""
        logger.info("Starting full database initialization...")
        
        try:
            await self.initialize_threat_feeds()
            await self.initialize_sample_data()
            logger.info("Database initialization completed successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
