"""Analysis endpoints for URL, email, and SMS detection."""

import asyncio
import logging
import re
import time
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, EmailStr

from app.models.detection import DetectionResult, Verdict, EmailClassification
from app.models.email import EmailData, Attachment
from app.core.auth_middleware import get_current_user
from app.models.user import TokenData
from app.services.url_analysis_orchestrator import get_url_analysis_orchestrator
from app.services.gemini_service import get_gemini_service
from app.services.nlp_detector import get_nlp_detector
from app.services.threat_intelligence_service import get_threat_intelligence_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analyze", tags=["analysis"])


class URLAnalysisRequest(BaseModel):
    """Request model for URL analysis."""
    url: str = Field(..., description="URL to analyze", min_length=1)
    context: Optional[Dict[str, Any]] = Field(None, description="Optional request context")
    use_cache: bool = Field(True, description="Whether to use cached results")


class URLAnalysisResponse(DetectionResult):
    """Response model for URL analysis."""
    pass


class EmailAnalysisRequest(BaseModel):
    """Request model for email analysis."""
    email_content: str = Field(..., description="Email body content", min_length=1)
    email_headers: Dict[str, str] = Field(default_factory=dict, description="Email headers")
    sender: EmailStr = Field(..., description="Sender email address")
    subject: Optional[str] = Field(None, description="Email subject")
    recipients: List[EmailStr] = Field(default_factory=list, description="Recipient email addresses")
    html_body: Optional[str] = Field(None, description="HTML version of email body")


class URLAnalysisInEmail(BaseModel):
    """URL analysis result within email."""
    url: str
    verdict: Verdict
    confidence: float
    risk_score: float
    threat_matches: List[str] = []


class EmailAnalysisResponse(BaseModel):
    """Response model for email analysis."""
    scan_id: str
    verdict: Verdict
    confidence: float
    risk_score: float
    email_classification: EmailClassification
    extracted_urls: List[URLAnalysisInEmail] = []
    sender_spoofing_detected: bool
    suspicious_patterns: List[str] = []
    threat_intel_matches: List[str] = []
    recommended_action: str
    timestamp: datetime
    analysis_time_ms: int


@router.post("/url", response_model=URLAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_url(
    request: URLAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
) -> DetectionResult:
    """
    Analyze URL for phishing indicators.
    
    This endpoint performs comprehensive URL analysis with <100ms response time through:
    - Parallel execution of detection engines
    - Redis caching of results
    - Timeout handling for slow operations
    
    **Request Body:**
    - `url`: URL to analyze (required)
    - `context`: Optional request context
    - `use_cache`: Whether to use cached results (default: true)
    
    **Response:**
    - `scan_id`: Unique scan identifier
    - `url`: URL analyzed
    - `verdict`: PHISHING, LEGITIMATE, or SUSPICIOUS
    - `confidence`: Confidence score (0-1)
    - `risk_score`: Overall risk score (0-100)
    - `url_analysis`: Detailed URL structure analysis
    - `threat_intel_matches`: Threat intelligence sources that matched
    - `recommended_action`: Recommended action for the URL
    - `timestamp`: Analysis timestamp
    - `analysis_time_ms`: Time taken for analysis (should be <100ms)
    
    **Example:**
    ```json
    {
        "url": "https://secure-paypal-verify.com/login",
        "context": {"source": "browser_extension"},
        "use_cache": true
    }
    ```
    
    **Response Example:**
    ```json
    {
        "scan_id": "550e8400-e29b-41d4-a716-446655440000",
        "url": "https://secure-paypal-verify.com/login",
        "verdict": "PHISHING",
        "confidence": 0.92,
        "risk_score": 85.5,
        "url_analysis": {
            "url": "https://secure-paypal-verify.com/login",
            "is_phishing": true,
            "confidence": 0.88,
            "risk_score": 82.0,
            "domain_age": 45,
            "ssl_valid": true,
            "redirect_chains": 0,
            "suspicious_characters": ["hyphen_in_domain"],
            "analysis_time_ms": 35
        },
        "threat_intel_matches": ["MISP", "OTX"],
        "recommended_action": "BLOCK - High confidence phishing detected",
        "timestamp": "2024-01-15T10:30:45.123456",
        "analysis_time_ms": 42
    }
    ```
    
    Args:
        request: URLAnalysisRequest with URL and options
        current_user: Authenticated user (from token)
        
    Returns:
        DetectionResult with comprehensive analysis
        
    Raises:
        HTTPException: If URL is invalid or analysis fails
    """
    try:
        # Validate URL format
        if not request.url.startswith(('http://', 'https://')):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="URL must start with http:// or https://"
            )

        # Get orchestrator and run analysis
        orchestrator = get_url_analysis_orchestrator()
        result = await orchestrator.analyze_url(
            url=request.url,
            user_id=current_user.sub,
            context=request.context,
            use_cache=request.use_cache
        )

        logger.info(
            f"URL analysis completed for user {current_user.sub}: "
            f"{request.url} | Verdict: {result.verdict} | Time: {result.analysis_time_ms}ms"
        )

        return result

    except ValueError as e:
        logger.warning(f"Invalid URL from user {current_user.sub}: {request.url} - {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid URL: {str(e)}"
        )
    except Exception as e:
        logger.error(
            f"Error analyzing URL for user {current_user.sub}: {request.url} - {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="URL analysis failed"
        )


