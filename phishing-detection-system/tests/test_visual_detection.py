"""Tests for visual detection services (Tasks 3.2-3.8)."""

import pytest
import numpy as np
from PIL import Image
import io
import networkx as nx
from datetime import datetime

# Import services
from app.services.cnn_login_detector import CNNLoginDetector, LoginPageAnalysis
from app.services.logo_detector import LogoDetector, LogoAnalysisResult
from app.services.visual_similarity import VisualSimilarityScorer, VisualSimilarityReport
from app.services.domain_graph import DomainGraph, DomainNode, DomainEdge
from app.services.domain_clustering import DomainClusteringEngine, DomainCluster
from app.services.campaign_detector import CampaignDetector, Campaign
from app.services.campaign_predictor import CampaignPredictor, ExpansionPrediction


# ============================================================================
# Task 3.2: CNN Login Detector Tests
# ============================================================================


class TestCNNLoginDetector:
    """Tests for CNN login page detection."""

    @pytest.fixture
    def detector(self):
        """Create detector instance."""
        return CNNLoginDetector()

    @pytest.fixture
    def sample_screenshot(self):
        """Create sample screenshot."""
        img = Image.new("RGB", (224, 224), color="white")
        return io.BytesIO()

    def test_detector_initialization(self, detector):
        """Test detector initialization."""
        assert detector is not None
        assert detector.model is not None
        assert detector.input_shape == (224, 224, 3)

    def test_detect_fake_login_page_returns_analysis(self, detector):
        """Test that detection returns LoginPageAnalysis."""
        # Create a simple test image
        img = Image.new("RGB", (224, 224), color="white")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        result = detector.detect_fake_login_page(img_bytes.getvalue())

        assert isinstance(result, LoginPageAnalysis)
        assert 0 <= result.confidence <= 1
        assert isinstance(result.is_fake_login, bool)

    def test_detect_fake_login_page_with_invalid_data(self, detector):
        """Test detection with invalid image data."""
        result = detector.detect_fake_login_page(b"invalid_data")

        assert isinstance(result, LoginPageAnalysis)
        assert result.confidence == 0.0
        assert result.is_fake_login is False

    def test_login_page_analysis_to_dict(self):
        """Test LoginPageAnalysis conversion to dict."""
        analysis = LoginPageAnalysis(
            is_fake_login=True,
            confidence=0.85,
            form_elements=2,
            input_fields=3,
            suspicious_patterns=["high_white_area"],
        )

        result_dict = analysis.to_dict()

        assert result_dict["is_fake_login"] is True
        assert result_dict["confidence"] == 0.85
        assert result_dict["form_elements"] == 2
        assert result_dict["input_fields"] == 3

    def test_model_training(self, detector):
        """Test model training."""
        # Create dummy training data
        training_data = np.random.rand(10, 224, 224, 3)
        training_labels = np.array([0, 1, 0, 1, 0, 1, 0, 1, 0, 1])

        history = detector.train(training_data, training_labels, epochs=1)

        assert isinstance(history, dict)

    def test_model_evaluation(self, detector):
        """Test model evaluation."""
        test_data = np.random.rand(5, 224, 224, 3)
        test_labels = np.array([0, 1, 0, 1, 0])

        metrics = detector.evaluate(test_data, test_labels)

        assert "loss" in metrics
        assert "accuracy" in metrics

    def test_model_save_and_load(self, detector, tmp_path):
        """Test model save and load."""
        model_path = tmp_path / "test_model.h5"

        # Save model
        success = detector.save_model(str(model_path))
        assert success is True

        # Load model
        new_detector = CNNLoginDetector(str(model_path))
        assert new_detector.model is not None

    def test_extract_visual_features(self, detector):
        """Test visual feature extraction."""
        img = Image.new("RGB", (224, 224), color="white")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        form_elements, input_fields, patterns = detector._extract_visual_features(
            img_bytes.getvalue()
        )

        assert isinstance(form_elements, int)
        assert isinstance(input_fields, int)
        assert isinstance(patterns, list)


