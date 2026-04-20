"""
Unit tests for Graph Analysis Engines.
Target: >90% code coverage for graph-based detection components.

Tests cover:
- Domain Clustering Engine
- Campaign Detector
- Campaign Predictor
- Domain Graph Builder
"""

import pytest
import networkx as nx
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.domain_clustering import DomainClusteringEngine, DomainCluster
from app.services.campaign_detector import CampaignDetector
from app.services.campaign_predictor import CampaignPredictor
from app.services.domain_graph import DomainGraphBuilder


class TestDomainClusteringEngine:
    """Test suite for Domain Clustering Engine."""

    @pytest.fixture
    def engine(self):
        """Create clustering engine instance."""
        return DomainClusteringEngine(similarity_threshold=0.6)

    @pytest.fixture
    def sample_graph(self):
        """Create sample domain graph for testing."""
        G = nx.DiGraph()
        domains = [
            "phishing1.com",
            "phishing2.com",
            "phishing3.com",
            "legitimate.com",
            "another-legit.com"
        ]
        for domain in domains:
            G.add_node(domain)
        
        # Add edges between similar domains
        G.add_edge("phishing1.com", "phishing2.com", weight=0.8)
        G.add_edge("phishing2.com", "phishing3.com", weight=0.7)
        G.add_edge("legitimate.com", "another-legit.com", weight=0.5)
        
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
        assert all(c.size > 0 for c in clusters)

    def test_cluster_metrics_calculation(self, engine, sample_graph):
        """Test cluster metrics calculation."""
        clusters = engine.detect_clusters(sample_graph)
        
        for cluster in clusters:
            assert "density" in cluster.metrics
            assert "average_degree" in cluster.metrics
            assert "clustering_coefficient" in cluster.metrics

    def test_identify_cluster_patterns(self, engine):
        """Test pattern identification in clusters."""
        cluster = DomainCluster(0, {"phishing1.com", "phishing2.com", "phishing3.com"})
        
        patterns = engine.identify_cluster_patterns(cluster)
        
        assert isinstance(patterns, dict)
        assert "typosquatting" in patterns
        assert "subdomain_abuse" in patterns
        assert "tld_variation" in patterns
        assert "character_substitution" in patterns

    def test_is_typosquatting_positive(self, engine):
        """Test typosquatting detection - positive case."""
        assert engine._is_typosquatting("google.com", "gogle.com") is True
        assert engine._is_typosquatting("facebook.com", "facbook.com") is True

    def test_is_typosquatting_negative(self, engine):
        """Test typosquatting detection - negative case."""
        assert engine._is_typosquatting("google.com", "amazon.com") is False
        assert engine._is_typosquatting("example.com", "completely-different.com") is False

    def test_is_subdomain_abuse_positive(self, engine):
        """Test subdomain abuse detection - positive case."""
        assert engine._is_subdomain_abuse("sub.example.com", "example.com") is True
        assert engine._is_subdomain_abuse("example.com", "sub.example.com") is True

    def test_is_subdomain_abuse_negative(self, engine):
        """Test subdomain abuse detection - negative case."""
        assert engine._is_subdomain_abuse("example.com", "different.com") is False

    def test_is_tld_variation_positive(self, engine):
        """Test TLD variation detection - positive case."""
        assert engine._is_tld_variation("example.com", "example.net") is True
        assert engine._is_tld_variation("example.org", "example.io") is True

    def test_is_tld_variation_negative(self, engine):
        """Test TLD variation detection - negative case."""
        assert engine._is_tld_variation("example.com", "different.com") is False
        assert engine._is_tld_variation("example.com", "example.com") is False

    def test_is_character_substitution_positive(self, engine):
        """Test character substitution detection - positive case."""
        assert engine._is_character_substitution("g00gle.com", "google.com") is True
        assert engine._is_character_substitution("amaz0n.com", "amazon.com") is True
        assert engine._is_character_substitution("micr0soft.com", "microsoft.com") is True

    def test_is_character_substitution_negative(self, engine):
        """Test character substitution detection - negative case."""
        assert engine._is_character_substitution("google.com", "amazon.com") is False

    def test_levenshtein_distance(self, engine):
        """Test Levenshtein distance calculation."""
        assert engine._levenshtein_distance("", "") == 0
        assert engine._levenshtein_distance("abc", "abc") == 0
        assert engine._levenshtein_distance("abc", "abd") == 1
        assert engine._levenshtein_distance("abc", "xyz") == 3
        assert engine._levenshtein_distance("kitten", "sitting") == 3

    def test_levenshtein_distance_empty_strings(self, engine):
        """Test Levenshtein distance with empty strings."""
        assert engine._levenshtein_distance("", "abc") == 3
        assert engine._levenshtein_distance("abc", "") == 3

    def test_get_cluster_summary(self, engine, sample_graph):
        """Test cluster summary generation."""
        engine.detect_clusters(sample_graph)
        summary = engine.get_cluster_summary()
        
        assert isinstance(summary, list)
        assert all("cluster_id" in s for s in summary)
        assert all("size" in s for s in summary)
        assert all("domains" in s for s in summary)

    def test_merge_similar_clusters(self, engine):
        """Test merging of similar clusters."""
        # Create overlapping clusters
        cluster1 = DomainCluster(0, {"domain1.com", "domain2.com"})
        cluster2 = DomainCluster(1, {"domain2.com", "domain3.com"})
        engine.clusters = [cluster1, cluster2]
        
        merged = engine.merge_similar_clusters(similarity_threshold=0.3)
        
        assert len(merged) <= 2

    def test_calculate_cluster_similarity(self, engine):
        """Test cluster similarity calculation."""
        cluster1 = DomainCluster(0, {"domain1.com", "domain2.com", "domain3.com"})
        cluster2 = DomainCluster(1, {"domain2.com", "domain3.com", "domain4.com"})
        
        similarity = engine._calculate_cluster_similarity(cluster1, cluster2)
        
        assert 0 <= similarity <= 1
        assert similarity > 0  # Should have some overlap

    def test_calculate_cluster_similarity_no_overlap(self, engine):
        """Test cluster similarity with no overlap."""
        cluster1 = DomainCluster(0, {"domain1.com", "domain2.com"})
        cluster2 = DomainCluster(1, {"domain3.com", "domain4.com"})
        
        similarity = engine._calculate_cluster_similarity(cluster1, cluster2)
        
        assert similarity == 0.0

    def test_spectral_clustering_fallback(self, engine):
        """Test fallback to connected components on clustering error."""
        G = nx.Graph()
        G.add_node("domain1.com")
        G.add_node("domain2.com")
        
        # Should use fallback clustering
        clusters = engine._fallback_clustering(G)
        
        assert len(clusters) > 0

    def test_compute_similarity_matrix(self, engine):
        """Test similarity matrix computation."""
        import numpy as np
        adj_matrix = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
        
        similarity = engine._compute_similarity_matrix(adj_matrix)
        
        assert similarity.shape == adj_matrix.shape
        assert np.all(similarity >= 0)

    def test_compute_similarity_matrix_zero_rows(self, engine):
        """Test similarity matrix with zero rows."""
        import numpy as np
        adj_matrix = np.array([[0, 0, 0], [1, 0, 1], [0, 1, 0]])
        
        similarity = engine._compute_similarity_matrix(adj_matrix)
        
        assert similarity.shape == adj_matrix.shape

    def test_cluster_to_dict(self):
        """Test DomainCluster to_dict conversion."""
        cluster = DomainCluster(0, {"domain1.com", "domain2.com"})
        cluster.metrics = {"density": 0.5}
        
        cluster_dict = cluster.to_dict()
        
        assert isinstance(cluster_dict, dict)
        assert cluster_dict["cluster_id"] == 0
        assert cluster_dict["size"] == 2
        assert "domain1.com" in cluster_dict["domains"]
        assert cluster_dict["metrics"]["density"] == 0.5


