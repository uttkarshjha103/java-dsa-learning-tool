"""Email plugin integration endpoints."""

import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.models.email import EmailData, EmailAnalysisResult
from app.services.email_plugin import EmailPlugin
from app.services.detection_engine import DetectionEngine
from app.services.nlp_detector import NLPDetector
from app.core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/email-plugin", tags=["email-plugin"])

# Initialize services
email_plugin = None
detection_engine = None
nlp_detector = None


def get_email_plugin() -> EmailPlugin:
    """Get email plugin instance."""
    global email_plugin, detection_engine, nlp_detector
    
    if email_plugin is None:
        detection_engine = DetectionEngine()
        nlp_detector = NLPDetector()
        email_plugin = EmailPlugin(detection_engine, nlp_detector)
    
    return email_plugin


class EmailPluginAnalysisRequest(BaseModel):
    """Email plugin analysis request."""
    
    message_id: str = Field(..., description="Email message ID")
    sender: str = Field(..., description="Sender email address")
    sender_domain: str = Field(..., description="Sender domain")
    recipients: List[str] = Field(default_factory=list, description="Recipient email addresses")
    subject: str = Field(..., description="Email subject")
    body: str = Field(..., description="Email body text")
    html_body: Optional[str] = Field(None, description="Email HTML body")
    headers: dict = Field(default_factory=dict, description="Email headers")
    urls: List[str] = Field(default_factory=list, description="URLs in email")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Email timestamp")


class SuspiciousLink(BaseModel):
    """Suspicious link information."""
    
    url: str
    type: str = Field(default="href", description="Link type (href or plain)")
    is_suspicious: bool = False
    risk_level: str = Field(default="low", description="Risk level (low, medium, high)")


class EmailPluginAnalysisResponse(BaseModel):
    """Email plugin analysis response."""
    
    message_id: str
    is_phishing: bool
    confidence: float = Field(ge=0.0, le=1.0)
    suspicious_urls: List[str] = []
    suspicious_patterns: List[str] = []
    sender_spoofing_detected: bool = False
    highlighted_links: List[SuspiciousLink] = []
    threat_alert: Optional[dict] = None
    analysis_time_ms: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PhishingReportRequest(BaseModel):
    """Phishing report request."""
    
    message_id: str
    sender: str
    subject: str
    is_phishing: bool
    confidence: float
    urls: List[str] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    reason: Optional[str] = None


class PhishingReportResponse(BaseModel):
    """Phishing report response."""
    
    success: bool
    report_id: str
    message: str


class SenderSpoofingCheckRequest(BaseModel):
    """Sender spoofing check request."""
    
    sender: str
    sender_domain: str
    body: str
    headers: dict = Field(default_factory=dict)


class SenderSpoofingCheckResponse(BaseModel):
    """Sender spoofing check response."""
    
    is_spoofed: bool
    evidence: List[str] = []
    missing_authentication: List[str] = []
    has_dkim: bool = False
    has_spf: bool = False


