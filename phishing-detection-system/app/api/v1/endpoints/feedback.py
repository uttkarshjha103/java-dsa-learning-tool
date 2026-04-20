"""User feedback endpoints."""

from fastapi import APIRouter, HTTPException

from app.models.feedback import PhishingReport, UserFeedback
from app.services.feedback_service import feedback_service

router = APIRouter(prefix="", tags=["feedback"])


@router.post("/feedback")
async def submit_feedback(feedback: UserFeedback) -> dict:
    """Submit user feedback on detection result.
    
    Args:
        feedback: User feedback data
        
    Returns:
        Feedback submission result
    """
    try:
        result = await feedback_service.collect_feedback(feedback)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to collect feedback: {str(e)}")


@router.get("/feedback/stats")
async def get_feedback_stats() -> dict:
    """Get feedback statistics.
    
    Returns:
        Feedback statistics
    """
    try:
        stats = await feedback_service.get_feedback_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@router.get("/feedback/scan/{scan_id}")
async def get_feedback_by_scan(scan_id: str) -> dict:
    """Get feedback for a specific scan.
    
    Args:
        scan_id: Scan ID to lookup
        
    Returns:
        User feedback if exists
    """
    try:
        feedback = await feedback_service.get_feedback_by_scan(scan_id)
        if feedback:
            return {"feedback": feedback}
        else:
            raise HTTPException(status_code=404, detail="No feedback found for this scan")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get feedback: {str(e)}")


@router.post("/report")
async def submit_report(report: PhishingReport) -> dict:
    """Submit phishing report.
    
    Args:
        report: Phishing report data
        
    Returns:
        Report submission result
    """
    # Placeholder implementation
    raise HTTPException(status_code=501, detail="Not implemented")