class TestCampaignDetector:
    """Test suite for Campaign Detector."""

    @pytest.fixture
    def detector(self):
        """Create campaign detector instance."""
        from app.services.campaign_detector import CampaignDetector
        return CampaignDetector()

    @pytest.fixture
    def sample_graph(self):
        """Create sample domain graph."""
        G = nx.DiGraph()
        domains = ["phish1.com", "phish2.com", "phish3.com"]
        for domain in domains:
            G.add_node(domain)
        G.add_edge("phish1.com", "phish2.com", weight=0.8)
        G.add_edge("phish2.com", "phish3.com", weight=0.7)
        return G

    @pytest.mark.asyncio
    async def test_detect_campaigns(self, detector, sample_graph):
        """Test campaign detection."""
        campaigns = await detector.detect_campaigns(sample_graph)
        
        assert isinstance(campaigns, list)

    @pytest.mark.asyncio
    async def test_identify_campaign_patterns(self, detector):
        """Test campaign pattern identification."""
        domains = ["phish1.com", "phish2.com", "phish3.com"]
        
        patterns = await detector.identify_campaign_patterns(domains)
        
        assert isinstance(patterns, dict)

    @pytest.mark.asyncio
    async def test_analyze_campaign_infrastructure(self, detector):
        """Test campaign infrastructure analysis."""
        campaign_id = "campaign_123"
        domains = ["phish1.com", "phish2.com"]
        
        analysis = await detector.analyze_campaign_infrastructure(campaign_id, domains)
        
        assert isinstance(analysis, dict)