@router.post("/email", response_model=EmailAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_email(
    request: EmailAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
) -> EmailAnalysisResponse:
    """
    Analyze email for phishing indicators.
    
    This endpoint performs comprehensive email analysis including:
    - NLP-based email classification using Gemini API
    - URL extraction and individual analysis
    - Sender spoofing detection
    - Suspicious pattern identification
    - Threat intelligence matching
    
    **Request Body:**
    - `email_content`: Email body content (required)
    - `email_headers`: Email headers dictionary (optional)
    - `sender`: Sender email address (required)
    - `subject`: Email subject (optional)
    - `recipients`: List of recipient email addresses (optional)
    - `html_body`: HTML version of email body (optional)
    
    **Response:**
    - `scan_id`: Unique scan identifier
    - `verdict`: PHISHING, LEGITIMATE, or SUSPICIOUS
    - `confidence`: Confidence score (0-1)
    - `risk_score`: Overall risk score (0-100)
    - `email_classification`: NLP classification result
    - `extracted_urls`: List of URLs with individual analysis
    - `sender_spoofing_detected`: Whether sender spoofing was detected
    - `suspicious_patterns`: List of detected suspicious patterns
    - `threat_intel_matches`: Threat intelligence sources that matched
    - `recommended_action`: Recommended action for the email
    - `timestamp`: Analysis timestamp
    - `analysis_time_ms`: Time taken for analysis
    
    **Example:**
    ```json
    {
        "email_content": "Click here to verify your account: https://secure-paypal-verify.com/login",
        "email_headers": {"From": "noreply@bank-alert.com"},
        "sender": "noreply@bank-alert.com",
        "subject": "Urgent: Verify Your Account",
        "recipients": ["user@example.com"]
    }
    ```
    
    Args:
        request: EmailAnalysisRequest with email data
        current_user: Authenticated user (from token)
        
    Returns:
        EmailAnalysisResponse with comprehensive analysis
        
    Raises:
        HTTPException: If email data is invalid or analysis fails
    """
    start_time = time.time()
    scan_id = str(uuid.uuid4())
    
    try:
        # Validate email data
        if not request.email_content or not request.email_content.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email content cannot be empty"
            )
        
        if not request.sender:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sender email address is required"
            )
        
        # Extract URLs from email content
        extracted_urls = _extract_urls_from_email(request.email_content, request.html_body)
        
        # Analyze each URL
        url_analysis_orchestrator = get_url_analysis_orchestrator()
        url_analyses: List[URLAnalysisInEmail] = []
        threat_intel_matches_set = set()
        
        for url in extracted_urls:
            try:
                url_result = await url_analysis_orchestrator.analyze_url(
                    url=url,
                    user_id=current_user.sub,
                    use_cache=True
                )
                
                url_analyses.append(URLAnalysisInEmail(
                    url=url,
                    verdict=url_result.verdict,
                    confidence=url_result.confidence,
                    risk_score=url_result.risk_score,
                    threat_matches=url_result.threat_intel_matches
                ))
                
                # Collect threat intelligence matches
                threat_intel_matches_set.update(url_result.threat_intel_matches)
            except Exception as e:
                logger.warning(f"Error analyzing URL {url} in email: {e}")
                # Continue with other URLs
        
        # Detect sender spoofing
        sender_spoofing = _detect_sender_spoofing(
            request.sender,
            request.email_headers,
            request.email_content
        )
        
        # Classify email using NLP and Gemini
        nlp_detector = get_nlp_detector()
        gemini_service = get_gemini_service()
        
        # Run NLP detection
        nlp_result = await nlp_detector.detect(
            request.email_content + " " + (request.subject or "")
        )
        
        # Run Gemini classification
        gemini_result = await gemini_service.classify_email(
            email_text=request.email_content,
            sender=request.sender,
            subject=request.subject or ""
        )
        
        # Combine NLP and Gemini results
        email_classification = EmailClassification(
            is_phishing=nlp_result.is_phishing or gemini_result.is_phishing,
            confidence=max(nlp_result.confidence / 100.0, gemini_result.confidence / 100.0),
            suspicious_patterns=nlp_result.indicators
        )
        
        # Determine overall verdict
        verdict = _determine_email_verdict(
            email_classification,
            url_analyses,
            sender_spoofing
        )
        
        # Calculate overall risk score
        risk_score = _calculate_email_risk_score(
            email_classification,
            url_analyses,
            sender_spoofing
        )
        
        # Collect suspicious patterns
        suspicious_patterns = list(set(
            nlp_result.indicators +
            ([f"sender_spoofing_detected"] if sender_spoofing else []) +
            ([f"phishing_url_detected" for _ in url_analyses if _.verdict == Verdict.PHISHING])
        ))
        
        # Get recommended action
        recommended_action = _get_email_recommended_action(verdict, email_classification.confidence)
        
        # Calculate analysis time
        analysis_time_ms = int((time.time() - start_time) * 1000)
        
        response = EmailAnalysisResponse(
            scan_id=scan_id,
            verdict=verdict,
            confidence=email_classification.confidence,
            risk_score=risk_score,
            email_classification=email_classification,
            extracted_urls=url_analyses,
            sender_spoofing_detected=sender_spoofing,
            suspicious_patterns=suspicious_patterns,
            threat_intel_matches=list(threat_intel_matches_set),
            recommended_action=recommended_action,
            timestamp=datetime.now(),
            analysis_time_ms=analysis_time_ms
        )
        
        logger.info(
            f"Email analysis completed for user {current_user.sub}: "
            f"Verdict: {verdict} | Confidence: {email_classification.confidence:.2f} | "
            f"URLs: {len(url_analyses)} | Time: {analysis_time_ms}ms"
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error analyzing email for user {current_user.sub}: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email analysis failed"
        )


def _extract_urls_from_email(email_content: str, html_body: Optional[str] = None) -> List[str]:
    """
    Extract all URLs from email content.
    
    Args:
        email_content: Plain text email content
        html_body: Optional HTML email body
        
    Returns:
        List of unique URLs found in email
    """
    urls = set()
    
    # URL regex pattern
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]*'
    
    # Extract from plain text
    plain_urls = re.findall(url_pattern, email_content)
    urls.update(plain_urls)
    
    # Extract from HTML if provided
    if html_body:
        html_urls = re.findall(url_pattern, html_body)
        urls.update(html_urls)
        
        # Also extract from href attributes
        href_pattern = r'href=["\']([^"\']+)["\']'
        href_urls = re.findall(href_pattern, html_body)
        urls.update(href_urls)
    
    # Filter out invalid URLs
    valid_urls = []
    for url in urls:
        if url.startswith(('http://', 'https://')):
            valid_urls.append(url)
    
    return list(set(valid_urls))


