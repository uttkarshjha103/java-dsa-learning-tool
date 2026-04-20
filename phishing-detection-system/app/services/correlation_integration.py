"""
Integration module for threat indicator correlation with threat intelligence service.

Provides integration between the correlation engine and the threat database manager
to enable real-time correlation of threat indicators.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.threat_indicator_correlation import (
    ThreatIndicatorCorrelationEngine,
    IndicatorCluster
)
from app.services.threat_database_manager import ThreatDatabaseManager
from app.core.redis_manager import RedisConnectionManager

logger = logging.getLogger(__name__)


class CorrelationIntegrationService:
    """
    Integrates threat indicator correlation with threat database management.
    
    Responsibilities:
    - Correlate indicators from threat database
    - Store correlation results
    - Provide correlation queries and reports
    - Update correlations as new indicators arrive
    """
    
    def __init__(
        self,
        db: AsyncIOMotorDatabase,
        threat_db_manager: ThreatDatabaseManager,
        redis_manager: Optional[RedisConnectionManager] = None
    ):
        """
        Initialize correlation integration service.
        
        Args:
            db: MongoDB database instance
            threat_db_manager: Threat database manager
            redis_manager: Optional Redis connection manager
        """
        self.db = db
        self.threat_db_manager = threat_db_manager
        self.redis_manager = redis_manager
        self.correlation_engine = ThreatIndicatorCorrelationEngine()
        self.collection_name = "threat_correlations"
    
    async def correlate_threat_database(
        self,
        indicator_type: Optional[str] = None,
        threat_level: Optional[str] = None,
        min_confidence: float = 0.0,
        limit: int = 1000
    ) -> Dict[str, Any]:
        """
        Correlate indicators from the threat database.
        
        Args:
            indicator_type: Optional filter by indicator type
            threat_level: Optional filter by threat level
            min_confidence: Minimum confidence threshold
            limit: Maximum number of indicators to correlate
            
        Returns:
            Dictionary with correlation results
        """
        try:
            # Query indicators from database
            indicators = await self.threat_db_manager.query_indicators(
                indicator_type=indicator_type,
                threat_level=threat_level,
                min_confidence=min_confidence,
                limit=limit
            )
            
            if not indicators:
                logger.info("No indicators found for correlation")
                return {
                    "status": "success",
                    "total_indicators": 0,
                    "relationships_found": 0,
                    "clusters_identified": 0,
                    "timestamp": datetime.now().isoformat()
                }
            
            # Correlate indicators
            result = self.correlation_engine.correlate_indicators(indicators)
            
            # Store correlation results
            await self._store_correlation_results(result)
            
            logger.info(f"Correlation completed: {result['relationships_found']} relationships, "
                       f"{result['clusters_identified']} clusters")
            
            return result
            
        except Exception as e:
            logger.error(f"Error correlating threat database: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def correlate_new_indicator(
        self,
        indicator: str,
        indicator_type: str,
        threat_level: str,
        confidence: float,
        source: str
    ) -> Dict[str, Any]:
        """
        Correlate a newly added indicator with existing indicators.
        
        Args:
            indicator: The indicator value
            indicator_type: Type of indicator
            threat_level: Threat level
            confidence: Confidence score
            source: Source of the indicator
            
        Returns:
            Dictionary with correlation results
        """
        try:
            # Get all indicators of the same type
            similar_indicators = await self.threat_db_manager.query_indicators(
                indicator_type=indicator_type,
                limit=500
            )
            
            # Add the new indicator
            new_indicator = {
                "indicator": indicator,
                "indicator_type": indicator_type,
                "threat_level": threat_level,
                "confidence": confidence,
                "source": source
            }
            similar_indicators.append(new_indicator)
            
            # Correlate
            result = self.correlation_engine.correlate_indicators(similar_indicators)
            
            # Get relationships for the new indicator
            relationships = self.correlation_engine.get_indicator_relationships(indicator)
            
            logger.info(f"New indicator {indicator} correlated with {len(relationships)} relationships")
            
            return {
                "status": "success",
                "indicator": indicator,
                "relationships_found": len(relationships),
                "relationships": relationships,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error correlating new indicator {indicator}: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_indicator_correlations(
        self,
        indicator: str
    ) -> Dict[str, Any]:
        """
        Get all correlations for a specific indicator.
        
        Args:
            indicator: The indicator value
            
        Returns:
            Dictionary with correlation information
        """
        try:
            # Get relationships
            relationships = self.correlation_engine.get_indicator_relationships(indicator)
            
            # Find clusters containing this indicator
            clusters = []
            for cluster_id, cluster in self.correlation_engine.clusters.items():
                if indicator in cluster.indicators:
                    clusters.append(cluster.to_dict())
            
            return {
                "status": "success",
                "indicator": indicator,
                "relationships": relationships,
                "clusters": clusters,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting correlations for {indicator}: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_cluster_indicators(
        self,
        cluster_id: str
    ) -> Dict[str, Any]:
        """
        Get all indicators in a cluster.
        
        Args:
            cluster_id: The cluster ID
            
        Returns:
            Dictionary with cluster information
        """
        try:
            cluster_details = self.correlation_engine.get_cluster_details(cluster_id)
            
            if not cluster_details:
                return {
                    "status": "error",
                    "error_message": f"Cluster {cluster_id} not found",
                    "timestamp": datetime.now().isoformat()
                }
            
            # Get detailed information for each indicator
            indicators_info = []
            for indicator_value in cluster_details["indicators"]:
                indicator_data = await self.threat_db_manager.get_indicator(indicator_value)
                if indicator_data:
                    indicators_info.append(indicator_data)
            
            return {
                "status": "success",
                "cluster_id": cluster_id,
                "cluster_type": cluster_details["cluster_type"],
                "confidence": cluster_details["confidence"],
                "threat_level": cluster_details["threat_level"],
                "patterns": cluster_details["patterns"],
                "indicators": indicators_info,
                "relationship_count": cluster_details["relationship_count"],
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting cluster indicators: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_correlation_report(self) -> Dict[str, Any]:
        """
        Get comprehensive correlation report.
        
        Returns:
            Dictionary with correlation statistics and report
        """
        try:
            # Get graph statistics
            graph_stats = self.correlation_engine.get_correlation_graph_stats()
            
            # Get cluster statistics
            clusters = list(self.correlation_engine.clusters.values())
            cluster_stats = self.correlation_engine._calculate_cluster_statistics(clusters)
            
            # Get threat database statistics
            db_stats = await self.threat_db_manager.get_database_statistics()
            
            return {
                "status": "success",
                "database_statistics": db_stats,
                "correlation_graph": graph_stats,
                "cluster_statistics": cluster_stats,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating correlation report: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _store_correlation_results(
        self,
        correlation_result: Dict[str, Any]
    ) -> bool:
        """
        Store correlation results in MongoDB.
        
        Args:
            correlation_result: Correlation result dictionary
            
        Returns:
            True if stored successfully
        """
        try:
            collection = self.db[self.collection_name]
            
            # Prepare document
            doc = {
                "timestamp": datetime.now(),
                "total_indicators": correlation_result.get("total_indicators", 0),
                "relationships_found": correlation_result.get("relationships_found", 0),
                "clusters_identified": correlation_result.get("clusters_identified", 0),
                "cluster_statistics": correlation_result.get("cluster_statistics", {}),
                "export_data": self.correlation_engine.export_correlations()
            }
            
            # Insert document
            result = await collection.insert_one(doc)
            
            logger.info(f"Stored correlation results: {result.inserted_id}")
            
            # Cache in Redis if available
            if self.redis_manager and self.redis_manager.is_connected:
                cache_key = f"correlation_results:{result.inserted_id}"
                client = self.redis_manager.get_client()
                
                import json
                await client.setex(
                    cache_key,
                    86400,  # 24 hours
                    json.dumps({
                        "total_indicators": doc["total_indicators"],
                        "relationships_found": doc["relationships_found"],
                        "clusters_identified": doc["clusters_identified"],
                        "timestamp": doc["timestamp"].isoformat()
                    })
                )
            
            return True
            
        except Exception as e:
            logger.error(f"Error storing correlation results: {e}")
            return False
    
    async def get_correlation_history(
        self,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get correlation history.
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of correlation results
        """
        try:
            collection = self.db[self.collection_name]
            
            docs = await collection.find({}).sort("timestamp", -1).limit(limit).to_list(None)
            
            results = []
            for doc in docs:
                doc["_id"] = str(doc["_id"])
                doc["timestamp"] = doc["timestamp"].isoformat()
                results.append(doc)
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting correlation history: {e}")
            return []
    
    async def identify_campaigns(
        self,
        threat_level: str = "high"
    ) -> Dict[str, Any]:
        """
        Identify phishing campaigns from correlated indicators.
        
        Args:
            threat_level: Minimum threat level to consider
            
        Returns:
            Dictionary with identified campaigns
        """
        try:
            # Get high-threat indicators
            indicators = await self.threat_db_manager.query_indicators(
                threat_level=threat_level,
                limit=1000
            )
            
            # Correlate
            result = self.correlation_engine.correlate_indicators(indicators)
            
            # Extract campaigns (clusters with typosquatting or subdomain patterns)
            campaigns = []
            for cluster_id, cluster in self.correlation_engine.clusters.items():
                if cluster.cluster_type in [
                    "typosquatting_campaign",
                    "subdomain_abuse_campaign",
                    "email_spoofing_campaign"
                ]:
                    campaigns.append({
                        "campaign_id": cluster_id,
                        "type": cluster.cluster_type,
                        "indicators": list(cluster.indicators),
                        "confidence": cluster.confidence,
                        "threat_level": cluster.threat_level,
                        "patterns": cluster.patterns,
                        "size": len(cluster.indicators)
                    })
            
            return {
                "status": "success",
                "campaigns_identified": len(campaigns),
                "campaigns": campaigns,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error identifying campaigns: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }


async def get_correlation_integration_service(
    db: AsyncIOMotorDatabase,
    threat_db_manager: ThreatDatabaseManager,
    redis_manager: Optional[RedisConnectionManager] = None
) -> CorrelationIntegrationService:
    """
    Factory function to create correlation integration service.
    
    Args:
        db: MongoDB database instance
        threat_db_manager: Threat database manager
        redis_manager: Optional Redis connection manager
        
    Returns:
        CorrelationIntegrationService instance
    """
    return CorrelationIntegrationService(db, threat_db_manager, redis_manager)