# ============================================================================
# Task 3.3: Logo Detector Tests
# ============================================================================


class TestLogoDetector:
    """Tests for logo misuse detection."""

    @pytest.fixture
    def detector(self):
        """Create detector instance."""
        return LogoDetector()

    def test_detector_initialization(self, detector):
        """Test detector initialization."""
        assert detector is not None
        assert detector.similarity_threshold == 0.7
        assert detector.misuse_threshold == 0.6

    def test_detect_logos_in_screenshot(self, detector):
        """Test logo detection in screenshot."""
        img = Image.new("RGB", (400, 300), color="white")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        result = detector.detect_logos_in_screenshot(img_bytes.getvalue())

        assert isinstance(result, LogoAnalysisResult)
        assert result.logos_detected >= 0
        assert 0 <= result.confidence <= 1

    def test_logo_analysis_result_to_dict(self):
        """Test LogoAnalysisResult conversion to dict."""
        result = LogoAnalysisResult(
            logos_detected=2,
            suspicious_logos=[{"brand": "paypal", "similarity": 0.8}],
            similarity_scores=[0.8, 0.6],
            is_logo_misuse=True,
            confidence=0.8,
        )

        result_dict = result.to_dict()

        assert result_dict["logos_detected"] == 2
        assert result_dict["is_logo_misuse"] is True
        assert result_dict["confidence"] == 0.8

    def test_compare_logos(self, detector):
        """Test logo comparison."""
        img1 = Image.new("RGB", (100, 100), color="blue")
        img1_bytes = io.BytesIO()
        img1.save(img1_bytes, format="PNG")
        img1_bytes.seek(0)

        img2 = Image.new("RGB", (100, 100), color="blue")
        img2_bytes = io.BytesIO()
        img2.save(img2_bytes, format="PNG")
        img2_bytes.seek(0)

        similarity = detector.compare_logos(img1_bytes.getvalue(), img2_bytes.getvalue())

        assert 0 <= similarity <= 1

    def test_flag_suspicious_logo_usage(self, detector):
        """Test flagging suspicious logo usage."""
        img = Image.new("RGB", (400, 300), color="white")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        result = detector.flag_suspicious_logo_usage(img_bytes.getvalue(), "example.com")

        assert "domain" in result
        assert "is_suspicious" in result
        assert "confidence" in result
        assert result["domain"] == "example.com"

    def test_extract_dominant_colors(self, detector):
        """Test color extraction."""
        img = Image.new("RGB", (100, 100), color=(255, 0, 0))
        img_array = np.array(img)

        colors = detector._extract_dominant_colors(img_array)

        assert isinstance(colors, list)
        assert len(colors) > 0


# ============================================================================
# Task 3.4: Visual Similarity Tests
# ============================================================================


