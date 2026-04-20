"""Phishing report submission endpoints."""

import logging
import time
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field

from app.models.feedback import PhishingReport, ReportType
from app.core.auth_middleware import get_current_user
from app.models.user import TokenData
from app.services.threat_intelligence_service import get_threat_intelligence_service
from app.services.threat_database_manager import ThreatDatabaseManager
from app.core.config import get_mongodb, get_redis
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/reports", tags=["reports"])


class PhishingReportRequest(BaseModel):
    """Request model for phishing report submission."""
    
    report_type: ReportType = Field(..., description="Type of report: url, email, sms, or domain")
    content: str = Field(..., description="The content being reported (URL, email address, SMS text, or domain)")
    description: Optional[str] = Field(None, description="Additional description of the phishing attempt")
    user_feedback: str = Field(..., description="User's assessment: phishing, legitimate, or unsure")
    email: Optional[str] = Field(None, description="Reporter's email address")


class ValidationResult(BaseModel):
    """Validation result for report data."""
    
    is_valid: bool
    errors: list = []
    warnings: list = []


class ThreatDatabaseUpdateStatus(BaseModel):
    """Status of threat database update."""
    
    updated: bool
    indicators_added: int = 0
    indicators_updated: int = 0
    error: Optional[str] = None


class PhishingReportResponse(BaseModel):
    """Response model for phishing report submission."""
    
    report_id: str = Field(..., description="Unique report ID")
    submission_status: str = Field(..., description="Status of submission: success, partial, failed")
    validation_results: ValidationResult = Field(..., description="Validation results for report data")
    threat_database_status: ThreatDatabaseUpdateStatus = Field(..., description="Status of threat database update")
    recommended_next_steps: list = Field(..., description="Recommended actions for the user")
    timestamp: datetime = Field(..., description="Report submission timestamp")
    analysis_time_ms: int = Field(..., description="Time taken to process report in milliseconds")


def _validate_url(url: str) -> tuple[bool, list]:
    """Validate URL format and structure."""
    errors = []
    
    if not url:
        errors.append("URL cannot be empty")
        return False, errors
    
    if len(url) > 2048:
        errors.append("URL exceeds maximum length of 2048 characters")
        return False, errors
    
    try:
        parsed = urlparse(url)
        if not parsed.scheme:
            errors.append("URL must include scheme (http:// or https://)")
        if not parsed.netloc:
            errors.append("URL must include domain")
    except Exception as e:
        errors.append(f"Invalid URL format: {str(e)}")
        return False, errors
    
    return len(errors) == 0, errors


def _validate_email(email: str) -> tuple[bool, list]:
    """Validate email address format."""
    errors = []
    
    if not email:
        errors.append("Email cannot be empty")
        return False, errors
    
    if len(email) > 254:
        errors.append("Email exceeds maximum length of 254 characters")
        return False, errors
    
    # Basic email validation
    if "@" not in email or "." not in email.split("@")[-1]:
        errors.append("Invalid email format")
        return False, errors
    
    return len(errors) == 0, errors


def _validate_domain(domain: str) -> tuple[bool, list]:
    """Validate domain format."""
    errors = []
    
    if not domain:
        errors.append("Domain cannot be empty")
        return False, errors
    
    if len(domain) > 253:
        errors.append("Domain exceeds maximum length of 253 characters")
        return False, errors
    
    # Remove protocol if present
    if domain.startswith(("http://", "https://")):
        domain = urlparse(domain).netloc
    
    # Basic domain validation
    if not domain or "." not in domain:
        errors.append("Invalid domain format")
        return False, errors
    
    return len(errors) == 0, errors


def _validate_sms(sms_content: str) -> tuple[bool, list]:
    """Validate SMS content."""
    errors = []
    
    if not sms_content:
        errors.append("SMS content cannot be empty")
        return False, errors
    
    if len(sms_content) > 1600:  # SMS can be up to 160 chars per message, allow multiple
        errors.append("SMS content exceeds maximum length of 1600 characters")
        return False, errors
    
    return len(errors) == 0, errors


def _validate_report_data(report: PhishingReportRequest) -> ValidationResult:
    """Validate phishing report data."""
    errors = []
    warnings = []
    
    # Validate report type
    if report.report_type not in ReportType:
        errors.append(f"Invalid report type: {report.report_type}")
    
    # Validate content based on report type
    if report.report_type == ReportType.URL:
        is_valid, url_errors = _validate_url(report.content)
        errors.extend(url_errors)
    elif report.report_type == ReportType.EMAIL:
        is_valid, email_errors = _validate_email(report.content)
        errors.extend(email_errors)
    elif report.report_type == ReportType.DOMAIN:
        is_valid, domain_errors = _validate_domain(report.content)
        errors.extend(domain_errors)
    elif report.report_type == ReportType.SMS:
        is_valid, sms_errors = _validate_sms(report.content)
        errors.extend(sms_errors)
    
    # Validate user feedback
    valid_feedback = ["phishing", "legitimate", "unsure"]
    if report.user_feedback.lower() not in valid_feedback:
        errors.append(f"Invalid user feedback: {report.user_feedback}. Must be one of: {', '.join(valid_feedback)}")
    
    # Validate reporter email if provided
    if report.email:
        is_valid, email_errors = _validate_email(report.email)
        if not is_valid:
            warnings.extend(email_errors)
    
    # Validate description length
    if report.description and len(report.description) > 5000:
        warnings.append("Description exceeds recommended length of 5000 characters")
    
    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings
    )


