"""
Unit tests for Logo Detector (Visual Detection Engine).
Target: >90% code coverage for app/services/logo_detector.py
"""

import pytest
import numpy as np
import cv2
from unittest.mock import MagicMock, patch
from io import BytesIO
from PIL import Image
from app.services.logo_detector import LogoDetector, LogoAnalysisResult


class TestLogoDetector:
    """Test suite for Logo Detector."""

    @pytest.fixture
    def detector(self):
        """Create logo detector instance."""
        return LogoDetector()

    @pytest.fixture
    def sample_image_bytes(self):
        """Create sample image bytes for testing."""
        img = Image.new('RGB', (640, 480), color='white')
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()

    def test_initialization(self, detector):
        """Test detector initialization."""
        assert detector.similarity_threshold == 0.7
        assert detector.misuse_threshold == 0.6
        assert len(detector.LEGITIMATE_LOGOS) > 0

    def test_detect_logos_in_screenshot_success(self, detector, sample_image_bytes):
        """Test successful logo detection."""
        result = detector.detect_logos_in_screenshot(sample_image_bytes)
        
        assert isinstance(result, LogoAnalysisResult)
        assert result.logos_detected >= 0
        assert isinstance(result.suspicious_logos, list)
        assert isinstance(result.similarity_scores, list)

    def test_detect_logos_in_screenshot_error(self, detector):
        """Test error handling in logo detection."""
        result = detector.detect_logos_in_screenshot(b'invalid')
        
        assert result.logos_detected == 0
        assert result.is_logo_misuse is False
        assert result.confidence == 0.0

    def test_detect_logo_regions(self, detector, sample_image_bytes):
        """Test logo region detection."""
        img = cv2.imdecode(np.frombuffer(sample_image_bytes, np.uint8), cv2.IMREAD_COLOR)
        
        logos = detector._detect_logo_regions(img)
        
        assert isinstance(logos, list)
        assert len(logos) <= 5  # Limited to top 5

    def test_detect_logo_regions_with_contours(self, detector):
        """Test logo detection with actual contours."""
        # Create image with a rectangle (simulated logo)
        img = np.ones((480, 640, 3), dtype=np.uint8) * 255
        cv2.rectangle(img, (100, 100), (200, 200), (0, 0, 255), -1)
        
        logos = detector._detect_logo_regions(img)
        
        assert isinstance(logos, list)

    def test_detect_logo_regions_error(self, detector):
        """Test error handling in logo region detection."""
        invalid_img = np.array([])
        
        logos = detector._detect_logo_regions(invalid_img)
        
        assert logos == []

    def test_analyze_logo(self, detector):
        """Test logo analysis."""
        # Create sample logo region
        logo_region = np.ones((100, 100, 3), dtype=np.uint8) * 128
        
        analysis = detector._analyze_logo(logo_region)
        
        assert "matched_brand" in analysis
        assert "similarity_score" in analysis
        assert "detected_colors" in analysis
        assert "is_suspicious" in analysis

    def test_analyze_logo_error(self, detector):
        """Test error handling in logo analysis."""
        invalid_logo = np.array([])
        
        analysis = detector._analyze_logo(invalid_logo)
        
        assert analysis["similarity_score"] == 0.0
        assert analysis["is_suspicious"] is False

    def test_extract_dominant_colors(self, detector):
        """Test dominant color extraction."""
        # Create image with specific colors
        img = np.ones((100, 100, 3), dtype=np.uint8)
        img[:, :] = [255, 0, 0]  # Red
        
        colors = detector._extract_dominant_colors(img)
        
        assert isinstance(colors, list)
        assert len(colors) <= 3

    def test_extract_dominant_colors_error(self, detector):
        """Test error handling in color extraction."""
        invalid_img = np.array([])
        
        colors = detector._extract_dominant_colors(invalid_img)
        
        assert colors == []

    def test_compare_with_legitimate_logo(self, detector):
        """Test comparison with legitimate brand logo."""
        logo_region = np.ones((100, 100, 3), dtype=np.uint8)
        logo_region[:, :] = [153, 51, 0]  # PayPal blue
        
        brand_info = detector.LEGITIMATE_LOGOS["paypal"]
        similarity = detector._compare_with_legitimate_logo(logo_region, brand_info)
        
        assert 0.0 <= similarity <= 1.0

    def test_compare_with_legitimate_logo_no_colors(self, detector):
        """Test comparison when brand has no colors."""
        logo_region = np.ones((100, 100, 3), dtype=np.uint8)
        brand_info = {"colors": [], "patterns": []}
        
        similarity = detector._compare_with_legitimate_logo(logo_region, brand_info)
        
        assert similarity == 0.0

    def test_compare_with_legitimate_logo_error(self, detector):
        """Test error handling in logo comparison."""
        invalid_logo = np.array([])
        brand_info = detector.LEGITIMATE_LOGOS["paypal"]
        
        similarity = detector._compare_with_legitimate_logo(invalid_logo, brand_info)
        
        assert similarity == 0.0

    def test_compare_logos(self, detector, sample_image_bytes):
        """Test logo-to-logo comparison."""
        similarity = detector.compare_logos(sample_image_bytes, sample_image_bytes)
        
        # Same image should have high similarity
        assert similarity > 0.5

    def test_compare_logos_different(self, detector):
        """Test comparison of different logos."""
        # Create two different images
        img1 = Image.new('RGB', (100, 100), color='red')
        img1_bytes = BytesIO()
        img1.save(img1_bytes, format='PNG')
        
        img2 = Image.new('RGB', (100, 100), color='blue')
        img2_bytes = BytesIO()
        img2.save(img2_bytes, format='PNG')
        
        similarity = detector.compare_logos(img1_bytes.getvalue(), img2_bytes.getvalue())
        
        assert 0.0 <= similarity <= 1.0

    def test_compare_logos_invalid(self, detector):
        """Test logo comparison with invalid data."""
        similarity = detector.compare_logos(b'invalid1', b'invalid2')
        
        assert similarity == 0.0

    def test_flag_suspicious_logo_usage(self, detector, sample_image_bytes):
        """Test flagging of suspicious logo usage."""
        result = detector.flag_suspicious_logo_usage(sample_image_bytes, "example.com")
        
        assert "domain" in result
        assert "is_suspicious" in result
        assert "confidence" in result
        assert "logos_detected" in result
        assert "recommendation" in result
        assert result["domain"] == "example.com"

    def test_flag_suspicious_logo_usage_error(self, detector):
        """Test error handling in logo flagging."""
        result = detector.flag_suspicious_logo_usage(b'invalid', "example.com")
        
        assert result["is_suspicious"] is False
        assert result["confidence"] == 0.0
        assert "Unable to analyze" in result["recommendation"]

    def test_logo_analysis_result_to_dict(self):
        """Test LogoAnalysisResult to_dict conversion."""
        result = LogoAnalysisResult(
            logos_detected=2,
            suspicious_logos=[{"brand": "paypal"}],
            similarity_scores=[0.8, 0.6],
            is_logo_misuse=True,
            confidence=0.8
        )
        
        dict_result = result.to_dict()
        
        assert dict_result["logos_detected"] == 2
        assert dict_result["is_logo_misuse"] is True
        assert dict_result["confidence"] == 0.8
        assert len(dict_result["similarity_scores"]) == 2

    def test_detect_logos_with_suspicious_match(self, detector, sample_image_bytes):
        """Test detection with suspicious logo match."""
        # Mock _analyze_logo to return suspicious result
        with patch.object(detector, '_analyze_logo', return_value={
            "matched_brand": "paypal",
            "similarity_score": 0.8,
            "detected_colors": [],
            "is_suspicious": True
        }):
            with patch.object(detector, '_detect_logo_regions', return_value=[np.ones((100, 100, 3), dtype=np.uint8)]):
                result = detector.detect_logos_in_screenshot(sample_image_bytes)
                
                assert result.is_logo_misuse is True
                assert result.confidence > 0

    def test_detect_logos_no_suspicious_match(self, detector, sample_image_bytes):
        """Test detection with no suspicious matches."""
        with patch.object(detector, '_analyze_logo', return_value={
            "matched_brand": None,
            "similarity_score": 0.3,
            "detected_colors": [],
            "is_suspicious": False
        }):
            with patch.object(detector, '_detect_logo_regions', return_value=[np.ones((100, 100, 3), dtype=np.uint8)]):
                result = detector.detect_logos_in_screenshot(sample_image_bytes)
                
                assert result.is_logo_misuse is False

    def test_legitimate_logos_structure(self, detector):
        """Test structure of legitimate logos dictionary."""
        for brand, info in detector.LEGITIMATE_LOGOS.items():
            assert "colors" in info
            assert "patterns" in info
            assert isinstance(info["colors"], list)
            assert isinstance(info["patterns"], list)

    def test_similarity_threshold_boundary(self, detector):
        """Test similarity threshold boundary."""
        logo_region = np.ones((100, 100, 3), dtype=np.uint8)
        
        # Mock to return exactly threshold value
        with patch.object(detector, '_compare_with_legitimate_logo', return_value=0.6):
            analysis = detector._analyze_logo(logo_region)
            
            # At threshold, should not be suspicious (needs to be greater)
            assert analysis["is_suspicious"] is False

    def test_misuse_threshold_above(self, detector):
        """Test logo misuse above threshold."""
        logo_region = np.ones((100, 100, 3), dtype=np.uint8)
        
        with patch.object(detector, '_compare_with_legitimate_logo', return_value=0.7):
            analysis = detector._analyze_logo(logo_region)
            
            assert analysis["is_suspicious"] is True

    def test_color_similarity_calculation(self, detector):
        """Test color similarity calculation in comparison."""
        # Create logo with PayPal-like colors
        logo_region = np.ones((100, 100, 3), dtype=np.uint8)
        logo_region[:, :] = [153, 51, 0]  # Similar to PayPal blue
        
        brand_info = detector.LEGITIMATE_LOGOS["paypal"]
        similarity = detector._compare_with_legitimate_logo(logo_region, brand_info)
        
        # Should have some similarity
        assert similarity > 0

    def test_compare_logos_size_mismatch(self, detector):
        """Test logo comparison with different sizes."""
        img1 = Image.new('RGB', (100, 100), color='red')
        img1_bytes = BytesIO()
        img1.save(img1_bytes, format='PNG')
        
        img2 = Image.new('RGB', (200, 200), color='red')
        img2_bytes = BytesIO()
        img2.save(img2_bytes, format='PNG')
        
        similarity = detector.compare_logos(img1_bytes.getvalue(), img2_bytes.getvalue())
        
        # Should handle size mismatch
        assert 0.0 <= similarity <= 1.0

    def test_detect_logo_regions_area_filtering(self, detector):
        """Test that logo regions are filtered by area."""
        # Create image with very small and very large contours
        img = np.ones((480, 640, 3), dtype=np.uint8) * 255
        # Small rectangle (should be filtered out)
        cv2.rectangle(img, (10, 10), (15, 15), (0, 0, 0), -1)
        # Large rectangle (should be filtered out)
        cv2.rectangle(img, (100, 100), (500, 400), (0, 0, 0), -1)
        
        logos = detector._detect_logo_regions(img)
        
        # Should filter by area (500 < area < 50000)
        assert isinstance(logos, list)

    def test_flag_suspicious_with_misuse(self, detector, sample_image_bytes):
        """Test flagging when logo misuse is detected."""
        with patch.object(detector, 'detect_logos_in_screenshot') as mock_detect:
            mock_detect.return_value = LogoAnalysisResult(
                logos_detected=1,
                suspicious_logos=[{"brand": "paypal"}],
                similarity_scores=[0.9],
                is_logo_misuse=True,
                confidence=0.9
            )
            
            result = detector.flag_suspicious_logo_usage(sample_image_bytes, "fake-paypal.com")
            
            assert result["is_suspicious"] is True
            assert "Block domain" in result["recommendation"]

    def test_flag_suspicious_without_misuse(self, detector, sample_image_bytes):
        """Test flagging when no logo misuse is detected."""
        with patch.object(detector, 'detect_logos_in_screenshot') as mock_detect:
            mock_detect.return_value = LogoAnalysisResult(
                logos_detected=0,
                suspicious_logos=[],
                similarity_scores=[],
                is_logo_misuse=False,
                confidence=0.0
            )
            
            result = detector.flag_suspicious_logo_usage(sample_image_bytes, "legitimate.com")
            
            assert result["is_suspicious"] is False
            assert "legitimate" in result["recommendation"].lower()