class TestVisualSimilarityScorer:
    """Tests for visual similarity scoring."""

    @pytest.fixture
    def scorer(self):
        """Create scorer instance."""
        return VisualSimilarityScorer()

    def test_scorer_initialization(self, scorer):
        """Test scorer initialization."""
        assert scorer is not None
        assert scorer.similarity_threshold == 0.7

    def test_compare_websites(self, scorer):
        """Test website comparison."""
        img1 = Image.new("RGB", (400, 300), color="white")
        img1_bytes = io.BytesIO()
        img1.save(img1_bytes, format="PNG")
        img1_bytes.seek(0)

        img2 = Image.new("RGB", (400, 300), color="white")
        img2_bytes = io.BytesIO()
        img2.save(img2_bytes, format="PNG")
        img2_bytes.seek(0)

        report = scorer.compare_websites(img1_bytes.getvalue(), img2_bytes.getvalue())

        assert isinstance(report, VisualSimilarityReport)
        assert 0 <= report.layout_similarity <= 1
        assert 0 <= report.color_similarity <= 1
        assert 0 <= report.structural_similarity <= 1
        assert 0 <= report.overall_similarity <= 1

    def test_visual_similarity_report_to_dict(self):
        """Test VisualSimilarityReport conversion to dict."""
        report = VisualSimilarityReport(
            layout_similarity=0.8,
            color_similarity=0.7,
            structural_similarity=0.75,
            overall_similarity=0.75,
            suspicious_patterns=["high_visual_similarity_to_legitimate"],
        )

        report_dict = report.to_dict()

        assert report_dict["layout_similarity"] == 0.8
        assert report_dict["overall_similarity"] == 0.75
        assert len(report_dict["suspicious_patterns"]) > 0

    def test_generate_similarity_report(self, scorer):
        """Test report generation."""
        report = VisualSimilarityReport(
            layout_similarity=0.8,
            color_similarity=0.7,
            structural_similarity=0.75,
            overall_similarity=0.75,
            suspicious_patterns=[],
        )

        summary = scorer.generate_similarity_report(
            "https://phishing.com", "https://legitimate.com", report
        )

        assert summary["phishing_url"] == "https://phishing.com"
        assert summary["legitimate_url"] == "https://legitimate.com"
        assert "is_suspicious" in summary
        assert "recommendation" in summary


# ============================================================================
# Task 3.5: Domain Graph Tests
# ============================================================================


class TestDomainGraph:
    """Tests for domain graph management."""

    @pytest.fixture
    def graph(self):
        """Create graph instance."""
        return DomainGraph()

    def test_graph_initialization(self, graph):
        """Test graph initialization."""
        assert graph is not None
        assert graph.graph.number_of_nodes() == 0
        assert graph.graph.number_of_edges() == 0

    def test_add_domain(self, graph):
        """Test adding domain node."""
        success = graph.add_domain("example.com", is_phishing=True, confidence=0.9)

        assert success is True
        assert graph.graph.number_of_nodes() == 1
        assert "example.com" in graph.nodes_data

    def test_add_duplicate_domain(self, graph):
        """Test adding duplicate domain."""
        graph.add_domain("example.com")
        success = graph.add_domain("example.com")

        assert success is False
        assert graph.graph.number_of_nodes() == 1

    def test_add_relationship(self, graph):
        """Test adding relationship."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")

        success = graph.add_relationship(
            "domain1.com", "domain2.com", "similar_domain", strength=0.8
        )

        assert success is True
        assert graph.graph.number_of_edges() == 1

    def test_get_domain_neighbors(self, graph):
        """Test getting domain neighbors."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")
        graph.add_domain("domain3.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")
        graph.add_relationship("domain1.com", "domain3.com", "shared_ip")

        neighbors = graph.get_domain_neighbors("domain1.com")

        assert "similar_domain" in neighbors or "shared_ip" in neighbors

    def test_find_shortest_path(self, graph):
        """Test finding shortest path."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")
        graph.add_domain("domain3.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")
        graph.add_relationship("domain2.com", "domain3.com", "similar_domain")

        path = graph.find_shortest_path("domain1.com", "domain3.com")

        assert path is not None
        assert len(path) == 3

    def test_get_connected_components(self, graph):
        """Test getting connected components."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")
        graph.add_domain("domain3.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")

        components = graph.get_connected_components()

        assert len(components) >= 1

    def test_calculate_centrality(self, graph):
        """Test centrality calculation."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")

        centrality = graph.calculate_centrality("domain1.com")

        assert "degree_centrality" in centrality
        assert "betweenness_centrality" in centrality
        assert "closeness_centrality" in centrality

    def test_get_graph_statistics(self, graph):
        """Test graph statistics."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")

        stats = graph.get_graph_statistics()

        assert stats["num_nodes"] == 2
        assert stats["num_edges"] == 1
        assert "density" in stats

    def test_save_and_load_graph(self, graph, tmp_path):
        """Test saving and loading graph."""
        graph.add_domain("domain1.com", is_phishing=True)
        graph.add_domain("domain2.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")

        filepath = tmp_path / "test_graph.json"
        success = graph.save_to_file(str(filepath))
        assert success is True

        new_graph = DomainGraph()
        success = new_graph.load_from_file(str(filepath))
        assert success is True
        assert new_graph.graph.number_of_nodes() == 2

    def test_export_to_dict(self, graph):
        """Test exporting graph to dict."""
        graph.add_domain("domain1.com")
        graph.add_domain("domain2.com")
        graph.add_relationship("domain1.com", "domain2.com", "similar_domain")

        export = graph.export_to_dict()

        assert "nodes" in export
        assert "edges" in export
        assert "statistics" in export

    def test_get_phishing_domains(self, graph):
        """Test getting phishing domains."""
        graph.add_domain("phishing1.com", is_phishing=True)
        graph.add_domain("phishing2.com", is_phishing=True)
        graph.add_domain("legitimate.com", is_phishing=False)

        phishing = graph.get_phishing_domains()

        assert len(phishing) == 2
        assert "phishing1.com" in phishing