class TestCampaignPredictor:
    """Test suite for Campaign Predictor."""

    @pytest.fixture
    def predictor(self):
        """Create campaign predictor instance."""
        from app.services.campaign_predictor import CampaignPredictor
        return CampaignPredictor()

    @pytest.mark.asyncio
    async def test_predict_expansion(self, predictor):
        """Test campaign expansion prediction."""
        campaign_data = {
            "domains": ["phish1.com", "phish2.com"],
            "patterns": ["typosquatting"]
        }
        
        prediction = await predictor.predict_expansion(campaign_data)
        
        assert isinstance(prediction, dict)
        assert "predicted_domains" in prediction or "expansion_likelihood" in prediction

    @pytest.mark.asyncio
    async def test_predict_targets(self, predictor):
        """Test target prediction."""
        campaign_data = {
            "domains": ["phish1.com", "phish2.com"],
            "target_brands": ["example"]
        }
        
        targets = await predictor.predict_targets(campaign_data)
        
        assert isinstance(targets, list)


class TestDomainGraphBuilder:
    """Test suite for Domain Graph Builder."""

    @pytest.fixture
    def builder(self):
        """Create domain graph builder instance."""
        from app.services.domain_graph import DomainGraphBuilder
        return DomainGraphBuilder()

    @pytest.mark.asyncio
    async def test_build_graph(self, builder):
        """Test graph building from domains."""
        domains = ["example.com", "test.com", "sample.com"]
        
        graph = await builder.build_graph(domains)
        
        assert isinstance(graph, nx.DiGraph)
        assert graph.number_of_nodes() == len(domains)

    @pytest.mark.asyncio
    async def test_add_domain_to_graph(self, builder):
        """Test adding domain to existing graph."""
        graph = nx.DiGraph()
        graph.add_node("existing.com")
        
        updated_graph = await builder.add_domain(graph, "new.com")
        
        assert updated_graph.number_of_nodes() == 2
        assert "new.com" in updated_graph.nodes()

    @pytest.mark.asyncio
    async def test_calculate_domain_similarity(self, builder):
        """Test domain similarity calculation."""
        similarity = await builder.calculate_similarity("example.com", "examp1e.com")
        
        assert isinstance(similarity, float)
        assert 0 <= similarity <= 1

    @pytest.mark.asyncio
    async def test_find_similar_domains(self, builder):
        """Test finding similar domains."""
        graph = nx.DiGraph()
        graph.add_node("example.com")
        graph.add_node("examp1e.com")
        graph.add_node("different.com")
        
        similar = await builder.find_similar_domains(graph, "example.com", threshold=0.5)
        
        assert isinstance(similar, list)
