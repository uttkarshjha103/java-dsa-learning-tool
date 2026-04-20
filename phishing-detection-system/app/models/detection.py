"""Data models for detection results."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    """Detection verdict enum."""

    PHISHING = "PHISHING"
    LEGITIMATE = "LEGITIMATE"
    SUSPICIOUS = "SUSPICIOUS"


class URLAnalysisResult(BaseModel):
    """URL analysis result model."""

    url: str
    is_phishing: bool
    confidence: float = Field(ge=0.0, le=1.0)
    risk_score: float = Field(ge=0.0, le=100.0)
    domain_age: Optional[int] = None
    ssl_valid: Optional[bool] = None
    redirect_chains: int = 0
    suspicious_characters: List[str] = []
    analysis_time_ms: int


class EmailClassification(BaseModel):
    """Email classification result model."""

    is_phishing: bool
    confidence: float = Field(ge=0.0, le=1.0)
    intent_score: Optional[float] = None
    ai_generation_score: Optional[float] = None
    suspicious_patterns: List[str] = []


class DetectionResult(BaseModel):
    """Complete detection result model."""

    scan_id: str
    url: str
    verdict: Verdict
    confidence: float = Field(ge=0.0, le=1.0)
    risk_score: float = Field(ge=0.0, le=100.0)
    url_analysis: Optional[URLAnalysisResult] = None
    email_classification: Optional[EmailClassification] = None
    threat_intel_matches: List[str] = []
    recommended_action: str
    timestamp: datetime
    analysis_time_ms: int


class ReputationScore(BaseModel):
    """Domain reputation score model."""

    domain: str
    score: float = Field(ge=0.0, le=100.0)
    phishing_verdict: str = Field(description="phishing/legitimate/suspicious")
    threat_count: int = 0
    threat_sources: List[str] = []
    domain_age_days: Optional[int] = None
    domain_creation_date: Optional[datetime] = None
    domain_expiry_date: Optional[datetime] = None
    ssl_valid: Optional[bool] = None
    ssl_issuer: Optional[str] = None
    ssl_expiry_date: Optional[datetime] = None
    redirect_chain_count: int = 0
    redirect_chain: List[str] = []
    confidence_level: float = Field(ge=0.0, le=1.0)
    last_updated: datetime
    analysis_indicators: List[str] = []
