"""
Unit tests for visual detection and graph analysis engines.
Covers screenshot capture, CNN fake login detection, logo misuse, domain clustering, and campaign detection.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import numpy as np
from datetime import datetime


# Visual Detection Engine Tests
class TestScreenshotService:
    """Unit tests for screenshot capture service."""

    @pytest.fixture
    def screenshot_service(self):
        from app.services.screenshot_service import ScreenshotService
        return ScreenshotService()

    @pytest.mark.asyncio
    async def test_capture_screenshot_success(self, screenshot_service):
        """Test successful screenshot capture."""
        with patch('app.services.screenshot_service.webdriver') as mock_webdriver:
            mock_driver = Mock()
            mock_driver.get_screenshot_as_png = Mock(return_value=b'fake_image_data')
            mock_webdriver.Chrome.return_value = mock_driver
            
            screenshot_service.driver = mock_driver
            result = await screenshot_service.capture_screenshot("https://example.com")
            
            assert result is not None
            assert isinstance(result, bytes)

    @pytest.mark.asyncio
    async def test_capture_screenshot_timeout(self, screenshot_service):
        """Test screenshot capture timeout handling."""
        with patch('app.services.screenshot_service.webdriver') as mock_webdriver:
            mock_driver = Mock()
            mock_driver.get = Mock(side_effect=TimeoutError("Timeout"))
            mock_webdriver.Chrome.return_value = mock_driver
            
            screenshot_service.driver = mock_driver
            result = await screenshot_service.capture_screenshot("https://slow-site.com")
            
            # Should handle timeout gracefully
            assert result is None or isinstance(result, bytes)

    @pytest.mark.asyncio
    async def test_capture_screenshot_invalid_url(self, screenshot_service):
        """Test screenshot capture with invalid URL."""
        with patch('app.services.screenshot_service.webdriver') as mock_webdriver:
            mock_driver = Mock()
            mock_driver.get = Mock(side_effect=Exception("Invalid URL"))
            mock_webdriver.Chrome.return_value = mock_driver
            
            screenshot_service.driver = mock_driver
            result = await screenshot_service.capture_screenshot("invalid-url")
            
            assert result is None


class TestCNNLoginDetector:
    """Unit tests for CNN fake login page detection."""

    @pytest.fixture
    def cnn_detector(self):
        """Create CNN detector with mocked TensorFlow."""
        with patch('app.services.cnn_login_detector.tf'):
            from app.services.cnn_login_detector import CNNLoginDetector
            detector = CNNLoginDetector()
            detector.model = Mock()
            return detector

    @pytest.mark.asyncio
    async def test_detect_fake_login_page(self, cnn_detector):
        """Test detection of fake login page."""
        # Mock image data
        fake_image = np.random.rand(224, 224, 3).astype(np.float32)
        
        # Mock model prediction (high probability of fake login)
        cnn_detector.model.predict = Mock(return_value=np.array([[0.9]]))
        
        with patch('app.services.cnn_login_detector.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(return_value=fake_image)
            mock_cv2.resize = Mock(return_value=fake_image)
            
            result = await cnn_detector.detect_fake_login(b'fake_image_data')
            
            assert result.is_fake_login is True
            assert result.confidence > 0.5

    @pytest.mark.asyncio
    async def test_detect_legitimate_page(self, cnn_detector):
        """Test detection of legitimate page."""
        fake_image = np.random.rand(224, 224, 3).astype(np.float32)
        
        # Mock model prediction (low probability of fake login)
        cnn_detector.model.predict = Mock(return_value=np.array([[0.1]]))
        
        with patch('app.services.cnn_login_detector.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(return_value=fake_image)
            mock_cv2.resize = Mock(return_value=fake_image)
            
            result = await cnn_detector.detect_fake_login(b'fake_image_data')
            
            assert result.is_fake_login is False
            assert result.confidence < 0.5

    @pytest.mark.asyncio
    async def test_detect_with_invalid_image(self, cnn_detector):
        """Test detection with invalid image data."""
        with patch('app.services.cnn_login_detector.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(return_value=None)
            
            result = await cnn_detector.detect_fake_login(b'invalid_data')
            
            assert result.confidence == 0

    @pytest.mark.asyncio
    async def test_preprocess_image(self, cnn_detector):
        """Test image preprocessing."""
        fake_image = np.random.rand(500, 500, 3).astype(np.float32)
        
        with patch('app.services.cnn_login_detector.cv2') as mock_cv2:
            mock_cv2.resize = Mock(return_value=np.random.rand(224, 224, 3))
            
            processed = cnn_detector._preprocess_image(fake_image)
            
            assert processed is not None
            assert processed.shape[0] == 1  # Batch dimension


class TestLogoDetector:
    """Unit tests for logo misuse detection."""

    @pytest.fixture
    def logo_detector(self):
        """Create logo detector with mocked OpenCV."""
        with patch('app.services.logo_detector.cv2'):
            from app.services.logo_detector import LogoDetector
            return LogoDetector()

    @pytest.mark.asyncio
    async def test_detect_logo_misuse(self, logo_detector):
        """Test detection of logo misuse."""
        fake_image = np.random.rand(500, 500, 3).astype(np.uint8)
        
        with patch('app.services.logo_detector.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(return_value=fake_image)
            mock_cv2.matchTemplate = Mock(return_value=np.array([[0.9]]))
            mock_cv2.minMaxLoc = Mock(return_value=(0, 0.9, (0, 0), (100, 100)))
            
            result = await logo_detector.detect_logo_misuse(
                b'fake_image_data',
                "paypal"
            )
            
            assert result.logo_found is True
            assert result.similarity_score > 0.5

    @pytest.mark.asyncio
    async def test_detect_no_logo(self, logo_detector):
        """Test detection when no logo is found."""
        fake_image = np.random.rand(500, 500, 3).astype(np.uint8)
        
        with patch('app.services.logo_detector.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(return_value=fake_image)
            mock_cv2.matchTemplate = Mock(return_value=np.array([[0.2]]))
            mock_cv2.minMaxLoc = Mock(return_value=(0, 0.2, (0, 0), (100, 100)))
            
            result = await logo_detector.detect_logo_misuse(
                b'fake_image_data',
                "paypal"
            )
            
            assert result.logo_found is False
            assert result.similarity_score < 0.5

    @pytest.mark.asyncio
    async def test_compare_with_legitimate_site(self, logo_detector):
        """Test comparison with legitimate site."""
        fake_image1 = np.random.rand(500, 500, 3).astype(np.uint8)
        fake_image2 = np.random.rand(500, 500, 3).astype(np.uint8)
        
        with patch('app.services.logo_detector.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(return_value=fake_image1)
            
            similarity = await logo_detector.compare_with_legitimate(
                b'fake_image_data',
                "https://paypal.com"
            )
            
            assert 0 <= similarity <= 1


class TestVisualSimilarity:
    """Unit tests for visual similarity analysis."""

    @pytest.fixture
    def visual_similarity(self):
        """Create visual similarity analyzer."""
        with patch('app.services.visual_similarity.cv2'):
            from app.services.visual_similarity import VisualSimilarityAnalyzer
            return VisualSimilarityAnalyzer()

    @pytest.mark.asyncio
    async def test_calculate_similarity_high(self, visual_similarity):
        """Test calculation of high similarity."""
        image1 = np.random.rand(500, 500, 3).astype(np.uint8)
        image2 = image1.copy()  # Identical images
        
        with patch('app.services.visual_similarity.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(side_effect=[image1, image2])
            mock_cv2.resize = Mock(side_effect=[image1, image2])
            
            similarity = await visual_similarity.calculate_similarity(
                b'image1_data',
                b'image2_data'
            )
            
            assert similarity > 0.8

    @pytest.mark.asyncio
    async def test_calculate_similarity_low(self, visual_similarity):
        """Test calculation of low similarity."""
        image1 = np.random.rand(500, 500, 3).astype(np.uint8)
        image2 = np.random.rand(500, 500, 3).astype(np.uint8)
        
        with patch('app.services.visual_similarity.cv2') as mock_cv2:
            mock_cv2.imdecode = Mock(side_effect=[image1, image2])
            mock_cv2.resize = Mock(side_effect=[image1, image2])
            
            similarity = await visual_similarity.calculate_similarity(
                b'image1_data',
                b'image2_data'
            )
            
            assert 0 <= similarity <= 1


# Graph Analysis Engine Tests
class TestDomainClustering:
    """Unit tests for domain clustering."""

    @pytest.fixture
    def domain_clustering(self):
        """Create domain clustering analyzer."""
        from app.services.domain_clustering import DomainClusteringAnalyzer
        return DomainClusteringAnalyzer()

    @pytest.mark.asyncio
    async def test_cluster_similar_domains(self, domain_clustering):
        """Test clustering of similar domains."""
        domains = [
            "paypal-verify.com",
            "paypal-secure.com",
            "paypal-login.com",
            "google.com",
            "amazon.com"
        ]
        
        clusters = await domain_clustering.cluster_domains(domains)
        
        assert len(clusters) > 0
        # PayPal-related domains should be in same cluster
        paypal_cluster = None
        for cluster in clusters:
            if "paypal-verify.com" in cluster.domains:
                paypal_cluster = cluster
                break
        
        if paypal_cluster:
            assert "paypal-secure.com" in paypal_cluster.domains or \
                   "paypal-login.com" in paypal_cluster.domains

    @pytest.mark.asyncio
    async def test_calculate_domain_similarity(self, domain_clustering):
        """Test domain similarity calculation."""
        similarity = domain_clustering.calculate_similarity(
            "paypal-verify.com",
            "paypal-secure.com"
        )
        
        assert 0 <= similarity <= 1
        assert similarity > 0.5  # Should be similar

    @pytest.mark.asyncio
    async def test_calculate_domain_dissimilarity(self, domain_clustering):
        """Test domain dissimilarity calculation."""
        similarity = domain_clustering.calculate_similarity(
            "paypal.com",
            "google.com"
        )
        
        assert similarity < 0.5  # Should be dissimilar

    @pytest.mark.asyncio
    async def test_empty_domain_list(self, domain_clustering):
        """Test clustering with empty domain list."""
        clusters = await domain_clustering.cluster_domains([])
        
        assert len(clusters) == 0


class TestCampaignDetector:
    """Unit tests for phishing campaign detection."""

    @pytest.fixture
    def campaign_detector(self):
        """Create campaign detector."""
        from app.services.campaign_detector import CampaignDetector
        return CampaignDetector()

    @pytest.mark.asyncio
    async def test_detect_phishing_campaign(self, campaign_detector):
        """Test detection of phishing campaign."""
        domains = [
            "paypal-verify-2024.com",
            "paypal-secure-2024.com",
            "paypal-login-2024.com"
        ]
        
        campaigns = await campaign_detector.detect_campaigns(domains)
        
        assert len(campaigns) > 0
        assert campaigns[0].domain_count >= 2

    @pytest.mark.asyncio
    async def test_identify_campaign_patterns(self, campaign_detector):
        """Test identification of campaign patterns."""
        domains = [
            "bank-verify-01.com",
            "bank-verify-02.com",
            "bank-verify-03.com"
        ]
        
        patterns = campaign_detector.identify_patterns(domains)
        
        assert len(patterns) > 0
        assert "sequential_numbering" in patterns or "common_prefix" in patterns

    @pytest.mark.asyncio
    async def test_calculate_campaign_confidence(self, campaign_detector):
        """Test campaign confidence calculation."""
        domains = [
            "phishing-site-1.com",
            "phishing-site-2.com",
            "phishing-site-3.com"
        ]
        
        confidence = campaign_detector.calculate_confidence(domains)
        
        assert 0 <= confidence <= 1
        assert confidence > 0.5  # Strong pattern


class TestCampaignPredictor:
    """Unit tests for campaign expansion prediction."""

    @pytest.fixture
    def campaign_predictor(self):
        """Create campaign predictor."""
        from app.services.campaign_predictor import CampaignPredictor
        return CampaignPredictor()

    @pytest.mark.asyncio
    async def test_predict_next_domains(self, campaign_predictor):
        """Test prediction of next campaign domains."""
        known_domains = [
            "phishing-01.com",
            "phishing-02.com",
            "phishing-03.com"
        ]
        
        predictions = await campaign_predictor.predict_expansion(known_domains)
        
        assert len(predictions) > 0
        # Should predict phishing-04.com, phishing-05.com, etc.
        assert any("04" in pred or "4" in pred for pred in predictions)

    @pytest.mark.asyncio
    async def test_predict_with_date_pattern(self, campaign_predictor):
        """Test prediction with date-based patterns."""
        known_domains = [
            "phishing-2024-01.com",
            "phishing-2024-02.com"
        ]
        
        predictions = await campaign_predictor.predict_expansion(known_domains)
        
        assert len(predictions) > 0

    @pytest.mark.asyncio
    async def test_predict_confidence_score(self, campaign_predictor):
        """Test prediction confidence scoring."""
        known_domains = [
            "campaign-a.com",
            "campaign-b.com",
            "campaign-c.com"
        ]
        
        predictions = await campaign_predictor.predict_expansion(known_domains)
        
        for prediction in predictions:
            assert hasattr(prediction, 'confidence') or isinstance(prediction, str)


class TestDomainGraph:
    """Unit tests for domain graph construction."""

    @pytest.fixture
    def domain_graph(self):
        """Create domain graph builder."""
        from app.services.domain_graph import DomainGraph
        return DomainGraph()

    def test_add_domain_node(self, domain_graph):
        """Test adding domain node to graph."""
        domain_graph.add_domain("example.com", is_phishing=True)
        
        assert domain_graph.has_domain("example.com")

    def test_add_relationship(self, domain_graph):
        """Test adding relationship between domains."""
        domain_graph.add_domain("domain1.com")
        domain_graph.add_domain("domain2.com")
        domain_graph.add_relationship("domain1.com", "domain2.com", similarity=0.8)
        
        assert domain_graph.has_relationship("domain1.com", "domain2.com")

    def test_get_related_domains(self, domain_graph):
        """Test getting related domains."""
        domain_graph.add_domain("central.com")
        domain_graph.add_domain("related1.com")
        domain_graph.add_domain("related2.com")
        domain_graph.add_relationship("central.com", "related1.com", similarity=0.9)
        domain_graph.add_relationship("central.com", "related2.com", similarity=0.8)
        
        related = domain_graph.get_related_domains("central.com", min_similarity=0.7)
        
        assert len(related) >= 2

    def test_find_clusters(self, domain_graph):
        """Test finding domain clusters in graph."""
        # Add cluster 1
        domain_graph.add_domain("cluster1-a.com")
        domain_graph.add_domain("cluster1-b.com")
        domain_graph.add_relationship("cluster1-a.com", "cluster1-b.com", similarity=0.9)
        
        # Add cluster 2
        domain_graph.add_domain("cluster2-a.com")
        domain_graph.add_domain("cluster2-b.com")
        domain_graph.add_relationship("cluster2-a.com", "cluster2-b.com", similarity=0.9)
        
        clusters = domain_graph.find_clusters(min_cluster_size=2)
        
        assert len(clusters) >= 1

    def test_calculate_centrality(self, domain_graph):
        """Test calculation of domain centrality."""
        domain_graph.add_domain("hub.com")
        domain_graph.add_domain("spoke1.com")
        domain_graph.add_domain("spoke2.com")
        domain_graph.add_domain("spoke3.com")
        
        domain_graph.add_relationship("hub.com", "spoke1.com", similarity=0.8)
        domain_graph.add_relationship("hub.com", "spoke2.com", similarity=0.8)
        domain_graph.add_relationship("hub.com", "spoke3.com", similarity=0.8)
        
        centrality = domain_graph.calculate_centrality("hub.com")
        
        assert centrality > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
