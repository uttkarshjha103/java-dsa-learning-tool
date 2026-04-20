"""NetworkX-based domain graph for relationship analysis."""

import logging
from typing import List, Dict, Optional, Set, Tuple
import networkx as nx
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class DomainNode:
    """Represents a domain node in the graph."""

    def __init__(
        self,
        domain: str,
        is_phishing: bool = False,
        confidence: float = 0.0,
        first_seen: Optional[datetime] = None,
        last_seen: Optional[datetime] = None,
    ):
        self.domain = domain
        self.is_phishing = is_phishing
        self.confidence = confidence
        self.first_seen = first_seen or datetime.utcnow()
        self.last_seen = last_seen or datetime.utcnow()
        self.metadata = {}

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "domain": self.domain,
            "is_phishing": self.is_phishing,
            "confidence": float(self.confidence),
            "first_seen": self.first_seen.isoformat() if self.first_seen else None,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "metadata": self.metadata,
        }


class DomainEdge:
    """Represents a relationship between domains."""

    def __init__(
        self,
        source: str,
        target: str,
        relationship_type: str,
        strength: float = 0.5,
        metadata: Optional[dict] = None,
    ):
        self.source = source
        self.target = target
        self.relationship_type = relationship_type
        self.strength = strength
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "source": self.source,
            "target": self.target,
            "relationship_type": self.relationship_type,
            "strength": float(self.strength),
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
        }


