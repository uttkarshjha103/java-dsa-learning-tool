import re
import logging
from typing import List, Dict
from pydantic import BaseModel

from app.core.tracing import get_tracer, add_span_attributes, record_exception

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


class NLPDetectionResult(BaseModel):
    is_phishing: bool
    confidence: float  # 0-100
    urgency_score: float
    authority_score: float
    request_score: float
    emotional_score: float
    grammar_score: float
    indicators: List[str]


class NLPDetector:
    """NLP-based phishing detection"""

    # Urgency indicators
    URGENCY_KEYWORDS = [
        "urgent", "immediately", "asap", "act now", "verify now",
        "confirm now", "update now", "click here", "limited time",
        "expires", "deadline", "hurry", "quickly", "right away",
        "don't delay", "act fast", "time sensitive"
    ]

    # Authority impersonation
    AUTHORITY_KEYWORDS = [
        "bank", "paypal", "amazon", "apple", "microsoft", "google",
        "irs", "government", "federal", "official", "administrator",
        "support team", "security team", "account team", "verification"
    ]

    # Sensitive info requests
    SENSITIVE_KEYWORDS = [
        "password", "pin", "credit card", "ssn", "social security",
        "bank account", "routing number", "cvv", "verify identity",
        "confirm identity", "authenticate", "login", "username",
        "account number", "security code", "otp"
    ]

    # Emotional manipulation
    EMOTIONAL_KEYWORDS = [
        "congratulations", "won", "prize", "claim", "reward",
        "lucky", "selected", "exclusive", "special offer",
        "limited offer", "act now", "don't miss", "fear",
        "worried", "concerned", "problem", "issue", "trouble"
    ]

    def __init__(self):
        self.urgency_pattern = self._compile_pattern(self.URGENCY_KEYWORDS)
        self.authority_pattern = self._compile_pattern(self.AUTHORITY_KEYWORDS)
        self.sensitive_pattern = self._compile_pattern(self.SENSITIVE_KEYWORDS)
        self.emotional_pattern = self._compile_pattern(self.EMOTIONAL_KEYWORDS)

    async def detect(self, text: str) -> NLPDetectionResult:
        """
        Detect phishing using NLP analysis
        
        Args:
            text: Text to analyze
            
        Returns:
            NLPDetectionResult with detection scores
        """
        with tracer.start_as_current_span("nlp_detection") as span:
            try:
                add_span_attributes(
                    text_length=len(text),
                    detection_engine="nlp"
                )
                
                text_lower = text.lower()
                
                urgency_score = self._calculate_urgency(text_lower)
                authority_score = self._calculate_authority(text_lower)
                request_score = self._calculate_request(text_lower)
                emotional_score = self._calculate_emotional(text_lower)
                grammar_score = self._calculate_grammar(text)
                
                indicators = self._extract_indicators(text_lower)
                
                # Calculate overall confidence
                confidence = (
                    urgency_score * 0.25 +
                    authority_score * 0.25 +
                    request_score * 0.30 +
                    emotional_score * 0.10 +
                    (100 - grammar_score) * 0.10
                )
                
                result = NLPDetectionResult(
                    is_phishing=confidence > 50,
                    confidence=min(100, confidence),
                    urgency_score=urgency_score,
                    authority_score=authority_score,
                    request_score=request_score,
                    emotional_score=emotional_score,
                    grammar_score=grammar_score,
                    indicators=indicators
                )
                
                add_span_attributes(
                    is_phishing=result.is_phishing,
                    confidence=result.confidence,
                    indicators_count=len(indicators)
                )
                
                return result
            except Exception as e:
                logger.error(f"Error in NLP detection: {e}")
                record_exception(e)
                return NLPDetectionResult(
                    is_phishing=False,
                    confidence=0,
                    urgency_score=0,
                    authority_score=0,
                    request_score=0,
                    emotional_score=0,
                    grammar_score=100,
                    indicators=[f"Error: {str(e)}"]
                )

    def _calculate_urgency(self, text: str) -> float:
        """Calculate urgency score"""
        matches = len(self.urgency_pattern.findall(text))
        # Normalize: 0-5 matches = 0-100
        return min(100, (matches / 5) * 100)

    def _calculate_authority(self, text: str) -> float:
        """Calculate authority impersonation score"""
        matches = len(self.authority_pattern.findall(text))
        return min(100, (matches / 3) * 100)

    def _calculate_request(self, text: str) -> float:
        """Calculate sensitive info request score"""
        matches = len(self.sensitive_pattern.findall(text))
        return min(100, (matches / 4) * 100)

    def _calculate_emotional(self, text: str) -> float:
        """Calculate emotional manipulation score"""
        matches = len(self.emotional_pattern.findall(text))
        return min(100, (matches / 4) * 100)

    def _calculate_grammar(self, text: str) -> float:
        """Calculate grammar quality score (higher = better grammar)"""
        # Simple grammar checks
        score = 100.0
        
        # Check for common misspellings
        misspellings = [
            (r"\byour\b.*\byour\b", -10),  # Repeated words
            (r"teh\b", -5),
            (r"recieve", -5),
            (r"occured", -5),
            (r"seperate", -5),
        ]
        
        for pattern, penalty in misspellings:
            if re.search(pattern, text, re.IGNORECASE):
                score += penalty
        
        # Check for excessive punctuation
        if len(re.findall(r"[!?]{2,}", text)) > 2:
            score -= 10
        
        # Check for ALL CAPS words (spam indicator)
        all_caps = len(re.findall(r"\b[A-Z]{3,}\b", text))
        if all_caps > 3:
            score -= (all_caps * 2)
        
        return max(0, min(100, score))

    def _extract_indicators(self, text: str) -> List[str]:
        """Extract phishing indicators from text"""
        indicators = []
        
        if self.urgency_pattern.search(text):
            indicators.append("urgency_language")
        
        if self.authority_pattern.search(text):
            indicators.append("authority_impersonation")
        
        if self.sensitive_pattern.search(text):
            indicators.append("sensitive_info_request")
        
        if self.emotional_pattern.search(text):
            indicators.append("emotional_manipulation")
        
        # Check for suspicious links
        if re.search(r"http[s]?://", text):
            indicators.append("contains_links")
        
        # Check for suspicious attachments
        if re.search(r"\.(exe|zip|rar|scr|bat|cmd|com|pif|vbs|js)", text, re.IGNORECASE):
            indicators.append("suspicious_attachments")
        
        return indicators

    def _compile_pattern(self, keywords: List[str]) -> re.Pattern:
        """Compile keyword pattern"""
        pattern = r"\b(" + "|".join(keywords) + r")\b"
        return re.compile(pattern, re.IGNORECASE)


# Global instance
_nlp_detector: NLPDetector = None


def get_nlp_detector() -> NLPDetector:
    """Get or create NLP detector instance"""
    global _nlp_detector
    if _nlp_detector is None:
        _nlp_detector = NLPDetector()
    return _nlp_detector