def _detect_sender_spoofing(
    sender: str,
    headers: Dict[str, str],
    email_content: str
) -> bool:
    """
    Detect sender spoofing patterns.
    
    Args:
        sender: Sender email address
        headers: Email headers dictionary
        email_content: Email body content
        
    Returns:
        True if sender spoofing is detected
    """
    spoofing_indicators = 0
    
    # Check 1: Mismatch between From header and Return-Path
    from_header = headers.get("From", "").lower()
    return_path = headers.get("Return-Path", "").lower()
    
    if from_header and return_path and from_header != return_path:
        spoofing_indicators += 1
    
    # Check 2: Suspicious domain patterns
    sender_domain = sender.split("@")[1].lower() if "@" in sender else ""
    
    # Check for homograph attacks (similar looking domains)
    suspicious_patterns = [
        r"paypa1\.com",  # l instead of 1
        r"goog1e\.com",  # l instead of 1
        r"amaz0n\.com",  # 0 instead of o
        r"micr0soft\.com",  # 0 instead of o
    ]
    
    for pattern in suspicious_patterns:
        if re.search(pattern, sender_domain):
            spoofing_indicators += 1
    
    # Check 3: Newly registered domain (very short domain age)
    # This would require WHOIS lookup, so we check for suspicious TLDs
    suspicious_tlds = [".tk", ".ml", ".ga", ".cf"]
    if any(sender_domain.endswith(tld) for tld in suspicious_tlds):
        spoofing_indicators += 1
    
    # Check 4: Mismatch between sender and content references
    # If email claims to be from Bank X but sender domain is different
    bank_names = ["paypal", "amazon", "apple", "microsoft", "google", "bank"]
    sender_mentions = []
    
    for bank in bank_names:
        if bank in email_content.lower():
            sender_mentions.append(bank)
    
    if sender_mentions and not any(bank in sender_domain for bank in sender_mentions):
        spoofing_indicators += 1
    
    # Check 5: Reply-To different from From
    reply_to = headers.get("Reply-To", "").lower()
    if reply_to and from_header and reply_to != from_header:
        spoofing_indicators += 1
    
    # Spoofing detected if 1 or more indicators present
    return spoofing_indicators >= 1


def _determine_email_verdict(
    email_classification: EmailClassification,
    url_analyses: List[URLAnalysisInEmail],
    sender_spoofing: bool
) -> Verdict:
    """
    Determine overall email verdict based on all analyses.
    
    Args:
        email_classification: NLP/Gemini classification result
        url_analyses: List of URL analysis results
        sender_spoofing: Whether sender spoofing was detected
        
    Returns:
        Verdict (PHISHING, LEGITIMATE, or SUSPICIOUS)
    """
    phishing_signals = 0
    total_signals = 0
    
    # Signal 1: Email classification
    total_signals += 1
    if email_classification.is_phishing:
        phishing_signals += 1
    
    # Signal 2: Phishing URLs
    if url_analyses:
        total_signals += 1
        phishing_urls = sum(1 for url in url_analyses if url.verdict == Verdict.PHISHING)
        if phishing_urls > 0:
            phishing_signals += 1
    
    # Signal 3: Sender spoofing
    total_signals += 1
    if sender_spoofing:
        phishing_signals += 1
    
    # Decision logic
    if total_signals == 0:
        return Verdict.SUSPICIOUS
    
    signal_ratio = phishing_signals / total_signals
    
    if signal_ratio >= 0.7:
        return Verdict.PHISHING
    elif signal_ratio >= 0.4:
        return Verdict.SUSPICIOUS
    else:
        return Verdict.LEGITIMATE


def _calculate_email_risk_score(
    email_classification: EmailClassification,
    url_analyses: List[URLAnalysisInEmail],
    sender_spoofing: bool
) -> float:
    """
    Calculate overall email risk score (0-100).
    
    Args:
        email_classification: Email classification result
        url_analyses: List of URL analysis results
        sender_spoofing: Whether sender spoofing was detected
        
    Returns:
        Risk score (0-100)
    """
    scores = []
    weights = []
    
    # Email classification score
    scores.append(email_classification.confidence * 100)
    weights.append(0.40)
    
    # URL analysis scores
    if url_analyses:
        avg_url_risk = sum(url.risk_score for url in url_analyses) / len(url_analyses)
        scores.append(avg_url_risk)
        weights.append(0.40)
    
    # Sender spoofing score
    spoofing_score = 80.0 if sender_spoofing else 10.0
    scores.append(spoofing_score)
    weights.append(0.20)
    
    if not scores:
        return 0.0
    
    # Normalize weights
    total_weight = sum(weights)
    normalized_weights = [w / total_weight for w in weights]
    
    # Calculate weighted average
    risk_score = sum(s * w for s, w in zip(scores, normalized_weights))
    return min(risk_score, 100.0)


def _get_email_recommended_action(verdict: Verdict, confidence: float) -> str:
    """
    Get recommended action based on verdict and confidence.
    
    Args:
        verdict: Detection verdict
        confidence: Confidence score
        
    Returns:
        Recommended action string
    """
    if verdict == Verdict.PHISHING:
        if confidence > 0.9:
            return "BLOCK - High confidence phishing email detected"
        else:
            return "BLOCK - Phishing email detected"
    elif verdict == Verdict.SUSPICIOUS:
        if confidence > 0.7:
            return "WARN - Suspicious email, user should verify sender"
        else:
            return "CAUTION - Some phishing indicators detected"
    else:
        return "ALLOW - Email appears legitimate"


