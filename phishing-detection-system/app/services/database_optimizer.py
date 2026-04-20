"""Database query optimization utilities."""

import logging
from typing import List, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


class DatabaseOptimizer:
    """
    Database query optimizer for MongoDB.
    
    Features:
    - Index verification and creation
    - Query performance analysis
    - Compound index optimization
    - TTL index management
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize database optimizer."""
        self.db = db

    async def verify_indexes(self) -> Dict[str, List[str]]:
        """
        Verify all required indexes exist.
        
        Returns:
            Dictionary mapping collection names to list of indexes
        """
        collections = await self.db.list_collection_names()
        index_report = {}

        for collection_name in collections:
            collection = self.db[collection_name]
            indexes = await collection.index_information()
            index_report[collection_name] = list(indexes.keys())
            logger.info(f"Collection {collection_name}: {len(indexes)} indexes")

        return index_report

    async def analyze_query_performance(
        self,
        collection_name: str,
        query: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze query performance using explain().
        
        Args:
            collection_name: Collection to query
            query: Query to analyze
            
        Returns:
            Query execution statistics
        """
        collection = self.db[collection_name]
        
        try:
            # Use explain to analyze query
            explain_result = await collection.find(query).explain()
            
            execution_stats = explain_result.get("executionStats", {})
            
            analysis = {
                "collection": collection_name,
                "query": query,
                "execution_time_ms": execution_stats.get("executionTimeMillis", 0),
                "total_docs_examined": execution_stats.get("totalDocsExamined", 0),
                "total_keys_examined": execution_stats.get("totalKeysExamined", 0),
                "n_returned": execution_stats.get("nReturned", 0),
                "index_used": explain_result.get("queryPlanner", {}).get("winningPlan", {}).get("inputStage", {}).get("indexName"),
            }
            
            # Calculate efficiency
            if analysis["n_returned"] > 0:
                analysis["efficiency"] = analysis["n_returned"] / max(analysis["total_docs_examined"], 1)
            else:
                analysis["efficiency"] = 0.0
            
            logger.info(
                f"Query analysis: {collection_name} | "
                f"Time: {analysis['execution_time_ms']}ms | "
                f"Efficiency: {analysis['efficiency']:.2f}"
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            return {"error": str(e)}

    async def create_compound_indexes(self) -> None:
        """Create optimized compound indexes for common queries."""
        from pymongo import ASCENDING, DESCENDING, IndexModel
        
        # URL analyses - compound indexes for common queries
        url_analyses = self.db["url_analyses"]
        await url_analyses.create_indexes([
            IndexModel(
                [("domain", ASCENDING), ("is_phishing", ASCENDING), ("timestamp", DESCENDING)],
                name="idx_domain_phishing_time"
            ),
            IndexModel(
                [("risk_score", DESCENDING), ("timestamp", DESCENDING)],
                name="idx_risk_time"
            ),
        ])
        logger.info("Created compound indexes for url_analyses")
        
        # Email analyses - compound indexes
        email_analyses = self.db["email_analyses"]
        await email_analyses.create_indexes([
            IndexModel(
                [("sender_domain", ASCENDING), ("is_phishing", ASCENDING), ("timestamp", DESCENDING)],
                name="idx_sender_domain_phishing_time"
            ),
        ])
        logger.info("Created compound indexes for email_analyses")
        
        # Threat indicators - compound indexes
        threat_indicators = self.db["threat_indicators"]
        await threat_indicators.create_indexes([
            IndexModel(
                [("indicator_type", ASCENDING), ("confidence", DESCENDING)],
                name="idx_type_confidence"
            ),
        ])
        logger.info("Created compound indexes for threat_indicators")

    async def optimize_collection(self, collection_name: str) -> Dict[str, Any]:
        """
        Optimize a specific collection.
        
        Args:
            collection_name: Collection to optimize
            
        Returns:
            Optimization report
        """
        collection = self.db[collection_name]
        
        # Get collection stats
        stats = await self.db.command("collStats", collection_name)
        
        report = {
            "collection": collection_name,
            "count": stats.get("count", 0),
            "size_bytes": stats.get("size", 0),
            "avg_obj_size": stats.get("avgObjSize", 0),
            "storage_size": stats.get("storageSize", 0),
            "indexes": stats.get("nindexes", 0),
            "total_index_size": stats.get("totalIndexSize", 0),
        }
        
        logger.info(
            f"Collection {collection_name}: "
            f"{report['count']} docs, "
            f"{report['indexes']} indexes, "
            f"{report['total_index_size']} bytes index size"
        )
        
        return report

    async def get_slow_queries(self, threshold_ms: int = 100) -> List[Dict[str, Any]]:
        """
        Get slow queries from system profiler.
        
        Args:
            threshold_ms: Threshold in milliseconds
            
        Returns:
            List of slow queries
        """
        try:
            # Enable profiling if not already enabled
            await self.db.command("profile", 2)
            
            # Query system.profile collection
            slow_queries = []
            async for doc in self.db["system.profile"].find(
                {"millis": {"$gte": threshold_ms}}
            ).sort("millis", -1).limit(10):
                slow_queries.append({
                    "op": doc.get("op"),
                    "ns": doc.get("ns"),
                    "millis": doc.get("millis"),
                    "query": doc.get("command", {}).get("filter", {}),
                    "timestamp": doc.get("ts"),
                })
            
            return slow_queries
            
        except Exception as e:
            logger.warning(f"Could not retrieve slow queries: {e}")
            return []

    async def create_text_indexes(self) -> None:
        """Create text indexes for full-text search."""
        from pymongo import TEXT, IndexModel
        
        # Email analyses - text search on subject and body
        email_analyses = self.db["email_analyses"]
        await email_analyses.create_indexes([
            IndexModel(
                [("subject", TEXT), ("body", TEXT)],
                name="idx_email_text_search"
            ),
        ])
        logger.info("Created text indexes for email_analyses")

    async def optimize_all_collections(self) -> Dict[str, Any]:
        """
        Run optimization on all collections.
        
        Returns:
            Optimization report for all collections
        """
        collections = await self.db.list_collection_names()
        
        # Filter out system collections
        collections = [c for c in collections if not c.startswith("system.")]
        
        report = {}
        for collection_name in collections:
            try:
                report[collection_name] = await self.optimize_collection(collection_name)
            except Exception as e:
                logger.error(f"Error optimizing {collection_name}: {e}")
                report[collection_name] = {"error": str(e)}
        
        return report


async def get_database_optimizer(db: AsyncIOMotorDatabase) -> DatabaseOptimizer:
    """Get database optimizer instance."""
    return DatabaseOptimizer(db)
