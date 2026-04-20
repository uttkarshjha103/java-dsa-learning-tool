from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr
from app.services.gemini_service import get_gemini_service, EmailClassificationResult
from app.services.url_analyzer import get_url_analyzer, URLAnalysisResult
from app.services.nlp_detector import get_nlp_detector, NLPDetectionResult
from app.core.auth_middleware import get_current_user
from app.models.user import TokenData

router = APIRouter(prefix="/detection", tags=["detection"])


class EmailAnalysisRequest(BaseModel):
    email_text: str
    sender: str = ""
    subject: str = ""


class URLAnalysisRequest(BaseModel):
    url: str


class TextAnalysisRequest(BaseModel):
    text: str


class CombinedAnalysisRequest(BaseModel):
    email_text: str
    sender: str = ""
    subject: str = ""
    urls: list[str] = []


class CombinedAnalysisResult(BaseModel):
    email_classification: EmailClassificationResult
    url_analyses: list[URLAnalysisResult]
    nlp_detection: NLPDetectionResult
    overall_risk: float
    recommendation: str


@router.post("/email", response_model=EmailClassificationResult)
async def analyze_email(
    request: EmailAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Analyze email for phishing using Gemini API"""
    gemini_service = get_gemini_service()
    result = await gemini_service.classify_email(
        request.email_text,
        request.sender,
        request.subject
    )
    return result


@router.post("/url", response_model=URLAnalysisResult)
async def analyze_url(
    request: URLAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Analyze URL for phishing indicators"""
    url_analyzer = get_url_analyzer()
    result = await url_analyzer.analyze_url(request.url)
    return result


@router.post("/text", response_model=NLPDetectionResult)
async def analyze_text(
    request: TextAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Analyze text for phishing using NLP"""
    nlp_detector = get_nlp_detector()
    result = await nlp_detector.detect(request.text)
    return result


@router.post("/combined", response_model=CombinedAnalysisResult)
async def analyze_combined(
    request: CombinedAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Perform combined analysis on email with URLs"""
    gemini_service = get_gemini_service()
    url_analyzer = get_url_analyzer()
    nlp_detector = get_nlp_detector()

    # Analyze email
    email_result = await gemini_service.classify_email(
        request.email_text,
        request.sender,
        request.subject
    )

    # Analyze URLs
    url_results = []
    for url in request.urls:
        url_result = await url_analyzer.analyze_url(url)
        url_results.append(url_result)

    # Analyze text with NLP
    nlp_result = await nlp_detector.detect(request.email_text)

    # Calculate overall risk
    email_risk = email_result.confidence if email_result.is_phishing else 0
    url_risk = max([u.risk_score for u in url_results], default=0)
    nlp_risk = nlp_result.confidence if nlp_result.is_phishing else 0

    overall_risk = (email_risk * 0.4 + url_risk * 0.3 + nlp_risk * 0.3)

    # Generate recommendation
    if overall_risk > 80:
        recommendation = "BLOCK - High confidence phishing detected"
    elif overall_risk > 60:
        recommendation = "WARN - Suspicious email, user should verify"
    elif overall_risk > 40:
        recommendation = "CAUTION - Some phishing indicators detected"
    else:
        recommendation = "ALLOW - Low risk email"

    return CombinedAnalysisResult(
        email_classification=email_result,
        url_analyses=url_results,
        nlp_detection=nlp_result,
        overall_risk=overall_risk,
        recommendation=recommendation
    )


@router.post("/phishing-intent")
async def detect_phishing_intent(
    request: TextAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Detect phishing intent patterns"""
    gemini_service = get_gemini_service()
    result = await gemini_service.detect_phishing_intent(request.text)
    return result


@router.post("/ai-generated")
async def detect_ai_generated(
    request: TextAnalysisRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Detect if text is AI-generated"""
    gemini_service = get_gemini_service()
    result = await gemini_service.detect_ai_generated(request.text)
    return result