class SMSAnalysisRequest(BaseModel):
    """Request model for SMS analysis."""
    sms_content: str = Field(..., description="SMS message content", min_length=1)
    sender: str = Field(..., description="Sender phone number or identifier", min_length=1)
    phone_number: str = Field(..., description="Recipient phone number", min_length=1)
    timestamp: Optional[datetime] = Field(None, description="SMS timestamp")


class SMSAnalysisResponse(BaseModel):
    """Response model for SMS analysis."""
    scan_id: str
    verdict: Verdict
    confidence: float
    risk_score: float
    sms_classification: EmailClassification  # Reuse email classification model
    extracted_urls: List[URLAnalysisInEmail] = []
    suspicious_patterns: List[str] = []
    threat_intel_matches: List[str] = []
    recommended_action: str
    timestamp: datetime
    analysis_time_ms: int


@router.post("/sms", response_model=SMSAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_sms(
    request: SMSAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
) -> SMSAnalysisResponse:
    """
    Analyze SMS for phishing indicators.
    
    This endpoint performs comprehensive SMS analysis including:
    - NLP-based SMS classification using Gemini API
    - URL extraction and individual analysis
    - SMS-specific phishing pattern detection (urgency, authority, requests)
    - Shortened URL detection
    - Threat intelligence matching
    
    **Request Body:**
    - `sms_content`: SMS message content (required)
    - `sender`: Sender phone number or identifier (required)
    - `phone_number`: Recipient phone number (required)
    - `timestamp`: SMS timestamp (optional)
    
    **Response:**
    - `scan_id`: Unique scan identifier
    - `verdict`: PHISHING, LEGITIMATE, or SUSPICIOUS
    - `confidence`: Confidence score (0-1)
    - `risk_score`: Overall risk score (0-100)
    - `sms_classification`: NLP classification result
    - `extracted_urls`: List of URLs with individual analysis
    - `suspicious_patterns`: List of detected SMS-specific phishing patterns
    - `threat_intel_matches`: Threat intelligence sources that matched
    - `recommended_action`: Recommended action for the SMS
    - `timestamp`: Analysis timestamp
    - `analysis_time_ms`: Time taken for analysis
    
    **Example:**
    ```json
    {
        "sms_content": "URGENT: Verify your account at https://bit.ly/verify-now. Click immediately!",
        "sender": "+1234567890",
        "phone_number": "+9876543210",
        "timestamp": "2024-01-15T10:30:45.123456"
    }
    ```
    
    **Response Example:**
    ```json
    {
        "scan_id": "550e8400-e29b-41d4-a716-446655440000",
        "verdict": "PHISHING",
        "confidence": 0.88,
        "risk_score": 82.0,
        "sms_classification": {
            "is_phishing": true,
            "confidence": 0.88,
            "suspicious_patterns": ["urgency_language", "shortened_url"]
        },
        "extracted_urls": [
            {
                "url": "https://bit.ly/verify-now",
                "verdict": "PHISHING",
                "confidence": 0.85,
                "risk_score": 80.0,
                "threat_matches": ["MISP"]
            }
        ],
        "suspicious_patterns": ["urgency_language", "shortened_url", "authority_impersonation"],
        "threat_intel_matches": ["MISP"],
        "recommended_action": "BLOCK - High confidence phishing SMS detected",
        "timestamp": "2024-01-15T10:30:45.123456",
        "analysis_time_ms": 45
    }
    ```
    
    Args:
        request: SMSAnalysisRequest with SMS data
        current_user: Authenticated user (from token)
        
    Returns:
        SMSAnalysisResponse with comprehensive analysis
        
    Raises:
        HTTPException: If SMS data is invalid or analysis fails
    """
    start_time = time.time()
    scan_id = str(uuid.uuid4())
    
    try:
        # Validate SMS data
        if not request.sms_content or not request.sms_content.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SMS content cannot be empty"
            )
        
        if not request.sender or not request.sender.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sender phone number is required"
            )
        
        if not request.phone_number or not request.phone_number.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Recipient phone number is required"
            )
        
        # Extract URLs from SMS content
        extracted_urls = _extract_urls_from_sms(request.sms_content)
        
        # Analyze each URL
        url_analysis_orchestrator = get_url_analysis_orchestrator()
        url_analyses: List[URLAnalysisInEmail] = []
        threat_intel_matches_set = set()
        
        for url in extracted_urls:
            try:
                url_result = await url_analysis_orchestrator.analyze_url(
                    url=url,
                    user_id=current_user.sub,
                    use_cache=True
                )
                
                url_analyses.append(URLAnalysisInEmail(
                    url=url,
                    verdict=url_result.verdict,
                    confidence=url_result.confidence,
                    risk_score=url_result.risk_score,
                    threat_matches=url_result.threat_intel_matches
                ))
                
                # Collect threat intelligence matches
                threat_intel_matches_set.update(url_result.threat_intel_matches)
            except Exception as e:
                logger.warning(f"Error analyzing URL {url} in SMS: {e}")
                # Continue with other URLs
        
        # Detect SMS-specific phishing patterns
        sms_patterns = _detect_sms_phishing_patterns(request.sms_content)
        
        # Classify SMS using NLP and Gemini
        nlp_detector = get_nlp_detector()
        gemini_service = get_gemini_service()
        
        # Run NLP detection
        nlp_result = await nlp_detector.detect(request.sms_content)
        
        # Run Gemini classification
        gemini_result = await gemini_service.classify_email(
            email_text=request.sms_content,
            sender=request.sender,
            subject=""
        )
        
        # Combine NLP and Gemini results
        sms_classification = EmailClassification(
            is_phishing=nlp_result.is_phishing or gemini_result.is_phishing,
            confidence=max(nlp_result.confidence / 100.0, gemini_result.confidence / 100.0),
            suspicious_patterns=nlp_result.indicators + sms_patterns
        )
        
        # Determine overall verdict
        verdict = _determine_sms_verdict(
            sms_classification,
            url_analyses,
            sms_patterns
        )
        
        # Calculate overall risk score
        risk_score = _calculate_sms_risk_score(
            sms_classification,
            url_analyses,
            sms_patterns
        )
        
        # Collect all suspicious patterns
        suspicious_patterns = list(set(
            nlp_result.indicators +
            sms_patterns +
            ([f"phishing_url_detected" for _ in url_analyses if _.verdict == Verdict.PHISHING])
        ))
        
        # Get recommended action
        recommended_action = _get_sms_recommended_action(verdict, sms_classification.confidence)
        
        # Calculate analysis time
        analysis_time_ms = int((time.time() - start_time) * 1000)
        
        response = SMSAnalysisResponse(
            scan_id=scan_id,
            verdict=verdict,
            confidence=sms_classification.confidence,
            risk_score=risk_score,
            sms_classification=sms_classification,
            extracted_urls=url_analyses,
            suspicious_patterns=suspicious_patterns,
            threat_intel_matches=list(threat_intel_matches_set),
            recommended_action=recommended_action,
            timestamp=datetime.now(),
            analysis_time_ms=analysis_time_ms
        )
        
        logger.info(
            f"SMS analysis completed for user {current_user.sub}: "
            f"Verdict: {verdict} | Confidence: {sms_classification.confidence:.2f} | "
            f"URLs: {len(url_analyses)} | Patterns: {len(sms_patterns)} | Time: {analysis_time_ms}ms"
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error analyzing SMS for user {current_user.sub}: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SMS analysis failed"
        )


