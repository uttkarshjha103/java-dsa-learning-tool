"""
Unit tests for Visual Detection Engines.
Target: >90% code coverage for visual analysis components.

Tests cover:
- CNN Login Detector
- Logo Detector
- Visual Similarity Analyzer
- Screenshot Service
"""

import pytest
import numpy as np
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
from PIL import Image
import io

from app.services.cnn_login_detector import CNNLoginDetector, LoginPageAnalysis
from app.services.logo_detector import LogoDetector
from app.services.visual_similarity import VisualSimilarityAnalyzer
from app.services.screenshot_service import ScreenshotService


class TestCNNLoginDetector:
    """Test suite for CNN Login Detector."""

    @pytest.fixture
    def detector(self):
        """Create CNN login detector instance."""
        return CNNLoginDetector(model_path=None)

    @pytest.fixture
    def sample_image_bytes(self):
        """Create sample image bytes for testing."""
        # Create a simple test image
        img = Image.new('RGB', (224, 224), color='white')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()

    def test_initialization(self, detector):
        """Test detector initialization."""
        assert detector.model is not None
        assert detector.input_shape == (224, 224, 3)
        assert detector.confidence_threshold == 0.5

    def test_preprocess_image_valid(self, detector, sample_image_bytes):
        """Test image preprocessing with valid image."""
        result = detector._preprocess_image(sample_image_bytes)
        
        assert result is not None
        assert result.shape == (1, 224, 224, 3)
        assert result.dtype == np.float32
        assert np.all(result >= 0) and np.all(result <= 1)

    def test_preprocess_image_invalid(self, detector):
        """Test image preprocessing with invalid data."""
        result = detector._preprocess_image(b"invalid image data")
        
        assert result is None

    def test_preprocess_image_grayscale(self, detector):
        """Test preprocessing of grayscale image."""
        # Create grayscale image
        img = Image.new('L', (224, 224), color=128)
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        
        result = detector._preprocess_image(img_bytes.getvalue())
        
        assert result is not None
        assert result.shape == (1, 224, 224, 3)

    def test_detect_fake_login_page_positive(self, detector, sample_image_bytes):
        """Test detection of fake login page (high confidence)."""
        # Mock model prediction to return high confidence
        with patch.object(detector.model, 'predict', return_value=np.array([[0.9]])):
            result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert isinstance(result, LoginPageAnalysis)
        assert result.is_fake_login is True
        assert result.confidence > 0.5

    def test_detect_fake_login_page_negative(self, detector, sample_image_bytes):
        """Test detection of legitimate page (low confidence)."""
        # Mock model prediction to return low confidence
        with patch.object(detector.model, 'predict', return_value=np.array([[0.2]])):
            result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert isinstance(result, LoginPageAnalysis)
        assert result.is_fake_login is False
        assert result.confidence < 0.5

    def test_detect_fake_login_page_invalid_image(self, detector):
        """Test detection with invalid image data."""
        result = detector.detect_fake_login_page(b"invalid")
        
        assert isinstance(result, LoginPageAnalysis)
        assert result.is_fake_login is False
        assert result.confidence == 0.0

    def test_extract_visual_features(self, detector, sample_image_bytes):
        """Test visual feature extraction."""
        form_elements, input_fields, patterns = detector._extract_visual_features(sample_image_bytes)
        
        assert isinstance(form_elements, int)
        assert isinstance(input_fields, int)
        assert isinstance(patterns, list)

    def test_extract_visual_features_white_background(self, detector):
        """Test feature extraction with white background (login form indicator)."""
        # Create image with high white ratio
        img = Image.new('RGB', (224, 224), color=(255, 255, 255))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        
        form_elements, input_fields, patterns = detector._extract_visual_features(img_bytes.getvalue())
        
        assert form_elements > 0
        assert "high_white_area" in patterns

    def test_extract_visual_features_dark_text(self, detector):
        """Test feature extraction with dark text areas."""
        # Create image with dark areas
        img_array = np.ones((224, 224, 3), dtype=np.uint8) * 255
        img_array[50:150, 50:150] = 50  # Dark area
        img = Image.fromarray(img_array)
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        
        form_elements, input_fields, patterns = detector._extract_visual_features(img_bytes.getvalue())
        
        assert input_fields > 0
        assert "dark_text_areas" in patterns

    def test_extract_visual_features_error_handling(self, detector):
        """Test error handling in feature extraction."""
        form_elements, input_fields, patterns = detector._extract_visual_features(b"invalid")
        
        assert form_elements == 0
        assert input_fields == 0
        assert patterns == []

    def test_train_model(self, detector):
        """Test model training."""
        # Create dummy training data
        training_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
        training_labels = np.random.randint(0, 2, 10).astype(np.float32)
        
        history = detector.train(training_data, training_labels, epochs=1, batch_size=2)
        
        assert isinstance(history, dict)
        assert 'loss' in history or len(history) == 0

    def test_save_model(self, detector, tmp_path):
        """Test model saving."""
        model_path = str(tmp_path / "test_model.h5")
        
        result = detector.save_model(model_path)
        
        assert result is True

    def test_save_model_no_model(self):
        """Test saving when no model exists."""
        detector = CNNLoginDetector()
        detector.model = None
        
        result = detector.save_model("/tmp/test.h5")
        
        assert result is False

    def test_evaluate_model(self, detector):
        """Test model evaluation."""
        # Create dummy test data
        test_data = np.random.rand(5, 224, 224, 3).astype(np.float32)
        test_labels = np.random.randint(0, 2, 5).astype(np.float32)
        
        metrics = detector.evaluate(test_data, test_labels)
        
        assert isinstance(metrics, dict)

    def test_evaluate_model_no_model(self):
        """Test evaluation when no model exists."""
        detector = CNNLoginDetector()
        detector.model = None
        
        metrics = detector.evaluate(np.array([]), np.array([]))
        
        assert metrics == {}

    def test_load_model_existing(self, tmp_path):
        """Test loading existing model."""
        # Create and save a model first
        detector1 = CNNLoginDetector()
        model_path = str(tmp_path / "test_model.h5")
        detector1.save_model(model_path)
        
        # Load the model
        detector2 = CNNLoginDetector(model_path=model_path)
        
        assert detector2.model is not None

    def test_confidence_threshold_boundary(self, detector, sample_image_bytes):
        """Test confidence threshold boundary."""
        # Test exactly at threshold
        with patch.object(detector.model, 'predict', return_value=np.array([[0.5]])):
            result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert result.is_fake_login is False  # Threshold is >, not >=

    def test_to_dict_conversion(self, detector, sample_image_bytes):
        """Test LoginPageAnalysis to_dict conversion."""
        with patch.object(detector.model, 'predict', return_value=np.array([[0.8]])):
            result = detector.detect_fake_login_page(sample_image_bytes)
        
        result_dict = result.to_dict()
        
        assert isinstance(result_dict, dict)
        assert "is_fake_login" in result_dict
        assert "confidence" in result_dict
        assert "form_elements" in result_dict
        assert "input_fields" in result_dict
        assert "suspicious_patterns" in result_dict


