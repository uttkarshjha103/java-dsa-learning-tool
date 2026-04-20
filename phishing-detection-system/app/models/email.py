"""Data models for email data."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class Attachment(BaseModel):
    """Email attachment model."""

    filename: str
    mime_type: str
    size: int
    hash: Optional[str] = None


class EmailData(BaseModel):
    """Email data model."""

    message_id: str
    sender: EmailStr
    sender_domain: str
    recipients: List[EmailStr]
    subject: str
    body: str
    html_body: Optional[str] = None
    headers: dict = Field(default_factory=dict)
    attachments: List[Attachment] = []
    urls: List[str] = []
    timestamp: datetime


class EmailAnalysisResult(BaseModel):
    """Email analysis result model."""

    message_id: str
    is_phishing: bool
    confidence: float = Field(ge=0.0, le=1.0)
    suspicious_urls: List[str] = []
    suspicious_patterns: List[str] = []
    sender_spoofing_detected: bool = False
    analysis_time_ms: int