def _extract_urls_from_sms(sms_content: str) -> List[str]:
    """
    Extract all URLs from SMS content.
    
    Args:
        sms_content: SMS message content
        
    Returns:
        List of unique URLs found in SMS
    """
    urls = set()
    
    # URL regex pattern (including shortened URLs)
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]*'
    
    # Extract URLs
    found_urls = re.findall(url_pattern, sms_content)
    urls.update(found_urls)
    
    # Filter out invalid URLs
    valid_urls = []
    for url in urls:
        if url.startswith(('http://', 'https://')):
            valid_urls.append(url)
    
    return list(set(valid_urls))


def _detect_sms_phishing_patterns(sms_content: str) -> List[str]:
    """
    Detect SMS-specific phishing patterns.
    
    Args:
        sms_content: SMS message content
        
    Returns:
        List of detected SMS phishing patterns
    """
    patterns = []
    sms_lower = sms_content.lower()
    
    # Pattern 1: Urgency indicators (very common in SMS phishing)
    urgency_keywords = [
        "urgent", "immediately", "asap", "act now", "verify now",
        "confirm now", "update now", "click here", "limited time",
        "expires", "deadline", "hurry", "quickly", "right away",
        "don't delay", "act fast", "time sensitive"
    ]
    
    if any(keyword in sms_lower for keyword in urgency_keywords):
        patterns.append("urgency_language")
    
    # Pattern 2: Authority impersonation (banks, payment services)
    authority_keywords = [
        "bank", "paypal", "amazon", "apple", "microsoft", "google",
        "irs", "government", "federal", "official", "administrator",
        "support", "security", "account", "verification"
    ]
    
    if any(keyword in sms_lower for keyword in authority_keywords):
        patterns.append("authority_impersonation")
    
    # Pattern 3: Sensitive information requests
    sensitive_keywords = [
        "password", "pin", "credit card", "ssn", "social security",
        "bank account", "routing number", "cvv", "verify identity",
        "confirm identity", "authenticate", "login", "username",
        "account number", "security code", "otp"
    ]
    
    if any(keyword in sms_lower for keyword in sensitive_keywords):
        patterns.append("sensitive_info_request")
    
    # Pattern 4: Shortened URLs (common in SMS)
    if re.search(r'(bit\.ly|tinyurl|short\.link|goo\.gl|ow\.ly|t\.co|is\.gd|buff\.ly)', sms_lower):
        patterns.append("shortened_url")
    
    # Pattern 5: URL shortener patterns (generic)
    if re.search(r'https?://[a-z0-9]{2,10}\.[a-z]{2,}(?:/[a-z0-9]+)?$', sms_lower):
        patterns.append("suspicious_short_url")
    
    # Pattern 6: Redirect chains (multiple URLs)
    url_count = len(re.findall(r'https?://', sms_content))
    if url_count > 1:
        patterns.append("multiple_urls")
    
    # Pattern 7: Suspicious characters or encoding
    if re.search(r'[^\x20-\x7E]', sms_content):  # Non-ASCII characters
        patterns.append("suspicious_encoding")
    
    # Pattern 8: All caps (spam/phishing indicator)
    all_caps_words = len(re.findall(r'\b[A-Z]{3,}\b', sms_content))
    if all_caps_words > 2:
        patterns.append("excessive_caps")
    
    # Pattern 9: Excessive punctuation
    if len(re.findall(r'[!?]{2,}', sms_content)) > 1:
        patterns.append("excessive_punctuation")
    
    # Pattern 10: Suspicious phone number patterns
    if re.search(r'\+?1?\s*\(?[0-9]{3}\)?[\s.-]?[0-9]{3}[\s.-]?[0-9]{4}', sms_content):
        patterns.append("phone_number_included")
    
    return list(set(patterns))


