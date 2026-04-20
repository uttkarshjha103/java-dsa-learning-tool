"""CNN-based fake login page detection service."""

import logging
import os
from typing import Optional, Tuple
import numpy as np
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from PIL import Image
import io

logger = logging.getLogger(__name__)


class LoginPageAnalysis:
    """Result of login page analysis."""

    def __init__(
        self,
        is_fake_login: bool,
        confidence: float,
        form_elements: int,
        input_fields: int,
        suspicious_patterns: list,
    ):
        self.is_fake_login = is_fake_login
        self.confidence = confidence
        self.form_elements = form_elements
        self.input_fields = input_fields
        self.suspicious_patterns = suspicious_patterns

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "is_fake_login": self.is_fake_login,
            "confidence": float(self.confidence),
            "form_elements": self.form_elements,
            "input_fields": self.input_fields,
            "suspicious_patterns": self.suspicious_patterns,
        }


class CNNLoginDetector:
    """CNN model for detecting fake login pages."""

    def __init__(self, model_path: Optional[str] = None):
        """Initialize CNN login detector.

        Args:
            model_path: Path to pre-trained model. If None, creates new model.
        """
        self.model_path = model_path or self._get_default_model_path()
        self.model = None
        self.input_shape = (224, 224, 3)
        self.confidence_threshold = 0.5

        if model_path and os.path.exists(model_path):
            self._load_model()
        else:
            self._initialize_model()

    def _get_default_model_path(self) -> str:
        """Get default model path."""
        return os.path.join(
            os.path.dirname(__file__), "..", "models", "login_detector_model.h5"
        )

    def _initialize_model(self) -> None:
        """Initialize CNN model architecture."""
        try:
            # Build a simple CNN model for login page detection
            self.model = keras.Sequential(
                [
                    keras.layers.Input(shape=self.input_shape),
                    keras.layers.Conv2D(32, (3, 3), activation="relu"),
                    keras.layers.MaxPooling2D((2, 2)),
                    keras.layers.Conv2D(64, (3, 3), activation="relu"),
                    keras.layers.MaxPooling2D((2, 2)),
                    keras.layers.Conv2D(64, (3, 3), activation="relu"),
                    keras.layers.Flatten(),
                    keras.layers.Dense(64, activation="relu"),
                    keras.layers.Dropout(0.5),
                    keras.layers.Dense(1, activation="sigmoid"),
                ]
            )

            self.model.compile(
                optimizer="adam",
                loss="binary_crossentropy",
                metrics=["accuracy"],
            )

            logger.info("CNN model initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing CNN model: {e}")
            raise

    def _load_model(self) -> None:
        """Load pre-trained model."""
        try:
            self.model = keras.models.load_model(self.model_path)
            logger.info(f"Model loaded from {self.model_path}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self._initialize_model()

    def _preprocess_image(self, image_data: bytes) -> Optional[np.ndarray]:
        """Preprocess image for model input.

        Args:
            image_data: Image bytes

        Returns:
            Preprocessed image array or None if error
        """
        try:
            # Load image from bytes
            image = Image.open(io.BytesIO(image_data))

            # Convert to RGB if necessary
            if image.mode != "RGB":
                image = image.convert("RGB")

            # Resize to model input shape
            image = image.resize((self.input_shape[0], self.input_shape[1]))

            # Convert to numpy array and normalize
            image_array = np.array(image, dtype=np.float32) / 255.0

            # Add batch dimension
            image_array = np.expand_dims(image_array, axis=0)

            return image_array
        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            return None

    def detect_fake_login_page(
        self, screenshot_data: bytes
    ) -> LoginPageAnalysis:
        """Detect if screenshot contains a fake login page.

        Args:
            screenshot_data: Screenshot image bytes

        Returns:
            LoginPageAnalysis with detection results
        """
        try:
            # Preprocess image
            processed_image = self._preprocess_image(screenshot_data)
            if processed_image is None:
                return LoginPageAnalysis(
                    is_fake_login=False,
                    confidence=0.0,
                    form_elements=0,
                    input_fields=0,
                    suspicious_patterns=[],
                )

            # Get model prediction
            prediction = self.model.predict(processed_image, verbose=0)
            confidence = float(prediction[0][0])

            # Determine if fake login
            is_fake_login = confidence > self.confidence_threshold

            # Extract visual features
            form_elements, input_fields, patterns = self._extract_visual_features(
                screenshot_data
            )

            return LoginPageAnalysis(
                is_fake_login=is_fake_login,
                confidence=confidence,
                form_elements=form_elements,
                input_fields=input_fields,
                suspicious_patterns=patterns,
            )

        except Exception as e:
            logger.error(f"Error detecting fake login page: {e}")
            return LoginPageAnalysis(
                is_fake_login=False,
                confidence=0.0,
                form_elements=0,
                input_fields=0,
                suspicious_patterns=[],
            )

    def _extract_visual_features(
        self, screenshot_data: bytes
    ) -> Tuple[int, int, list]:
        """Extract visual features from screenshot.

        Args:
            screenshot_data: Screenshot image bytes

        Returns:
            Tuple of (form_elements, input_fields, suspicious_patterns)
        """
        try:
            image = Image.open(io.BytesIO(screenshot_data))
            image_array = np.array(image)

            # Simple heuristic-based feature extraction
            form_elements = 0
            input_fields = 0
            patterns = []

            # Check for common login form colors (white/light backgrounds)
            if len(image_array.shape) == 3:
                # Check for predominantly white areas (login forms)
                white_pixels = np.sum(
                    (image_array[:, :, 0] > 200)
                    & (image_array[:, :, 1] > 200)
                    & (image_array[:, :, 2] > 200)
                )
                total_pixels = image_array.shape[0] * image_array.shape[1]
                white_ratio = white_pixels / total_pixels

                if white_ratio > 0.3:
                    form_elements += 1
                    patterns.append("high_white_area")

                # Check for dark text areas (input fields)
                dark_pixels = np.sum(
                    (image_array[:, :, 0] < 100)
                    & (image_array[:, :, 1] < 100)
                    & (image_array[:, :, 2] < 100)
                )
                dark_ratio = dark_pixels / total_pixels

                if dark_ratio > 0.1:
                    input_fields += 1
                    patterns.append("dark_text_areas")

            return form_elements, input_fields, patterns

        except Exception as e:
            logger.error(f"Error extracting visual features: {e}")
            return 0, 0, []

    def train(
        self,
        training_data: np.ndarray,
        training_labels: np.ndarray,
        epochs: int = 10,
        batch_size: int = 32,
    ) -> dict:
        """Train the CNN model.

        Args:
            training_data: Training images array
            training_labels: Training labels array
            epochs: Number of training epochs
            batch_size: Batch size for training

        Returns:
            Training history dictionary
        """
        try:
            if self.model is None:
                self._initialize_model()

            history = self.model.fit(
                training_data,
                training_labels,
                epochs=epochs,
                batch_size=batch_size,
                validation_split=0.2,
                verbose=1,
            )

            logger.info("Model training completed successfully")
            return history.history

        except Exception as e:
            logger.error(f"Error training model: {e}")
            return {}

    def save_model(self, path: Optional[str] = None) -> bool:
        """Save trained model.

        Args:
            path: Path to save model. If None, uses default path.

        Returns:
            True if successful, False otherwise
        """
        try:
            if self.model is None:
                logger.error("No model to save")
                return False

            save_path = path or self.model_path

            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(save_path), exist_ok=True)

            self.model.save(save_path)
            logger.info(f"Model saved to {save_path}")
            return True

        except Exception as e:
            logger.error(f"Error saving model: {e}")
            return False

    def evaluate(
        self, test_data: np.ndarray, test_labels: np.ndarray
    ) -> dict:
        """Evaluate model on test data.

        Args:
            test_data: Test images array
            test_labels: Test labels array

        Returns:
            Evaluation metrics dictionary
        """
        try:
            if self.model is None:
                logger.error("No model to evaluate")
                return {}

            loss, accuracy = self.model.evaluate(test_data, test_labels, verbose=0)

            return {
                "loss": float(loss),
                "accuracy": float(accuracy),
            }

        except Exception as e:
            logger.error(f"Error evaluating model: {e}")
            return {}