# ============================================================================
# Task 3.6: Domain Clustering Tests
# ============================================================================


class TestDomainClusteringEngine:
    """Tests for domain clustering."""

    @pytest.fixture
    def engine(self):
        """Create clustering engine."""
        return DomainClusteringEngine()

    @pytest.fixture
    def sample_graph(self):
        """Create sample graph."""
        graph = nx.DiGraph()
        domains = [
            "paypal.com",
            "paypa1.com",
            "paypal-verify.com",
            "amazon.com",
            "amaz0n.com",
        ]
        for domain in domains:
            graph.add_node(domain)

        # Add edges
        graph.add_edge("paypal.com", "paypa1.com")
        graph.add_edge("paypal.com", "paypal-verify.com")
        graph.add_edge("amazon.com", "amaz0n.com")

        return graph

    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.similarity_threshold == 0.6

    def test_detect_clusters(self, engine, sample_graph):
        """Test cluster detection."""
        clusters = engine.detect_clusters(sample_graph)

        assert isinstance(clusters, list)
        assert len(clusters) > 0

    def test_domain_cluster_to_dict(self):
        """Test DomainCluster conversion to dict."""
        cluster = DomainCluster(0, {"domain1.com", "domain2.com"})
        cluster.metrics = {"density": 0.5}

        cluster_dict = cluster.to_dict()

        assert cluster_dict["cluster_id"] == 0
        assert cluster_dict["size"] == 2
        assert "domain1.com" in cluster_dict["domains"]

    def test_identify_cluster_patterns(self, engine):
        """Test pattern identification."""
        cluster = DomainCluster(0, {"paypal.com", "paypa1.com", "paypal-verify.com"})

        patterns = engine.identify_cluster_patterns(cluster)

        assert isinstance(patterns, dict)
        assert "typosquatting" in patterns

    def test_merge_similar_clusters(self, engine):
        """Test merging similar clusters."""
        cluster1 = DomainCluster(0, {"domain1.com", "domain2.com"})
        cluster2 = DomainCluster(1, {"domain1.com", "domain3.com"})

        engine.clusters = [cluster1, cluster2]
        merged = engine.merge_similar_clusters(similarity_threshold=0.5)

        assert len(merged) <= len(engine.clusters)


# ============================================================================
# Task 3.7: Campaign Detector Tests
# ============================================================================