def _determine_sms_verdict(
    sms_classification: EmailClassification,
    url_analyses: List[URLAnalysisInEmail],
    sms_patterns: List[str]
) -> Verdict:
    """
    Determine overall SMS verdict based on all analyses.
    
    Args:
        sms_classification: NLP/Gemini classification result
        url_analyses: List of URL analysis results
        sms_patterns: List of detected SMS phishing patterns
        
    Returns:
        Verdict (PHISHING, LEGITIMATE, or SUSPICIOUS)
    """
    phishing_signals = 0
    total_signals = 0
    
    # Signal 1: SMS classification
    total_signals += 1
    if sms_classification.is_phishing:
        phishing_signals += 1
    
    # Signal 2: Phishing URLs
    if url_analyses:
        total_signals += 1
        phishing_urls = sum(1 for url in url_analyses if url.verdict == Verdict.PHISHING)
        if phishing_urls > 0:
            phishing_signals += 1
    
    # Signal 3: SMS-specific patterns
    if sms_patterns:
        total_signals += 1
        # High-risk patterns
        high_risk_patterns = [
            "urgency_language", "authority_impersonation",
            "sensitive_info_request", "shortened_url"
        ]
        if any(pattern in sms_patterns for pattern in high_risk_patterns):
            phishing_signals += 1
    
    # Decision logic
    if total_signals == 0:
        return Verdict.SUSPICIOUS
    
    signal_ratio = phishing_signals / total_signals
    
    if signal_ratio >= 0.7:
        return Verdict.PHISHING
    elif signal_ratio >= 0.4:
        return Verdict.SUSPICIOUS
    else:
        return Verdict.LEGITIMATE


def _calculate_sms_risk_score(
    sms_classification: EmailClassification,
    url_analyses: List[URLAnalysisInEmail],
    sms_patterns: List[str]
) -> float:
    """
    Calculate overall SMS risk score (0-100).
    
    Args:
        sms_classification: SMS classification result
        url_analyses: List of URL analysis results
        sms_patterns: List of detected SMS phishing patterns
        
    Returns:
        Risk score (0-100)
    """
    scores = []
    weights = []
    
    # SMS classification score
    scores.append(sms_classification.confidence * 100)
    weights.append(0.35)
    
    # URL analysis scores
    if url_analyses:
        avg_url_risk = sum(url.risk_score for url in url_analyses) / len(url_analyses)
        scores.append(avg_url_risk)
        weights.append(0.35)
    
    # SMS pattern score
    if sms_patterns:
        # High-risk patterns
        high_risk_patterns = [
            "urgency_language", "authority_impersonation",
            "sensitive_info_request", "shortened_url"
        ]
        high_risk_count = sum(1 for p in sms_patterns if p in high_risk_patterns)
        pattern_score = min((high_risk_count / len(high_risk_patterns)) * 100, 100.0)
        scores.append(pattern_score)
        weights.append(0.30)
    
    if not scores:
        return 0.0
    
    # Normalize weights
    total_weight = sum(weights)
    normalized_weights = [w / total_weight for w in weights]
    
    # Calculate weighted average
    risk_score = sum(s * w for s, w in zip(scores, normalized_weights))
    return min(risk_score, 100.0)


def _get_sms_recommended_action(verdict: Verdict, confidence: float) -> str:
    """
    Get recommended action based on verdict and confidence.
    
    Args:
        verdict: Detection verdict
        confidence: Confidence score
        
    Returns:
        Recommended action string
    """
    if verdict == Verdict.PHISHING:
        if confidence > 0.9:
            return "BLOCK - High confidence phishing SMS detected"
        else:
            return "BLOCK - Phishing SMS detected"
    elif verdict == Verdict.SUSPICIOUS:
        if confidence > 0.7:
            return "WARN - Suspicious SMS, user should verify sender"
        else:
            return "CAUTION - Some phishing indicators detected in SMS"
    else:
        return "ALLOW - SMS appears legitimate"


# ============================================================================
# BATCH ANALYSIS ENDPOINT
# ============================================================================

class BatchAnalysisItem(BaseModel):
    """Single item in batch analysis request."""
    type: str = Field(..., description="Item type: 'url', 'email', or 'domain'")
    content: str = Field(..., description="Item content (URL, email body, or domain)")
    email_headers: Optional[Dict[str, str]] = Field(None, description="Email headers (for email type)")
    sender: Optional[EmailStr] = Field(None, description="Sender email (for email type)")
    subject: Optional[str] = Field(None, description="Email subject (for email type)")
    recipients: Optional[List[EmailStr]] = Field(None, description="Recipients (for email type)")
    html_body: Optional[str] = Field(None, description="HTML body (for email type)")


class BatchAnalysisRequest(BaseModel):
    """Request model for batch analysis."""
    items: List[BatchAnalysisItem] = Field(
        ...,
        description="List of items to analyze",
        min_items=1,
        max_items=100
    )
    parallel: bool = Field(True, description="Whether to process items in parallel")
    use_cache: bool = Field(True, description="Whether to use cached results")


class BatchItemResult(BaseModel):
    """Result for a single item in batch analysis."""
    item_index: int
    item_type: str
    content: str
    scan_id: str
    verdict: Verdict
    confidence: float
    risk_score: float
    analysis_time_ms: int
    error: Optional[str] = None


class BatchAnalysisSummary(BaseModel):
    """Summary statistics for batch analysis."""
    total_items: int
    successful_items: int
    failed_items: int
    phishing_count: int
    legitimate_count: int
    suspicious_count: int
    average_confidence: float
    average_risk_score: float
    average_analysis_time_ms: int
    highest_risk_score: float
    lowest_risk_score: float


class BatchAnalysisResponse(BaseModel):
    """Response model for batch analysis."""
    batch_id: str
    items: List[BatchItemResult]
    summary: BatchAnalysisSummary
    total_batch_time_ms: int
    timestamp: datetime


