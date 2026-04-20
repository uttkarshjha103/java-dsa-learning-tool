"""Tests for Threat Database Manager."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.threat_database_manager import ThreatDatabaseManager, IndicatorType
from app.core.redis_manager import RedisConnectionManager


@pytest.fixture
def mock_db():
    """Create mock MongoDB database."""
    return MagicMock(spec=AsyncIOMotorDatabase)


@pytest.fixture
def mock_redis_manager():
    """Create mock Redis manager."""
    manager = MagicMock(spec=RedisConnectionManager)
    manager.is_connected = True
    manager.get_client = MagicMock(return_value=AsyncMock())
    return manager


@pytest.fixture
def threat_db_manager(mock_db, mock_redis_manager):
    """Create threat database manager instance."""
    return ThreatDatabaseManager(mock_db, mock_redis_manager)


class TestStoreIndicator:
    """Tests for storing individual threat indicators."""

    @pytest.mark.asyncio
    async def test_store_indicator_success(self, threat_db_manager, mock_db):
        """Test successful storage of a threat indicator."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.update_one = AsyncMock(return_value=MagicMock(upserted_id="123"))

        result = await threat_db_manager.store_indicator(
            indicator="phishing.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.8,
            source="OTX",
            details={"pulse_id": "test"}
        )

        assert result is True
        mock_collection.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_store_indicator_with_ttl(self, threat_db_manager, mock_db):
        """Test storage with custom TTL."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.update_one = AsyncMock()

        await threat_db_manager.store_indicator(
            indicator="phishing.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.8,
            source="OTX",
            ttl_hours=48
        )

        # Verify update_one was called
        mock_collection.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_store_indicator_redis_cache(self, threat_db_manager, mock_db, mock_redis_manager):
        """Test that indicator is cached in Redis."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.update_one = AsyncMock()
        
        mock_redis_client = AsyncMock()
        mock_redis_manager.get_client.return_value = mock_redis_client

        await threat_db_manager.store_indicator(
            indicator="phishing.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.8,
            source="OTX"
        )

        # Verify Redis setex was called
        mock_redis_client.setex.assert_called_once()

    @pytest.mark.asyncio
    async def test_store_indicator_error_handling(self, threat_db_manager, mock_db):
        """Test error handling when storage fails."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.update_one = AsyncMock(side_effect=Exception("DB Error"))

        result = await threat_db_manager.store_indicator(
            indicator="phishing.com",
            indicator_type="domain",
            threat_level="high",
            confidence=0.8,
            source="OTX"
        )

        assert result is False


class TestBatchStoreIndicators:
    """Tests for batch storing threat indicators."""

    @pytest.mark.asyncio
    async def test_batch_store_empty_list(self, threat_db_manager):
        """Test batch store with empty list."""
        result = await threat_db_manager.batch_store_indicators([])

        assert result["status"] == "success"
        assert result["total_indicators"] == 0
        assert result["inserted"] == 0

    @pytest.mark.asyncio
    async def test_batch_store_single_indicator(self, threat_db_manager, mock_db):
        """Test batch store with single indicator."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.bulk_write = AsyncMock(return_value=MagicMock(
            upserted_ids=[],
            modified_count=1
        ))

        indicators = [{
            "indicator": "phishing.com",
            "indicator_type": "domain",
            "threat_level": "high",
            "confidence": 0.8,
            "source": "OTX"
        }]

        result = await threat_db_manager.batch_store_indicators(indicators)

        assert result["status"] == "success"
        assert result["total_indicators"] == 1

    @pytest.mark.asyncio
    async def test_batch_store_multiple_indicators(self, threat_db_manager, mock_db):
        """Test batch store with multiple indicators."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.bulk_write = AsyncMock(return_value=MagicMock(
            upserted_ids=[],
            modified_count=5
        ))

        indicators = [
            {
                "indicator": f"phishing{i}.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.8,
                "source": "OTX"
            }
            for i in range(5)
        ]

        result = await threat_db_manager.batch_store_indicators(indicators)

        assert result["status"] == "success"
        assert result["total_indicators"] == 5

    @pytest.mark.asyncio
    async def test_batch_store_error_handling(self, threat_db_manager, mock_db):
        """Test error handling in batch store."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.bulk_write = AsyncMock(side_effect=Exception("Bulk write error"))

        indicators = [{
            "indicator": "phishing.com",
            "indicator_type": "domain",
            "threat_level": "high",
            "confidence": 0.8,
            "source": "OTX"
        }]

        result = await threat_db_manager.batch_store_indicators(indicators)

        assert result["status"] == "error"
        assert result["errors"] == 1