class TestLogoDetector:
    """Test suite for Logo Detector."""

    @pytest.fixture
    def detector(self):
        """Create logo detector instance."""
        from app.services.logo_detector import LogoDetector
        return LogoDetector()

    @pytest.fixture
    def sample_image(self):
        """Create sample image for testing."""
        return Image.new('RGB', (800, 600), color='white')

    @pytest.mark.asyncio
    async def test_detect_logo_misuse(self, detector, sample_image):
        """Test logo misuse detection."""
        img_bytes = io.BytesIO()
        sample_image.save(img_bytes, format='PNG')
        
        result = await detector.detect_logo_misuse(img_bytes.getvalue(), "example.com")
        
        assert isinstance(result, dict)
        assert "has_logo_misuse" in result
        assert "confidence" in result

    @pytest.mark.asyncio
    async def test_compare_logos(self, detector, sample_image):
        """Test logo comparison."""
        img_bytes = io.BytesIO()
        sample_image.save(img_bytes, format='PNG')
        
        similarity = await detector.compare_logos(img_bytes.getvalue(), img_bytes.getvalue())
        
        assert isinstance(similarity, float)
        assert 0 <= similarity <= 1

    @pytest.mark.asyncio
    async def test_extract_logo_features(self, detector, sample_image):
        """Test logo feature extraction."""
        img_bytes = io.BytesIO()
        sample_image.save(img_bytes, format='PNG')
        
        features = await detector.extract_logo_features(img_bytes.getvalue())
        
        assert features is not None


