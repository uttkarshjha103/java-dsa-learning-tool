"""API endpoints for visual detection services."""

import logging
from typing import Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
from pydantic import BaseModel, Field
import io

from app.services.cnn_login_detector import CNNLoginDetector
from app.services.logo_detector import LogoDetector
from app.services.visual_similarity import VisualSimilarityScorer
from app.services.domain_graph import DomainGraph
from app.services.domain_clustering import DomainClusteringEngine
from app.services.campaign_detector import CampaignDetector
from app.services.campaign_predictor import CampaignPredictor
from app.core.auth_middleware import verify_token
from app.core.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/visual", tags=["visual-detection"])

# Initialize services
cnn_detector = CNNLoginDetector()
logo_detector = LogoDetector()
visual_scorer = VisualSimilarityScorer()
domain_graph = DomainGraph()
clustering_engine = DomainClusteringEngine()
campaign_detector = CampaignDetector()
campaign_predictor = CampaignPredictor()

# Rate limiter
rate_limiter = RateLimiter()


# ============================================================================
# Request/Response Models
# ============================================================================


class LoginPageDetectionRequest(BaseModel):
    """Request for login page detection."""

    url: str = Field(..., description="URL of the page to analyze")
    screenshot_base64: Optional[str] = Field(None, description="Base64 encoded screenshot")


class LoginPageDetectionResponse(BaseModel):
    """Response for login page detection."""

    is_fake_login: bool
    confidence: float
    form_elements: int
    input_fields: int
    suspicious_patterns: list


class LogoMisuseDetectionRequest(BaseModel):
    """Request for logo misuse detection."""

    url: str = Field(..., description="URL to analyze")
    screenshot_base64: Optional[str] = Field(None, description="Base64 encoded screenshot")


class LogoMisuseDetectionResponse(BaseModel):
    """Response for logo misuse detection."""

    logos_detected: int
    suspicious_logos: list
    similarity_scores: list
    is_logo_misuse: bool
    confidence: float


class VisualSimilarityRequest(BaseModel):
    """Request for visual similarity comparison."""

    phishing_url: str = Field(..., description="Phishing site URL")
    legitimate_url: str = Field(..., description="Legitimate site URL")
    phishing_screenshot_base64: Optional[str] = Field(None, description="Phishing screenshot")
    legitimate_screenshot_base64: Optional[str] = Field(None, description="Legitimate screenshot")


class VisualSimilarityResponse(BaseModel):
    """Response for visual similarity."""

    layout_similarity: float
    color_similarity: float
    structural_similarity: float
    overall_similarity: float
    suspicious_patterns: list
    is_suspicious: bool
    recommendation: str


class DomainGraphRequest(BaseModel):
    """Request for domain graph operations."""

    domain: str = Field(..., description="Domain to add")
    is_phishing: bool = Field(False, description="Whether domain is phishing")
    confidence: float = Field(0.0, description="Confidence score")


class DomainGraphResponse(BaseModel):
    """Response for domain graph operations."""

    success: bool
    message: str
    domain: str


class DomainRelationshipRequest(BaseModel):
    """Request for adding domain relationship."""

    source: str = Field(..., description="Source domain")
    target: str = Field(..., description="Target domain")
    relationship_type: str = Field(..., description="Type of relationship")
    strength: float = Field(0.5, description="Relationship strength")


class CampaignDetectionResponse(BaseModel):
    """Response for campaign detection."""

    num_campaigns: int
    campaigns: list
    total_domains: int


class CampaignExpansionResponse(BaseModel):
    """Response for campaign expansion prediction."""

    campaign_id: str
    predicted_domains: list
    expansion_probability: float
    target_patterns: list
    confidence: float
    recommendation: str


# ============================================================================
# Task 3.2: CNN Login Page Detection Endpoints
# ============================================================================


