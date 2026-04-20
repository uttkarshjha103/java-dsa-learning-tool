"""Logo misuse detection service using image comparison."""

import logging
import os
from typing import Optional, List, Tuple
import numpy as np
import cv2
from PIL import Image
import io
from skimage.metrics import structural_similarity as ssim

logger = logging.getLogger(__name__)


class LogoAnalysisResult:
    """Result of logo analysis."""

    def __init__(
        self,
        logos_detected: int,
        suspicious_logos: List[dict],
        similarity_scores: List[float],
        is_logo_misuse: bool,
        confidence: float,
    ):
        self.logos_detected = logos_detected
        self.suspicious_logos = suspicious_logos
        self.similarity_scores = similarity_scores
        self.is_logo_misuse = is_logo_misuse
        self.confidence = confidence

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "logos_detected": self.logos_detected,
            "suspicious_logos": self.suspicious_logos,
            "similarity_scores": [float(s) for s in self.similarity_scores],
            "is_logo_misuse": self.is_logo_misuse,
            "confidence": float(self.confidence),
        }


class LogoDetector:
    """Detect logo misuse and brand impersonation."""

    # Legitimate brand logos (simplified - in production would be more comprehensive)
    LEGITIMATE_LOGOS = {
        "paypal": {"colors": [(0, 51, 153)], "patterns": ["oval", "blue"]},
        "amazon": {"colors": [(255, 153, 0)], "patterns": ["arrow", "orange"]},
        "apple": {"colors": [(0, 0, 0)], "patterns": ["apple", "black"]},
        "google": {"colors": [(66, 133, 244)], "patterns": ["google", "multicolor"]},
        "microsoft": {"colors": [(0, 120, 215)], "patterns": ["square", "blue"]},
        "facebook": {"colors": [(59, 89, 152)], "patterns": ["f", "blue"]},
        "twitter": {"colors": [(29, 161, 242)], "patterns": ["bird", "blue"]},
        "linkedin": {"colors": [(0, 119, 181)], "patterns": ["in", "blue"]},
    }

    def __init__(self):
        """Initialize logo detector."""
        self.similarity_threshold = 0.7
        self.misuse_threshold = 0.6

    def detect_logos_in_screenshot(
        self, screenshot_data: bytes
    ) -> LogoAnalysisResult:
        """Detect logos in screenshot and check for misuse.

        Args:
            screenshot_data: Screenshot image bytes

        Returns:
            LogoAnalysisResult with detection results
        """
        try:
            # Convert bytes to image
            image = Image.open(io.BytesIO(screenshot_data))
            image_array = np.array(image)

            # Convert to BGR for OpenCV
            if len(image_array.shape) == 3 and image_array.shape[2] == 3:
                image_bgr = cv2.cvtColor(image_array, cv2.COLOR_RGB2BGR)
            else:
                image_bgr = image_array

            # Detect potential logos
            logos = self._detect_logo_regions(image_bgr)

            # Analyze each detected logo
            suspicious_logos = []
            similarity_scores = []

            for logo_region in logos:
                analysis = self._analyze_logo(logo_region)
                if analysis["is_suspicious"]:
                    suspicious_logos.append(analysis)
                    similarity_scores.append(analysis["similarity_score"])

            # Determine if logo misuse
            is_misuse = len(suspicious_logos) > 0
            confidence = (
                max(similarity_scores) if similarity_scores else 0.0
            )

            return LogoAnalysisResult(
                logos_detected=len(logos),
                suspicious_logos=suspicious_logos,
                similarity_scores=similarity_scores,
                is_logo_misuse=is_misuse,
                confidence=confidence,
            )

        except Exception as e:
            logger.error(f"Error detecting logos: {e}")
            return LogoAnalysisResult(
                logos_detected=0,
                suspicious_logos=[],
                similarity_scores=[],
                is_logo_misuse=False,
                confidence=0.0,
            )

    def _detect_logo_regions(self, image: np.ndarray) -> List[np.ndarray]:
        """Detect potential logo regions in image.

        Args:
            image: Image array in BGR format

        Returns:
            List of logo region arrays
        """
        try:
            logos = []

            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # Apply edge detection
            edges = cv2.Canny(gray, 100, 200)

            # Find contours
            contours, _ = cv2.findContours(
                edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
            )

            # Filter contours by size and shape
            for contour in contours:
                area = cv2.contourArea(contour)
                # Logo regions typically have moderate area
                if 500 < area < 50000:
                    x, y, w, h = cv2.boundingRect(contour)
                    # Extract region
                    logo_region = image[y : y + h, x : x + w]
                    if logo_region.size > 0:
                        logos.append(logo_region)

            return logos[:5]  # Limit to top 5 logos

        except Exception as e:
            logger.error(f"Error detecting logo regions: {e}")
            return []

    def _analyze_logo(self, logo_region: np.ndarray) -> dict:
        """Analyze a detected logo region.

        Args:
            logo_region: Logo region array

        Returns:
            Analysis dictionary
        """
        try:
            # Extract color features
            colors = self._extract_dominant_colors(logo_region)

            # Check against legitimate logos
            best_match = None
            best_similarity = 0.0

            for brand, brand_info in self.LEGITIMATE_LOGOS.items():
                similarity = self._compare_with_legitimate_logo(
                    logo_region, brand_info
                )
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = brand

            # Determine if suspicious
            is_suspicious = best_similarity > self.misuse_threshold

            return {
                "matched_brand": best_match,
                "similarity_score": best_similarity,
                "detected_colors": colors,
                "is_suspicious": is_suspicious,
            }

        except Exception as e:
            logger.error(f"Error analyzing logo: {e}")
            return {
                "matched_brand": None,
                "similarity_score": 0.0,
                "detected_colors": [],
                "is_suspicious": False,
            }

    def _extract_dominant_colors(self, image: np.ndarray) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from image.

        Args:
            image: Image array

        Returns:
            List of dominant colors as BGR tuples
        """
        try:
            # Reshape image to 2D array of pixels
            pixels = image.reshape((-1, 3))
            pixels = np.float32(pixels)

            # K-means clustering
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            _, _, centers = cv2.kmeans(pixels, 3, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)

            # Convert back to uint8
            centers = np.uint8(centers)

            return [tuple(center) for center in centers]

        except Exception as e:
            logger.error(f"Error extracting colors: {e}")
            return []

    def _compare_with_legitimate_logo(
        self, logo_region: np.ndarray, brand_info: dict
    ) -> float:
        """Compare detected logo with legitimate brand logo.

        Args:
            logo_region: Detected logo region
            brand_info: Legitimate brand information

        Returns:
            Similarity score (0-1)
        """
        try:
            # Extract colors from detected logo
            detected_colors = self._extract_dominant_colors(logo_region)

            if not detected_colors:
                return 0.0

            # Compare colors with legitimate brand colors
            brand_colors = brand_info.get("colors", [])
            if not brand_colors:
                return 0.0

            # Calculate color similarity
            color_similarity = 0.0
            for detected_color in detected_colors:
                for brand_color in brand_colors:
                    # Calculate Euclidean distance in color space
                    distance = np.sqrt(
                        sum((d - b) ** 2 for d, b in zip(detected_color, brand_color))
                    )
                    # Normalize distance (max distance is ~441 for RGB)
                    similarity = 1.0 - (distance / 441.0)
                    color_similarity = max(color_similarity, similarity)

            # Check for structural similarity
            gray_logo = cv2.cvtColor(logo_region, cv2.COLOR_BGR2GRAY)
            structural_sim = np.mean(gray_logo) / 255.0  # Simplified structural check

            # Combine similarities
            combined_similarity = (color_similarity * 0.7) + (structural_sim * 0.3)

            return min(combined_similarity, 1.0)

        except Exception as e:
            logger.error(f"Error comparing with legitimate logo: {e}")
            return 0.0

    def compare_logos(
        self, logo1_data: bytes, logo2_data: bytes
    ) -> float:
        """Compare two logos for similarity.

        Args:
            logo1_data: First logo image bytes
            logo2_data: Second logo image bytes

        Returns:
            Similarity score (0-1)
        """
        try:
            # Load images
            logo1 = cv2.imdecode(np.frombuffer(logo1_data, np.uint8), cv2.IMREAD_COLOR)
            logo2 = cv2.imdecode(np.frombuffer(logo2_data, np.uint8), cv2.IMREAD_COLOR)

            if logo1 is None or logo2 is None:
                return 0.0

            # Resize to same size
            h, w = logo1.shape[:2]
            logo2 = cv2.resize(logo2, (w, h))

            # Convert to grayscale
            gray1 = cv2.cvtColor(logo1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(logo2, cv2.COLOR_BGR2GRAY)

            # Calculate SSIM
            similarity, _ = ssim(gray1, gray2, full=True)

            return float(similarity)

        except Exception as e:
            logger.error(f"Error comparing logos: {e}")
            return 0.0

    def flag_suspicious_logo_usage(
        self, screenshot_data: bytes, domain: str
    ) -> dict:
        """Flag suspicious logo usage on a domain.

        Args:
            screenshot_data: Screenshot image bytes
            domain: Domain being analyzed

        Returns:
            Dictionary with flagging results
        """
        try:
            analysis = self.detect_logos_in_screenshot(screenshot_data)

            return {
                "domain": domain,
                "is_suspicious": analysis.is_logo_misuse,
                "confidence": analysis.confidence,
                "logos_detected": analysis.logos_detected,
                "suspicious_logos": analysis.suspicious_logos,
                "recommendation": (
                    "Block domain - suspicious logo usage detected"
                    if analysis.is_logo_misuse
                    else "Domain appears legitimate"
                ),
            }

        except Exception as e:
            logger.error(f"Error flagging suspicious logo usage: {e}")
            return {
                "domain": domain,
                "is_suspicious": False,
                "confidence": 0.0,
                "logos_detected": 0,
                "suspicious_logos": [],
                "recommendation": "Unable to analyze",
            }
