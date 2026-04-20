"""Threat Intelligence Service for aggregating threat data from multiple sources."""

import logging
import asyncio
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum

from motor.motor_asyncio import AsyncIOMotorDatabase
from app.services.misp_client import MISPClient, MISPQueryResult, IndicatorType
from app.services.otx_client import OTXClient, OTXQueryResult
from app.core.redis_manager import RedisConnectionManager
from app.services.threat_database_manager import ThreatDatabaseManager

logger = logging.getLogger(__name__)


class ThreatLevel(Enum):
    """Threat level enumeration."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class AggregationStrategy(Enum):
    """Strategy for aggregating confidence scores from multiple sources."""
    AVERAGE = "average"  # Simple average of all confidence scores
    WEIGHTED = "weighted"  # Weighted average based on source reliability
    MAX = "max"  # Take maximum confidence score
    MIN = "min"  # Take minimum confidence score


class ThreatMatch(dict):
    """Represents a threat match from threat intelligence."""
    
    def __init__(self, source: str, indicator: str, confidence: float, 
                 threat_level: str, details: Optional[Dict[str, Any]] = None):
        super().__init__()
        self["source"] = source
        self["indicator"] = indicator
        self["confidence"] = confidence
        self["threat_level"] = threat_level
        self["details"] = details or {}
        self["timestamp"] = datetime.now().isoformat()


class AggregatedThreatResult(dict):
    """Represents aggregated threat intelligence results."""
    
    def __init__(self, indicator: str, aggregated_confidence: float, 
                 aggregated_threat_level: str, matches: List[ThreatMatch],
                 aggregation_stats: Optional[Dict[str, Any]] = None):
        super().__init__()
        self["indicator"] = indicator
        self["aggregated_confidence"] = aggregated_confidence
        self["aggregated_threat_level"] = aggregated_threat_level
        self["matches"] = matches
        self["aggregation_stats"] = aggregation_stats or {}
        self["timestamp"] = datetime.now().isoformat()
        self["is_threat"] = aggregated_confidence > 0.5


class ThreatIntelligenceService:
    """
    Service for querying and aggregating threat intelligence from multiple sources.
    
    Currently supports:
    - MISP (Malware Information Sharing Platform)
    - AlienVault OTX (Open Threat Exchange)
    - Local threat database (via Redis/MongoDB)
    
    Features:
    - Aggregation of results from multiple sources
    - Confidence score calculation and normalization
    - Deduplication of threat indicators
    - Prioritization based on threat level and confidence
    - Conflict resolution when sources disagree
    - Result ranking and sorting
    - Aggregation statistics and reporting
    """

    def __init__(self, misp_client: Optional[MISPClient] = None,
                 otx_client: Optional[OTXClient] = None,
                 redis_manager: Optional[RedisConnectionManager] = None,
                 db: Optional[AsyncIOMotorDatabase] = None,
                 threat_db_manager: Optional[ThreatDatabaseManager] = None):
        """
        Initialize threat intelligence service.
        
        Args:
            misp_client: Optional MISP client instance
            otx_client: Optional OTX client instance
            redis_manager: Optional Redis connection manager
            db: Optional MongoDB database instance
            threat_db_manager: Optional threat database manager
        """
        self.misp_client = misp_client
        self.otx_client = otx_client
        self.redis_manager = redis_manager
        self.db = db
        self.threat_db_manager = threat_db_manager
        self._cache_ttl = 24 * 3600  # 24 hours
        
        # Source reliability weights for weighted aggregation
        self._source_weights = {
            "MISP": 0.4,
            "OTX": 0.35,
            "LOCAL": 0.25
        }
        
        # Threat level priority mapping
        self._threat_level_priority = {
            ThreatLevel.CRITICAL.value: 4,
            ThreatLevel.HIGH.value: 3,
            ThreatLevel.MEDIUM.value: 2,
            ThreatLevel.LOW.value: 1,
            ThreatLevel.UNKNOWN.value: 0
        }

    async def query_indicator(
        self,
        indicator: str,
        indicator_type: Optional[str] = None,
        include_misp: bool = True,
        include_otx: bool = True,
        include_local: bool = True,
        aggregate: bool = True,
        aggregation_strategy: AggregationStrategy = AggregationStrategy.WEIGHTED
    ) -> Any:
        """
        Query threat intelligence for an indicator.
        
        Args:
            indicator: The indicator to query (domain, URL, IP, email, hash)
            indicator_type: Type of indicator (auto-detected if not provided)
            include_misp: Whether to query MISP
            include_otx: Whether to query OTX
            include_local: Whether to query local threat database
            aggregate: Whether to aggregate results from multiple sources
            aggregation_strategy: Strategy for aggregating confidence scores
            
        Returns:
            If aggregate=True: AggregatedThreatResult
            If aggregate=False: List of ThreatMatch objects
        """
        matches = []

        # Query MISP if enabled
        if include_misp and self.misp_client:
            misp_matches = await self._query_misp(indicator, indicator_type)
            matches.extend(misp_matches)

        # Query OTX if enabled
        if include_otx and self.otx_client:
            otx_matches = await self._query_otx(indicator, indicator_type)
            matches.extend(otx_matches)

        # Query local threat database if enabled
        if include_local:
            local_matches = await self._query_local_database(indicator)
            matches.extend(local_matches)

        # Aggregate results if requested
        if aggregate and matches:
            return self._aggregate_threat_matches(
                indicator, 
                matches, 
                aggregation_strategy
            )
        
        # Sort by confidence (highest first)
        matches.sort(key=lambda x: x["confidence"], reverse=True)
        return matches

    async def query_domain(self, domain: str) -> List[ThreatMatch]:
        """Query threat intelligence for a domain."""
        return await self.query_indicator(domain, "domain")

    async def query_url(self, url: str) -> List[ThreatMatch]:
        """Query threat intelligence for a URL."""
        return await self.query_indicator(url, "url")

    async def query_ip(self, ip: str) -> List[ThreatMatch]:
        """Query threat intelligence for an IP address."""
        return await self.query_indicator(ip, "ip")

    async def query_email(self, email: str) -> List[ThreatMatch]:
        """Query threat intelligence for an email address."""
        return await self.query_indicator(email, "email")

    async def query_hash(self, hash_value: str) -> List[ThreatMatch]:
        """Query threat intelligence for a file hash."""
        return await self.query_indicator(hash_value, "hash")

    async def query_multiple(
        self,
        indicators: List[str],
        include_misp: bool = True,
        include_otx: bool = True,
        include_local: bool = True
    ) -> Dict[str, List[ThreatMatch]]:
        """
        Query threat intelligence for multiple indicators.
        
        Args:
            indicators: List of indicators to query
            include_misp: Whether to query MISP
            include_otx: Whether to query OTX
            include_local: Whether to query local database
            
        Returns:
            Dictionary mapping indicators to their threat matches
        """
        tasks = [
            self.query_indicator(
                indicator,
                include_misp=include_misp,
                include_otx=include_otx,
                include_local=include_local
            )
            for indicator in indicators
        ]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return {indicator: matches for indicator, matches in zip(indicators, results)}

    async def _query_misp(
        self,
        indicator: str,
        indicator_type: Optional[str] = None
    ) -> List[ThreatMatch]:
        """Query MISP for threat intelligence."""
        try:
            if not self.misp_client:
                return []

            # Query MISP
            result = await self.misp_client.query_indicator(
                indicator,
                indicator_type=self._map_indicator_type(indicator_type),
                use_cache=True
            )

            # Convert MISP result to ThreatMatch objects
            matches = []
            if result.found:
                for event in result.events:
                    threat_level = self._get_threat_level(event.threat_level_id)
                    match = ThreatMatch(
                        source="MISP",
                        indicator=indicator,
                        confidence=result.confidence,
                        threat_level=threat_level,
                        details={
                            "event_id": event.event_id,
                            "event_uuid": event.uuid,
                            "event_info": event.info,
                            "tags": event.tags,
                            "indicators_count": len(event.indicators)
                        }
                    )
                    matches.append(match)

            return matches

        except Exception as e:
            logger.error(f"Error querying MISP for {indicator}: {e}")
            return []

    async def _query_otx(
        self,
        indicator: str,
        indicator_type: Optional[str] = None
    ) -> List[ThreatMatch]:
        """Query OTX for threat intelligence."""
        try:
            if not self.otx_client:
                return []

            # Query OTX
            result = await self.otx_client.query_indicator(
                indicator,
                use_cache=True
            )

            # Convert OTX result to ThreatMatch objects
            matches = []
            if result.found:
                for pulse in result.pulses:
                    # Determine threat level based on pulse characteristics
                    threat_level = "medium"
                    if pulse.tags:
                        if any(tag in ["malware", "botnet", "ransomware"] for tag in pulse.tags):
                            threat_level = "high"
                        elif any(tag in ["suspicious", "phishing"] for tag in pulse.tags):
                            threat_level = "medium"
                        else:
                            threat_level = "low"

                    match = ThreatMatch(
                        source="OTX",
                        indicator=indicator,
                        confidence=result.confidence,
                        threat_level=threat_level,
                        details={
                            "pulse_id": pulse.pulse_id,
                            "pulse_name": pulse.name,
                            "pulse_description": pulse.description,
                            "tags": pulse.tags,
                            "indicators_count": len(pulse.indicators),
                            "author": pulse.author_name,
                            "reputation": result.reputation
                        }
                    )
                    matches.append(match)

            return matches

        except Exception as e:
            logger.error(f"Error querying OTX for {indicator}: {e}")
            return []

    async def _query_local_database(self, indicator: str) -> List[ThreatMatch]:
        """Query local threat database (Redis/MongoDB)."""
        try:
            if not self.redis_manager or not self.redis_manager.is_connected:
                return []

            # Check Redis cache for threat indicators
            cache_key = f"threat_indicator:{indicator}"
            client = self.redis_manager.get_client()
            cached_data = await client.get(cache_key)

            if cached_data:
                logger.debug(f"Found cached threat data for {indicator}")
                # Parse cached data and return as ThreatMatch
                import json
                data = json.loads(cached_data)
                return [ThreatMatch(**data)]

            return []

        except Exception as e:
            logger.error(f"Error querying local database for {indicator}: {e}")
            return []

    async def store_threat_indicator(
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
        Store a threat indicator in the local database.
        
        Args:
            indicator: The indicator value
            indicator_type: Type of indicator
            threat_level: Threat level (low, medium, high, critical)
            confidence: Confidence score (0-1)
            source: Source of the threat data
            details: Additional details about the threat
            ttl_hours: Time to live in hours
            
        Returns:
            True if stored successfully
        """
        try:
            if not self.redis_manager or not self.redis_manager.is_connected:
                logger.warning("Redis not connected, cannot store threat indicator")
                return False

            import json

            cache_key = f"threat_indicator:{indicator}"
            threat_data = {
                "source": source,
                "indicator": indicator,
                "indicator_type": indicator_type,
                "threat_level": threat_level,
                "confidence": confidence,
                "details": details or {},
                "timestamp": datetime.now().isoformat()
            }

            # Store in Redis with TTL
            client = self.redis_manager.get_client()
            await client.setex(
                cache_key,
                ttl_hours * 3600,
                json.dumps(threat_data)
            )

            logger.info(f"Stored threat indicator: {indicator} (source: {source})")
            return True

        except Exception as e:
            logger.error(f"Error storing threat indicator {indicator}: {e}")
            return False

    async def sync_threat_feeds(self) -> Dict[str, Any]:
        """
        Synchronize threat feeds from external sources and update local database.
        
        Returns:
            Dictionary with sync results
        """
        try:
            results = {
                "timestamp": datetime.now().isoformat(),
                "sources": {},
                "total_indicators": 0,
                "database_updates": {},
                "errors": []
            }

            # Sync MISP feed
            if self.misp_client:
                misp_result = await self._sync_misp_feed()
                results["sources"]["MISP"] = misp_result
                results["total_indicators"] += misp_result.get("indicators_synced", 0)
                
                # Update local database with MISP indicators
                if self.threat_db_manager and misp_result.get("indicators"):
                    db_result = await self.threat_db_manager.batch_store_indicators(
                        misp_result["indicators"],
                        ttl_hours=24
                    )
                    results["database_updates"]["MISP"] = db_result

            # Sync OTX feed
            if self.otx_client:
                otx_result = await self._sync_otx_feed()
                results["sources"]["OTX"] = otx_result
                results["total_indicators"] += otx_result.get("indicators_synced", 0)
                
                # Update local database with OTX indicators
                if self.threat_db_manager and otx_result.get("indicators"):
                    db_result = await self.threat_db_manager.batch_store_indicators(
                        otx_result["indicators"],
                        ttl_hours=24
                    )
                    results["database_updates"]["OTX"] = db_result

            # Cleanup expired indicators
            if self.threat_db_manager:
                cleanup_result = await self.threat_db_manager.cleanup_expired_indicators()
                results["cleanup"] = cleanup_result
                
                # Get database statistics
                stats = await self.threat_db_manager.get_database_statistics()
                results["database_statistics"] = stats

            logger.info(f"Threat feed sync completed: {results}")
            return results

        except Exception as e:
            logger.error(f"Error syncing threat feeds: {e}")
            return {
                "timestamp": datetime.now().isoformat(),
                "sources": {},
                "total_indicators": 0,
                "database_updates": {},
                "errors": [str(e)]
            }

    async def _sync_misp_feed(self) -> Dict[str, Any]:
        """Sync MISP threat feed and return indicators."""
        try:
            indicators = []
            
            # Query MISP for recent events with phishing/malware attributes
            if not self.misp_client:
                return {
                    "status": "success",
                    "indicators_synced": 0,
                    "indicators": [],
                    "last_sync": datetime.now().isoformat()
                }
            
            # Get recent events (this would be implemented in MISP client)
            # For now, return empty list as placeholder
            
            result = {
                "status": "success",
                "indicators_synced": len(indicators),
                "indicators": indicators,
                "last_sync": datetime.now().isoformat()
            }

            logger.info(f"MISP feed sync completed: {len(indicators)} indicators")
            return result

        except Exception as e:
            logger.error(f"Error syncing MISP feed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "indicators_synced": 0,
                "indicators": []
            }

    async def _sync_otx_feed(self) -> Dict[str, Any]:
        """Sync OTX threat feed and return indicators."""
        try:
            indicators = []
            
            if not self.otx_client:
                return {
                    "status": "success",
                    "indicators_synced": 0,
                    "indicators": [],
                    "last_sync": datetime.now().isoformat()
                }
            
            # Query OTX for recent pulses with phishing/malware tags
            threat_tags = ["phishing", "malware", "botnet", "ransomware"]

            for tag in threat_tags:
                try:
                    pulses = await self.otx_client.get_pulses_by_tag(tag, limit=5)
                    for pulse in pulses:
                        for indicator in pulse.indicators:
                            indicators.append({
                                "indicator": indicator.indicator,
                                "indicator_type": indicator.type,
                                "threat_level": "high",
                                "confidence": 0.8,
                                "source": "OTX",
                                "details": {
                                    "pulse_id": pulse.pulse_id,
                                    "pulse_name": pulse.name,
                                    "tags": pulse.tags
                                }
                            })
                except Exception as e:
                    logger.warning(f"Error syncing OTX tag {tag}: {e}")

            result = {
                "status": "success",
                "indicators_synced": len(indicators),
                "indicators": indicators,
                "last_sync": datetime.now().isoformat()
            }

            logger.info(f"OTX feed sync completed: {len(indicators)} indicators")
            return result

        except Exception as e:
            logger.error(f"Error syncing OTX feed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "indicators_synced": 0,
                "indicators": []
            }

    def _map_indicator_type(self, indicator_type: Optional[str]) -> Optional[IndicatorType]:
        """Map indicator type string to IndicatorType enum."""
        if not indicator_type:
            return None

        type_map = {
            "domain": IndicatorType.DOMAIN,
            "url": IndicatorType.URL,
            "ip": IndicatorType.IP,
            "email": IndicatorType.EMAIL,
            "hash": IndicatorType.HASH,
            "hostname": IndicatorType.HOSTNAME,
        }

        return type_map.get(indicator_type.lower())

    @staticmethod
    def _get_threat_level(threat_level_id: int) -> str:
        """Convert MISP threat level ID to string."""
        threat_levels = {
            1: "high",
            2: "medium",
            3: "low",
            4: "undefined"
        }
        return threat_levels.get(threat_level_id, "unknown")

    def _aggregate_threat_matches(
        self,
        indicator: str,
        matches: List[ThreatMatch],
        strategy: AggregationStrategy = AggregationStrategy.WEIGHTED
    ) -> AggregatedThreatResult:
        """
        Aggregate threat matches from multiple sources.
        
        Performs:
        1. Deduplication - removes duplicate matches from same source
        2. Normalization - normalizes confidence scores
        3. Conflict resolution - handles disagreements between sources
        4. Prioritization - ranks results by threat level and confidence
        5. Statistics - calculates aggregation metrics
        
        Args:
            indicator: The indicator being analyzed
            matches: List of ThreatMatch objects from multiple sources
            strategy: Aggregation strategy to use
            
        Returns:
            AggregatedThreatResult with aggregated data
        """
        if not matches:
            return AggregatedThreatResult(
                indicator=indicator,
                aggregated_confidence=0.0,
                aggregated_threat_level=ThreatLevel.UNKNOWN.value,
                matches=[],
                aggregation_stats=self._calculate_aggregation_stats([], [])
            )
        
        # Step 1: Deduplicate matches
        deduplicated = self._deduplicate_matches(matches)
        
        # Step 2: Normalize confidence scores
        normalized = self._normalize_confidence_scores(deduplicated)
        
        # Step 3: Resolve conflicts
        resolved = self._resolve_conflicts(normalized)
        
        # Step 4: Calculate aggregated confidence and threat level
        aggregated_confidence = self._calculate_aggregated_confidence(
            resolved, 
            strategy
        )
        aggregated_threat_level = self._calculate_aggregated_threat_level(resolved)
        
        # Step 5: Prioritize and sort results
        prioritized = self._prioritize_matches(resolved)
        
        # Calculate statistics
        stats = self._calculate_aggregation_stats(matches, prioritized)
        
        return AggregatedThreatResult(
            indicator=indicator,
            aggregated_confidence=aggregated_confidence,
            aggregated_threat_level=aggregated_threat_level,
            matches=prioritized,
            aggregation_stats=stats
        )

    def _deduplicate_matches(self, matches: List[ThreatMatch]) -> List[ThreatMatch]:
        """
        Remove duplicate threat matches.
        
        Deduplication logic:
        - Same source + same threat level = keep highest confidence
        - Different sources = keep all (will be resolved later)
        
        Args:
            matches: List of ThreatMatch objects
            
        Returns:
            Deduplicated list of ThreatMatch objects
        """
        seen = {}
        deduplicated = []
        
        for match in matches:
            source = match["source"]
            threat_level = match["threat_level"]
            key = f"{source}:{threat_level}"
            
            if key not in seen:
                seen[key] = match
                deduplicated.append(match)
            else:
                # Keep the one with higher confidence
                if match["confidence"] > seen[key]["confidence"]:
                    deduplicated.remove(seen[key])
                    seen[key] = match
                    deduplicated.append(match)
        
        logger.debug(f"Deduplicated {len(matches)} matches to {len(deduplicated)}")
        return deduplicated

    def _normalize_confidence_scores(self, matches: List[ThreatMatch]) -> List[ThreatMatch]:
        """
        Normalize confidence scores across different sources.
        
        Different sources may use different confidence scales:
        - OTX: 0-1 scale
        - MISP: 0-1 scale
        - Local: 0-1 scale
        
        This ensures all scores are on 0-1 scale.
        
        Args:
            matches: List of ThreatMatch objects
            
        Returns:
            List with normalized confidence scores
        """
        normalized = []
        
        for match in matches:
            confidence = match["confidence"]
            
            # Ensure confidence is between 0 and 1
            if confidence < 0:
                confidence = 0.0
            elif confidence > 1:
                confidence = 1.0
            
            match["confidence"] = confidence
            normalized.append(match)
        
        return normalized

    def _resolve_conflicts(self, matches: List[ThreatMatch]) -> List[ThreatMatch]:
        """
        Resolve conflicts when sources disagree on threat level.
        
        Conflict resolution strategy:
        - If sources agree on threat level: keep all
        - If sources disagree: use highest threat level (conservative approach)
        - If confidence differs significantly: flag as conflicting
        
        Args:
            matches: List of ThreatMatch objects
            
        Returns:
            List with conflict resolution applied
        """
        if len(matches) <= 1:
            return matches
        
        # Group by threat level
        by_threat_level = {}
        for match in matches:
            level = match["threat_level"]
            if level not in by_threat_level:
                by_threat_level[level] = []
            by_threat_level[level].append(match)
        
        # Check for conflicts
        if len(by_threat_level) > 1:
            # Sources disagree on threat level
            # Use conservative approach: take highest threat level
            threat_levels = list(by_threat_level.keys())
            highest_level = max(
                threat_levels,
                key=lambda x: self._threat_level_priority.get(x, 0)
            )
            
            logger.warning(
                f"Conflict detected: sources disagree on threat level. "
                f"Using highest level: {highest_level}"
            )
            
            # Mark matches with conflict flag
            for match in matches:
                if match["threat_level"] != highest_level:
                    match["details"]["conflict"] = True
                    match["details"]["conflicting_levels"] = threat_levels
        
        return matches

    def _calculate_aggregated_confidence(
        self,
        matches: List[ThreatMatch],
        strategy: AggregationStrategy
    ) -> float:
        """
        Calculate aggregated confidence score from multiple sources.
        
        Strategies:
        - AVERAGE: Simple average of all confidence scores
        - WEIGHTED: Weighted average based on source reliability
        - MAX: Take maximum confidence score
        - MIN: Take minimum confidence score
        
        Args:
            matches: List of ThreatMatch objects
            strategy: Aggregation strategy to use
            
        Returns:
            Aggregated confidence score (0-1)
        """
        if not matches:
            return 0.0
        
        confidences = [m["confidence"] for m in matches]
        
        if strategy == AggregationStrategy.AVERAGE:
            return sum(confidences) / len(confidences)
        
        elif strategy == AggregationStrategy.WEIGHTED:
            total_weight = 0.0
            weighted_sum = 0.0
            
            for match in matches:
                source = match["source"]
                weight = self._source_weights.get(source, 0.2)
                confidence = match["confidence"]
                
                weighted_sum += confidence * weight
                total_weight += weight
            
            return weighted_sum / total_weight if total_weight > 0 else 0.0
        
        elif strategy == AggregationStrategy.MAX:
            return max(confidences)
        
        elif strategy == AggregationStrategy.MIN:
            return min(confidences)
        
        else:
            # Default to weighted
            return self._calculate_aggregated_confidence(
                matches,
                AggregationStrategy.WEIGHTED
            )

    def _calculate_aggregated_threat_level(self, matches: List[ThreatMatch]) -> str:
        """
        Calculate aggregated threat level from multiple sources.
        
        Uses conservative approach: takes highest threat level from any source.
        
        Args:
            matches: List of ThreatMatch objects
            
        Returns:
            Aggregated threat level string
        """
        if not matches:
            return ThreatLevel.UNKNOWN.value
        
        threat_levels = [m["threat_level"] for m in matches]
        
        # Find highest priority threat level
        highest_level = max(
            threat_levels,
            key=lambda x: self._threat_level_priority.get(x, 0)
        )
        
        return highest_level

    def _prioritize_matches(self, matches: List[ThreatMatch]) -> List[ThreatMatch]:
        """
        Prioritize and sort threat matches.
        
        Sorting criteria (in order):
        1. Threat level (highest first)
        2. Confidence score (highest first)
        3. Source reliability (most reliable first)
        
        Args:
            matches: List of ThreatMatch objects
            
        Returns:
            Sorted list of ThreatMatch objects
        """
        def sort_key(match):
            threat_level_priority = self._threat_level_priority.get(
                match["threat_level"], 0
            )
            source_weight = self._source_weights.get(match["source"], 0.2)
            confidence = match["confidence"]
            
            # Return tuple for multi-level sorting (higher values first)
            return (threat_level_priority, confidence, source_weight)
        
        sorted_matches = sorted(matches, key=sort_key, reverse=True)
        return sorted_matches

    def _calculate_aggregation_stats(
        self,
        original_matches: List[ThreatMatch],
        aggregated_matches: List[ThreatMatch]
    ) -> Dict[str, Any]:
        """
        Calculate aggregation statistics.
        
        Stats include:
        - Number of sources
        - Deduplication ratio
        - Confidence distribution
        - Threat level distribution
        - Conflicts detected
        
        Args:
            original_matches: Original matches before aggregation
            aggregated_matches: Matches after aggregation
            
        Returns:
            Dictionary with aggregation statistics
        """
        stats = {
            "total_matches_before": len(original_matches),
            "total_matches_after": len(aggregated_matches),
            "deduplication_ratio": 0.0,
            "sources_count": 0,
            "sources": [],
            "threat_level_distribution": {},
            "confidence_stats": {
                "min": 0.0,
                "max": 0.0,
                "average": 0.0
            },
            "conflicts_detected": 0
        }
        
        if original_matches:
            stats["deduplication_ratio"] = (
                1.0 - (len(aggregated_matches) / len(original_matches))
            )
        
        # Count sources
        sources = set()
        for match in aggregated_matches:
            sources.add(match["source"])
        stats["sources_count"] = len(sources)
        stats["sources"] = list(sources)
        
        # Threat level distribution
        for match in aggregated_matches:
            level = match["threat_level"]
            stats["threat_level_distribution"][level] = (
                stats["threat_level_distribution"].get(level, 0) + 1
            )
        
        # Confidence statistics
        if aggregated_matches:
            confidences = [m["confidence"] for m in aggregated_matches]
            stats["confidence_stats"]["min"] = min(confidences)
            stats["confidence_stats"]["max"] = max(confidences)
            stats["confidence_stats"]["average"] = sum(confidences) / len(confidences)
        
        # Count conflicts
        conflicts = sum(
            1 for m in aggregated_matches
            if m.get("details", {}).get("conflict", False)
        )
        stats["conflicts_detected"] = conflicts
        
        return stats

    async def close(self):
        """Close connections."""
        if self.misp_client:
            await self.misp_client.close()
        if self.otx_client:
            await self.otx_client.close()


# Global instance
_threat_intel_service: Optional[ThreatIntelligenceService] = None


async def get_threat_intelligence_service(
    misp_client: Optional[MISPClient] = None,
    otx_client: Optional[OTXClient] = None,
    redis_manager: Optional[RedisConnectionManager] = None,
    db: Optional[AsyncIOMotorDatabase] = None,
    threat_db_manager: Optional[ThreatDatabaseManager] = None
) -> ThreatIntelligenceService:
    """
    Get or create threat intelligence service instance.
    
    Args:
        misp_client: Optional MISP client instance
        otx_client: Optional OTX client instance
        redis_manager: Optional Redis connection manager
        db: Optional MongoDB database instance
        threat_db_manager: Optional threat database manager
        
    Returns:
        ThreatIntelligenceService instance
    """
    global _threat_intel_service
    if _threat_intel_service is None:
        _threat_intel_service = ThreatIntelligenceService(
            misp_client, otx_client, redis_manager, db, threat_db_manager
        )
    return _threat_intel_service