async def _extract_indicator_from_report(report: PhishingReportRequest) -> tuple[str, str]:
    """Extract threat indicator and type from report."""
    if report.report_type == ReportType.URL:
        return report.content, "url"
    elif report.report_type == ReportType.EMAIL:
        return report.content, "email"
    elif report.report_type == ReportType.DOMAIN:
        return report.content, "domain"
    elif report.report_type == ReportType.SMS:
        # For SMS, extract URLs if present
        return report.content, "sms"
    
    return report.content, "unknown"


async def _update_threat_database(
    report: PhishingReportRequest,
    report_id: str
) -> ThreatDatabaseUpdateStatus:
    """Update threat database with reported indicators."""
    try:
        db_manager = get_mongodb()
        if not db_manager:
            return ThreatDatabaseUpdateStatus(
                updated=False,
                error="Database connection unavailable"
            )
        
        db = db_manager.db
        threat_db_manager = ThreatDatabaseManager(db)
        
        indicator, indicator_type = await _extract_indicator_from_report(report)
        
        # Determine threat level based on user feedback
        threat_level = "high" if report.user_feedback.lower() == "phishing" else "low"
        
        # Store indicator in threat database
        success = await threat_db_manager.store_indicator(
            indicator=indicator,
            indicator_type=indicator_type,
            threat_level=threat_level,
            confidence=0.7 if report.user_feedback.lower() == "phishing" else 0.3,
            source="user_report",
            details={
                "report_id": report_id,
                "description": report.description,
                "reporter_email": report.email,
                "user_feedback": report.user_feedback
            },
            ttl_hours=24 * 30  # 30 days
        )
        
        if success:
            return ThreatDatabaseUpdateStatus(
                updated=True,
                indicators_added=1
            )
        else:
            return ThreatDatabaseUpdateStatus(
                updated=False,
                error="Failed to store indicator in database"
            )
    
    except Exception as e:
        logger.error(f"Error updating threat database for report {report_id}: {e}")
        return ThreatDatabaseUpdateStatus(
            updated=False,
            error=str(e)
        )


async def _store_report_in_mongodb(
    report: PhishingReportRequest,
    report_id: str,
    validation_results: ValidationResult,
    current_user: Optional[TokenData]
) -> bool:
    """Store report in MongoDB for audit and analysis."""
    try:
        db_manager = get_mongodb()
        if not db_manager:
            logger.warning("Database connection unavailable for storing report")
            return False
        
        db = db_manager.db
        collection = db["phishing_reports"]
        
        report_doc = {
            "report_id": report_id,
            "report_type": report.report_type.value,
            "content": report.content,
            "description": report.description,
            "user_feedback": report.user_feedback,
            "reporter_email": report.email,
            "user_id": current_user.sub if current_user else None,
            "validation_results": validation_results.dict(),
            "timestamp": datetime.now(),
            "status": "submitted"
        }
        
        result = await collection.insert_one(report_doc)
        return result.inserted_id is not None
    
    except Exception as e:
        logger.error(f"Error storing report in MongoDB: {e}")
        return False


def _get_recommended_next_steps(
    report: PhishingReportRequest,
    validation_results: ValidationResult,
    threat_db_status: ThreatDatabaseUpdateStatus
) -> list:
    """Generate recommended next steps for the user."""
    steps = []
    
    if not validation_results.is_valid:
        steps.append("Please verify the reported content and resubmit with valid information")
    
    if report.user_feedback.lower() == "phishing":
        steps.append("Avoid clicking on any links or downloading attachments from this source")
        steps.append("Report this to your email provider or SMS carrier")
        steps.append("Consider enabling two-factor authentication on your accounts")
    
    if threat_db_status.updated:
        steps.append("Your report has been added to our threat database and will help protect other users")
    
    if report.report_type == ReportType.URL:
        steps.append("Do not visit the reported URL")
        steps.append("If you visited the URL, consider changing your passwords")
    elif report.report_type == ReportType.EMAIL:
        steps.append("Mark the email as spam or phishing in your email client")
        steps.append("Do not reply to the email")
    elif report.report_type == ReportType.SMS:
        steps.append("Block the sender's phone number")
        steps.append("Do not reply to the SMS")
    
    if not steps:
        steps.append("Thank you for your report. We will analyze it and take appropriate action")
    
    return steps