class TestCampaignDetector:
    """Tests for campaign detection."""

    @pytest.fixture
    def detector(self):
        """Create detector instance."""
        return CampaignDetector()

    @pytest.fixture
    def sample_cluster(self):
        """Create sample cluster."""
        cluster = DomainCluster(
            0, {"paypal-verify.com", "paypa1-verify.com", "paypal-confirm.com"}
        )
        cluster.metrics = {"density": 0.7}
        return cluster

    def test_detector_initialization(self, detector):
        """Test detector initialization."""
        assert detector is not None
        assert detector.campaign_threshold == 0.65

    def test_detect_campaigns(self, detector, sample_cluster):
        """Test campaign detection."""
        campaigns = detector.detect_campaigns([sample_cluster])

        assert isinstance(campaigns, list)

    def test_campaign_to_dict(self):
        """Test Campaign conversion to dict."""
        campaign = Campaign(
            "campaign-1",
            {"paypal-verify.com", "paypa1-verify.com"},
            target_brand="paypal",
            confidence=0.8,
        )

        campaign_dict = campaign.to_dict()

        assert campaign_dict["campaign_id"] == "campaign-1"
        assert campaign_dict["target_brand"] == "paypal"
        assert campaign_dict["confidence"] == 0.8

    def test_identify_target_brand(self, detector):
        """Test brand identification."""
        domains = {"paypal-verify.com", "paypa1-verify.com", "paypal-confirm.com"}

        brand = detector._identify_target_brand(domains)

        assert brand == "paypal"

    def test_link_related_campaigns(self, detector):
        """Test linking related campaigns."""
        campaign1 = Campaign(
            "campaign-1",
            {"paypal-verify.com", "paypa1-verify.com"},
            target_brand="paypal",
            confidence=0.8,
        )
        campaign2 = Campaign(
            "campaign-2",
            {"paypal-confirm.com", "paypal-secure.com"},
            target_brand="paypal",
            confidence=0.75,
        )

        groups = detector.link_related_campaigns([campaign1, campaign2])

        assert isinstance(groups, list)

    def test_get_campaign_summary(self, detector):
        """Test campaign summary."""
        campaign = Campaign(
            "campaign-1",
            {"paypal-verify.com", "paypa1-verify.com"},
            target_brand="paypal",
            confidence=0.8,
        )

        summary = detector.get_campaign_summary(campaign)

        assert summary["campaign_id"] == "campaign-1"
        assert summary["target_brand"] == "paypal"
        assert summary["num_domains"] == 2


# ============================================================================
# Task 3.8: Campaign Predictor Tests
# ============================================================================


class TestCampaignPredictor:
    """Tests for campaign expansion prediction."""

    @pytest.fixture
    def predictor(self):
        """Create predictor instance."""
        return CampaignPredictor()

    @pytest.fixture
    def sample_campaign(self):
        """Create sample campaign."""
        return Campaign(
            "campaign-1",
            {"paypal-verify.com", "paypa1-verify.com", "paypal-confirm.com"},
            target_brand="paypal",
            confidence=0.8,
        )

    def test_predictor_initialization(self, predictor):
        """Test predictor initialization."""
        assert predictor is not None
        assert isinstance(predictor.predictions, dict)

    def test_predict_expansion(self, predictor, sample_campaign):
        """Test expansion prediction."""
        prediction = predictor.predict_expansion(sample_campaign)

        assert isinstance(prediction, ExpansionPrediction)
        assert prediction.campaign_id == "campaign-1"
        assert 0 <= prediction.expansion_probability <= 1
        assert 0 <= prediction.confidence <= 1

    def test_expansion_prediction_to_dict(self):
        """Test ExpansionPrediction conversion to dict."""
        prediction = ExpansionPrediction(
            "campaign-1",
            ["paypal-secure.com", "paypal-login.com"],
            expansion_probability=0.75,
            target_patterns=["typosquatting"],
            confidence=0.8,
        )

        pred_dict = prediction.to_dict()

        assert pred_dict["campaign_id"] == "campaign-1"
        assert len(pred_dict["predicted_domains"]) == 2
        assert pred_dict["expansion_probability"] == 0.75

    def test_analyze_target_patterns(self, predictor, sample_campaign):
        """Test pattern analysis."""
        patterns = predictor._analyze_target_patterns(sample_campaign.domains)

        assert isinstance(patterns, list)

    def test_generate_predicted_domains(self, predictor, sample_campaign):
        """Test domain prediction."""
        patterns = ["typosquatting", "character_variation"]
        predicted = predictor._generate_predicted_domains(
            sample_campaign.domains, patterns
        )

        assert isinstance(predicted, list)

    def test_identify_target_patterns(self, predictor, sample_campaign):
        """Test target pattern identification."""
        patterns = predictor.identify_target_patterns(sample_campaign)

        assert "brand_targets" in patterns
        assert "domain_patterns" in patterns
        assert "expansion_patterns" in patterns

    def test_get_prediction_summary(self, predictor):
        """Test prediction summary."""
        prediction = ExpansionPrediction(
            "campaign-1",
            ["paypal-secure.com"],
            expansion_probability=0.75,
            target_patterns=["typosquatting"],
            confidence=0.8,
        )

        summary = predictor.get_prediction_summary(prediction)

        assert summary["campaign_id"] == "campaign-1"
        assert "recommendation" in summary