class DomainGraph:
    """Graph-based domain relationship management."""

    # Relationship types
    RELATIONSHIP_TYPES = {
        "similar_domain": "Domains are similar (typosquatting)",
        "shared_ip": "Domains share IP address",
        "shared_registrar": "Domains share registrar",
        "shared_nameserver": "Domains share nameserver",
        "similar_content": "Domains have similar content",
        "campaign_related": "Domains part of same campaign",
        "infrastructure": "Domains share infrastructure",
    }

    def __init__(self):
        """Initialize domain graph."""
        self.graph = nx.DiGraph()
        self.nodes_data = {}
        self.edges_data = {}

    def add_domain(
        self,
        domain: str,
        is_phishing: bool = False,
        confidence: float = 0.0,
        metadata: Optional[dict] = None,
    ) -> bool:
        """Add domain node to graph.

        Args:
            domain: Domain name
            is_phishing: Whether domain is phishing
            confidence: Confidence score
            metadata: Additional metadata

        Returns:
            True if added, False if already exists
        """
        try:
            if domain in self.graph:
                return False

            node = DomainNode(domain, is_phishing, confidence)
            if metadata:
                node.metadata = metadata

            self.graph.add_node(domain)
            self.nodes_data[domain] = node

            logger.debug(f"Added domain node: {domain}")
            return True

        except Exception as e:
            logger.error(f"Error adding domain: {e}")
            return False

    def add_relationship(
        self,
        source: str,
        target: str,
        relationship_type: str,
        strength: float = 0.5,
        metadata: Optional[dict] = None,
    ) -> bool:
        """Add relationship edge between domains.

        Args:
            source: Source domain
            target: Target domain
            relationship_type: Type of relationship
            strength: Relationship strength (0-1)
            metadata: Additional metadata

        Returns:
            True if added, False otherwise
        """
        try:
            # Ensure both nodes exist
            if source not in self.graph:
                self.add_domain(source)
            if target not in self.graph:
                self.add_domain(target)

            # Add edge
            edge_key = f"{source}-{target}-{relationship_type}"
            edge = DomainEdge(source, target, relationship_type, strength, metadata)

            self.graph.add_edge(source, target, weight=strength, type=relationship_type)
            self.edges_data[edge_key] = edge

            logger.debug(f"Added relationship: {source} -> {target} ({relationship_type})")
            return True

        except Exception as e:
            logger.error(f"Error adding relationship: {e}")
            return False

    def get_domain_neighbors(self, domain: str, depth: int = 1) -> Dict[str, List[str]]:
        """Get neighboring domains.

        Args:
            domain: Domain to query
            depth: Traversal depth

        Returns:
            Dictionary of neighbors by relationship type
        """
        try:
            if domain not in self.graph:
                return {}

            neighbors = {}

            # Get successors (outgoing edges)
            for successor in nx.descendants(self.graph, domain):
                edge_data = self.graph.get_edge_data(domain, successor)
                if edge_data:
                    rel_type = edge_data.get("type", "unknown")
                    if rel_type not in neighbors:
                        neighbors[rel_type] = []
                    neighbors[rel_type].append(successor)

            # Get predecessors (incoming edges)
            for predecessor in nx.ancestors(self.graph, domain):
                edge_data = self.graph.get_edge_data(predecessor, domain)
                if edge_data:
                    rel_type = edge_data.get("type", "unknown")
                    if rel_type not in neighbors:
                        neighbors[rel_type] = []
                    neighbors[rel_type].append(predecessor)

            return neighbors

        except Exception as e:
            logger.error(f"Error getting neighbors: {e}")
            return {}

    def find_shortest_path(self, source: str, target: str) -> Optional[List[str]]:
        """Find shortest path between two domains.

        Args:
            source: Source domain
            target: Target domain

        Returns:
            List of domains in path, or None if no path exists
        """
        try:
            if source not in self.graph or target not in self.graph:
                return None

            path = nx.shortest_path(self.graph, source, target)
            return path

        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None
        except Exception as e:
            logger.error(f"Error finding path: {e}")
            return None

    def get_connected_components(self) -> List[Set[str]]:
        """Get connected components in graph.

        Returns:
            List of sets of connected domains
        """
        try:
            # Convert to undirected for component analysis
            undirected = self.graph.to_undirected()
            components = list(nx.connected_components(undirected))
            return components

        except Exception as e:
            logger.error(f"Error getting components: {e}")
            return []

    def calculate_centrality(self, domain: str) -> dict:
        """Calculate centrality metrics for domain.

        Args:
            domain: Domain to analyze

        Returns:
            Dictionary of centrality metrics
        """
        try:
            if domain not in self.graph:
                return {}

            # Calculate various centrality measures
            degree_centrality = nx.degree_centrality(self.graph)
            betweenness_centrality = nx.betweenness_centrality(self.graph)
            closeness_centrality = nx.closeness_centrality(self.graph)

            return {
                "degree_centrality": float(degree_centrality.get(domain, 0.0)),
                "betweenness_centrality": float(betweenness_centrality.get(domain, 0.0)),
                "closeness_centrality": float(closeness_centrality.get(domain, 0.0)),
                "in_degree": self.graph.in_degree(domain),
                "out_degree": self.graph.out_degree(domain),
            }

        except Exception as e:
            logger.error(f"Error calculating centrality: {e}")
            return {}

    def detect_cycles(self) -> List[List[str]]:
        """Detect cycles in graph.

        Returns:
            List of cycles (each cycle is a list of domains)
        """
        try:
            cycles = list(nx.simple_cycles(self.graph))
            return cycles

        except Exception as e:
            logger.error(f"Error detecting cycles: {e}")
            return []

    def get_graph_statistics(self) -> dict:
        """Get overall graph statistics.

        Returns:
            Dictionary of graph statistics
        """
        try:
            return {
                "num_nodes": self.graph.number_of_nodes(),
                "num_edges": self.graph.number_of_edges(),
                "density": float(nx.density(self.graph)),
                "num_components": nx.number_connected_components(self.graph.to_undirected()),
                "avg_degree": float(sum(dict(self.graph.degree()).values()) / max(self.graph.number_of_nodes(), 1)),
            }

        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}

    def save_to_file(self, filepath: str) -> bool:
        """Save graph to file.

        Args:
            filepath: Path to save file

        Returns:
            True if successful, False otherwise
        """
        try:
            # Prepare data for serialization
            nodes_data = {}
            for domain, node in self.nodes_data.items():
                nodes_data[domain] = node.to_dict()

            edges_data = []
            for edge_key, edge in self.edges_data.items():
                edges_data.append(edge.to_dict())

            data = {
                "nodes": nodes_data,
                "edges": edges_data,
                "saved_at": datetime.utcnow().isoformat(),
            }

            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)

            logger.info(f"Graph saved to {filepath}")
            return True

        except Exception as e:
            logger.error(f"Error saving graph: {e}")
            return False

    def load_from_file(self, filepath: str) -> bool:
        """Load graph from file.

        Args:
            filepath: Path to load file

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(filepath, "r") as f:
                data = json.load(f)

            # Clear existing graph
            self.graph.clear()
            self.nodes_data.clear()
            self.edges_data.clear()

            # Load nodes
            for domain, node_data in data.get("nodes", {}).items():
                self.add_domain(
                    domain,
                    is_phishing=node_data.get("is_phishing", False),
                    confidence=node_data.get("confidence", 0.0),
                    metadata=node_data.get("metadata", {}),
                )

            # Load edges
            for edge_data in data.get("edges", []):
                self.add_relationship(
                    edge_data["source"],
                    edge_data["target"],
                    edge_data["relationship_type"],
                    strength=edge_data.get("strength", 0.5),
                    metadata=edge_data.get("metadata", {}),
                )

            logger.info(f"Graph loaded from {filepath}")
            return True

        except Exception as e:
            logger.error(f"Error loading graph: {e}")
            return False

    def export_to_dict(self) -> dict:
        """Export graph to dictionary format.

        Returns:
            Dictionary representation of graph
        """
        try:
            nodes = {}
            for domain, node in self.nodes_data.items():
                nodes[domain] = node.to_dict()

            edges = []
            for edge_key, edge in self.edges_data.items():
                edges.append(edge.to_dict())

            return {
                "nodes": nodes,
                "edges": edges,
                "statistics": self.get_graph_statistics(),
            }

        except Exception as e:
            logger.error(f"Error exporting graph: {e}")
            return {}

    def get_phishing_domains(self) -> List[str]:
        """Get all phishing domains in graph.

        Returns:
            List of phishing domains
        """
        phishing_domains = []
        for domain, node in self.nodes_data.items():
            if node.is_phishing:
                phishing_domains.append(domain)
        return phishing_domains

    def get_domain_info(self, domain: str) -> Optional[dict]:
        """Get detailed information about a domain.

        Args:
            domain: Domain to query

        Returns:
            Dictionary with domain information or None
        """
        try:
            if domain not in self.nodes_data:
                return None

            node = self.nodes_data[domain]
            neighbors = self.get_domain_neighbors(domain)
            centrality = self.calculate_centrality(domain)

            return {
                "domain": domain,
                "node_info": node.to_dict(),
                "neighbors": neighbors,
                "centrality": centrality,
            }

        except Exception as e:
            logger.error(f"Error getting domain info: {e}")
            return None