class TestDeduplicateIndicators:
    """Tests for deduplicating threat indicators."""

    @pytest.mark.asyncio
    async def test_deduplicate_no_duplicates(self, threat_db_manager, mock_db):
        """Test deduplication when no duplicates exist."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        
        # Create a proper async mock for aggregation
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_collection.aggregate = MagicMock(return_value=mock_cursor)

        result = await threat_db_manager.deduplicate_indicators()

        assert result["status"] == "success"
        assert result["total_duplicate_groups"] == 0
        assert result["total_duplicates_removed"] == 0

    @pytest.mark.asyncio
    async def test_deduplicate_with_duplicates(self, threat_db_manager, mock_db):
        """Test deduplication with duplicate indicators."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        
        duplicate_group = {
            "_id": "phishing.com",
            "count": 2,
            "sources": ["OTX", "MISP"],
            "docs": [
                {"_id": "1", "indicator": "phishing.com", "confidence": 0.8, "source": "OTX"},
                {"_id": "2", "indicator": "phishing.com", "confidence": 0.7, "source": "MISP"}
            ]
        }
        
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[duplicate_group])
        mock_collection.aggregate = MagicMock(return_value=mock_cursor)
        mock_collection.delete_one = AsyncMock()

        result = await threat_db_manager.deduplicate_indicators()

        assert result["status"] == "success"
        assert result["total_duplicate_groups"] == 1
        assert result["total_duplicates_removed"] == 1


class TestUpdateIndicator:
    """Tests for updating threat indicators."""

    @pytest.mark.asyncio
    async def test_update_indicator_success(self, threat_db_manager, mock_db):
        """Test successful indicator update."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.update_one = AsyncMock(return_value=MagicMock(matched_count=1))
        mock_collection.find_one = AsyncMock(return_value={
            "indicator": "phishing.com",
            "confidence": 0.9
        })

        result = await threat_db_manager.update_indicator(
            indicator="phishing.com",
            source="OTX",
            updates={"confidence": 0.9}
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_update_indicator_not_found(self, threat_db_manager, mock_db):
        """Test update when indicator not found."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.update_one = AsyncMock(return_value=MagicMock(matched_count=0))

        result = await threat_db_manager.update_indicator(
            indicator="nonexistent.com",
            source="OTX",
            updates={"confidence": 0.9}
        )

        assert result is False


class TestCleanupExpiredIndicators:
    """Tests for cleaning up expired indicators."""

    @pytest.mark.asyncio
    async def test_cleanup_no_expired(self, threat_db_manager, mock_db):
        """Test cleanup when no indicators are expired."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.delete_many = AsyncMock(return_value=MagicMock(deleted_count=0))

        result = await threat_db_manager.cleanup_expired_indicators()

        assert result["status"] == "success"
        assert result["expired_indicators_removed"] == 0

    @pytest.mark.asyncio
    async def test_cleanup_with_expired(self, threat_db_manager, mock_db):
        """Test cleanup with expired indicators."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.delete_many = AsyncMock(return_value=MagicMock(deleted_count=5))

        result = await threat_db_manager.cleanup_expired_indicators()

        assert result["status"] == "success"
        assert result["expired_indicators_removed"] == 5


class TestGetDatabaseStatistics:
    """Tests for getting database statistics."""

    @pytest.mark.asyncio
    async def test_get_statistics_empty_db(self, threat_db_manager, mock_db):
        """Test statistics for empty database."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.count_documents = AsyncMock(return_value=0)
        
        # Create proper async mocks for aggregation calls
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_collection.aggregate = MagicMock(return_value=mock_cursor)
        mock_collection.find_one = AsyncMock(return_value=None)

        result = await threat_db_manager.get_database_statistics()

        assert result["status"] == "success"
        assert result["total_indicators"] == 0

    @pytest.mark.asyncio
    async def test_get_statistics_with_data(self, threat_db_manager, mock_db):
        """Test statistics with data in database."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.count_documents = AsyncMock(return_value=100)
        
        # Mock aggregation results
        threat_level_results = [
            {"_id": "high", "count": 50},
            {"_id": "medium", "count": 30},
            {"_id": "low", "count": 20}
        ]
        
        type_results = [
            {"_id": "domain", "count": 60},
            {"_id": "url", "count": 40}
        ]
        
        source_results = [
            {"_id": "OTX", "count": 60},
            {"_id": "MISP", "count": 40}
        ]
        
        confidence_results = [{
            "_id": None,
            "avg_confidence": 0.75,
            "min_confidence": 0.5,
            "max_confidence": 0.95
        }]
        
        # Create separate mock cursors for each aggregation call
        cursors = []
        for results in [threat_level_results, type_results, source_results, confidence_results]:
            cursor = AsyncMock()
            cursor.to_list = AsyncMock(return_value=results)
            cursors.append(cursor)
        
        mock_collection.aggregate = MagicMock(side_effect=cursors)
        mock_collection.find_one = AsyncMock(return_value={
            "timestamp": datetime.now()
        })

        result = await threat_db_manager.get_database_statistics()

        assert result["status"] == "success"
        assert result["total_indicators"] == 100
        assert result["threat_level_distribution"]["high"] == 50