@router.post(
    "/login-page-detection",
    response_model=LoginPageDetectionResponse,
    summary="Detect fake login pages",
)
async def detect_login_page(
    request: LoginPageDetectionRequest,
    token: str = Depends(verify_token),
):
    """Detect fake login pages using CNN model.

    Args:
        request: LoginPageDetectionRequest with URL and screenshot
        token: Authentication token

    Returns:
        LoginPageDetectionResponse with detection results
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "login_detection")

        # For now, use placeholder screenshot if not provided
        if request.screenshot_base64:
            import base64

            screenshot_data = base64.b64decode(request.screenshot_base64)
        else:
            # In production, would capture screenshot using Selenium
            screenshot_data = b""

        # Detect login page
        analysis = cnn_detector.detect_fake_login_page(screenshot_data)

        logger.info(f"Login page detection for {request.url}: {analysis.is_fake_login}")

        return LoginPageDetectionResponse(
            is_fake_login=analysis.is_fake_login,
            confidence=analysis.confidence,
            form_elements=analysis.form_elements,
            input_fields=analysis.input_fields,
            suspicious_patterns=analysis.suspicious_patterns,
        )

    except Exception as e:
        logger.error(f"Error detecting login page: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task 3.3: Logo Misuse Detection Endpoints
# ============================================================================


@router.post(
    "/logo-misuse-detection",
    response_model=LogoMisuseDetectionResponse,
    summary="Detect logo misuse",
)
async def detect_logo_misuse(
    request: LogoMisuseDetectionRequest,
    token: str = Depends(verify_token),
):
    """Detect logo misuse and brand impersonation.

    Args:
        request: LogoMisuseDetectionRequest with URL and screenshot
        token: Authentication token

    Returns:
        LogoMisuseDetectionResponse with detection results
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "logo_detection")

        # Get screenshot
        if request.screenshot_base64:
            import base64

            screenshot_data = base64.b64decode(request.screenshot_base64)
        else:
            screenshot_data = b""

        # Detect logo misuse
        analysis = logo_detector.detect_logos_in_screenshot(screenshot_data)

        logger.info(f"Logo detection for {request.url}: {analysis.is_logo_misuse}")

        return LogoMisuseDetectionResponse(
            logos_detected=analysis.logos_detected,
            suspicious_logos=analysis.suspicious_logos,
            similarity_scores=analysis.similarity_scores,
            is_logo_misuse=analysis.is_logo_misuse,
            confidence=analysis.confidence,
        )

    except Exception as e:
        logger.error(f"Error detecting logo misuse: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task 3.4: Visual Similarity Endpoints
# ============================================================================


@router.post(
    "/visual-similarity",
    response_model=VisualSimilarityResponse,
    summary="Compare visual similarity",
)
async def compare_visual_similarity(
    request: VisualSimilarityRequest,
    token: str = Depends(verify_token),
):
    """Compare visual similarity between phishing and legitimate sites.

    Args:
        request: VisualSimilarityRequest with URLs and screenshots
        token: Authentication token

    Returns:
        VisualSimilarityResponse with comparison results
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "visual_similarity")

        # Get screenshots
        if request.phishing_screenshot_base64:
            import base64

            phishing_data = base64.b64decode(request.phishing_screenshot_base64)
        else:
            phishing_data = b""

        if request.legitimate_screenshot_base64:
            import base64

            legitimate_data = base64.b64decode(request.legitimate_screenshot_base64)
        else:
            legitimate_data = b""

        # Compare similarity
        report = visual_scorer.compare_websites(phishing_data, legitimate_data)

        logger.info(
            f"Visual similarity: {request.phishing_url} vs {request.legitimate_url}: "
            f"{report.overall_similarity}"
        )

        return VisualSimilarityResponse(
            layout_similarity=report.layout_similarity,
            color_similarity=report.color_similarity,
            structural_similarity=report.structural_similarity,
            overall_similarity=report.overall_similarity,
            suspicious_patterns=report.suspicious_patterns,
            is_suspicious=report.overall_similarity > visual_scorer.similarity_threshold,
            recommendation=(
                "High visual similarity - likely phishing clone"
                if report.overall_similarity > visual_scorer.similarity_threshold
                else "Visual similarity within normal range"
            ),
        )

    except Exception as e:
        logger.error(f"Error comparing visual similarity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task 3.5: Domain Graph Endpoints
# ============================================================================


@router.post(
    "/graph/add-domain",
    response_model=DomainGraphResponse,
    summary="Add domain to graph",
)
async def add_domain_to_graph(
    request: DomainGraphRequest,
    token: str = Depends(verify_token),
):
    """Add domain node to graph.

    Args:
        request: DomainGraphRequest with domain info
        token: Authentication token

    Returns:
        DomainGraphResponse with result
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "graph_operations")

        success = domain_graph.add_domain(
            request.domain,
            is_phishing=request.is_phishing,
            confidence=request.confidence,
        )

        logger.info(f"Added domain to graph: {request.domain}")

        return DomainGraphResponse(
            success=success,
            message="Domain added successfully" if success else "Domain already exists",
            domain=request.domain,
        )

    except Exception as e:
        logger.error(f"Error adding domain: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/graph/add-relationship",
    response_model=DomainGraphResponse,
    summary="Add domain relationship",
)
async def add_domain_relationship(
    request: DomainRelationshipRequest,
    token: str = Depends(verify_token),
):
    """Add relationship between domains.

    Args:
        request: DomainRelationshipRequest with relationship info
        token: Authentication token

    Returns:
        DomainGraphResponse with result
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "graph_operations")

        success = domain_graph.add_relationship(
            request.source,
            request.target,
            request.relationship_type,
            strength=request.strength,
        )

        logger.info(
            f"Added relationship: {request.source} -> {request.target} "
            f"({request.relationship_type})"
        )

        return DomainGraphResponse(
            success=success,
            message="Relationship added successfully" if success else "Failed to add relationship",
            domain=request.source,
        )

    except Exception as e:
        logger.error(f"Error adding relationship: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/graph/statistics",
    summary="Get graph statistics",
)
async def get_graph_statistics(token: str = Depends(verify_token)):
    """Get domain graph statistics.

    Args:
        token: Authentication token

    Returns:
        Dictionary with graph statistics
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "graph_operations")

        stats = domain_graph.get_graph_statistics()

        logger.info(f"Retrieved graph statistics")

        return stats

    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task 3.6: Domain Clustering Endpoints
