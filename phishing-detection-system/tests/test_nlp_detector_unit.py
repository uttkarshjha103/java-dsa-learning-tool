"""
Unit tests for NLP Phishing Detector.
Target: >90% code coverage for app/services/nlp_detector.py
"""

import pytest
from app.services.nlp_detector import NLPDetector, NLPDetectionResult, get_nlp_detector


class TestNLPDetector:
    """Test suite for NLP Detector."""

    @pytest.fixture
    def detector(self):
        """Create NLP detector instance."""
        return NLPDetector()

    @pytest.mark.asyncio
    async def test_detect_phishing_email_high_confidence(self, detector):
        """Test detection of obvious phishing email."""
        text = """
        URGENT: Your bank account has been suspended!
        Click here immediately to verify your password and credit card details.
        Act now or your account will be closed within 24 hours!
        """
        
        result = await detector.detect(text)
        
        assert isinstance(result, NLPDetectionResult)
        assert result.is_phishing is True
        assert result.confidence > 50
        assert result.urgency_score > 0
        assert result.request_score > 0
        assert "urgency_language" in result.indicators

    @pytest.mark.asyncio
    async def test_detect_legitimate_email(self, detector):
        """Test detection of legitimate email."""
        text = """
        Hello,
        Thank you for your recent purchase. Your order has been shipped.
        You can track your package using the tracking number provided.
        Best regards,
        Customer Service
        """
        
        result = await detector.detect(text)
        
        assert isinstance(result, NLPDetectionResult)
        assert result.is_phishing is False
        assert result.confidence < 50
        assert result.urgency_score < 50

    @pytest.mark.asyncio
    async def test_urgency_detection(self, detector):
        """Test urgency keyword detection."""
        text = "URGENT! Act now! Immediately verify your account ASAP!"
        
        result = await detector.detect(text)
        
        assert result.urgency_score > 50
        assert "urgency_language" in result.indicators

    @pytest.mark.asyncio
    async def test_authority_impersonation_detection(self, detector):
        """Test authority impersonation detection."""
        text = "This is PayPal security team. Your bank account needs verification from Microsoft support."
        
        result = await detector.detect(text)
        
        assert result.authority_score > 0
        assert "authority_impersonation" in result.indicators

    @pytest.mark.asyncio
    async def test_sensitive_info_request_detection(self, detector):
        """Test sensitive information request detection."""
        text = "Please provide your password, credit card number, CVV, and social security number."
        
        result = await detector.detect(text)
        
        assert result.request_score > 50
        assert "sensitive_info_request" in result.indicators

    @pytest.mark.asyncio
    async def test_emotional_manipulation_detection(self, detector):
        """Test emotional manipulation detection."""
        text = "Congratulations! You've won a prize! Claim your exclusive reward now!"
        
        result = await detector.detect(text)
        
        assert result.emotional_score > 0
        assert "emotional_manipulation" in result.indicators

    @pytest.mark.asyncio
    async def test_grammar_score_good_grammar(self, detector):
        """Test grammar scoring with good grammar."""
        text = "This is a well-written email with proper grammar and punctuation."
        
        result = await detector.detect(text)
        
        assert result.grammar_score > 80

    @pytest.mark.asyncio
    async def test_grammar_score_poor_grammar(self, detector):
        """Test grammar scoring with poor grammar."""
        text = "URGENT!!! teh recieve your prize NOW!!! ALL CAPS EVERYWHERE!!!"
        
        result = await detector.detect(text)
        
        assert result.grammar_score < 100

    @pytest.mark.asyncio
    async def test_link_detection(self, detector):
        """Test detection of links in text."""
        text = "Click here: https://suspicious-site.com to verify your account."
        
        result = await detector.detect(text)
        
        assert "contains_links" in result.indicators

    @pytest.mark.asyncio
    async def test_suspicious_attachment_detection(self, detector):
        """Test detection of suspicious attachments."""
        text = "Please download and run this file: invoice.exe"
        
        result = await detector.detect(text)
        
        assert "suspicious_attachments" in result.indicators

    @pytest.mark.asyncio
    async def test_empty_text(self, detector):
        """Test handling of empty text."""
        result = await detector.detect("")
        
        assert isinstance(result, NLPDetectionResult)
        assert result.confidence >= 0

    @pytest.mark.asyncio
    async def test_very_long_text(self, detector):
        """Test handling of very long text."""
        text = "urgent " * 1000  # Very long text with repeated urgency keywords
        
        result = await detector.detect(text)
        
        assert isinstance(result, NLPDetectionResult)
        assert result.urgency_score > 0

    @pytest.mark.asyncio
    async def test_mixed_case_keywords(self, detector):
        """Test case-insensitive keyword matching."""
        text = "URGENT urgent Urgent uRgEnT"
        
        result = await detector.detect(text)
        
        assert result.urgency_score > 0

    @pytest.mark.asyncio
    async def test_confidence_calculation(self, detector):
        """Test confidence score calculation."""
        # High phishing indicators
        text = """
        URGENT! Your PayPal account needs immediate verification!
        Please provide your password and credit card details now!
        Act fast or lose access! Congratulations on being selected!
        """
        
        result = await detector.detect(text)
        
        # Should have high confidence due to multiple indicators
        assert result.confidence > 60
        assert result.is_phishing is True

    @pytest.mark.asyncio
    async def test_confidence_bounded(self, detector):
        """Test that confidence is bounded between 0 and 100."""
        # Extreme case with many indicators
        text = "urgent " * 100 + "password credit card " * 100
        
        result = await detector.detect(text)
        
        assert 0 <= result.confidence <= 100

    @pytest.mark.asyncio
    async def test_multiple_indicator_types(self, detector):
        """Test detection with multiple indicator types."""
        text = """
        URGENT! PayPal security alert!
        Your bank account requires immediate password verification.
        Congratulations! You've won a prize!
        Click here: https://fake-site.com
        Download attachment.exe
        """
        
        result = await detector.detect(text)
        
        # Should detect multiple indicator types
        assert len(result.indicators) >= 4
        assert "urgency_language" in result.indicators
        assert "authority_impersonation" in result.indicators
        assert "sensitive_info_request" in result.indicators
        assert "contains_links" in result.indicators

    @pytest.mark.asyncio
    async def test_error_handling(self, detector, monkeypatch):
        """Test error handling in detection."""
        # Simulate an error in pattern matching
        def mock_findall(*args, **kwargs):
            raise ValueError("Simulated error")
        
        monkeypatch.setattr(detector.urgency_pattern, "findall", mock_findall)
        
        result = await detector.detect("test text")
        
        # Should return safe default result
        assert isinstance(result, NLPDetectionResult)
        assert result.confidence == 0
        assert result.is_phishing is False
        assert "Error:" in result.indicators[0]

    def test_get_nlp_detector_singleton(self):
        """Test singleton pattern for get_nlp_detector."""
        detector1 = get_nlp_detector()
        detector2 = get_nlp_detector()
        
        assert detector1 is detector2

    @pytest.mark.asyncio
    async def test_calculate_urgency_normalization(self, detector):
        """Test urgency score normalization."""
        # Test with exactly 5 matches (should be 100)
        text = "urgent immediately asap act now verify now"
        result = await detector.detect(text)
        assert result.urgency_score == 100
        
        # Test with more than 5 matches (should cap at 100)
        text = "urgent " * 10
        result = await detector.detect(text)
        assert result.urgency_score == 100

    @pytest.mark.asyncio
    async def test_calculate_authority_normalization(self, detector):
        """Test authority score normalization."""
        text = "bank paypal amazon"
        result = await detector.detect(text)
        assert result.authority_score == 100

    @pytest.mark.asyncio
    async def test_calculate_request_normalization(self, detector):
        """Test request score normalization."""
        text = "password pin credit card ssn"
        result = await detector.detect(text)
        assert result.request_score == 100

    @pytest.mark.asyncio
    async def test_calculate_emotional_normalization(self, detector):
        """Test emotional score normalization."""
        text = "congratulations won prize claim"
        result = await detector.detect(text)
        assert result.emotional_score == 100

    @pytest.mark.asyncio
    async def test_grammar_excessive_punctuation(self, detector):
        """Test grammar penalty for excessive punctuation."""
        text = "Hello!!! How are you??? Really!!!"
        result = await detector.detect(text)
        assert result.grammar_score < 100

    @pytest.mark.asyncio
    async def test_grammar_all_caps(self, detector):
        """Test grammar penalty for ALL CAPS."""
        text = "THIS IS ALL CAPS TEXT WITH MANY WORDS"
        result = await detector.detect(text)
        assert result.grammar_score < 100

    @pytest.mark.asyncio
    async def test_no_indicators(self, detector):
        """Test text with no phishing indicators."""
        text = "Hello, this is a normal message."
        result = await detector.detect(text)
        
        assert result.is_phishing is False
        assert result.confidence < 30
        assert len(result.indicators) == 0 or result.indicators == []
