"""
Threat Indicator Correlation Engine

Correlates threat indicators to identify relationships, patterns, and campaigns.
Links related indicators together to provide comprehensive threat intelligence.
"""

import logging
from typing import Dict, List, Set, Optional, Tuple, Any
from datetime import datetime
from collections import defaultdict
import re
from urllib.parse import urlparse
import networkx as nx
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class IndicatorRelationship:
    """Represents a relationship between two indicators."""
    source_indicator: str
    target_indicator: str
    relationship_type: str  # "domain_ip", "url_domain", "email_domain", "typosquatting", etc.
    confidence: float  # 0.0 to 1.0
    evidence: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "source_indicator": self.source_indicator,
            "target_indicator": self.target_indicator,
            "relationship_type": self.relationship_type,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class IndicatorCluster:
    """Represents a cluster of correlated indicators."""
    cluster_id: str
    indicators: Set[str] = field(default_factory=set)
    relationships: List[IndicatorRelationship] = field(default_factory=list)
    cluster_type: str = "unknown"  # "campaign", "infrastructure", "actor", etc.
    confidence: float = 0.0
    patterns: List[str] = field(default_factory=list)
    threat_level: str = "unknown"
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "cluster_id": self.cluster_id,
            "indicators": list(self.indicators),
            "relationship_count": len(self.relationships),
            "cluster_type": self.cluster_type,
            "confidence": self.confidence,
            "patterns": self.patterns,
            "threat_level": self.threat_level,
            "timestamp": self.timestamp.isoformat()
        }