class TestGetIndicator:
    """Tests for retrieving threat indicators."""

    @pytest.mark.asyncio
    async def test_get_indicator_found(self, threat_db_manager, mock_db):
        """Test retrieving an existing indicator."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.find_one = AsyncMock(return_value={
            "_id": "123",
            "indicator": "phishing.com",
            "confidence": 0.8,
            "timestamp": datetime.now(),
            "expires_at": datetime.now() + timedelta(hours=24)
        })

        result = await threat_db_manager.get_indicator("phishing.com")

        assert result is not None
        assert result["indicator"] == "phishing.com"

    @pytest.mark.asyncio
    async def test_get_indicator_not_found(self, threat_db_manager, mock_db):
        """Test retrieving non-existent indicator."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.find_one = AsyncMock(return_value=None)

        result = await threat_db_manager.get_indicator("nonexistent.com")

        assert result is None


class TestQueryIndicators:
    """Tests for querying threat indicators."""

    @pytest.mark.asyncio
    async def test_query_all_indicators(self, threat_db_manager, mock_db):
        """Test querying all indicators."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        
        mock_cursor = AsyncMock()
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_cursor.to_list = AsyncMock(return_value=[
            {
                "_id": "1",
                "indicator": "phishing.com",
                "confidence": 0.8,
                "timestamp": datetime.now(),
                "expires_at": datetime.now() + timedelta(hours=24)
            }
        ])
        
        mock_collection.find = MagicMock(return_value=mock_cursor)

        result = await threat_db_manager.query_indicators()

        assert len(result) == 1
        assert result[0]["indicator"] == "phishing.com"

    @pytest.mark.asyncio
    async def test_query_with_filters(self, threat_db_manager, mock_db):
        """Test querying with filters."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        
        mock_cursor = AsyncMock()
        mock_cursor.sort = AsyncMock(return_value=mock_cursor)
        mock_cursor.limit = AsyncMock(return_value=mock_cursor)
        mock_cursor.to_list = AsyncMock(return_value=[])
        
        mock_collection.find = AsyncMock(return_value=mock_cursor)

        result = await threat_db_manager.query_indicators(
            indicator_type="domain",
            threat_level="high",
            min_confidence=0.7
        )

        assert isinstance(result, list)


class TestDeleteIndicator:
    """Tests for deleting threat indicators."""

    @pytest.mark.asyncio
    async def test_delete_indicator_success(self, threat_db_manager, mock_db):
        """Test successful indicator deletion."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))

        result = await threat_db_manager.delete_indicator("phishing.com")

        assert result is True

    @pytest.mark.asyncio
    async def test_delete_indicator_not_found(self, threat_db_manager, mock_db):
        """Test deletion when indicator not found."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.delete_one = AsyncMock(return_value=MagicMock(deleted_count=0))

        result = await threat_db_manager.delete_indicator("nonexistent.com")

        assert result is False


class TestBulkDeleteIndicators:
    """Tests for bulk deleting threat indicators."""

    @pytest.mark.asyncio
    async def test_bulk_delete_success(self, threat_db_manager, mock_db):
        """Test successful bulk deletion."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.delete_many = AsyncMock(return_value=MagicMock(deleted_count=10))

        result = await threat_db_manager.bulk_delete_indicators(
            {"threat_level": "low"}
        )

        assert result["status"] == "success"
        assert result["deleted_count"] == 10


class TestExportIndicators:
    """Tests for exporting threat indicators."""

    @pytest.mark.asyncio
    async def test_export_all_indicators(self, threat_db_manager, mock_db):
        """Test exporting all indicators."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {
                "_id": "1",
                "indicator": "phishing.com",
                "confidence": 0.8,
                "timestamp": datetime.now(),
                "expires_at": datetime.now() + timedelta(hours=24)
            }
        ])
        
        mock_collection.find = MagicMock(return_value=mock_cursor)

        result = await threat_db_manager.export_indicators()

        assert len(result) == 1
        assert result[0]["indicator"] == "phishing.com"

    @pytest.mark.asyncio
    async def test_export_with_query(self, threat_db_manager, mock_db):
        """Test exporting with query filter."""
        mock_collection = AsyncMock()
        mock_db.__getitem__.return_value = mock_collection
        
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        
        mock_collection.find = AsyncMock(return_value=mock_cursor)

        result = await threat_db_manager.export_indicators(
            query={"threat_level": "high"}
        )

        assert isinstance(result, list)