class TestVisualSimilarityAnalyzer:
    """Test suite for Visual Similarity Analyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create visual similarity analyzer instance."""
        from app.services.visual_similarity import VisualSimilarityAnalyzer
        return VisualSimilarityAnalyzer()

    @pytest.fixture
    def sample_image(self):
        """Create sample image for testing."""
        return Image.new('RGB', (800, 600), color='white')

    @pytest.mark.asyncio
    async def test_calculate_similarity(self, analyzer, sample_image):
        """Test similarity calculation between images."""
        img_bytes = io.BytesIO()
        sample_image.save(img_bytes, format='PNG')
        
        similarity = await analyzer.calculate_similarity(
            img_bytes.getvalue(),
            img_bytes.getvalue()
        )
        
        assert isinstance(similarity, float)
        assert 0 <= similarity <= 1
        # Same image should have high similarity
        assert similarity > 0.9

    @pytest.mark.asyncio
    async def test_compare_with_legitimate(self, analyzer, sample_image):
        """Test comparison with legitimate site."""
        img_bytes = io.BytesIO()
        sample_image.save(img_bytes, format='PNG')
        
        result = await analyzer.compare_with_legitimate(
            "example.com",
            img_bytes.getvalue()
        )
        
        assert isinstance(result, dict)
        assert "similarity_score" in result

    @pytest.mark.asyncio
    async def test_extract_visual_features(self, analyzer, sample_image):
        """Test visual feature extraction."""
        img_bytes = io.BytesIO()
        sample_image.save(img_bytes, format='PNG')
        
        features = await analyzer.extract_visual_features(img_bytes.getvalue())
        
        assert features is not None


class TestScreenshotService:
    """Test suite for Screenshot Service."""

    @pytest.fixture
    def service(self):
        """Create screenshot service instance."""
        from app.services.screenshot_service import ScreenshotService
        return ScreenshotService()

    @pytest.mark.asyncio
    async def test_capture_screenshot(self, service):
        """Test screenshot capture."""
        with patch('app.services.screenshot_service.webdriver') as mock_driver:
            mock_browser = MagicMock()
            mock_browser.get_screenshot_as_png.return_value = b"fake_screenshot"
            mock_driver.Chrome.return_value = mock_browser
            
            screenshot = await service.capture_screenshot("https://example.com")
            
            assert screenshot is not None
            assert isinstance(screenshot, bytes)

    @pytest.mark.asyncio
    async def test_capture_screenshot_timeout(self, service):
        """Test screenshot capture with timeout."""
        with patch('app.services.screenshot_service.webdriver') as mock_driver:
            mock_browser = MagicMock()
            mock_browser.get_screenshot_as_png.side_effect = Exception("Timeout")
            mock_driver.Chrome.return_value = mock_browser
            
            screenshot = await service.capture_screenshot("https://example.com", timeout=1)
            
            # Should handle timeout gracefully
            assert screenshot is None or isinstance(screenshot, bytes)

    @pytest.mark.asyncio
    async def test_capture_screenshot_invalid_url(self, service):
        """Test screenshot capture with invalid URL."""
        screenshot = await service.capture_screenshot("invalid-url")
        
        # Should handle invalid URL gracefully
        assert screenshot is None or isinstance(screenshot, bytes)