class ThreatIndicatorCorrelationEngine:
    """
    Correlates threat indicators to identify relationships and patterns.
    
    Capabilities:
    - Link related indicators (domains, URLs, IPs, emails)
    - Detect pattern relationships (typosquatting, subdomain abuse, etc.)
    - Build relationship graphs
    - Identify indicator clusters and campaigns
    - Calculate correlation confidence scores
    - Generate correlation statistics and reports
    """
    
    def __init__(self):
        """Initialize correlation engine."""
        self.relationships: Dict[str, List[IndicatorRelationship]] = defaultdict(list)
        self.clusters: Dict[str, IndicatorCluster] = {}
        self.correlation_graph = nx.Graph()
        
        # Correlation thresholds
        self.typosquatting_threshold = 0.75
        self.subdomain_threshold = 0.85
        self.ip_correlation_threshold = 0.80
        self.email_domain_threshold = 0.90
        
    def correlate_indicators(
        self,
        indicators: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Correlate a list of threat indicators.
        
        Args:
            indicators: List of indicator dictionaries with keys:
                - indicator: The indicator value
                - indicator_type: Type (domain, url, ip, email, hash)
                - threat_level: Threat level
                - confidence: Confidence score
                - source: Source of the indicator
                
        Returns:
            Dictionary with correlation results
        """
        try:
            if not indicators:
                return {
                    "status": "success",
                    "total_indicators": 0,
                    "relationships_found": 0,
                    "clusters_identified": 0,
                    "timestamp": datetime.now().isoformat()
                }
            
            # Clear previous correlations
            self.relationships.clear()
            self.clusters.clear()
            self.correlation_graph.clear()
            
            # Add indicators to graph
            for ind in indicators:
                indicator_value = ind.get("indicator")
                if indicator_value:
                    self.correlation_graph.add_node(
                        indicator_value,
                        indicator_type=ind.get("indicator_type"),
                        threat_level=ind.get("threat_level"),
                        confidence=ind.get("confidence", 0.0),
                        source=ind.get("source")
                    )
            
            # Find relationships between indicators
            relationships = self._find_relationships(indicators)
            
            # Add relationships to graph
            for rel in relationships:
                self.correlation_graph.add_edge(
                    rel.source_indicator,
                    rel.target_indicator,
                    relationship_type=rel.relationship_type,
                    confidence=rel.confidence,
                    evidence=rel.evidence
                )
                self.relationships[rel.source_indicator].append(rel)
            
            # Identify clusters
            clusters = self._identify_clusters()
            
            # Calculate cluster statistics
            cluster_stats = self._calculate_cluster_statistics(clusters)
            
            logger.info(f"Correlation completed: {len(relationships)} relationships, "
                       f"{len(clusters)} clusters identified")
            
            return {
                "status": "success",
                "total_indicators": len(indicators),
                "relationships_found": len(relationships),
                "clusters_identified": len(clusters),
                "cluster_statistics": cluster_stats,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error correlating indicators: {e}")
            return {
                "status": "error",
                "error_message": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _find_relationships(
        self,
        indicators: List[Dict[str, Any]]
    ) -> List[IndicatorRelationship]:
        """
        Find relationships between indicators.
        
        Args:
            indicators: List of indicators
            
        Returns:
            List of identified relationships
        """
        relationships = []
        
        # Group indicators by type for efficient comparison
        by_type = defaultdict(list)
        for ind in indicators:
            by_type[ind.get("indicator_type")].append(ind)
        
        # Check domain-to-domain relationships
        if "domain" in by_type:
            domain_rels = self._find_domain_relationships(by_type["domain"])
            relationships.extend(domain_rels)
        
        # Check URL-to-domain relationships
        if "url" in by_type and "domain" in by_type:
            url_domain_rels = self._find_url_domain_relationships(
                by_type["url"],
                by_type["domain"]
            )
            relationships.extend(url_domain_rels)
        
        # Check email-to-domain relationships
        if "email" in by_type and "domain" in by_type:
            email_domain_rels = self._find_email_domain_relationships(
                by_type["email"],
                by_type["domain"]
            )
            relationships.extend(email_domain_rels)
        
        # Check IP-to-domain relationships
        if "ip" in by_type and "domain" in by_type:
            ip_domain_rels = self._find_ip_domain_relationships(
                by_type["ip"],
                by_type["domain"]
            )
            relationships.extend(ip_domain_rels)
        
        return relationships
    
    def _find_domain_relationships(
        self,
        domains: List[Dict[str, Any]]
    ) -> List[IndicatorRelationship]:
        """Find relationships between domains."""
        relationships = []
        
        for i, domain1 in enumerate(domains):
            for domain2 in domains[i+1:]:
                d1 = domain1.get("indicator")
                d2 = domain2.get("indicator")
                
                if not d1 or not d2:
                    continue
                
                # Check for typosquatting
                typo_score = self._calculate_typosquatting_score(d1, d2)
                if typo_score >= self.typosquatting_threshold:
                    rel = IndicatorRelationship(
                        source_indicator=d1,
                        target_indicator=d2,
                        relationship_type="typosquatting",
                        confidence=typo_score,
                        evidence=[
                            f"Levenshtein distance indicates typosquatting pattern",
                            f"Similarity score: {typo_score:.2f}"
                        ]
                    )
                    relationships.append(rel)
                
                # Check for subdomain abuse
                subdomain_score = self._calculate_subdomain_score(d1, d2)
                if subdomain_score >= self.subdomain_threshold:
                    rel = IndicatorRelationship(
                        source_indicator=d1,
                        target_indicator=d2,
                        relationship_type="subdomain_abuse",
                        confidence=subdomain_score,
                        evidence=[
                            f"Subdomain relationship detected",
                            f"Similarity score: {subdomain_score:.2f}"
                        ]
                    )
                    relationships.append(rel)
                
                # Check for TLD variation
                tld_score = self._calculate_tld_variation_score(d1, d2)
                if tld_score >= 0.85:
                    rel = IndicatorRelationship(
                        source_indicator=d1,
                        target_indicator=d2,
                        relationship_type="tld_variation",
                        confidence=tld_score,
                        evidence=[
                            f"TLD variation pattern detected",
                            f"Similarity score: {tld_score:.2f}"
                        ]
                    )
                    relationships.append(rel)
        
        return relationships
    
    def _find_url_domain_relationships(
        self,
        urls: List[Dict[str, Any]],
        domains: List[Dict[str, Any]]
    ) -> List[IndicatorRelationship]:
        """Find relationships between URLs and domains."""
        relationships = []
        
        for url_ind in urls:
            url = url_ind.get("indicator")
            if not url:
                continue
            
            try:
                parsed_url = urlparse(url)
                url_domain = parsed_url.netloc.lower()
                
                for domain_ind in domains:
                    domain = domain_ind.get("indicator", "").lower()
                    
                    if not domain:
                        continue
                    
                    # Check if URL contains domain
                    if url_domain == domain or url_domain.endswith("." + domain):
                        rel = IndicatorRelationship(
                            source_indicator=url,
                            target_indicator=domain,
                            relationship_type="url_domain",
                            confidence=0.95,
                            evidence=[
                                f"URL contains domain",
                                f"URL domain: {url_domain}"
                            ]
                        )
                        relationships.append(rel)
            except Exception as e:
                logger.warning(f"Error parsing URL {url}: {e}")
        
        return relationships
    
    def _find_email_domain_relationships(
        self,
        emails: List[Dict[str, Any]],
        domains: List[Dict[str, Any]]
    ) -> List[IndicatorRelationship]:
        """Find relationships between emails and domains."""
        relationships = []
        
        for email_ind in emails:
            email = email_ind.get("indicator", "").lower()
            if not email or "@" not in email:
                continue
            
            email_domain = email.split("@")[1]
            
            for domain_ind in domains:
                domain = domain_ind.get("indicator", "").lower()
                
                if not domain:
                    continue
                
                # Check if email domain matches or is subdomain
                if email_domain == domain or email_domain.endswith("." + domain):
                    rel = IndicatorRelationship(
                        source_indicator=email,
                        target_indicator=domain,
                        relationship_type="email_domain",
                        confidence=0.98,
                        evidence=[
                            f"Email uses domain",
                            f"Email domain: {email_domain}"
                        ]
                    )
                    relationships.append(rel)
        
        return relationships
    
    def _find_ip_domain_relationships(
        self,
        ips: List[Dict[str, Any]],
        domains: List[Dict[str, Any]]
    ) -> List[IndicatorRelationship]:
        """Find relationships between IPs and domains."""
        relationships = []
        
        # This would typically require DNS lookups or passive DNS data
        # For now, we'll implement a basic structure
        for ip_ind in ips:
            ip = ip_ind.get("indicator")
            if not ip:
                continue
            
            # In a real implementation, you would:
            # 1. Query passive DNS databases
            # 2. Check DNS resolution history
            # 3. Correlate with domain registration data
            
            # Placeholder for IP-domain correlation
            logger.debug(f"IP-domain correlation for {ip} would require DNS data")
        
        return relationships
    
    def _identify_clusters(self) -> List[IndicatorCluster]:
        """
        Identify clusters of correlated indicators.
        
        Returns:
            List of indicator clusters
        """
        clusters = []
        
        # Find connected components in the correlation graph
        connected_components = list(nx.connected_components(self.correlation_graph))
        
        for i, component in enumerate(connected_components):
            if len(component) < 2:
                continue  # Skip single-indicator components
            
            cluster_id = f"cluster_{i}_{datetime.now().timestamp()}"
            
            # Extract relationships for this cluster
            cluster_relationships = []
            for node in component:
                if node in self.relationships:
                    for rel in self.relationships[node]:
                        if rel.target_indicator in component:
                            cluster_relationships.append(rel)
            
            # Determine cluster type
            cluster_type = self._determine_cluster_type(component, cluster_relationships)
            
            # Calculate cluster confidence
            cluster_confidence = self._calculate_cluster_confidence(cluster_relationships)
            
            # Identify patterns
            patterns = self._identify_cluster_patterns(component, cluster_relationships)
            
            # Determine threat level
            threat_level = self._determine_cluster_threat_level(component)
            
            cluster = IndicatorCluster(
                cluster_id=cluster_id,
                indicators=component,
                relationships=cluster_relationships,
                cluster_type=cluster_type,
                confidence=cluster_confidence,
                patterns=patterns,
                threat_level=threat_level
            )
            
            clusters.append(cluster)
            self.clusters[cluster_id] = cluster
        
        return clusters
    
    def _determine_cluster_type(
        self,
        indicators: Set[str],
        relationships: List[IndicatorRelationship]
    ) -> str:
        """Determine the type of cluster."""
        if not relationships:
            return "unknown"
        
        # Count relationship types
        rel_types = defaultdict(int)
        for rel in relationships:
            rel_types[rel.relationship_type] += 1
        
        # Determine cluster type based on dominant relationship type
        if rel_types.get("typosquatting", 0) > rel_types.get("subdomain_abuse", 0):
            return "typosquatting_campaign"
        elif rel_types.get("subdomain_abuse", 0) > 0:
            return "subdomain_abuse_campaign"
        elif rel_types.get("url_domain", 0) > 0:
            return "phishing_infrastructure"
        elif rel_types.get("email_domain", 0) > 0:
            return "email_spoofing_campaign"
        else:
            return "infrastructure_cluster"
    
    def _calculate_cluster_confidence(
        self,
        relationships: List[IndicatorRelationship]
    ) -> float:
        """Calculate overall confidence for a cluster."""
        if not relationships:
            return 0.0
        
        # Average confidence of all relationships
        total_confidence = sum(rel.confidence for rel in relationships)
        return total_confidence / len(relationships)
    
    def _identify_cluster_patterns(
        self,
        indicators: Set[str],
        relationships: List[IndicatorRelationship]
    ) -> List[str]:
        """Identify patterns in a cluster."""
        patterns = []
        
        # Check for typosquatting pattern
        typo_rels = [r for r in relationships if r.relationship_type == "typosquatting"]
        if typo_rels:
            patterns.append("typosquatting")
        
        # Check for subdomain abuse pattern
        subdomain_rels = [r for r in relationships if r.relationship_type == "subdomain_abuse"]
        if subdomain_rels:
            patterns.append("subdomain_abuse")
        
        # Check for TLD variation pattern
        tld_rels = [r for r in relationships if r.relationship_type == "tld_variation"]
        if tld_rels:
            patterns.append("tld_variation")
        
        # Check for character substitution pattern
        if self._has_character_substitution(indicators):
            patterns.append("character_substitution")
        
        # Check for homograph pattern
        if self._has_homograph_pattern(indicators):
            patterns.append("homograph_attack")
        
        return patterns
    
    def _determine_cluster_threat_level(self, indicators: Set[str]) -> str:
        """Determine threat level for a cluster."""
        # Get threat levels from graph nodes
        threat_levels = []
        for indicator in indicators:
            if indicator in self.correlation_graph.nodes:
                threat_level = self.correlation_graph.nodes[indicator].get("threat_level")
                if threat_level:
                    threat_levels.append(threat_level)
        
        # Determine overall threat level
        if "critical" in threat_levels:
            return "critical"
        elif "high" in threat_levels:
            return "high"
        elif "medium" in threat_levels:
            return "medium"
        else:
            return "low"
    
    def _calculate_typosquatting_score(self, domain1: str, domain2: str) -> float:
        """Calculate typosquatting similarity score."""
        # Normalize domains
        d1 = domain1.lower().replace("www.", "")
        d2 = domain2.lower().replace("www.", "")
        
        # Remove TLD for comparison
        d1_base = ".".join(d1.split(".")[:-1])
        d2_base = ".".join(d2.split(".")[:-1])
        
        # Calculate Levenshtein distance
        distance = self._levenshtein_distance(d1_base, d2_base)
        max_len = max(len(d1_base), len(d2_base))
        
        if max_len == 0:
            return 0.0
        
        # Convert distance to similarity score
        similarity = 1.0 - (distance / max_len)
        return similarity
    
    def _calculate_subdomain_score(self, domain1: str, domain2: str) -> float:
        """Calculate subdomain relationship score."""
        d1 = domain1.lower()
        d2 = domain2.lower()
        
        # Check if one is subdomain of the other
        if d1.endswith("." + d2):
            return 0.95
        elif d2.endswith("." + d1):
            return 0.95
        
        return 0.0
    
    def _calculate_tld_variation_score(self, domain1: str, domain2: str) -> float:
        """Calculate TLD variation similarity score."""
        d1 = domain1.lower()
        d2 = domain2.lower()
        
        # Extract base domain (without TLD)
        d1_parts = d1.split(".")
        d2_parts = d2.split(".")
        
        if len(d1_parts) < 2 or len(d2_parts) < 2:
            return 0.0
        
        d1_base = ".".join(d1_parts[:-1])
        d2_base = ".".join(d2_parts[:-1])
        
        # Check if base domains are identical
        if d1_base == d2_base:
            return 0.95
        
        return 0.0
    
    def _has_character_substitution(self, indicators: Set[str]) -> bool:
        """Check if indicators show character substitution pattern."""
        # Common character substitutions: 0->O, 1->l, 5->S, etc.
        substitutions = {
            "0": "o", "1": "l", "5": "s", "3": "e",
            "4": "a", "7": "t", "8": "b"
        }
        
        for i, ind1 in enumerate(list(indicators)):
            for ind2 in list(indicators)[i+1:]:
                # Check if substitution pattern exists
                for digit, letter in substitutions.items():
                    if digit in ind1 and letter in ind2:
                        return True
        
        return False
    
    def _has_homograph_pattern(self, indicators: Set[str]) -> bool:
        """Check if indicators show homograph attack pattern."""
        # Homograph attacks use visually similar characters
        # e.g., Cyrillic 'а' (U+0430) vs Latin 'a' (U+0061)
        
        for i, ind1 in enumerate(list(indicators)):
            for ind2 in list(indicators)[i+1:]:
                # Check for mixed character sets
                if self._has_mixed_scripts(ind1, ind2):
                    return True
        
        return False
    
    def _has_mixed_scripts(self, str1: str, str2: str) -> bool:
        """Check if strings use mixed character scripts."""
        # Simplified check for mixed scripts
        # In production, use proper Unicode script detection
        try:
            str1.encode('ascii')
            str2.encode('ascii')
            return False
        except UnicodeEncodeError:
            return True
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculate Levenshtein distance between two strings."""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    def _calculate_cluster_statistics(
        self,
        clusters: List[IndicatorCluster]
    ) -> Dict[str, Any]:
        """Calculate statistics for identified clusters."""
        if not clusters:
            return {
                "total_clusters": 0,
                "average_cluster_size": 0,
                "cluster_types": {},
                "threat_level_distribution": {}
            }
        
        # Count by cluster type
        type_counts = defaultdict(int)
        for cluster in clusters:
            type_counts[cluster.cluster_type] += 1
        
        # Count by threat level
        threat_counts = defaultdict(int)
        for cluster in clusters:
            threat_counts[cluster.threat_level] += 1
        
        # Calculate average cluster size
        total_indicators = sum(len(cluster.indicators) for cluster in clusters)
        avg_size = total_indicators / len(clusters) if clusters else 0
        
        # Calculate average confidence
        avg_confidence = sum(cluster.confidence for cluster in clusters) / len(clusters) if clusters else 0
        
        return {
            "total_clusters": len(clusters),
            "total_indicators_in_clusters": total_indicators,
            "average_cluster_size": avg_size,
            "average_cluster_confidence": avg_confidence,
            "cluster_types": dict(type_counts),
            "threat_level_distribution": dict(threat_counts),
            "patterns_identified": self._get_all_patterns(clusters)
        }
    
    def _get_all_patterns(self, clusters: List[IndicatorCluster]) -> Dict[str, int]:
        """Get count of all patterns identified."""
        pattern_counts = defaultdict(int)
        for cluster in clusters:
            for pattern in cluster.patterns:
                pattern_counts[pattern] += 1
        return dict(pattern_counts)
    
    def get_indicator_relationships(
        self,
        indicator: str
    ) -> List[Dict[str, Any]]:
        """
        Get all relationships for a specific indicator.
        
        Args:
            indicator: The indicator value
            
        Returns:
            List of relationships
        """
        if indicator not in self.relationships:
            return []
        
        return [rel.to_dict() for rel in self.relationships[indicator]]
    
    def get_cluster_details(
        self,
        cluster_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a cluster.
        
        Args:
            cluster_id: The cluster ID
            
        Returns:
            Cluster details or None
        """
        if cluster_id not in self.clusters:
            return None
        
        cluster = self.clusters[cluster_id]
        return {
            "cluster_id": cluster.cluster_id,
            "indicators": list(cluster.indicators),
            "relationships": [rel.to_dict() for rel in cluster.relationships],
            "cluster_type": cluster.cluster_type,
            "confidence": cluster.confidence,
            "patterns": cluster.patterns,
            "threat_level": cluster.threat_level,
            "timestamp": cluster.timestamp.isoformat()
        }
    
    def get_correlation_graph_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the correlation graph.
        
        Returns:
            Graph statistics
        """
        return {
            "total_nodes": self.correlation_graph.number_of_nodes(),
            "total_edges": self.correlation_graph.number_of_edges(),
            "connected_components": nx.number_connected_components(self.correlation_graph),
            "average_degree": sum(dict(self.correlation_graph.degree()).values()) / max(
                self.correlation_graph.number_of_nodes(), 1
            ),
            "density": nx.density(self.correlation_graph) if self.correlation_graph.number_of_nodes() > 0 else 0
        }
    
    def export_correlations(self) -> Dict[str, Any]:
        """
        Export all correlations and clusters.
        
        Returns:
            Dictionary with all correlation data
        """
        return {
            "relationships": {
                indicator: [rel.to_dict() for rel in rels]
                for indicator, rels in self.relationships.items()
            },
            "clusters": {
                cluster_id: cluster.to_dict()
                for cluster_id, cluster in self.clusters.items()
            },
            "graph_statistics": self.get_correlation_graph_stats(),
            "timestamp": datetime.now().isoformat()
        }


async def get_threat_indicator_correlation_engine() -> ThreatIndicatorCorrelationEngine:
    """
    Factory function to create correlation engine instance.
    
    Returns:
        ThreatIndicatorCorrelationEngine instance
    """
    return ThreatIndicatorCorrelationEngine()
