"""
Unit tests for CNN Login Detector (Visual Detection Engine).
Target: >90% code coverage for app/services/cnn_login_detector.py
"""

import pytest
import numpy as np
from unittest.mock import MagicMock, patch, mock_open
from io import BytesIO
from PIL import Image
from app.services.cnn_login_detector import CNNLoginDetector, LoginPageAnalysis


class TestCNNLoginDetector:
    """Test suite for CNN Login Detector."""

    @pytest.fixture
    def detector(self):
        """Create CNN login detector instance."""
        with patch('app.services.cnn_login_detector.keras'):
            return CNNLoginDetector()

    @pytest.fixture
    def sample_image_bytes(self):
        """Create sample image bytes for testing."""
        # Create a simple test image
        img = Image.new('RGB', (224, 224), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()

    def test_initialization(self, detector):
        """Test detector initialization."""
        assert detector.input_shape == (224, 224, 3)
        assert detector.confidence_threshold == 0.5
        assert detector.model is not None

    def test_get_default_model_path(self, detector):
        """Test default model path generation."""
        path = detector._get_default_model_path()
        assert "login_detector_model.h5" in path

    def test_preprocess_image_success(self, detector, sample_image_bytes):
        """Test successful image preprocessing."""
        result = detector._preprocess_image(sample_image_bytes)
        
        assert result is not None
        assert result.shape == (1, 224, 224, 3)
        assert result.dtype == np.float32
        assert np.all(result >= 0) and np.all(result <= 1)

    def test_preprocess_image_grayscale(self, detector):
        """Test preprocessing of grayscale image."""
        # Create grayscale image
        img = Image.new('L', (224, 224), color=128)
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        
        result = detector._preprocess_image(img_bytes.getvalue())
        
        assert result is not None
        assert result.shape == (1, 224, 224, 3)

    def test_preprocess_image_invalid(self, detector):
        """Test preprocessing with invalid image data."""
        invalid_bytes = b'not an image'
        
        result = detector._preprocess_image(invalid_bytes)
        
        assert result is None

    def test_detect_fake_login_page_positive(self, detector, sample_image_bytes):
        """Test detection of fake login page."""
        # Mock model prediction
        detector.model.predict = MagicMock(return_value=np.array([[0.8]]))
        
        result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert isinstance(result, LoginPageAnalysis)
        assert result.is_fake_login is True
        assert result.confidence == 0.8

    def test_detect_fake_login_page_negative(self, detector, sample_image_bytes):
        """Test detection of legitimate login page."""
        # Mock model prediction
        detector.model.predict = MagicMock(return_value=np.array([[0.3]]))
        
        result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert result.is_fake_login is False
        assert result.confidence == 0.3

    def test_detect_fake_login_page_threshold(self, detector, sample_image_bytes):
        """Test confidence threshold boundary."""
        # Test exactly at threshold
        detector.model.predict = MagicMock(return_value=np.array([[0.5]]))
        
        result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert result.is_fake_login is False  # Not greater than threshold

    def test_detect_fake_login_page_invalid_image(self, detector):
        """Test detection with invalid image."""
        result = detector.detect_fake_login_page(b'invalid')
        
        assert result.is_fake_login is False
        assert result.confidence == 0.0
        assert result.form_elements == 0

    def test_extract_visual_features_white_background(self, detector):
        """Test feature extraction with white background."""
        # Create image with white background
        img = Image.new('RGB', (224, 224), color=(255, 255, 255))
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        
        form_elements, input_fields, patterns = detector._extract_visual_features(
            img_bytes.getvalue()
        )
        
        assert form_elements > 0
        assert "high_white_area" in patterns

    def test_extract_visual_features_dark_text(self, detector):
        """Test feature extraction with dark text areas."""
        # Create image with dark areas
        img_array = np.ones((224, 224, 3), dtype=np.uint8) * 255
        img_array[50:150, 50:150] = [50, 50, 50]  # Dark area
        img = Image.fromarray(img_array)
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        
        form_elements, input_fields, patterns = detector._extract_visual_features(
            img_bytes.getvalue()
        )
        
        assert input_fields > 0
        assert "dark_text_areas" in patterns

    def test_extract_visual_features_invalid_image(self, detector):
        """Test feature extraction with invalid image."""
        form_elements, input_fields, patterns = detector._extract_visual_features(b'invalid')
        
        assert form_elements == 0
        assert input_fields == 0
        assert patterns == []

    def test_train_model(self, detector):
        """Test model training."""
        # Create dummy training data
        training_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
        training_labels = np.random.randint(0, 2, 10).astype(np.float32)
        
        # Mock fit method
        detector.model.fit = MagicMock(return_value=MagicMock(history={'loss': [0.5], 'accuracy': [0.8]}))
        
        history = detector.train(training_data, training_labels, epochs=1, batch_size=2)
        
        assert 'loss' in history
        assert 'accuracy' in history
        detector.model.fit.assert_called_once()

    def test_train_model_no_model(self):
        """Test training when model is not initialized."""
        with patch('app.services.cnn_login_detector.keras'):
            detector = CNNLoginDetector()
            detector.model = None
            
            training_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
            training_labels = np.random.randint(0, 2, 10).astype(np.float32)
            
            # Should initialize model
            with patch.object(detector, '_initialize_model'):
                history = detector.train(training_data, training_labels)
                detector._initialize_model.assert_called_once()

    def test_train_model_error(self, detector):
        """Test error handling during training."""
        detector.model.fit = MagicMock(side_effect=Exception("Training error"))
        
        training_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
        training_labels = np.random.randint(0, 2, 10).astype(np.float32)
        
        history = detector.train(training_data, training_labels)
        
        assert history == {}

    def test_save_model_success(self, detector):
        """Test successful model saving."""
        with patch('os.makedirs'), patch.object(detector.model, 'save'):
            result = detector.save_model()
            
            assert result is True
            detector.model.save.assert_called_once()

    def test_save_model_no_model(self):
        """Test saving when no model exists."""
        with patch('app.services.cnn_login_detector.keras'):
            detector = CNNLoginDetector()
            detector.model = None
            
            result = detector.save_model()
            
            assert result is False

    def test_save_model_error(self, detector):
        """Test error handling during model saving."""
        detector.model.save = MagicMock(side_effect=Exception("Save error"))
        
        result = detector.save_model()
        
        assert result is False

    def test_save_model_custom_path(self, detector):
        """Test saving model to custom path."""
        custom_path = "/custom/path/model.h5"
        
        with patch('os.makedirs'), patch.object(detector.model, 'save'):
            result = detector.save_model(custom_path)
            
            assert result is True
            detector.model.save.assert_called_with(custom_path)

    def test_evaluate_model(self, detector):
        """Test model evaluation."""
        test_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
        test_labels = np.random.randint(0, 2, 10).astype(np.float32)
        
        detector.model.evaluate = MagicMock(return_value=(0.3, 0.85))
        
        metrics = detector.evaluate(test_data, test_labels)
        
        assert 'loss' in metrics
        assert 'accuracy' in metrics
        assert metrics['loss'] == 0.3
        assert metrics['accuracy'] == 0.85

    def test_evaluate_model_no_model(self):
        """Test evaluation when no model exists."""
        with patch('app.services.cnn_login_detector.keras'):
            detector = CNNLoginDetector()
            detector.model = None
            
            test_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
            test_labels = np.random.randint(0, 2, 10).astype(np.float32)
            
            metrics = detector.evaluate(test_data, test_labels)
            
            assert metrics == {}

    def test_evaluate_model_error(self, detector):
        """Test error handling during evaluation."""
        detector.model.evaluate = MagicMock(side_effect=Exception("Evaluation error"))
        
        test_data = np.random.rand(10, 224, 224, 3).astype(np.float32)
        test_labels = np.random.randint(0, 2, 10).astype(np.float32)
        
        metrics = detector.evaluate(test_data, test_labels)
        
        assert metrics == {}

    def test_load_model_success(self):
        """Test successful model loading."""
        model_path = "/path/to/model.h5"
        
        with patch('os.path.exists', return_value=True), \
             patch('app.services.cnn_login_detector.keras.models.load_model') as mock_load:
            detector = CNNLoginDetector(model_path)
            mock_load.assert_called_once_with(model_path)

    def test_load_model_failure(self):
        """Test model loading failure."""
        model_path = "/path/to/model.h5"
        
        with patch('os.path.exists', return_value=True), \
             patch('app.services.cnn_login_detector.keras.models.load_model', side_effect=Exception("Load error")), \
             patch('app.services.cnn_login_detector.keras'):
            detector = CNNLoginDetector(model_path)
            # Should fall back to initializing new model
            assert detector.model is not None

    def test_login_page_analysis_to_dict(self):
        """Test LoginPageAnalysis to_dict conversion."""
        analysis = LoginPageAnalysis(
            is_fake_login=True,
            confidence=0.85,
            form_elements=2,
            input_fields=3,
            suspicious_patterns=["pattern1", "pattern2"]
        )
        
        result = analysis.to_dict()
        
        assert result["is_fake_login"] is True
        assert result["confidence"] == 0.85
        assert result["form_elements"] == 2
        assert result["input_fields"] == 3
        assert result["suspicious_patterns"] == ["pattern1", "pattern2"]

    def test_detect_with_visual_features(self, detector, sample_image_bytes):
        """Test detection includes visual features."""
        detector.model.predict = MagicMock(return_value=np.array([[0.7]]))
        
        result = detector.detect_fake_login_page(sample_image_bytes)
        
        assert result.form_elements >= 0
        assert result.input_fields >= 0
        assert isinstance(result.suspicious_patterns, list)

    def test_preprocess_image_resize(self, detector):
        """Test image resizing during preprocessing."""
        # Create image with different size
        img = Image.new('RGB', (512, 512), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        
        result = detector._preprocess_image(img_bytes.getvalue())
        
        # Should be resized to model input shape
        assert result.shape == (1, 224, 224, 3)

    def test_preprocess_image_normalization(self, detector, sample_image_bytes):
        """Test image normalization to 0-1 range."""
        result = detector._preprocess_image(sample_image_bytes)
        
        assert np.all(result >= 0)
        assert np.all(result <= 1)

    def test_extract_visual_features_grayscale(self, detector):
        """Test feature extraction with grayscale image."""
        img = Image.new('L', (224, 224), color=128)
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        
        form_elements, input_fields, patterns = detector._extract_visual_features(
            img_bytes.getvalue()
        )
        
        # Should handle grayscale images
        assert isinstance(form_elements, int)
        assert isinstance(input_fields, int)
        assert isinstance(patterns, list)