@router.post("/phishing", response_model=PhishingReportResponse, status_code=status.HTTP_201_CREATED)
async def submit_phishing_report(
    report_request: PhishingReportRequest,
    current_user: Optional[TokenData] = Depends(get_current_user)
) -> PhishingReportResponse:
    """
    Submit a phishing report for analysis and threat database update.
    
    This endpoint accepts phishing reports from users and:
    1. Validates the report data (URL, email, SMS, or domain)
    2. Stores the report in MongoDB for audit trail
    3. Updates threat databases with reported indicators
    4. Provides feedback on report status and recommended actions
    
    **Request Body:**
    - `report_type`: Type of report (url, email, sms, domain)
    - `content`: The content being reported (URL, email address, SMS text, or domain)
    - `description`: Optional description of the phishing attempt
    - `user_feedback`: User's assessment (phishing, legitimate, unsure)
    - `email`: Optional reporter's email address
    
    **Response:**
    - `report_id`: Unique identifier for the report
    - `submission_status`: Status of submission (success, partial, failed)
    - `validation_results`: Validation results for the report data
    - `threat_database_status`: Status of threat database update
    - `recommended_next_steps`: List of recommended actions for the user
    - `timestamp`: Report submission timestamp
    - `analysis_time_ms`: Time taken to process the report
    
    **Example:**
    ```json
    POST /api/v1/reports/phishing
    {
        "report_type": "url",
        "content": "https://suspicious-paypal-login.com",
        "description": "Fake PayPal login page",
        "user_feedback": "phishing",
        "email": "user@example.com"
    }
    ```
    
    **Response Example:**
    ```json
    {
        "report_id": "550e8400-e29b-41d4-a716-446655440000",
        "submission_status": "success",
        "validation_results": {
            "is_valid": true,
            "errors": [],
            "warnings": []
        },
        "threat_database_status": {
            "updated": true,
            "indicators_added": 1,
            "indicators_updated": 0
        },
        "recommended_next_steps": [
            "Avoid clicking on any links or downloading attachments from this source",
            "Report this to your email provider or SMS carrier",
            "Consider enabling two-factor authentication on your accounts",
            "Do not visit the reported URL",
            "If you visited the URL, consider changing your passwords",
            "Your report has been added to our threat database and will help protect other users"
        ],
        "timestamp": "2024-01-15T10:30:00Z",
        "analysis_time_ms": 245
    }
    ```
    """
    start_time = time.time()
    
    try:
        # Generate unique report ID
        report_id = str(uuid.uuid4())
        
        logger.info(f"Processing phishing report {report_id}: type={report_request.report_type}, "
                   f"user={current_user.sub if current_user else 'anonymous'}")
        
        # Validate report data
        validation_results = _validate_report_data(report_request)
        
        if not validation_results.is_valid:
            logger.warning(f"Report {report_id} validation failed: {validation_results.errors}")
            
            # Still store the report even if validation fails
            await _store_report_in_mongodb(report_request, report_id, validation_results, current_user)
            
            analysis_time_ms = int((time.time() - start_time) * 1000)
            
            return PhishingReportResponse(
                report_id=report_id,
                submission_status="failed",
                validation_results=validation_results,
                threat_database_status=ThreatDatabaseUpdateStatus(
                    updated=False,
                    error="Validation failed"
                ),
                recommended_next_steps=_get_recommended_next_steps(
                    report_request,
                    validation_results,
                    ThreatDatabaseUpdateStatus(updated=False)
                ),
                timestamp=datetime.now(),
                analysis_time_ms=analysis_time_ms
            )
        
        # Store report in MongoDB
        stored = await _store_report_in_mongodb(report_request, report_id, validation_results, current_user)
        
        if not stored:
            logger.warning(f"Failed to store report {report_id} in MongoDB")
        
        # Update threat database with reported indicators
        threat_db_status = await _update_threat_database(report_request, report_id)
        
        # Determine submission status
        if threat_db_status.updated:
            submission_status = "success"
        else:
            submission_status = "partial"
        
        # Get recommended next steps
        recommended_steps = _get_recommended_next_steps(
            report_request,
            validation_results,
            threat_db_status
        )
        
        analysis_time_ms = int((time.time() - start_time) * 1000)
        
        logger.info(f"Report {report_id} processed successfully in {analysis_time_ms}ms. "
                   f"Status: {submission_status}, DB updated: {threat_db_status.updated}")
        
        return PhishingReportResponse(
            report_id=report_id,
            submission_status=submission_status,
            validation_results=validation_results,
            threat_database_status=threat_db_status,
            recommended_next_steps=recommended_steps,
            timestamp=datetime.now(),
            analysis_time_ms=analysis_time_ms
        )
    
    except Exception as e:
        logger.error(f"Error processing phishing report: {e}", exc_info=True)
        
        analysis_time_ms = int((time.time() - start_time) * 1000)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing report: {str(e)}"
        )
