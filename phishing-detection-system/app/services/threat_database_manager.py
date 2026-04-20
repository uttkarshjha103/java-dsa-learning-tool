"""Local Threat Database Manager for storing and updating threat indicators."""

import logging
import json
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict

from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection
from app.core.redis_manager import RedisConnectionManager

logger = logging.getLogger(__name__)


class IndicatorType(Enum):
    """Types of threat indicators."""
    DOMAIN = "domain"
    URL = "url"
    IP = "ip"
    EMAIL = "email"
    HASH = "hash"
    UNKNOWN = "unknown"


class ThreatDatabaseManager:
    """
    Manager for local threat database operations.
    
    Handles:
    - Storing threat indicators in Redis (cache) and MongoDB (persistence)
    - Batch insert operations for efficiency
    - Deduplication of indicators
    - TTL management for stale indicators
    - Database statistics and reporting
    - Cleanup of expired indicators
    """

    def __init__(self, db: AsyncIOMotorDatabase, redis_manager: Optional[RedisConnectionManager] = None):
        """
        Initialize threat database manager.
        
        Args:
            db: MongoDB database instance
            redis_manager: Optional Redis connection manager for caching
        """
        self.db = db
        self.redis_manager = redis_manager
        self.collection_name = "threat_indicators"
        self._default_ttl_hours = 24
        self._batch_size = 1000
        self._redis_ttl_seconds = 24 * 3600  # 24 hours

    async def store_indicator(
        self,
        indicator: str,
        indicator_type: str,
        threat_level: str,
        confidence: float,
        source: str,
        details: Optional[Dict[str, Any]] = None,
        ttl_hours: int = 24
    ) -> bool:
        """
        Store a single threat indicator in both Redis and MongoDB.
        
        Args:
            indicator: The indicator value (domain, URL, IP, etc.)
            indicator_type: Type of indicator
            threat_level: Threat level (low, medium, high, critical)
            confidence: Confidence score (0-1)
            source: Source of the threat data (MISP, OTX, etc.)
            details: Additional details about the threat
            ttl_hours: Time to live in hours
            
        Returns:
            True if stored successfully
        """
        try:
            threat_data = {
                "indicator": indicator,
                "indicator_type": indicator_type,
                "threat_level": threat_level,
                "confidence": confidence,
                "source": source,
                "details": details or {},
                "timestamp": datetime.now(),
                "expires_at": datetime.now() + timedelta(hours=ttl_hours)
            }

            # Store in MongoDB
            collection = self.db[self.collection_name]
            result = await collection.update_one(
                {"indicator": indicator, "source": source},
                {"$set": threat_data},
                upsert=True
            )

            # Store in Redis cache
            if self.redis_manager and self.redis_manager.is_connected:
                cache_key = f"threat_indicator:{indicator}:{source}"
                client = self.redis_manager.get_client()
                await client.setex(
                    cache_key,
                    self._redis_ttl_seconds,
                    json.dumps({
                        "indicator": indicator,
                        "indicator_type": indicator_type,
                        "threat_level": threat_level,
                        "confidence": confidence,
                        "source": source,
                        "timestamp": datetime.now().isoformat()
                    })
                )

            logger.info(f"Stored threat indicator: {indicator} (source: {source})")
            return True

        except Exception as e:
            logger.error(f"Error storing threat indicator {indicator}: {e}")
            return False

    async def batch_store_indicators(
        self,
        indicators: List[Dict[str, Any]],
        ttl_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Store multiple threat indicators in batch for efficiency.
        
        Args:
            indicators: List of indicator dictionaries with keys:
                - indicator: The indicator value
                - indicator_type: Type of indicator
                - threat_level: Threat level
                - confidence: Confidence score
                - source: Source of the threat data
                - details: Optional additional details
            ttl_hours: Time to live in hours
            
        Returns:
            Dictionary with batch operation results
        """
        try:
            if not indicators:
                return {
                    "status": "success",
                    "total_indicators": 0,
                    "inserted": 0,
                    "updated": 0,
                    "duplicates": 0,
                    "errors": 0,
                    "timestamp": datetime.now().isoformat()
                }

            collection = self.db[self.collection_name]
            inserted = 0
            updated = 0
            duplicates = 0
            errors = 0
            expires_at = datetime.now() + timedelta(hours=ttl_hours)

            # Process in batches
            for i in range(0, len(indicators), self._batch_size):
                batch = indicators[i:i + self._batch_size]
                
                # Prepare bulk operations
                operations = []
                for ind in batch:
                    try:
                        threat_data = {
                            "indicator": ind["indicator"],
                            "indicator_type": ind.get("indicator_type", "unknown"),
                            "threat_level": ind.get("threat_level", "unknown"),
                            "confidence": ind.get("confidence", 0.0),
                            "source": ind.get("source", "unknown"),
                            "details": ind.get("details", {}),
                            "timestamp": datetime.now(),
                            "expires_at": expires_at
                        }

                        # Use upsert to handle duplicates
                        from pymongo import UpdateOne
                        operations.append(
                            UpdateOne(
                                {"indicator": ind["indicator"], "source": ind.get("source", "unknown")},
                                {"$set": threat_data},
                                upsert=True
                            )
                        )
                    except Exception as e:
                        logger.error(f"Error preparing indicator {ind.get('indicator')}: {e}")
                        errors += 1

                # Execute bulk operations
                if operations:
                    result = await collection.bulk_write(operations)
                    inserted += result.upserted_ids.__len__() if hasattr(result, 'upserted_ids') else 0
                    updated += result.modified_count

            # Store in Redis cache
            if self.redis_manager and self.redis_manager.is_connected:
                await self._batch_store_redis_cache(indicators)

            logger.info(f"Batch stored {len(indicators)} indicators: "
                       f"inserted={inserted}, updated={updated}, errors={errors}")

            return {
                "status": "success",
                "total_indicators": len(indicators),
                "inserted": inserted,
                "updated": updated,
                "duplicates": duplicates,
                "errors": errors,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error in batch store indicators: {e}")
            return {
                "status": "error",
                "total_indicators": len(indicators),
                "inserted": 0,
                "updated": 0,
                "duplicates": 0,
                "errors": len(indicators),
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _batch_store_redis_cache(self, indicators: List[Dict[str, Any]]) -> None:
        """Store indicators in Redis cache for fast access."""
        try:
            if not self.redis_manager or not self.redis_manager.is_connected:
                return

            client = self.redis_manager.get_client()
            
            for ind in indicators:
                cache_key = f"threat_indicator:{ind['indicator']}:{ind.get('source', 'unknown')}"
                cache_data = {
                    "indicator": ind["indicator"],
                    "indicator_type": ind.get("indicator_type", "unknown"),
                    "threat_level": ind.get("threat_level", "unknown"),
                    "confidence": ind.get("confidence", 0.0),
                    "source": ind.get("source", "unknown"),
                    "timestamp": datetime.now().isoformat()
                }
                
                await client.setex(
                    cache_key,
                    self._redis_ttl_seconds,
                    json.dumps(cache_data)
                )

        except Exception as e:
            logger.error(f"Error storing indicators in Redis cache: {e}")

    async def deduplicate_indicators(self) -> Dict[str, Any]:
        """
        Remove duplicate indicators from the database.
        
        Returns:
            Dictionary with deduplication results
        """
        try:
            collection = self.db[self.collection_name]
            
            # Find duplicates: same indicator but different sources
            pipeline = [
                {
                    "$group": {
                        "_id": "$indicator",
                        "count": {"$sum": 1},
                        "sources": {"$push": "$source"},
                        "docs": {"$push": "$$ROOT"}
                    }
                },
                {
                    "$match": {"count": {"$gt": 1}}
                }
            ]

            duplicates = await collection.aggregate(pipeline).to_list(None)
            
            total_duplicates = 0
            removed = 0

            for dup_group in duplicates:
                indicator = dup_group["_id"]
                docs = dup_group["docs"]
                
                # Keep the one with highest confidence
                best_doc = max(docs, key=lambda x: x.get("confidence", 0))
                
                # Remove others
                for doc in docs:
                    if doc["_id"] != best_doc["_id"]:
                        await collection.delete_one({"_id": doc["_id"]})
                        removed += 1
                        total_duplicates += 1

            logger.info(f"Deduplication completed: removed {removed} duplicates")

            return {
                "status": "success",
                "total_duplicate_groups": len(duplicates),
                "total_duplicates_removed": removed,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error deduplicating indicators: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def update_indicator(
        self,
        indicator: str,
        source: str,
        updates: Dict[str, Any]
    ) -> bool:
        """
        Update an existing threat indicator.
        
        Args:
            indicator: The indicator value
            source: Source of the threat data
            updates: Dictionary of fields to update
            
        Returns:
            True if updated successfully
        """
        try:
            collection = self.db[self.collection_name]
            
            # Add timestamp to updates
            updates["timestamp"] = datetime.now()
            
            result = await collection.update_one(
                {"indicator": indicator, "source": source},
                {"$set": updates}
            )

            if result.matched_count > 0:
                logger.info(f"Updated threat indicator: {indicator} (source: {source})")
                
                # Update Redis cache
                if self.redis_manager and self.redis_manager.is_connected:
                    cache_key = f"threat_indicator:{indicator}:{source}"
                    client = self.redis_manager.get_client()
                    
                    # Get updated document
                    doc = await collection.find_one({"indicator": indicator, "source": source})
                    if doc:
                        cache_data = {
                            "indicator": doc.get("indicator"),
                            "indicator_type": doc.get("indicator_type"),
                            "threat_level": doc.get("threat_level"),
                            "confidence": doc.get("confidence"),
                            "source": doc.get("source"),
                            "timestamp": datetime.now().isoformat()
                        }
                        await client.setex(
                            cache_key,
                            self._redis_ttl_seconds,
                            json.dumps(cache_data)
                        )
                
                return True
            else:
                logger.warning(f"Indicator not found for update: {indicator} (source: {source})")
                return False

        except Exception as e:
            logger.error(f"Error updating threat indicator {indicator}: {e}")
            return False

    async def cleanup_expired_indicators(self) -> Dict[str, Any]:
        """
        Remove expired threat indicators from the database.
        
        Returns:
            Dictionary with cleanup results
        """
        try:
            collection = self.db[self.collection_name]
            
            # Delete indicators that have expired
            result = await collection.delete_many({
                "expires_at": {"$lt": datetime.now()}
            })

            logger.info(f"Cleanup completed: removed {result.deleted_count} expired indicators")

            return {
                "status": "success",
                "expired_indicators_removed": result.deleted_count,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error cleaning up expired indicators: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def get_database_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics about the threat database.
        
        Returns:
            Dictionary with database statistics
        """
        try:
            collection = self.db[self.collection_name]
            
            # Total indicators
            total_count = await collection.count_documents({})
            
            # Count by threat level
            threat_level_pipeline = [
                {
                    "$group": {
                        "_id": "$threat_level",
                        "count": {"$sum": 1}
                    }
                }
            ]
            threat_levels = await collection.aggregate(threat_level_pipeline).to_list(None)
            threat_level_dist = {item["_id"]: item["count"] for item in threat_levels}
            
            # Count by indicator type
            type_pipeline = [
                {
                    "$group": {
                        "_id": "$indicator_type",
                        "count": {"$sum": 1}
                    }
                }
            ]
            types = await collection.aggregate(type_pipeline).to_list(None)
            type_dist = {item["_id"]: item["count"] for item in types}
            
            # Count by source
            source_pipeline = [
                {
                    "$group": {
                        "_id": "$source",
                        "count": {"$sum": 1}
                    }
                }
            ]
            sources = await collection.aggregate(source_pipeline).to_list(None)
            source_dist = {item["_id"]: item["count"] for item in sources}
            
            # Confidence statistics
            confidence_pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "avg_confidence": {"$avg": "$confidence"},
                        "min_confidence": {"$min": "$confidence"},
                        "max_confidence": {"$max": "$confidence"}
                    }
                }
            ]
            confidence_stats = await collection.aggregate(confidence_pipeline).to_list(None)
            conf_stats = confidence_stats[0] if confidence_stats else {
                "avg_confidence": 0,
                "min_confidence": 0,
                "max_confidence": 0
            }
            
            # Count expired indicators
            expired_count = await collection.count_documents({
                "expires_at": {"$lt": datetime.now()}
            })
            
            # Count indicators expiring soon (within 24 hours)
            expiring_soon = await collection.count_documents({
                "expires_at": {
                    "$gte": datetime.now(),
                    "$lt": datetime.now() + timedelta(hours=24)
                }
            })
            
            # Get oldest and newest indicators
            oldest = await collection.find_one({}, sort=[("timestamp", 1)])
            newest = await collection.find_one({}, sort=[("timestamp", -1)])
            
            return {
                "status": "success",
                "total_indicators": total_count,
                "threat_level_distribution": threat_level_dist,
                "indicator_type_distribution": type_dist,
                "source_distribution": source_dist,
                "confidence_statistics": {
                    "average": conf_stats.get("avg_confidence", 0),
                    "minimum": conf_stats.get("min_confidence", 0),
                    "maximum": conf_stats.get("max_confidence", 0)
                },
                "expired_indicators": expired_count,
                "expiring_soon_24h": expiring_soon,
                "oldest_indicator_timestamp": oldest["timestamp"].isoformat() if oldest else None,
                "newest_indicator_timestamp": newest["timestamp"].isoformat() if newest else None,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error getting database statistics: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def get_indicator(
        self,
        indicator: str,
        source: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve a threat indicator from the database.
        
        Args:
            indicator: The indicator value
            source: Optional source filter
            
        Returns:
            Indicator document or None if not found
        """
        try:
            collection = self.db[self.collection_name]
            
            query = {"indicator": indicator}
            if source:
                query["source"] = source
            
            doc = await collection.find_one(query)
            
            if doc:
                # Convert ObjectId to string for JSON serialization
                doc["_id"] = str(doc["_id"])
                doc["timestamp"] = doc["timestamp"].isoformat()
                doc["expires_at"] = doc["expires_at"].isoformat()
                return doc
            
            return None

        except Exception as e:
            logger.error(f"Error retrieving indicator {indicator}: {e}")
            return None

    async def query_indicators(
        self,
        indicator_type: Optional[str] = None,
        threat_level: Optional[str] = None,
        source: Optional[str] = None,
        min_confidence: float = 0.0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Query threat indicators with filters.
        
        Args:
            indicator_type: Filter by indicator type
            threat_level: Filter by threat level
            source: Filter by source
            min_confidence: Minimum confidence threshold
            limit: Maximum number of results
            
        Returns:
            List of matching indicators
        """
        try:
            collection = self.db[self.collection_name]
            
            query = {
                "confidence": {"$gte": min_confidence},
                "expires_at": {"$gt": datetime.now()}
            }
            
            if indicator_type:
                query["indicator_type"] = indicator_type
            if threat_level:
                query["threat_level"] = threat_level
            if source:
                query["source"] = source
            
            docs = await collection.find(query).sort("confidence", -1).limit(limit).to_list(None)
            
            results = []
            for doc in docs:
                doc["_id"] = str(doc["_id"])
                doc["timestamp"] = doc["timestamp"].isoformat()
                doc["expires_at"] = doc["expires_at"].isoformat()
                results.append(doc)
            
            return results

        except Exception as e:
            logger.error(f"Error querying indicators: {e}")
            return []

    async def delete_indicator(
        self,
        indicator: str,
        source: Optional[str] = None
    ) -> bool:
        """
        Delete a threat indicator from the database.
        
        Args:
            indicator: The indicator value
            source: Optional source filter
            
        Returns:
            True if deleted successfully
        """
        try:
            collection = self.db[self.collection_name]
            
            query = {"indicator": indicator}
            if source:
                query["source"] = source
            
            result = await collection.delete_one(query)
            
            if result.deleted_count > 0:
                logger.info(f"Deleted threat indicator: {indicator}")
                
                # Delete from Redis cache
                if self.redis_manager and self.redis_manager.is_connected:
                    cache_key = f"threat_indicator:{indicator}:{source or '*'}"
                    client = self.redis_manager.get_client()
                    await client.delete(cache_key)
                
                return True
            
            return False

        except Exception as e:
            logger.error(f"Error deleting indicator {indicator}: {e}")
            return False

    async def bulk_delete_indicators(
        self,
        query: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Delete multiple indicators matching a query.
        
        Args:
            query: MongoDB query filter
            
        Returns:
            Dictionary with deletion results
        """
        try:
            collection = self.db[self.collection_name]
            
            result = await collection.delete_many(query)
            
            logger.info(f"Bulk deleted {result.deleted_count} indicators")
            
            return {
                "status": "success",
                "deleted_count": result.deleted_count,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error bulk deleting indicators: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def export_indicators(
        self,
        query: Optional[Dict[str, Any]] = None,
        format: str = "json"
    ) -> List[Dict[str, Any]]:
        """
        Export threat indicators for analysis or backup.
        
        Args:
            query: Optional MongoDB query filter
            format: Export format (json, csv)
            
        Returns:
            List of indicators in requested format
        """
        try:
            collection = self.db[self.collection_name]
            
            if query is None:
                query = {}
            
            docs = await collection.find(query).to_list(None)
            
            results = []
            for doc in docs:
                doc["_id"] = str(doc["_id"])
                doc["timestamp"] = doc["timestamp"].isoformat()
                doc["expires_at"] = doc["expires_at"].isoformat()
                results.append(doc)
            
            logger.info(f"Exported {len(results)} indicators")
            
            return results

        except Exception as e:
            logger.error(f"Error exporting indicators: {e}")
            return []


async def get_threat_database_manager(
    db: AsyncIOMotorDatabase,
    redis_manager: Optional[RedisConnectionManager] = None
) -> ThreatDatabaseManager:
    """
    Factory function to create threat database manager instance.
    
    Args:
        db: MongoDB database instance
        redis_manager: Optional Redis connection manager
        
    Returns:
        ThreatDatabaseManager instance
    """
    return ThreatDatabaseManager(db, redis_manager)