# ============================================================================


@router.post(
    "/clustering/detect",
    response_model=dict,
    summary="Detect domain clusters",
)
async def detect_clusters(token: str = Depends(verify_token)):
    """Detect clusters in domain graph.

    Args:
        token: Authentication token

    Returns:
        Dictionary with cluster information
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "clustering")

        clusters = clustering_engine.detect_clusters(domain_graph.graph)

        logger.info(f"Detected {len(clusters)} clusters")

        return {
            "num_clusters": len(clusters),
            "clusters": [cluster.to_dict() for cluster in clusters],
        }

    except Exception as e:
        logger.error(f"Error detecting clusters: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task 3.7: Campaign Detection Endpoints
# ============================================================================


@router.post(
    "/campaigns/detect",
    response_model=CampaignDetectionResponse,
    summary="Detect phishing campaigns",
)
async def detect_campaigns(token: str = Depends(verify_token)):
    """Detect phishing campaigns from clusters.

    Args:
        token: Authentication token

    Returns:
        CampaignDetectionResponse with campaign information
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "campaign_detection")

        # Get clusters
        clusters = clustering_engine.detect_clusters(domain_graph.graph)

        # Detect campaigns
        campaigns = campaign_detector.detect_campaigns(clusters)

        logger.info(f"Detected {len(campaigns)} campaigns")

        return CampaignDetectionResponse(
            num_campaigns=len(campaigns),
            campaigns=[campaign.to_dict() for campaign in campaigns],
            total_domains=sum(len(c.domains) for c in campaigns),
        )

    except Exception as e:
        logger.error(f"Error detecting campaigns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task 3.8: Campaign Expansion Prediction Endpoints
# ============================================================================


@router.post(
    "/campaigns/predict-expansion",
    response_model=dict,
    summary="Predict campaign expansion",
)
async def predict_campaign_expansion(
    campaign_id: str,
    token: str = Depends(verify_token),
):
    """Predict campaign expansion.

    Args:
        campaign_id: Campaign ID to predict
        token: Authentication token

    Returns:
        Dictionary with expansion predictions
    """
    try:
        # Rate limiting
        await rate_limiter.check_rate_limit(token, "campaign_prediction")

        # Get campaign
        campaign = campaign_detector.campaigns.get(campaign_id)
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found")

        # Predict expansion
        prediction = campaign_predictor.predict_expansion(campaign)

        logger.info(f"Predicted expansion for campaign {campaign_id}")

        return prediction.to_dict()

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error predicting expansion: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Health Check
# ============================================================================


@router.get("/health", summary="Health check")
async def health_check():
    """Health check for visual detection services.

    Returns:
        Dictionary with health status
    """
    return {
        "status": "healthy",
        "services": {
            "cnn_detector": "operational",
            "logo_detector": "operational",
            "visual_scorer": "operational",
            "domain_graph": "operational",
            "clustering_engine": "operational",
            "campaign_detector": "operational",
            "campaign_predictor": "operational",
        },
    }
