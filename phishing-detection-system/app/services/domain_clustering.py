"""Graph-based domain clustering algorithm."""

import logging
from typing import List, Dict, Set, Optional, Tuple
import networkx as nx
from sklearn.cluster import SpectralClustering
import numpy as np

logger = logging.getLogger(__name__)


class DomainCluster:
    """Represents a cluster of related domains."""

    def __init__(self, cluster_id: int, domains: Set[str]):
        self.cluster_id = cluster_id
        self.domains = domains
        self.size = len(domains)
        self.metrics = {}

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "cluster_id": self.cluster_id,
            "domains": list(self.domains),
            "size": self.size,
            "metrics": self.metrics,
        }


class DomainClusteringEngine:
    """Detect and analyze domain clusters."""

    def __init__(self, similarity_threshold: float = 0.6):
        """Initialize clustering engine.

        Args:
            similarity_threshold: Threshold for domain similarity
        """
        self.similarity_threshold = similarity_threshold
        self.clusters = []

    def detect_clusters(self, graph: nx.DiGraph) -> List[DomainCluster]:
        """Detect clusters in domain graph.

        Args:
            graph: NetworkX domain graph

        Returns:
            List of detected clusters
        """
        try:
            if graph.number_of_nodes() == 0:
                return []

            # Convert to undirected for clustering
            undirected_graph = graph.to_undirected()

            # Use spectral clustering
            clusters = self._spectral_clustering(undirected_graph)

            # Calculate cluster metrics
            for cluster in clusters:
                cluster.metrics = self._calculate_cluster_metrics(
                    cluster.domains, undirected_graph
                )

            self.clusters = clusters
            logger.info(f"Detected {len(clusters)} clusters")
            return clusters

        except Exception as e:
            logger.error(f"Error detecting clusters: {e}")
            return []

    def _spectral_clustering(self, graph: nx.Graph) -> List[DomainCluster]:
        """Perform spectral clustering on graph.

        Args:
            graph: NetworkX graph

        Returns:
            List of clusters
        """
        try:
            nodes = list(graph.nodes())
            if len(nodes) < 2:
                return [DomainCluster(0, set(nodes))]

            # Create adjacency matrix
            adj_matrix = nx.to_numpy_array(graph, nodelist=nodes)

            # Determine optimal number of clusters
            num_clusters = max(2, min(len(nodes) // 3, 10))

            # Apply spectral clustering
            clustering = SpectralClustering(
                n_clusters=num_clusters,
                affinity="precomputed",
                random_state=42,
                assign_labels="kmeans",
            )

            # Use similarity matrix instead of adjacency
            similarity_matrix = self._compute_similarity_matrix(adj_matrix)
            labels = clustering.fit_predict(similarity_matrix)

            # Group nodes by cluster
            clusters = {}
            for node, label in zip(nodes, labels):
                if label not in clusters:
                    clusters[label] = set()
                clusters[label].add(node)

            # Create cluster objects
            cluster_objects = []
            for cluster_id, domains in clusters.items():
                cluster_objects.append(DomainCluster(cluster_id, domains))

            return cluster_objects

        except Exception as e:
            logger.error(f"Error in spectral clustering: {e}")
            # Fallback to connected components
            return self._fallback_clustering(graph)

    def _compute_similarity_matrix(self, adj_matrix: np.ndarray) -> np.ndarray:
        """Compute similarity matrix from adjacency matrix.

        Args:
            adj_matrix: Adjacency matrix

        Returns:
            Similarity matrix
        """
        try:
            # Normalize adjacency matrix
            row_sum = np.array(adj_matrix.sum(axis=1)).flatten()
            row_sum[row_sum == 0] = 1  # Avoid division by zero
            normalized = adj_matrix / row_sum[:, np.newaxis]

            # Compute similarity (Jaccard-like)
            similarity = np.dot(normalized, normalized.T)

            return similarity

        except Exception as e:
            logger.error(f"Error computing similarity matrix: {e}")
            return adj_matrix

    def _fallback_clustering(self, graph: nx.Graph) -> List[DomainCluster]:
        """Fallback clustering using connected components.

        Args:
            graph: NetworkX graph

        Returns:
            List of clusters
        """
        try:
            components = list(nx.connected_components(graph))
            clusters = []
            for cluster_id, component in enumerate(components):
                clusters.append(DomainCluster(cluster_id, component))
            return clusters

        except Exception as e:
            logger.error(f"Error in fallback clustering: {e}")
            return []

    def _calculate_cluster_metrics(
        self, domains: Set[str], graph: nx.Graph
    ) -> dict:
        """Calculate metrics for a cluster.

        Args:
            domains: Set of domains in cluster
            graph: NetworkX graph

        Returns:
            Dictionary of metrics
        """
        try:
            subgraph = graph.subgraph(domains)

            # Calculate density
            density = nx.density(subgraph)

            # Calculate average degree
            degrees = [subgraph.degree(node) for node in domains]
            avg_degree = np.mean(degrees) if degrees else 0

            # Calculate clustering coefficient
            clustering_coeff = nx.average_clustering(subgraph)

            # Calculate diameter (if connected)
            if nx.is_connected(subgraph):
                diameter = nx.diameter(subgraph)
            else:
                diameter = None

            return {
                "density": float(density),
                "average_degree": float(avg_degree),
                "clustering_coefficient": float(clustering_coeff),
                "diameter": diameter,
                "num_edges": subgraph.number_of_edges(),
            }

        except Exception as e:
            logger.error(f"Error calculating cluster metrics: {e}")
            return {}

    def identify_cluster_patterns(self, cluster: DomainCluster) -> dict:
        """Identify patterns in a cluster.

        Args:
            cluster: DomainCluster object

        Returns:
            Dictionary of identified patterns
        """
        patterns = {
            "typosquatting": [],
            "subdomain_abuse": [],
            "tld_variation": [],
            "character_substitution": [],
        }

        try:
            domains = sorted(list(cluster.domains))

            for i, domain1 in enumerate(domains):
                for domain2 in domains[i + 1 :]:
                    # Check for typosquatting
                    if self._is_typosquatting(domain1, domain2):
                        patterns["typosquatting"].append((domain1, domain2))

                    # Check for subdomain abuse
                    if self._is_subdomain_abuse(domain1, domain2):
                        patterns["subdomain_abuse"].append((domain1, domain2))

                    # Check for TLD variation
                    if self._is_tld_variation(domain1, domain2):
                        patterns["tld_variation"].append((domain1, domain2))

                    # Check for character substitution
                    if self._is_character_substitution(domain1, domain2):
                        patterns["character_substitution"].append((domain1, domain2))

            return patterns

        except Exception as e:
            logger.error(f"Error identifying patterns: {e}")
            return patterns

    def _is_typosquatting(self, domain1: str, domain2: str) -> bool:
        """Check if domains are typosquatting variants.

        Args:
            domain1: First domain
            domain2: Second domain

        Returns:
            True if likely typosquatting
        """
        try:
            # Remove TLD
            base1 = domain1.split(".")[0]
            base2 = domain2.split(".")[0]

            # Calculate edit distance
            distance = self._levenshtein_distance(base1, base2)
            max_len = max(len(base1), len(base2))

            # If edit distance is small relative to length, likely typosquatting
            return distance <= max(1, max_len // 4)

        except Exception:
            return False

    def _is_subdomain_abuse(self, domain1: str, domain2: str) -> bool:
        """Check if domains are subdomain abuse variants.

        Args:
            domain1: First domain
            domain2: Second domain

        Returns:
            True if likely subdomain abuse
        """
        try:
            # Check if one is subdomain of the other
            return domain1.endswith("." + domain2) or domain2.endswith("." + domain1)

        except Exception:
            return False

    def _is_tld_variation(self, domain1: str, domain2: str) -> bool:
        """Check if domains differ only in TLD.

        Args:
            domain1: First domain
            domain2: Second domain

        Returns:
            True if likely TLD variation
        """
        try:
            base1 = ".".join(domain1.split(".")[:-1])
            base2 = ".".join(domain2.split(".")[:-1])

            return base1 == base2 and domain1 != domain2

        except Exception:
            return False

    def _is_character_substitution(self, domain1: str, domain2: str) -> bool:
        """Check if domains use character substitution.

        Args:
            domain1: First domain
            domain2: Second domain

        Returns:
            True if likely character substitution
        """
        try:
            # Common character substitutions
            substitutions = {
                "0": "o",
                "1": "l",
                "3": "e",
                "4": "a",
                "5": "s",
                "7": "t",
                "8": "b",
            }

            # Check if domains match with substitutions
            for char, replacement in substitutions.items():
                if domain1.replace(char, replacement) == domain2:
                    return True
                if domain2.replace(char, replacement) == domain1:
                    return True

            return False

        except Exception:
            return False

    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculate Levenshtein distance between strings.

        Args:
            s1: First string
            s2: Second string

        Returns:
            Levenshtein distance
        """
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

    def get_cluster_summary(self) -> List[dict]:
        """Get summary of all clusters.

        Returns:
            List of cluster summaries
        """
        summaries = []
        for cluster in self.clusters:
            summary = {
                "cluster_id": cluster.cluster_id,
                "size": cluster.size,
                "domains": list(cluster.domains),
                "metrics": cluster.metrics,
            }
            summaries.append(summary)
        return summaries

    def merge_similar_clusters(self, similarity_threshold: float = 0.7) -> List[DomainCluster]:
        """Merge clusters that are too similar.

        Args:
            similarity_threshold: Threshold for merging

        Returns:
            List of merged clusters
        """
        try:
            if len(self.clusters) < 2:
                return self.clusters

            merged_clusters = []
            used = set()

            for i, cluster1 in enumerate(self.clusters):
                if i in used:
                    continue

                merged_domains = set(cluster1.domains)

                for j, cluster2 in enumerate(self.clusters[i + 1 :], start=i + 1):
                    if j in used:
                        continue

                    # Calculate similarity between clusters
                    similarity = self._calculate_cluster_similarity(cluster1, cluster2)

                    if similarity > similarity_threshold:
                        merged_domains.update(cluster2.domains)
                        used.add(j)

                merged_cluster = DomainCluster(len(merged_clusters), merged_domains)
                merged_clusters.append(merged_cluster)
                used.add(i)

            self.clusters = merged_clusters
            return merged_clusters

        except Exception as e:
            logger.error(f"Error merging clusters: {e}")
            return self.clusters

    def _calculate_cluster_similarity(
        self, cluster1: DomainCluster, cluster2: DomainCluster
    ) -> float:
        """Calculate similarity between two clusters.

        Args:
            cluster1: First cluster
            cluster2: Second cluster

        Returns:
            Similarity score (0-1)
        """
        try:
            # Jaccard similarity
            intersection = len(cluster1.domains & cluster2.domains)
            union = len(cluster1.domains | cluster2.domains)

            if union == 0:
                return 0.0

            return intersection / union

        except Exception:
            return 0.0
