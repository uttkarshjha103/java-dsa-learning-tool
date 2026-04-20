"""Data models for user feedback."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FeedbackType(str, Enum):
    """User feedback type enum."""

    FALSE_POSITIVE = "false_positive"
    FALSE_NEGATIVE = "false_negative"
    CORRECT_DETECTION = "correct_detection"


class ReportType(str, Enum):
    """Phishing report type enum."""

    URL = "url"
    EMAIL = "email"
    SMS = "sms"
    DOMAIN = "domain"


class UserFeedback(BaseModel):
    """User feedback model."""

    scan_id: str
    user_verdict: bool = Field(description="True = phishing, False = legitimate")
    confidence: float = Field(ge=0.0, le=1.0)
    reason: Optional[str] = None
    user_id: str
    timestamp: datetime


class PhishingReport(BaseModel):
    """Phishing report model."""

    report_type: ReportType = Field(..., description="Type of report: url, email, sms, or domain")
    content: str = Field(..., description="The content being reported (URL, email address, SMS text, or domain)")
    description: Optional[str] = Field(None, description="Additional description of the phishing attempt")
    user_feedback: str = Field(..., description="User's assessment: phishing, legitimate, or unsure")
    user_id: Optional[str] = Field(None, description="User ID (optional, can be anonymous)")
    email: Optional[str] = Field(None, description="Reporter's email address")
    timestamp: Optional[datetime] = Field(None, description="Report timestamp")