@router.post("/batch", response_model=BatchAnalysisResponse, status_code=status.HTTP_200_OK)
async def analyze_batch(
    request: BatchAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
) -> BatchAnalysisResponse:
    """
    Analyze multiple items in a single batch request.
    
    This endpoint performs bulk analysis of URLs, emails, and domains with:
    - Parallel processing for performance
    - Progress tracking for long-running batches
    - Comprehensive batch summary statistics
    - Individual result tracking with error handling
    
    **Request Body:**
    - `items`: List of items to analyze (1-100 items)
      - `type`: Item type ('url', 'email', or 'domain')
      - `content`: Item content
      - Additional fields based on type (email_headers, sender, etc. for emails)
    - `parallel`: Whether to process items in parallel (default: true)
    - `use_cache`: Whether to use cached results (default: true)
    
    **Response:**
    - `batch_id`: Unique batch identifier
    - `items`: List of individual analysis results
    - `summary`: Batch summary statistics
    - `total_batch_time_ms`: Total time for batch processing
    - `timestamp`: Analysis timestamp
    
    **Example Request:**
    ```json
    {
        "items": [
            {
                "type": "url",
                "content": "https://secure-paypal-verify.com/login"
            },
            {
                "type": "url",
                "content": "https://amazon.com"
            },
            {
                "type": "email",
                "content": "Click here to verify your account",
                "sender": "noreply@bank-alert.com",
                "subject": "Urgent: Verify Your Account"
            }
        ],
        "parallel": true,
        "use_cache": true
    }
    ```
    
    **Response Example:**
    ```json
    {
        "batch_id": "550e8400-e29b-41d4-a716-446655440000",
        "items": [
            {
                "item_index": 0,
                "item_type": "url",
                "content": "https://secure-paypal-verify.com/login",
                "scan_id": "550e8400-e29b-41d4-a716-446655440001",
                "verdict": "PHISHING",
                "confidence": 0.92,
                "risk_score": 85.5,
                "analysis_time_ms": 42,
                "error": null
            },
            {
                "item_index": 1,
                "item_type": "url",
                "content": "https://amazon.com",
                "scan_id": "550e8400-e29b-41d4-a716-446655440002",
                "verdict": "LEGITIMATE",
                "confidence": 0.98,
                "risk_score": 5.0,
                "analysis_time_ms": 38,
                "error": null
            },
            {
                "item_index": 2,
                "item_type": "email",
                "content": "Click here to verify your account",
                "scan_id": "550e8400-e29b-41d4-a716-446655440003",
                "verdict": "PHISHING",
                "confidence": 0.88,
                "risk_score": 82.0,
                "analysis_time_ms": 125,
                "error": null
            }
        ],
        "summary": {
            "total_items": 3,
            "successful_items": 3,
            "failed_items": 0,
            "phishing_count": 2,
            "legitimate_count": 1,
            "suspicious_count": 0,
            "average_confidence": 0.926,
            "average_risk_score": 57.5,
            "average_analysis_time_ms": 68,
            "highest_risk_score": 85.5,
            "lowest_risk_score": 5.0
        },
        "total_batch_time_ms": 250,
        "timestamp": "2024-01-15T10:30:45.123456"
    }
    ```
    
    **Batch Size Limits:**
    - Maximum 100 items per batch request
    - Parallel processing recommended for batches >10 items
    - Sequential processing for small batches (<5 items)
    
    **Performance Notes:**
    - Parallel processing: ~50-100ms per item (depending on type)
    - Sequential processing: ~100-200ms per item
    - Email analysis takes longer than URL analysis
    - Results are cached for 24 hours
    
    Args:
        request: BatchAnalysisRequest with items to analyze
        current_user: Authenticated user (from token)
        
    Returns:
        BatchAnalysisResponse with all results and summary
        
    Raises:
        HTTPException: If batch request is invalid or analysis fails
    """
    batch_start_time = time.time()
    batch_id = str(uuid.uuid4())
    
    try:
        # Validate batch request
        if not request.items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Batch must contain at least 1 item"
            )
        
        if len(request.items) > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Batch cannot contain more than 100 items"
            )
        
        # Validate each item
        for idx, item in enumerate(request.items):
            if item.type not in ["url", "email", "domain"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Item {idx}: Invalid type '{item.type}'. Must be 'url', 'email', or 'domain'"
                )
            
            if not item.content or not item.content.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Item {idx}: Content cannot be empty"
                )
            
            # Type-specific validation
            if item.type == "email" and not item.sender:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Item {idx}: Email type requires 'sender' field"
                )
        
        # Process items
        if request.parallel and len(request.items) > 1:
            results = await _process_batch_parallel(
                request.items,
                current_user,
                request.use_cache
            )
        else:
            results = await _process_batch_sequential(
                request.items,
                current_user,
                request.use_cache
            )
        
        # Calculate summary statistics
        summary = _calculate_batch_summary(results)
        
        # Calculate total batch time
        total_batch_time_ms = int((time.time() - batch_start_time) * 1000)
        
        response = BatchAnalysisResponse(
            batch_id=batch_id,
            items=results,
            summary=summary,
            total_batch_time_ms=total_batch_time_ms,
            timestamp=datetime.now()
        )
        
        logger.info(
            f"Batch analysis completed for user {current_user.user_id}: "
            f"Batch ID: {batch_id} | Items: {len(request.items)} | "
            f"Phishing: {summary.phishing_count} | "
            f"Legitimate: {summary.legitimate_count} | "
            f"Suspicious: {summary.suspicious_count} | "
            f"Time: {total_batch_time_ms}ms"
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error processing batch for user {current_user.user_id}: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Batch analysis failed"
        )


async def _process_batch_parallel(
    items: List[BatchAnalysisItem],
    current_user: TokenData,
    use_cache: bool
) -> List[BatchItemResult]:
    """
    Process batch items in parallel.
    
    Args:
        items: List of items to analyze
        current_user: Current user
        use_cache: Whether to use cache
        
    Returns:
        List of batch item results
    """
    tasks = []
    
    for idx, item in enumerate(items):
        task = _analyze_batch_item(idx, item, current_user, use_cache)
        tasks.append(task)
    
    # Run all tasks in parallel with gather
    results = await asyncio.gather(*tasks, return_exceptions=False)
    
    return results


