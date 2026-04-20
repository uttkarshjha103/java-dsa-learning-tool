#!/usr/bin/env python3
"""Validate database schema structure without connecting to MongoDB."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import MongoDBConnectionManager
from app.core.migrations import DatabaseInitializer, MigrationManager


def validate_connection_manager():
    """Validate MongoDBConnectionManager structure."""
    print("✓ MongoDBConnectionManager imported successfully")
    
    # Check required methods
    required_methods = [
        "connect",
        "disconnect",
        "health_check",
        "get_database",
        "_initialize_schema",
        "_create_url_analyses_collection",
        "_create_email_analyses_collection",
        "_create_domain_reputation_collection",
        "_create_user_feedback_collection",
        "_create_threat_indicators_collection",
        "_create_phishing_campaigns_collection",
        "_create_analysis_cache_collection",
    ]
    
    for method in required_methods:
        if hasattr(MongoDBConnectionManager, method):
            print(f"  ✓ Method: {method}")
        else:
            print(f"  ✗ Missing method: {method}")
            return False
    
    return True


def validate_migration_manager():
    """Validate MigrationManager structure."""
    print("✓ MigrationManager imported successfully")
    
    # Check required methods
    required_methods = [
        "initialize",
        "get_current_version",
        "record_migration",
        "run_migrations",
    ]
    
    for method in required_methods:
        if hasattr(MigrationManager, method):
            print(f"  ✓ Method: {method}")
        else:
            print(f"  ✗ Missing method: {method}")
            return False
    
    return True


def validate_database_initializer():
    """Validate DatabaseInitializer structure."""
    print("✓ DatabaseInitializer imported successfully")
    
    # Check required methods
    required_methods = [
        "initialize_threat_feeds",
        "initialize_sample_data",
        "full_initialization",
    ]
    
    for method in required_methods:
        if hasattr(DatabaseInitializer, method):
            print(f"  ✓ Method: {method}")
        else:
            print(f"  ✗ Missing method: {method}")
            return False
    
    return True


def validate_imports():
    """Validate all required imports."""
    print("Validating imports...")
    
    try:
        from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
        print("  ✓ Motor imports successful")
    except ImportError as e:
        print(f"  ✗ Motor import failed: {e}")
        return False
    
    try:
        from pymongo import ASCENDING, DESCENDING, TEXT, IndexModel
        print("  ✓ PyMongo imports successful")
    except ImportError as e:
        print(f"  ✗ PyMongo import failed: {e}")
        return False
    
    try:
        from app.core.database import MongoDBConnectionManager
        print("  ✓ MongoDBConnectionManager import successful")
    except ImportError as e:
        print(f"  ✗ MongoDBConnectionManager import failed: {e}")
        return False
    
    try:
        from app.core.migrations import MigrationManager, DatabaseInitializer
        print("  ✓ Migration classes import successful")
    except ImportError as e:
        print(f"  ✗ Migration classes import failed: {e}")
        return False
    
    return True


def main():
    """Run validation."""
    print("=" * 60)
    print("Database Schema Validation")
    print("=" * 60)
    print()
    
    # Validate imports
    if not validate_imports():
        print("\n✗ Import validation failed")
        return 1
    
    print()
    
    # Validate connection manager
    if not validate_connection_manager():
        print("\n✗ Connection manager validation failed")
        return 1
    
    print()
    
    # Validate migration manager
    if not validate_migration_manager():
        print("\n✗ Migration manager validation failed")
        return 1
    
    print()
    
    # Validate database initializer
    if not validate_database_initializer():
        print("\n✗ Database initializer validation failed")
        return 1
    
    print()
    print("=" * 60)
    print("✓ All validations passed!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Start MongoDB: docker-compose up -d mongodb")
    print("2. Initialize database: python scripts/init_db.py")
    print("3. Run tests: pytest tests/test_database.py -v")
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
