"""Visual similarity scoring between phishing and legitimate sites."""

import logging
from typing import Optional, List, Tuple
import numpy as np
import cv2
from PIL import Image
import io
from skimage.metrics import structural_similarity as ssim
from skimage import color

logger = logging.getLogger(__name__)


class VisualSimilarityReport:
    """Report of visual similarity analysis."""

    def __init__(
        self,
        layout_similarity: float,
        color_similarity: float,
        structural_similarity: float,
        overall_similarity: float,
        suspicious_patterns: List[str],
    ):
        self.layout_similarity = layout_similarity
        self.color_similarity = color_similarity
        self.structural_similarity = structural_similarity
        self.overall_similarity = overall_similarity
        self.suspicious_patterns = suspicious_patterns

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "layout_similarity": float(self.layout_similarity),
            "color_similarity": float(self.color_similarity),
            "structural_similarity": float(self.structural_similarity),
            "overall_similarity": float(self.overall_similarity),
            "suspicious_patterns": self.suspicious_patterns,
        }


class VisualSimilarityScorer:
    """Score visual similarity between websites."""

    def __init__(self):
        """Initialize visual similarity scorer."""
        self.similarity_threshold = 0.7
        self.suspicious_threshold = 0.75

    def compare_websites(
        self, phishing_screenshot: bytes, legitimate_screenshot: bytes
    ) -> VisualSimilarityReport:
        """Compare visual similarity between phishing and legitimate sites.

        Args:
            phishing_screenshot: Phishing site screenshot bytes
            legitimate_screenshot: Legitimate site screenshot bytes

        Returns:
            VisualSimilarityReport with comparison results
        """
        try:
            # Load images
            phishing_img = Image.open(io.BytesIO(phishing_screenshot))
            legitimate_img = Image.open(io.BytesIO(legitimate_screenshot))

            # Convert to numpy arrays
            phishing_array = np.array(phishing_img)
            legitimate_array = np.array(legitimate_img)

            # Resize to same dimensions
            h, w = legitimate_array.shape[:2]
            phishing_array = cv2.resize(phishing_array, (w, h))

            # Calculate different similarity metrics
            layout_sim = self._calculate_layout_similarity(
                phishing_array, legitimate_array
            )
            color_sim = self._calculate_color_similarity(
                phishing_array, legitimate_array
            )
            structural_sim = self._calculate_structural_similarity(
                phishing_array, legitimate_array
            )

            # Calculate overall similarity (weighted average)
            overall_sim = (layout_sim * 0.3) + (color_sim * 0.4) + (structural_sim * 0.3)

            # Detect suspicious patterns
            patterns = self._detect_suspicious_patterns(
                phishing_array, legitimate_array
            )

            return VisualSimilarityReport(
                layout_similarity=layout_sim,
                color_similarity=color_sim,
                structural_similarity=structural_sim,
                overall_similarity=overall_sim,
                suspicious_patterns=patterns,
            )

        except Exception as e:
            logger.error(f"Error comparing websites: {e}")
            return VisualSimilarityReport(
                layout_similarity=0.0,
                color_similarity=0.0,
                structural_similarity=0.0,
                overall_similarity=0.0,
                suspicious_patterns=[],
            )

    def _calculate_layout_similarity(
        self, image1: np.ndarray, image2: np.ndarray
    ) -> float:
        """Calculate layout similarity between images.

        Args:
            image1: First image array
            image2: Second image array

        Returns:
            Layout similarity score (0-1)
        """
        try:
            # Convert to grayscale
            gray1 = cv2.cvtColor(image1, cv2.COLOR_RGB2GRAY)
            gray2 = cv2.cvtColor(image2, cv2.COLOR_RGB2GRAY)

            # Apply edge detection
            edges1 = cv2.Canny(gray1, 100, 200)
            edges2 = cv2.Canny(gray2, 100, 200)

            # Calculate structural similarity of edges
            similarity, _ = ssim(edges1, edges2, full=True)

            return float(similarity)

        except Exception as e:
            logger.error(f"Error calculating layout similarity: {e}")
            return 0.0

    def _calculate_color_similarity(
        self, image1: np.ndarray, image2: np.ndarray
    ) -> float:
        """Calculate color palette similarity.

        Args:
            image1: First image array
            image2: Second image array

        Returns:
            Color similarity score (0-1)
        """
        try:
            # Extract dominant colors from each image
            colors1 = self._extract_color_palette(image1)
            colors2 = self._extract_color_palette(image2)

            if not colors1 or not colors2:
                return 0.0

            # Compare color palettes
            similarity = 0.0
            for color1 in colors1:
                for color2 in colors2:
                    # Calculate color distance in LAB space
                    distance = np.sqrt(sum((c1 - c2) ** 2 for c1, c2 in zip(color1, color2)))
                    # Normalize (max distance in LAB is ~255)
                    sim = 1.0 - (distance / 255.0)
                    similarity = max(similarity, sim)

            return min(similarity, 1.0)

        except Exception as e:
            logger.error(f"Error calculating color similarity: {e}")
            return 0.0

    def _calculate_structural_similarity(
        self, image1: np.ndarray, image2: np.ndarray
    ) -> float:
        """Calculate structural similarity (SSIM).

        Args:
            image1: First image array
            image2: Second image array

        Returns:
            Structural similarity score (0-1)
        """
        try:
            # Convert to grayscale
            gray1 = cv2.cvtColor(image1, cv2.COLOR_RGB2GRAY)
            gray2 = cv2.cvtColor(image2, cv2.COLOR_RGB2GRAY)

            # Calculate SSIM
            similarity, _ = ssim(gray1, gray2, full=True)

            return float(similarity)

        except Exception as e:
            logger.error(f"Error calculating structural similarity: {e}")
            return 0.0

    def _extract_color_palette(self, image: np.ndarray) -> List[np.ndarray]:
        """Extract dominant colors from image.

        Args:
            image: Image array

        Returns:
            List of dominant colors in LAB space
        """
        try:
            # Convert to LAB color space
            if len(image.shape) == 3 and image.shape[2] == 3:
                # Normalize to 0-1 range if needed
                if image.dtype == np.uint8:
                    image_normalized = image.astype(np.float32) / 255.0
                else:
                    image_normalized = image

                lab_image = color.rgb2lab(image_normalized)
            else:
                return []

            # Reshape to 2D array of pixels
            pixels = lab_image.reshape((-1, 3))

            # K-means clustering
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            _, _, centers = cv2.kmeans(
                pixels.astype(np.float32), 5, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
            )

            return [center for center in centers]

        except Exception as e:
            logger.error(f"Error extracting color palette: {e}")
            return []

    def _detect_suspicious_patterns(
        self, phishing_img: np.ndarray, legitimate_img: np.ndarray
    ) -> List[str]:
        """Detect suspicious visual patterns.

        Args:
            phishing_img: Phishing site image
            legitimate_img: Legitimate site image

        Returns:
            List of suspicious patterns detected
        """
        patterns = []

        try:
            # Check for high similarity (potential clone)
            gray_phishing = cv2.cvtColor(phishing_img, cv2.COLOR_RGB2GRAY)
            gray_legitimate = cv2.cvtColor(legitimate_img, cv2.COLOR_RGB2GRAY)

            similarity, _ = ssim(gray_phishing, gray_legitimate, full=True)

            if similarity > self.suspicious_threshold:
                patterns.append("high_visual_similarity_to_legitimate")

            # Check for color inversion
            inverted_phishing = 255 - gray_phishing
            inv_similarity, _ = ssim(inverted_phishing, gray_legitimate, full=True)

            if inv_similarity > self.suspicious_threshold:
                patterns.append("inverted_color_scheme")

            # Check for text area differences
            phishing_text_ratio = self._estimate_text_ratio(phishing_img)
            legitimate_text_ratio = self._estimate_text_ratio(legitimate_img)

            text_diff = abs(phishing_text_ratio - legitimate_text_ratio)
            if text_diff > 0.2:
                patterns.append("unusual_text_distribution")

            # Check for button/form element positioning
            phishing_edges = cv2.Canny(gray_phishing, 100, 200)
            legitimate_edges = cv2.Canny(gray_legitimate, 100, 200)

            phishing_edge_ratio = np.sum(phishing_edges > 0) / phishing_edges.size
            legitimate_edge_ratio = np.sum(legitimate_edges > 0) / legitimate_edges.size

            edge_diff = abs(phishing_edge_ratio - legitimate_edge_ratio)
            if edge_diff > 0.15:
                patterns.append("different_element_density")

        except Exception as e:
            logger.error(f"Error detecting suspicious patterns: {e}")

        return patterns

    def _estimate_text_ratio(self, image: np.ndarray) -> float:
        """Estimate ratio of text/dark areas in image.

        Args:
            image: Image array

        Returns:
            Ratio of dark pixels (0-1)
        """
        try:
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image

            # Count dark pixels (text areas)
            dark_pixels = np.sum(gray < 128)
            total_pixels = gray.size

            return dark_pixels / total_pixels

        except Exception as e:
            logger.error(f"Error estimating text ratio: {e}")
            return 0.0

    def generate_similarity_report(
        self, phishing_url: str, legitimate_url: str, report: VisualSimilarityReport
    ) -> dict:
        """Generate detailed similarity report.

        Args:
            phishing_url: Phishing site URL
            legitimate_url: Legitimate site URL
            report: VisualSimilarityReport object

        Returns:
            Detailed report dictionary
        """
        return {
            "phishing_url": phishing_url,
            "legitimate_url": legitimate_url,
            "layout_similarity": report.layout_similarity,
            "color_similarity": report.color_similarity,
            "structural_similarity": report.structural_similarity,
            "overall_similarity": report.overall_similarity,
            "suspicious_patterns": report.suspicious_patterns,
            "is_suspicious": report.overall_similarity > self.similarity_threshold,
            "recommendation": (
                "High visual similarity detected - likely phishing clone"
                if report.overall_similarity > self.similarity_threshold
                else "Visual similarity within normal range"
            ),
        }