# ============================================================================
# Integration Tests
# ============================================================================


class TestVisualDetectionIntegration:
    """Integration tests for visual detection pipeline."""

    def test_full_visual_detection_pipeline(self):
        """Test complete visual detection pipeline."""
        # Create sample images
        img1 = Image.new("RGB", (400, 300), color="white")
        img1_bytes = io.BytesIO()
        img1.save(img1_bytes, format="PNG")
        img1_bytes.seek(0)

        img2 = Image.new("RGB", (400, 300), color="white")
        img2_bytes = io.BytesIO()
        img2.save(img2_bytes, format="PNG")
        img2_bytes.seek(0)

        # Test CNN detector
        cnn_detector = CNNLoginDetector()
        login_analysis = cnn_detector.detect_fake_login_page(img1_bytes.getvalue())
        assert isinstance(login_analysis, LoginPageAnalysis)

        # Test logo detector
        logo_detector = LogoDetector()
        img1_bytes.seek(0)
        logo_analysis = logo_detector.detect_logos_in_screenshot(img1_bytes.getvalue())
        assert isinstance(logo_analysis, LogoAnalysisResult)

        # Test visual similarity
        scorer = VisualSimilarityScorer()
        img1_bytes.seek(0)
        img2_bytes.seek(0)
        similarity = scorer.compare_websites(img1_bytes.getvalue(), img2_bytes.getvalue())
        assert isinstance(similarity, VisualSimilarityReport)

    def test_full_graph_analysis_pipeline(self):
        """Test complete graph analysis pipeline."""
        # Create domain graph
        graph = DomainGraph()
        domains = [
            "paypal-verify.com",
            "paypa1-verify.com",
            "paypal-confirm.com",
            "amazon-verify.com",
            "amaz0n-verify.com",
        ]

        for domain in domains:
            graph.add_domain(domain, is_phishing=True, confidence=0.9)

        # Add relationships
        graph.add_relationship("paypal-verify.com", "paypa1-verify.com", "similar_domain")
        graph.add_relationship("paypal-verify.com", "paypal-confirm.com", "similar_domain")
        graph.add_relationship("amazon-verify.com", "amaz0n-verify.com", "similar_domain")

        # Test clustering
        clustering_engine = DomainClusteringEngine()
        clusters = clustering_engine.detect_clusters(graph.graph)
        assert len(clusters) > 0

        # Test campaign detection
        campaign_detector = CampaignDetector()
        campaigns = campaign_detector.detect_campaigns(clusters)
        assert isinstance(campaigns, list)

        # Test campaign prediction
        if campaigns:
            predictor = CampaignPredictor()
            prediction = predictor.predict_expansion(campaigns[0])
            assert isinstance(prediction, ExpansionPrediction)
