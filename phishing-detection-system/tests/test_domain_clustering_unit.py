"""
Unit tests for Domain Clustering Engine (Graph Analysis).
Target: >90% code coverage for app/services/domain_clustering.py
"""

import pytest
import networkx as nx
from unittest.mock import patch, MagicMock
from app.services.domain_clustering import (
    DomainClusteringEngine,
    DomainCluster
)


class TestDomainCluster:
    """Test suite for DomainCluster."""

    def test_initialization(self):
        """Test cluster initialization."""
        domains = {"example.com", "test.com"}
        cluster = DomainCluster(cluster_id=1, domains=domains)
        
        assert cluster.cluster_id == 1
        assert cluster.domains == domains
        assert cluster.size == 2
        assert isinstance(cluster.metrics, dict)

    def test_to_dict(self):
        """Test cluster to_dict conversion."""
        domains = {"example.com", "test.com"}
        cluster = DomainCluster(cluster_id=1, domains=domains)
        cluster.metrics = {"density": 0.5}
        
        result = cluster.to_dict()
        
        assert result["cluster_id"] == 1
        assert set(result["domains"]) == domains
        assert result["size"] == 2
        assert result["metrics"] == {"density": 0.5}


class TestDomainClusteringEngine:
    """Test suite for Domain Clustering Engine."""

    @pytest.fixture
    def engine(self):
        """Create clustering engine instance."""
        return DomainClusteringEngine(similarity_threshold=0.6)

    @pytest.fixture
    def sample_graph(self):
        """Create sample domain graph."""
        G = nx.DiGraph()
        G.add_nodes_from(["example.com", "test.com", "sample.com"])
        G.add_edges_from([
            ("example.com", "test.com"),
            ("test.com", "sample.com")
        ])
        return G

    def test_initialization(self, engine):
        """Test engine initialization."""
        assert engine.similarity_threshold == 0.6
        assert engine.clusters == []

    def test_detect_clusters_empty_graph(self, engine):
        """Test cluster detection with empty graph."""
        G = nx.DiGraph()
        clusters = engine.detect_clusters(G)
        
        assert clusters == []

    def test_detect_clusters_single_node(self, engine):
        """Test cluster detection with single node."""
        G = nx.DiGraph()
        G.add_node("example.com")
        
        clusters = engine.detect_clusters(G)
        
        assert len(clusters) == 1
        assert "example.com" in clusters[0].domains

    def test_detect_clusters_multiple_nodes(self, engine, sample_graph):
        """Test cluster detection with multiple nodes."""
        clusters = engine.detect_clusters(sample_graph)
        
        assert len(clusters) > 0
        assert all(isinstance(c, DomainCluster) for c in clusters)

    def test_detect_clusters_with_metrics(self, engine, sample_graph):
        """Test that clusters have calculated metrics."""
        clusters = engine.detect_clusters(sample_graph)
        
        for cluster in clusters:
            assert isinstance(cluster.metrics, dict)

    def test_spectral_clustering_success(self, engine, sample_graph):
        """Test spectral clustering algorithm."""
        undirected = sample_graph.to_undirected()
        clusters = engine._spectral_clustering(undirected)
        
        assert len(clusters) > 0
        assert all(isinstance(c, DomainCluster) for c in clusters)

    def test_spectral_clustering_single_node(self, engine):
        """Test spectral clustering with single node."""
        G = nx.Graph()
        G.add_node("example.com")
        
        clusters = engine._spectral_clustering(G)
        
        assert len(clusters) == 1
        assert "example.com" in clusters[0].domains

    def test_spectral_clustering_error_fallback(self, engine, sample_graph):
        """Test fallback to connected components on error."""
        undirected = sample_graph.to_undirected()
        
        with patch('sklearn.cluster.SpectralClustering', side_effect=Exception("Clustering error")):
            clusters = engine._spectral_clustering(undirected)
            
            # Should fall back to connected components
            assert len(clusters) > 0

    def test_compute_similarity_matrix(self, engine):
        """Test similarity matrix computation."""
        adj_matrix = [[0, 1, 0], [1, 0, 1], [0, 1, 0]]
        import numpy as np
        adj_matrix = np.array(adj_matrix, dtype=float)
        
        similarity = engine._compute_similarity_matrix(adj_matrix)
        
        assert similarity.shape == adj_matrix.shape

    def test_compute_similarity_matrix_error(self, engine):
        """Test error handling in similarity computation."""
        import numpy as np
        invalid_matrix = np.array([])
        
        result = engine._compute_similarity_matrix(invalid_matrix)
        
        # Should return original matrix on error
        assert result.shape == invalid_matrix.shape

    def test_fallback_clustering(self, engine, sample_graph):
        """Test fallback clustering using connected components."""
        undirected = sample_graph.to_undirected()
        clusters = engine._fallback_clustering(undirected)
        
        assert len(clusters) > 0
        assert all(isinstance(c, DomainCluster) for c in clusters)

    def test_fallback_clustering_error(self, engine):
        """Test error handling in fallback clustering."""
        invalid_graph = None
        
        with patch('networkx.connected_components', side_effect=Exception("Error")):
            clusters = engine._fallback_clustering(invalid_graph)
            
            assert clusters == []

    def test_calculate_cluster_metrics(self, engine):
        """Test cluster metrics calculation."""
        G = nx.Graph()
        G.add_edges_from([("a.com", "b.com"), ("b.com", "c.com")])
        domains = {"a.com", "b.com", "c.com"}
        
        metrics = engine._calculate_cluster_metrics(domains, G)
        
        assert "density" in metrics
        assert "average_degree" in metrics
        assert "clustering_coefficient" in metrics
        assert "num_edges" in metrics

    def test_calculate_cluster_metrics_disconnected(self, engine):
        """Test metrics for disconnected cluster."""
        G = nx.Graph()
        G.add_nodes_from(["a.com", "b.com"])
        domains = {"a.com", "b.com"}
        
        metrics = engine._calculate_cluster_metrics(domains, G)
        
        assert metrics["diameter"] is None  # Disconnected graph

    def test_calculate_cluster_metrics_error(self, engine):
        """Test error handling in metrics calculation."""
        G = nx.Graph()
        domains = set()
        
        metrics = engine._calculate_cluster_metrics(domains, G)
        
        assert metrics == {}

    def test_identify_cluster_patterns(self, engine):
        """Test pattern identification in cluster."""
        domains = {"google.com", "goog1e.com", "sub.google.com", "google.net"}
        cluster = DomainCluster(1, domains)
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert "typosquatting" in patterns
        assert "subdomain_abuse" in patterns
        assert "tld_variation" in patterns
        assert "character_substitution" in patterns

    def test_is_typosquatting_true(self, engine):
        """Test typosquatting detection."""
        assert engine._is_typosquatting("google.com", "goog1e.com") is True
        assert engine._is_typosquatting("paypal.com", "paypa1.com") is True

    def test_is_typosquatting_false(self, engine):
        """Test non-typosquatting domains."""
        assert engine._is_typosquatting("google.com", "amazon.com") is False

    def test_is_subdomain_abuse_true(self, engine):
        """Test subdomain abuse detection."""
        assert engine._is_subdomain_abuse("sub.example.com", "example.com") is True
        assert engine._is_subdomain_abuse("example.com", "sub.example.com") is True

    def test_is_subdomain_abuse_false(self, engine):
        """Test non-subdomain abuse."""
        assert engine._is_subdomain_abuse("example.com", "test.com") is False

    def test_is_tld_variation_true(self, engine):
        """Test TLD variation detection."""
        assert engine._is_tld_variation("example.com", "example.net") is True
        assert engine._is_tld_variation("test.org", "test.io") is True

    def test_is_tld_variation_false(self, engine):
        """Test non-TLD variation."""
        assert engine._is_tld_variation("example.com", "test.com") is False

    def test_is_character_substitution_true(self, engine):
        """Test character substitution detection."""
        assert engine._is_character_substitution("g00gle.com", "google.com") is True
        assert engine._is_character_substitution("amaz0n.com", "amazon.com") is True

    def test_is_character_substitution_false(self, engine):
        """Test non-character substitution."""
        assert engine._is_character_substitution("google.com", "amazon.com") is False

    def test_levenshtein_distance(self, engine):
        """Test Levenshtein distance calculation."""
        assert engine._levenshtein_distance("", "") == 0
        assert engine._levenshtein_distance("abc", "abc") == 0
        assert engine._levenshtein_distance("abc", "abd") == 1
        assert engine._levenshtein_distance("abc", "xyz") == 3

    def test_levenshtein_distance_empty(self, engine):
        """Test Levenshtein distance with empty strings."""
        assert engine._levenshtein_distance("", "abc") == 3
        assert engine._levenshtein_distance("abc", "") == 3

    def test_get_cluster_summary(self, engine, sample_graph):
        """Test cluster summary generation."""
        engine.detect_clusters(sample_graph)
        summaries = engine.get_cluster_summary()
        
        assert isinstance(summaries, list)
        for summary in summaries:
            assert "cluster_id" in summary
            assert "size" in summary
            assert "domains" in summary
            assert "metrics" in summary

    def test_merge_similar_clusters(self, engine):
        """Test merging of similar clusters."""
        # Create clusters with overlapping domains
        cluster1 = DomainCluster(0, {"a.com", "b.com"})
        cluster2 = DomainCluster(1, {"b.com", "c.com"})
        engine.clusters = [cluster1, cluster2]
        
        merged = engine.merge_similar_clusters(similarity_threshold=0.3)
        
        assert len(merged) <= 2

    def test_merge_similar_clusters_no_merge(self, engine):
        """Test no merging when clusters are dissimilar."""
        cluster1 = DomainCluster(0, {"a.com", "b.com"})
        cluster2 = DomainCluster(1, {"x.com", "y.com"})
        engine.clusters = [cluster1, cluster2]
        
        merged = engine.merge_similar_clusters(similarity_threshold=0.9)
        
        assert len(merged) == 2

    def test_merge_similar_clusters_single(self, engine):
        """Test merging with single cluster."""
        cluster1 = DomainCluster(0, {"a.com", "b.com"})
        engine.clusters = [cluster1]
        
        merged = engine.merge_similar_clusters()
        
        assert len(merged) == 1

    def test_merge_similar_clusters_error(self, engine):
        """Test error handling in cluster merging."""
        engine.clusters = []
        
        merged = engine.merge_similar_clusters()
        
        assert merged == []

    def test_calculate_cluster_similarity(self, engine):
        """Test cluster similarity calculation."""
        cluster1 = DomainCluster(0, {"a.com", "b.com", "c.com"})
        cluster2 = DomainCluster(1, {"b.com", "c.com", "d.com"})
        
        similarity = engine._calculate_cluster_similarity(cluster1, cluster2)
        
        # Jaccard similarity: intersection / union = 2 / 4 = 0.5
        assert similarity == 0.5

    def test_calculate_cluster_similarity_no_overlap(self, engine):
        """Test similarity with no overlap."""
        cluster1 = DomainCluster(0, {"a.com", "b.com"})
        cluster2 = DomainCluster(1, {"x.com", "y.com"})
        
        similarity = engine._calculate_cluster_similarity(cluster1, cluster2)
        
        assert similarity == 0.0

    def test_calculate_cluster_similarity_identical(self, engine):
        """Test similarity of identical clusters."""
        cluster1 = DomainCluster(0, {"a.com", "b.com"})
        cluster2 = DomainCluster(1, {"a.com", "b.com"})
        
        similarity = engine._calculate_cluster_similarity(cluster1, cluster2)
        
        assert similarity == 1.0

    def test_calculate_cluster_similarity_error(self, engine):
        """Test error handling in similarity calculation."""
        cluster1 = DomainCluster(0, set())
        cluster2 = DomainCluster(1, set())
        
        similarity = engine._calculate_cluster_similarity(cluster1, cluster2)
        
        assert similarity == 0.0

    def test_identify_patterns_typosquatting(self, engine):
        """Test typosquatting pattern identification."""
        domains = {"google.com", "goog1e.com"}
        cluster = DomainCluster(1, domains)
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert len(patterns["typosquatting"]) > 0

    def test_identify_patterns_subdomain(self, engine):
        """Test subdomain abuse pattern identification."""
        domains = {"example.com", "sub.example.com"}
        cluster = DomainCluster(1, domains)
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert len(patterns["subdomain_abuse"]) > 0

    def test_identify_patterns_tld_variation(self, engine):
        """Test TLD variation pattern identification."""
        domains = {"example.com", "example.net"}
        cluster = DomainCluster(1, domains)
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert len(patterns["tld_variation"]) > 0

    def test_identify_patterns_character_substitution(self, engine):
        """Test character substitution pattern identification."""
        domains = {"g00gle.com", "google.com"}
        cluster = DomainCluster(1, domains)
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert len(patterns["character_substitution"]) > 0

    def test_identify_patterns_error(self, engine):
        """Test error handling in pattern identification."""
        cluster = DomainCluster(1, set())
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert all(len(v) == 0 for v in patterns.values())
