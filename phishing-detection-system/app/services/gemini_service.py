import os
import logging
from typing import Optional
import google.generativeai as genai
from pydantic import BaseModel
from app.core.tracing import get_tracer, add_span_attributes, record_exception

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


class GeminiConfig:
    """Configuration for Gemini API"""
    API_KEY = os.getenv("GEMINI_API_KEY", "")
    MODEL = "gemini-pro"
    TEMPERATURE = 0.3
    MAX_TOKENS = 500


class EmailClassificationResult(BaseModel):
    is_phishing: bool
    confidence: float  # 0-100
    reason: str
    risk_level: str  # low, medium, high, critical


class GeminiService:
    """Service for Gemini API integration"""

    def __init__(self):
        if not GeminiConfig.API_KEY:
            logger.warning("GEMINI_API_KEY not set. Gemini service will not work.")
            self.client = None
        else:
            genai.configure(api_key=GeminiConfig.API_KEY)
            self.client = genai.GenerativeModel(GeminiConfig.MODEL)

    async def classify_email(self, email_text: str, sender: str = "", subject: str = "") -> EmailClassificationResult:
        """
        Classify email as phishing or legitimate using Gemini API
        
        Args:
            email_text: Email body content
            sender: Email sender address
            subject: Email subject
            
        Returns:
            EmailClassificationResult with classification and confidence
        """
        with tracer.start_as_current_span("gemini.classify_email") as span:
            add_span_attributes(
                external_api="gemini",
                api_endpoint="generate_content",
                sender=sender,
                subject=subject
            )
            
            if not self.client:
                logger.error("Gemini client not initialized")
                return EmailClassificationResult(
                    is_phishing=False,
                    confidence=0,
                    reason="Gemini API not configured",
                    risk_level="unknown"
                )

            try:
                prompt = self._build_classification_prompt(email_text, sender, subject)
                response = await self._call_gemini(prompt)
                result = self._parse_response(response)
                
                add_span_attributes(
                    is_phishing=result.is_phishing,
                    confidence=result.confidence,
                    risk_level=result.risk_level
                )
                
                return result
            except Exception as e:
                logger.error(f"Error classifying email with Gemini: {e}")
                record_exception(e)
                return EmailClassificationResult(
                    is_phishing=False,
                    confidence=0,
                    reason=f"Error: {str(e)}",
                    risk_level="unknown"
                )

    async def detect_phishing_intent(self, text: str) -> dict:
        """
        Detect phishing intent patterns in text
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with intent analysis
        """
        if not self.client:
            return {"error": "Gemini API not configured"}

        try:
            prompt = f"""Analyze the following text for phishing intent patterns.
            
Text: {text}

Identify:
1. Urgency indicators (time pressure, threats)
2. Authority impersonation (banks, services)
3. Request for sensitive info (passwords, credentials)
4. Suspicious links or attachments
5. Grammar/spelling errors
6. Emotional manipulation

Respond in JSON format with scores 0-100 for each indicator."""

            response = await self._call_gemini(prompt)
            return {"analysis": response}
        except Exception as e:
            logger.error(f"Error detecting phishing intent: {e}")
            return {"error": str(e)}

    async def detect_ai_generated(self, text: str) -> dict:
        """
        Detect if text is AI-generated (potential phishing)
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with AI generation probability
        """
        if not self.client:
            return {"error": "Gemini API not configured"}

        try:
            prompt = f"""Analyze if the following text appears to be AI-generated.
            
Text: {text}

Evaluate:
1. Naturalness of language
2. Repetitive patterns
3. Unusual phrasing
4. Consistency of tone
5. Likelihood of AI generation (0-100%)

Respond with a JSON object containing the analysis."""

            response = await self._call_gemini(prompt)
            return {"analysis": response}
        except Exception as e:
            logger.error(f"Error detecting AI-generated text: {e}")
            return {"error": str(e)}

    def _build_classification_prompt(self, email_text: str, sender: str, subject: str) -> str:
        """Build the classification prompt for Gemini"""
        return f"""Analyze the following email and classify if it is phishing or legitimate.

Sender: {sender}
Subject: {subject}
Body: {email_text}

Provide your analysis in the following JSON format:
{{
    "is_phishing": true/false,
    "confidence": 0-100,
    "reason": "Brief explanation",
    "risk_level": "low/medium/high/critical",
    "indicators": ["list", "of", "phishing", "indicators"]
}}

Consider:
1. Sender legitimacy
2. Urgency language
3. Request for sensitive information
4. Suspicious links or attachments
5. Grammar and spelling
6. Known phishing patterns
7. Domain spoofing attempts
8. Emotional manipulation tactics"""

    async def _call_gemini(self, prompt: str) -> str:
        """Call Gemini API with prompt"""
        try:
            response = self.client.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=GeminiConfig.TEMPERATURE,
                    max_output_tokens=GeminiConfig.MAX_TOKENS,
                )
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}")
            raise

    def _parse_response(self, response: str) -> EmailClassificationResult:
        """Parse Gemini response into structured format"""
        import json
        
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                return EmailClassificationResult(
                    is_phishing=False,
                    confidence=0,
                    reason="Could not parse response",
                    risk_level="unknown"
                )
            
            json_str = response[json_start:json_end]
            data = json.loads(json_str)
            
            return EmailClassificationResult(
                is_phishing=data.get("is_phishing", False),
                confidence=float(data.get("confidence", 0)),
                reason=data.get("reason", ""),
                risk_level=data.get("risk_level", "unknown")
            )
        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}")
            return EmailClassificationResult(
                is_phishing=False,
                confidence=0,
                reason=f"Parse error: {str(e)}",
                risk_level="unknown"
            )


# Global instance
_gemini_service: Optional[GeminiService] = None


def get_gemini_service() -> GeminiService:
    """Get or create Gemini service instance"""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
