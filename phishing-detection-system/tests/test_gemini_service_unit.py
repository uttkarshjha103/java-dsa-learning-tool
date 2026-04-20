"""
Unit tests for Gemini Service (NLP Engine).
Target: >90% code coverage for app/services/gemini_service.py
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.gemini_service import (
    GeminiService,
    EmailClassificationResult,
    GeminiConfig,
    get_gemini_service
)


class TestGeminiService:
    """Test suite for Gemini Service."""

    @pytest.fixture
    def mock_gemini_client(self):
        """Mock Gemini client."""
        with patch('app.services.gemini_service.genai') as mock_genai:
            mock_model = MagicMock()
            mock_genai.GenerativeModel.return_value = mock_model
            yield mock_model

    @pytest.fixture
    def service_with_api_key(self, monkeypatch, mock_gemini_client):
        """Create service with API key configured."""
        monkeypatch.setenv("GEMINI_API_KEY", "test_api_key")
        return GeminiService()

    @pytest.fixture
    def service_without_api_key(self, monkeypatch):
        """Create service without API key."""
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        return GeminiService()

    @pytest.mark.asyncio
    async def test_classify_email_phishing(self, service_with_api_key, mock_gemini_client):
        """Test classification of phishing email."""
        # Mock Gemini response
        mock_response = MagicMock()
        mock_response.text = '''
        {
            "is_phishing": true,
            "confidence": 85,
            "reason": "Contains urgency language and requests sensitive information",
            "risk_level": "high"
        }
        '''
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key.classify_email(
            email_text="URGENT: Verify your password now!",
            sender="fake@phishing.com",
            subject="Account Suspended"
        )
        
        assert isinstance(result, EmailClassificationResult)
        assert result.is_phishing is True
        assert result.confidence == 85
        assert result.risk_level == "high"
        assert len(result.reason) > 0

    @pytest.mark.asyncio
    async def test_classify_email_legitimate(self, service_with_api_key, mock_gemini_client):
        """Test classification of legitimate email."""
        mock_response = MagicMock()
        mock_response.text = '''
        {
            "is_phishing": false,
            "confidence": 95,
            "reason": "Legitimate business communication",
            "risk_level": "low"
        }
        '''
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key.classify_email(
            email_text="Your order has been shipped.",
            sender="support@amazon.com",
            subject="Order Confirmation"
        )
        
        assert result.is_phishing is False
        assert result.confidence == 95
        assert result.risk_level == "low"

    @pytest.mark.asyncio
    async def test_classify_email_without_api_key(self, service_without_api_key):
        """Test classification when API key is not configured."""
        result = await service_without_api_key.classify_email(
            email_text="Test email",
            sender="test@example.com",
            subject="Test"
        )
        
        assert result.is_phishing is False
        assert result.confidence == 0
        assert "not configured" in result.reason.lower()
        assert result.risk_level == "unknown"

    @pytest.mark.asyncio
    async def test_classify_email_api_error(self, service_with_api_key, mock_gemini_client):
        """Test handling of API errors."""
        mock_gemini_client.generate_content = AsyncMock(side_effect=Exception("API Error"))
        
        result = await service_with_api_key.classify_email(
            email_text="Test email",
            sender="test@example.com",
            subject="Test"
        )
        
        assert result.is_phishing is False
        assert result.confidence == 0
        assert "Error:" in result.reason

    @pytest.mark.asyncio
    async def test_detect_phishing_intent(self, service_with_api_key, mock_gemini_client):
        """Test phishing intent detection."""
        mock_response = MagicMock()
        mock_response.text = "Analysis of phishing intent patterns..."
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key.detect_phishing_intent(
            "Click here to verify your account immediately!"
        )
        
        assert "analysis" in result
        assert len(result["analysis"]) > 0

    @pytest.mark.asyncio
    async def test_detect_phishing_intent_without_api_key(self, service_without_api_key):
        """Test phishing intent detection without API key."""
        result = await service_without_api_key.detect_phishing_intent("Test text")
        
        assert "error" in result
        assert "not configured" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_detect_phishing_intent_error(self, service_with_api_key, mock_gemini_client):
        """Test error handling in phishing intent detection."""
        mock_gemini_client.generate_content = AsyncMock(side_effect=Exception("API Error"))
        
        result = await service_with_api_key.detect_phishing_intent("Test text")
        
        assert "error" in result

    @pytest.mark.asyncio
    async def test_detect_ai_generated(self, service_with_api_key, mock_gemini_client):
        """Test AI-generated text detection."""
        mock_response = MagicMock()
        mock_response.text = "Analysis of AI generation likelihood..."
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key.detect_ai_generated(
            "This is a perfectly structured email with consistent tone."
        )
        
        assert "analysis" in result
        assert len(result["analysis"]) > 0

    @pytest.mark.asyncio
    async def test_detect_ai_generated_without_api_key(self, service_without_api_key):
        """Test AI generation detection without API key."""
        result = await service_without_api_key.detect_ai_generated("Test text")
        
        assert "error" in result
        assert "not configured" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_detect_ai_generated_error(self, service_with_api_key, mock_gemini_client):
        """Test error handling in AI generation detection."""
        mock_gemini_client.generate_content = AsyncMock(side_effect=Exception("API Error"))
        
        result = await service_with_api_key.detect_ai_generated("Test text")
        
        assert "error" in result

    def test_build_classification_prompt(self, service_with_api_key):
        """Test classification prompt building."""
        prompt = service_with_api_key._build_classification_prompt(
            email_text="Test body",
            sender="test@example.com",
            subject="Test Subject"
        )
        
        assert "test@example.com" in prompt
        assert "Test Subject" in prompt
        assert "Test body" in prompt
        assert "JSON" in prompt

    def test_parse_response_valid_json(self, service_with_api_key):
        """Test parsing of valid JSON response."""
        response = '''
        Some text before
        {
            "is_phishing": true,
            "confidence": 80,
            "reason": "Test reason",
            "risk_level": "high"
        }
        Some text after
        '''
        
        result = service_with_api_key._parse_response(response)
        
        assert result.is_phishing is True
        assert result.confidence == 80
        assert result.reason == "Test reason"
        assert result.risk_level == "high"

    def test_parse_response_invalid_json(self, service_with_api_key):
        """Test parsing of invalid JSON response."""
        response = "This is not JSON"
        
        result = service_with_api_key._parse_response(response)
        
        assert result.is_phishing is False
        assert result.confidence == 0
        assert "Could not parse" in result.reason

    def test_parse_response_no_json(self, service_with_api_key):
        """Test parsing when no JSON is present."""
        response = "No JSON here at all"
        
        result = service_with_api_key._parse_response(response)
        
        assert result.is_phishing is False
        assert result.confidence == 0

    def test_parse_response_malformed_json(self, service_with_api_key):
        """Test parsing of malformed JSON."""
        response = '{"is_phishing": true, "confidence": "not a number"}'
        
        result = service_with_api_key._parse_response(response)
        
        # Should handle gracefully
        assert isinstance(result, EmailClassificationResult)

    def test_parse_response_missing_fields(self, service_with_api_key):
        """Test parsing with missing fields."""
        response = '{"is_phishing": true}'
        
        result = service_with_api_key._parse_response(response)
        
        assert result.is_phishing is True
        assert result.confidence == 0  # Default value
        assert result.reason == ""  # Default value
        assert result.risk_level == "unknown"  # Default value

    def test_parse_response_exception(self, service_with_api_key):
        """Test exception handling in response parsing."""
        response = '{"is_phishing": true, "confidence": 80}'
        
        # Simulate exception during parsing
        with patch('json.loads', side_effect=Exception("Parse error")):
            result = service_with_api_key._parse_response(response)
            
            assert result.is_phishing is False
            assert result.confidence == 0
            assert "Parse error" in result.reason

    def test_get_gemini_service_singleton(self):
        """Test singleton pattern for get_gemini_service."""
        service1 = get_gemini_service()
        service2 = get_gemini_service()
        
        assert service1 is service2

    def test_gemini_config_defaults(self):
        """Test GeminiConfig default values."""
        assert GeminiConfig.MODEL == "gemini-pro"
        assert GeminiConfig.TEMPERATURE == 0.3
        assert GeminiConfig.MAX_TOKENS == 500

    @pytest.mark.asyncio
    async def test_classify_email_with_empty_fields(self, service_with_api_key, mock_gemini_client):
        """Test classification with empty sender and subject."""
        mock_response = MagicMock()
        mock_response.text = '''
        {
            "is_phishing": false,
            "confidence": 50,
            "reason": "Insufficient information",
            "risk_level": "medium"
        }
        '''
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key.classify_email(
            email_text="Test body",
            sender="",
            subject=""
        )
        
        assert isinstance(result, EmailClassificationResult)

    @pytest.mark.asyncio
    async def test_call_gemini_success(self, service_with_api_key, mock_gemini_client):
        """Test successful Gemini API call."""
        mock_response = MagicMock()
        mock_response.text = "Test response"
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key._call_gemini("Test prompt")
        
        assert result == "Test response"

    @pytest.mark.asyncio
    async def test_call_gemini_failure(self, service_with_api_key, mock_gemini_client):
        """Test Gemini API call failure."""
        mock_gemini_client.generate_content = AsyncMock(side_effect=Exception("API Error"))
        
        with pytest.raises(Exception):
            await service_with_api_key._call_gemini("Test prompt")

    @pytest.mark.asyncio
    async def test_classify_email_high_confidence_phishing(self, service_with_api_key, mock_gemini_client):
        """Test high confidence phishing classification."""
        mock_response = MagicMock()
        mock_response.text = '''
        {
            "is_phishing": true,
            "confidence": 98,
            "reason": "Multiple phishing indicators detected",
            "risk_level": "critical"
        }
        '''
        mock_gemini_client.generate_content = AsyncMock(return_value=mock_response)
        
        result = await service_with_api_key.classify_email(
            email_text="URGENT! Verify password and credit card NOW!",
            sender="phishing@evil.com",
            subject="ACCOUNT SUSPENDED"
        )
        
        assert result.is_phishing is True
        assert result.confidence >= 95
        assert result.risk_level == "critical"

    @pytest.mark.asyncio
    async def test_parse_response_with_extra_fields(self, service_with_api_key):
        """Test parsing response with extra fields."""
        response = '''
        {
            "is_phishing": true,
            "confidence": 75,
            "reason": "Test",
            "risk_level": "medium",
            "extra_field": "ignored"
        }
        '''
        
        result = service_with_api_key._parse_response(response)
        
        assert result.is_phishing is True
        assert result.confidence == 75
