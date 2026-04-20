"""MongoDB database connection manager with connection pooling and schema management."""

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, TEXT, IndexModel

logger = logging.getLogger(__name__)


class MongoDBConnectionManager:
    """Manages MongoDB connections with connection pooling."""

    def __init__(self, url: str, db_name: str, max_pool_size: int = 50, min_pool_size: int = 10):
        """Initialize MongoDB connection manager.
        
        Args:
            url: MongoDB connection URL
            db_name: Database name
            max_pool_size: Maximum connection pool size
            min_pool_size: Minimum connection pool size
        """
        self.url = url
        self.db_name = db_name
        self.max_pool_size = max_pool_size
        self.min_pool_size = min_pool_size
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None

    async def connect(self) -> AsyncIOMotorDatabase:
        """Connect to MongoDB with connection pooling.
        
        Returns:
            AsyncIOMotorDatabase instance
            
        Raises:
            RuntimeError: If connection fails
        """
        try:
            self.client = AsyncIOMotorClient(
                self.url,
                maxPoolSize=self.max_pool_size,
                minPoolSize=self.min_pool_size,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000,
                retryWrites=True,
            )
            
            # Verify connection
            await self.client.admin.command("ping")
            
            self.db = self.client[self.db_name]
            logger.info(f"Connected to MongoDB: {self.db_name}")
            
            # Initialize schema and indexes
            await self._initialize_schema()
            
            return self.db
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise RuntimeError(f"MongoDB connection failed: {e}")

    async def disconnect(self) -> None:
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")

    async def _initialize_schema(self) -> None:
        """Initialize database schema and create indexes."""
        if self.db is None:
            raise RuntimeError("Database not connected")

        logger.info("Initializing MongoDB schema and indexes...")

        # Create collections and indexes
        await self._create_users_collection()
        await self._create_api_keys_collection()
        await self._create_url_analyses_collection()
        await self._create_email_analyses_collection()
        await self._create_domain_reputation_collection()
        await self._create_user_feedback_collection()
        await self._create_threat_indicators_collection()
        await self._create_phishing_campaigns_collection()
        await self._create_analysis_cache_collection()

        logger.info("MongoDB schema initialization complete")

    async def _create_url_analyses_collection(self) -> None:
        """Create url_analyses collection with indexes."""
        collection_name = "url_analyses"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("url", ASCENDING)], name="idx_url", unique=True),
            IndexModel([("domain", ASCENDING)], name="idx_domain"),
            IndexModel([("is_phishing", ASCENDING)], name="idx_is_phishing"),
            IndexModel([("timestamp", DESCENDING)], name="idx_timestamp"),
            IndexModel([("risk_score", DESCENDING)], name="idx_risk_score"),
            IndexModel([("url", ASCENDING), ("timestamp", DESCENDING)], name="idx_url_timestamp"),
            IndexModel([("domain", ASCENDING), ("timestamp", DESCENDING)], name="idx_domain_timestamp"),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_email_analyses_collection(self) -> None:
        """Create email_analyses collection with indexes."""
        collection_name = "email_analyses"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("message_id", ASCENDING)], name="idx_message_id", unique=True),
            IndexModel([("sender", ASCENDING)], name="idx_sender"),
            IndexModel([("sender_domain", ASCENDING)], name="idx_sender_domain"),
            IndexModel([("is_phishing", ASCENDING)], name="idx_is_phishing"),
            IndexModel([("timestamp", DESCENDING)], name="idx_timestamp"),
            IndexModel([("sender", ASCENDING), ("timestamp", DESCENDING)], name="idx_sender_timestamp"),
            IndexModel([("sender_domain", ASCENDING), ("timestamp", DESCENDING)], name="idx_sender_domain_timestamp"),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_domain_reputation_collection(self) -> None:
        """Create domain_reputation collection with indexes and TTL."""
        collection_name = "domain_reputation"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("domain", ASCENDING)], name="idx_domain", unique=True),
            IndexModel([("score", DESCENDING)], name="idx_score"),
            IndexModel([("is_phishing", ASCENDING)], name="idx_is_phishing"),
            IndexModel([("last_updated", DESCENDING)], name="idx_last_updated"),
            # TTL index: documents expire after 24 hours (86400 seconds)
            IndexModel([("last_updated", ASCENDING)], name="idx_ttl", expireAfterSeconds=86400),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_user_feedback_collection(self) -> None:
        """Create user_feedback collection with indexes."""
        collection_name = "user_feedback"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("scan_id", ASCENDING)], name="idx_scan_id"),
            IndexModel([("user_id", ASCENDING)], name="idx_user_id"),
            IndexModel([("user_verdict", ASCENDING)], name="idx_user_verdict"),
            IndexModel([("timestamp", DESCENDING)], name="idx_timestamp"),
            IndexModel([("user_id", ASCENDING), ("timestamp", DESCENDING)], name="idx_user_timestamp"),
            IndexModel([("scan_id", ASCENDING), ("user_id", ASCENDING)], name="idx_scan_user", unique=True),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_threat_indicators_collection(self) -> None:
        """Create threat_indicators collection with indexes and TTL."""
        collection_name = "threat_indicators"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("indicator", ASCENDING)], name="idx_indicator", unique=True),
            IndexModel([("indicator_type", ASCENDING)], name="idx_indicator_type"),
            IndexModel([("source", ASCENDING)], name="idx_source"),
            IndexModel([("confidence", DESCENDING)], name="idx_confidence"),
            IndexModel([("timestamp", DESCENDING)], name="idx_timestamp"),
            # TTL index: documents expire after 30 days (2592000 seconds)
            IndexModel([("timestamp", ASCENDING)], name="idx_ttl", expireAfterSeconds=2592000),
            IndexModel([("indicator_type", ASCENDING), ("source", ASCENDING)], name="idx_type_source"),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_phishing_campaigns_collection(self) -> None:
        """Create phishing_campaigns collection with indexes."""
        collection_name = "phishing_campaigns"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("campaign_id", ASCENDING)], name="idx_campaign_id", unique=True),
            IndexModel([("domains", ASCENDING)], name="idx_domains"),
            IndexModel([("detected_at", DESCENDING)], name="idx_detected_at"),
            IndexModel([("status", ASCENDING)], name="idx_status"),
            IndexModel([("confidence", DESCENDING)], name="idx_confidence"),
            IndexModel([("status", ASCENDING), ("detected_at", DESCENDING)], name="idx_status_detected"),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_analysis_cache_collection(self) -> None:
        """Create analysis_cache collection with indexes and TTL."""
        collection_name = "analysis_cache"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("cache_key", ASCENDING)], name="idx_cache_key", unique=True),
            IndexModel([("created_at", DESCENDING)], name="idx_created_at"),
            # TTL index: cache expires after 24 hours (86400 seconds)
            IndexModel([("created_at", ASCENDING)], name="idx_ttl", expireAfterSeconds=86400),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_users_collection(self) -> None:
        """Create users collection with indexes."""
        collection_name = "users"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("email", ASCENDING)], name="idx_email", unique=True),
            IndexModel([("role", ASCENDING)], name="idx_role"),
            IndexModel([("is_active", ASCENDING)], name="idx_is_active"),
            IndexModel([("created_at", DESCENDING)], name="idx_created_at"),
            IndexModel([("last_login", DESCENDING)], name="idx_last_login"),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def _create_api_keys_collection(self) -> None:
        """Create api_keys collection with indexes."""
        collection_name = "api_keys"
        
        if collection_name not in await self.db.list_collection_names():
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")

        collection = self.db[collection_name]

        # Define indexes
        indexes = [
            IndexModel([("user_id", ASCENDING)], name="idx_user_id"),
            IndexModel([("key_hash", ASCENDING)], name="idx_key_hash", unique=True),
            IndexModel([("is_active", ASCENDING)], name="idx_is_active"),
            IndexModel([("created_at", DESCENDING)], name="idx_created_at"),
            IndexModel([("expires_at", ASCENDING)], name="idx_expires_at"),
            IndexModel([("user_id", ASCENDING), ("is_active", ASCENDING)], name="idx_user_active"),
        ]

        # Create indexes
        await collection.create_indexes(indexes)
        logger.info(f"Created indexes for {collection_name}")

    async def health_check(self) -> bool:
        """Check database connection health.
        
        Returns:
            True if connection is healthy, False otherwise
        """
        try:
            if self.client:
                await self.client.admin.command("ping")
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
        return False

    def get_database(self) -> AsyncIOMotorDatabase:
        """Get database instance.
        
        Returns:
            AsyncIOMotorDatabase instance
            
        Raises:
            RuntimeError: If database not connected
        """
        if self.db is None:
            raise RuntimeError("Database not connected")
        return self.db