async def _process_batch_sequential(
    items: List[BatchAnalysisItem],
    current_user: TokenData,
    use_cache: bool
) -> List[BatchItemResult]:
    """
    Process batch items sequentially.
    
    Args:
        items: List of items to analyze
        current_user: Current user
        use_cache: Whether to use cache
        
    Returns:
        List of batch item results
    """
    results = []
    
    for idx, item in enumerate(items):
        result = await _analyze_batch_item(idx, item, current_user, use_cache)
        results.append(result)
    
    return results


async def _analyze_batch_item(
    item_index: int,
    item: BatchAnalysisItem,
    current_user: TokenData,
    use_cache: bool
) -> BatchItemResult:
    """
    Analyze a single batch item.
    
    Args:
        item_index: Index of item in batch
        item: Item to analyze
        current_user: Current user
        use_cache: Whether to use cache
        
    Returns:
        BatchItemResult with analysis result
    """
    start_time = time.time()
    
    try:
        if item.type == "url":
            # Analyze URL
            orchestrator = get_url_analysis_orchestrator()
            result = await orchestrator.analyze_url(
                url=item.content,
                user_id=current_user.sub,
                use_cache=use_cache
            )
            
            return BatchItemResult(
                item_index=item_index,
                item_type="url",
                content=item.content,
                scan_id=result.scan_id,
                verdict=result.verdict,
                confidence=result.confidence,
                risk_score=result.risk_score,
                analysis_time_ms=result.analysis_time_ms,
                error=None
            )
        
        elif item.type == "email":
            # Analyze email
            email_request = EmailAnalysisRequest(
                email_content=item.content,
                email_headers=item.email_headers or {},
                sender=item.sender,
                subject=item.subject,
                recipients=item.recipients or [],
                html_body=item.html_body
            )
            
            result = await analyze_email(email_request, current_user)
            
            return BatchItemResult(
                item_index=item_index,
                item_type="email",
                content=item.content[:100],  # Truncate for summary
                scan_id=result.scan_id,
                verdict=result.verdict,
                confidence=result.confidence,
                risk_score=result.risk_score,
                analysis_time_ms=result.analysis_time_ms,
                error=None
            )
        
        elif item.type == "domain":
            # Analyze domain (treat as URL)
            url = f"https://{item.content}" if not item.content.startswith(("http://", "https://")) else item.content
            
            orchestrator = get_url_analysis_orchestrator()
            result = await orchestrator.analyze_url(
                url=url,
                user_id=current_user.sub,
                use_cache=use_cache
            )
            
            return BatchItemResult(
                item_index=item_index,
                item_type="domain",
                content=item.content,
                scan_id=result.scan_id,
                verdict=result.verdict,
                confidence=result.confidence,
                risk_score=result.risk_score,
                analysis_time_ms=result.analysis_time_ms,
                error=None
            )
        
        else:
            return BatchItemResult(
                item_index=item_index,
                item_type=item.type,
                content=item.content,
                scan_id=str(uuid.uuid4()),
                verdict=Verdict.SUSPICIOUS,
                confidence=0.0,
                risk_score=0.0,
                analysis_time_ms=int((time.time() - start_time) * 1000),
                error=f"Unknown item type: {item.type}"
            )
    
    except Exception as e:
        logger.warning(f"Error analyzing batch item {item_index}: {e}")
        
        return BatchItemResult(
            item_index=item_index,
            item_type=item.type,
            content=item.content[:100] if len(item.content) > 100 else item.content,
            scan_id=str(uuid.uuid4()),
            verdict=Verdict.SUSPICIOUS,
            confidence=0.0,
            risk_score=0.0,
            analysis_time_ms=int((time.time() - start_time) * 1000),
            error=str(e)
        )


def _calculate_batch_summary(results: List[BatchItemResult]) -> BatchAnalysisSummary:
    """
    Calculate summary statistics for batch analysis.
    
    Args:
        results: List of batch item results
        
    Returns:
        BatchAnalysisSummary with statistics
    """
    successful_items = [r for r in results if r.error is None]
    failed_items = [r for r in results if r.error is not None]
    
    phishing_count = sum(1 for r in successful_items if r.verdict == Verdict.PHISHING)
    legitimate_count = sum(1 for r in successful_items if r.verdict == Verdict.LEGITIMATE)
    suspicious_count = sum(1 for r in successful_items if r.verdict == Verdict.SUSPICIOUS)
    
    # Calculate averages
    if successful_items:
        average_confidence = sum(r.confidence for r in successful_items) / len(successful_items)
        average_risk_score = sum(r.risk_score for r in successful_items) / len(successful_items)
        average_analysis_time_ms = sum(r.analysis_time_ms for r in successful_items) / len(successful_items)
        highest_risk_score = max(r.risk_score for r in successful_items)
        lowest_risk_score = min(r.risk_score for r in successful_items)
    else:
        average_confidence = 0.0
        average_risk_score = 0.0
        average_analysis_time_ms = 0.0
        highest_risk_score = 0.0
        lowest_risk_score = 0.0
    
    return BatchAnalysisSummary(
        total_items=len(results),
        successful_items=len(successful_items),
        failed_items=len(failed_items),
        phishing_count=phishing_count,
        legitimate_count=legitimate_count,
        suspicious_count=suspicious_count,
        average_confidence=average_confidence,
        average_risk_score=average_risk_score,
        average_analysis_time_ms=int(average_analysis_time_ms),
        highest_risk_score=highest_risk_score,
        lowest_risk_score=lowest_risk_score
    )
