#!/usr/bin/env python3
"""Database initialization script."""

import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import MongoDBConnectionManager
from app.core.migrations import DatabaseInitializer, MigrationManager
from config import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    """Initialize database."""
    settings = get_settings()
    
    logger.info("Starting database initialization...")
    logger.info(f"MongoDB URL: {settings.MONGODB_URL}")
    logger.info(f"Database: {settings.MONGODB_DB_NAME}")

    # Create connection manager
    db_manager = MongoDBConnectionManager(
        url=settings.MONGODB_URL,
        db_name=settings.MONGODB_DB_NAME,
    )

    try:
        # Connect to database
        db = await db_manager.connect()
        logger.info("Connected to MongoDB")

        # Run migrations
        migration_manager = MigrationManager(db)
        await migration_manager.run_migrations()
        logger.info("Migrations completed")

        # Initialize data
        initializer = DatabaseInitializer(db)
        await initializer.full_initialization()
        logger.info("Database initialization completed")

        # Verify connection
        is_healthy = await db_manager.health_check()
        if is_healthy:
            logger.info("Database health check passed")
        else:
            logger.error("Database health check failed")
            return 1

        return 0

    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
        return 1

    finally:
        await db_manager.disconnect()
        logger.info("Disconnected from MongoDB")


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
