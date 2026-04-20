"""Tests for database optimizer."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.database_optimizer import DatabaseOptimizer


@pytest.mark.asyncio
async def test_verify_indexes():
    """Test index verification."""
    # Mock database
    mock_db = AsyncMock()
    mock_db.list_collection_names = AsyncMock(return_value=["url_analyses", "email_analyses"])
    
    # Mock collections
    mock_collection1 = AsyncMock()
    mock_collection1.index_information = AsyncMock(return_value={
        "_id_": {"key": [("_id", 1)]},
        "idx_url": {"key": [("url", 1)]},
    })
    
    mock_collection2 = AsyncMock()
    mock_collection2.index_information = AsyncMock(return_value={
        "_id_": {"key": [("_id", 1)]},
        "idx_sender": {"key": [("sender", 1)]},
    })
    
    mock_db.__getitem__ = lambda self, key: mock_collection1 if key == "url_analyses" else mock_collection2
    
    # Create optimizer
    optimizer = DatabaseOptimizer(mock_db)
    
    # Verify indexes
    report = await optimizer.verify_indexes()
    
    # Verify results
    assert "url_analyses" in report
    assert "email_analyses" in report
    assert "_id_" in report["url_analyses"]
    assert "idx_url" in report["url_analyses"]


@pytest.mark.asyncio
async def test_analyze_query_performance():
    """Test query performance analysis."""
    # Mock database
    mock_db = AsyncMock()
    
    # Mock collection with explain
    mock_cursor = AsyncMock()
    mock_cursor.explain = AsyncMock(return_value={
        "executionStats": {
            "executionTimeMillis": 5,
            "totalDocsExamined": 100,
            "totalKeysExamined": 10,
            "nReturned": 10,
        },
        "queryPlanner": {
            "winningPlan": {
                "inputStage": {
                    "indexName": "idx_url"
                }
            }
        }
    })
    
    mock_collection = AsyncMock()
    mock_collection.find = MagicMock(return_value=mock_cursor)
    mock_db.__getitem__ = lambda self, key: mock_collection
    
    # Create optimizer
    optimizer = DatabaseOptimizer(mock_db)
    
    # Analyze query
    analysis = await optimizer.analyze_query_performance(
        "url_analyses",
        {"url": "https://example.com"}
    )
    
    # Verify results
    assert analysis["execution_time_ms"] == 5
    assert analysis["total_docs_examined"] == 100
    assert analysis["n_returned"] == 10
    assert analysis["efficiency"] == 0.1  # 10/100


@pytest.mark.asyncio
async def test_optimize_collection():
    """Test collection optimization."""
    # Mock database
    mock_db = AsyncMock()
    mock_db.command = AsyncMock(return_value={
        "count": 1000,
        "size": 50000,
        "avgObjSize": 50,
        "storageSize": 60000,
        "nindexes": 5,
        "totalIndexSize": 10000,
    })
    
    # Create optimizer
    optimizer = DatabaseOptimizer(mock_db)
    
    # Optimize collection
    report = await optimizer.optimize_collection("url_analyses")
    
    # Verify results
    assert report["collection"] == "url_analyses"
    assert report["count"] == 1000
    assert report["indexes"] == 5
    assert report["total_index_size"] == 10000


@pytest.mark.asyncio
async def test_create_compound_indexes():
    """Test compound index creation."""
    # Mock database
    mock_db = AsyncMock()
    
    # Mock collections
    mock_url_collection = AsyncMock()
    mock_url_collection.create_indexes = AsyncMock()
    
    mock_email_collection = AsyncMock()
    mock_email_collection.create_indexes = AsyncMock()
    
    mock_threat_collection = AsyncMock()
    mock_threat_collection.create_indexes = AsyncMock()
    
    def get_collection(name):
        if name == "url_analyses":
            return mock_url_collection
        elif name == "email_analyses":
            return mock_email_collection
        elif name == "threat_indicators":
            return mock_threat_collection
    
    mock_db.__getitem__ = MagicMock(side_effect=get_collection)
    
    # Create optimizer
    optimizer = DatabaseOptimizer(mock_db)
    
    # Create compound indexes
    await optimizer.create_compound_indexes()
    
    # Verify indexes were created
    mock_url_collection.create_indexes.assert_called_once()
    mock_email_collection.create_indexes.assert_called_once()
    mock_threat_collection.create_indexes.assert_called_once()


@pytest.mark.asyncio
async def test_optimize_all_collections():
    """Test optimization of all collections."""
    # Mock database
    mock_db = AsyncMock()
    mock_db.list_collection_names = AsyncMock(return_value=[
        "url_analyses",
        "email_analyses",
        "system.profile"  # Should be filtered out
    ])
    mock_db.command = AsyncMock(return_value={
        "count": 100,
        "size": 5000,
        "avgObjSize": 50,
        "storageSize": 6000,
        "nindexes": 3,
        "totalIndexSize": 1000,
    })
    
    # Create optimizer
    optimizer = DatabaseOptimizer(mock_db)
    
    # Optimize all collections
    report = await optimizer.optimize_all_collections()
    
    # Verify results
    assert "url_analyses" in report
    assert "email_analyses" in report
    assert "system.profile" not in report  # System collections filtered out
    assert report["url_analyses"]["count"] == 100