@router.post("/analyze", response_model=EmailPluginAnalysisResponse)
async def analyze_email_plugin(
    request: EmailPluginAnalysisRequest,
    current_user: dict = Depends(get_current_user),
    plugin: EmailPlugin = Depends(get_email_plugin)
) -> EmailPluginAnalysisResponse:
    """Analyze email for phishing using email plugin.
    
    Args:
        request: Email analysis request
        current_user: Current authenticated user
        plugin: Email plugin instance
        
    Returns:
        Email analysis response
    """
    try:
        # Create EmailData object
        email_data = EmailData(
            message_id=request.message_id,
            sender=request.sender,
            sender_domain=request.sender_domain,
            recipients=request.recipients,
            subject=request.subject,
            body=request.body,
            html_body=request.html_body,
            headers=request.headers,
            urls=request.urls,
            timestamp=request.timestamp
        )
        
        # Analyze email
        analysis_result = await plugin.analyze_email(email_data)
        
        # Get highlighted links
        highlighted_links_data = plugin.highlight_suspicious_links(email_data)
        highlighted_links = [
            SuspiciousLink(**link) for link in highlighted_links_data.get('links', [])
        ]
        
        # Get threat alert if phishing
        threat_alert = plugin.get_threat_alert(analysis_result)
        
        response = EmailPluginAnalysisResponse(
            message_id=analysis_result.message_id,
            is_phishing=analysis_result.is_phishing,
            confidence=analysis_result.confidence,
            suspicious_urls=analysis_result.suspicious_urls,
            suspicious_patterns=analysis_result.suspicious_patterns,
            sender_spoofing_detected=analysis_result.sender_spoofing_detected,
            highlighted_links=highlighted_links,
            threat_alert=threat_alert,
            analysis_time_ms=analysis_result.analysis_time_ms
        )
        
        logger.info(f"Email analysis completed: {request.message_id}, "
                   f"is_phishing={analysis_result.is_phishing}")
        
        return response
        
    except Exception as e:
        logger.error(f"Email analysis failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Email analysis failed: {str(e)}"
        )


@router.post("/detect-spoofing", response_model=SenderSpoofingCheckResponse)
async def detect_sender_spoofing(
    request: SenderSpoofingCheckRequest,
    current_user: dict = Depends(get_current_user),
    plugin: EmailPlugin = Depends(get_email_plugin)
) -> SenderSpoofingCheckResponse:
    """Detect sender spoofing in email.
    
    Args:
        request: Sender spoofing check request
        current_user: Current authenticated user
        plugin: Email plugin instance
        
    Returns:
        Sender spoofing check response
    """
    try:
        # Create EmailData object
        email_data = EmailData(
            message_id="temp",
            sender=request.sender,
            sender_domain=request.sender_domain,
            recipients=[],
            subject="",
            body=request.body,
            headers=request.headers,
            timestamp=datetime.utcnow()
        )
        
        # Detect spoofing
        spoofing_info = plugin.detect_sender_spoofing(email_data)
        
        response = SenderSpoofingCheckResponse(
            is_spoofed=spoofing_info.get('is_spoofed', False),
            evidence=spoofing_info.get('evidence', []),
            missing_authentication=spoofing_info.get('missing_authentication', []),
            has_dkim=spoofing_info.get('has_dkim', False),
            has_spf=spoofing_info.get('has_spf', False)
        )
        
        logger.info(f"Sender spoofing check completed: {request.sender}, "
                   f"is_spoofed={spoofing_info.get('is_spoofed')}")
        
        return response
        
    except Exception as e:
        logger.error(f"Sender spoofing check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sender spoofing check failed: {str(e)}"
        )


@router.post("/report", response_model=PhishingReportResponse)
async def report_phishing(
    request: PhishingReportRequest,
    current_user: dict = Depends(get_current_user)
) -> PhishingReportResponse:
    """Submit phishing report for email.
    
    Args:
        request: Phishing report request
        current_user: Current authenticated user
        
    Returns:
        Phishing report response
    """
    try:
        import uuid
        
        report_id = str(uuid.uuid4())
        
        # Log phishing report
        logger.info(f"Phishing report submitted: {report_id}, "
                   f"message_id={request.message_id}, "
                   f"sender={request.sender}")
        
        # In a real implementation, this would:
        # 1. Store the report in database
        # 2. Add URLs to threat database
        # 3. Trigger threat intelligence update
        # 4. Mark email as spam in email client
        
        response = PhishingReportResponse(
            success=True,
            report_id=report_id,
            message="Phishing report submitted successfully"
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Failed to submit phishing report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit report: {str(e)}"
        )


@router.get("/health")
async def email_plugin_health() -> dict:
    """Check email plugin health status.
    
    Returns:
        Health status dictionary
    """
    return {
        "status": "healthy",
        "service": "email-plugin",
        "timestamp": datetime.utcnow().isoformat()
    }
