"""User feedback collection and validation service."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import uuid4

from app.models.feedback import FeedbackType, UserFeedback


class FeedbackService:
    """Service for collecting and validating user feedback."""

    def __init__(self):
        """Initialize feedback service."""
        self._feedback_store: Dict[str, UserFeedback] = {}
        self._scan_feedback_map: Dict[str, str] = {}  # scan_id -> feedback_id
        self._feedback_threshold = 100  # Trigger retraining after 100 feedbacks

    async def collect_feedback(self, feedback: UserFeedback) -> Dict:
        """Collect user feedback on detection result.
        
        Args:
            feedback: User feedback data
            
        Returns:
            Feedback collection result with confirmation
            
        Raises:
            ValueError: If feedback validation fails
        """
        # Validate feedback
        validation_result = await self.validate_feedback(feedback)
        if not validation_result["valid"]:
            raise ValueError(f"Invalid feedback: {validation_result['reason']}")
        
        # Check for duplicate feedback
        if feedback.scan_id in self._scan_feedback_map:
            return {
                "status": "duplicate",
                "message": "Feedback already submitted for this scan",
                "feedback_id": self._scan_feedback_map[feedback.scan_id]
            }
        
        # Store feedback
        feedback_id = str(uuid4())
        self._feedback_store[feedback_id] = feedback
        self._scan_feedback_map[feedback.scan_id] = feedback_id
        
        # Check if retraining threshold met
        should_retrain = len(self._feedback_store) >= self._feedback_threshold
        
        return {
            "status": "success",
            "message": "Feedback collected successfully",
            "feedback_id": feedback_id,
            "should_retrain": should_retrain,
            "total_feedback_count": len(self._feedback_store)
        }

    async def validate_feedback(self, feedback: UserFeedback) -> Dict:
        """Validate user feedback for consistency.
        
        Args:
            feedback: User feedback to validate
            
        Returns:
            Validation result with valid flag and reason
        """
        # Check required fields
        if not feedback.scan_id:
            return {"valid": False, "reason": "scan_id is required"}
        
        if not feedback.user_id:
            return {"valid": False, "reason": "user_id is required"}
        
        # Validate confidence range
        if not (0.0 <= feedback.confidence <= 1.0):
            return {"valid": False, "reason": "confidence must be between 0.0 and 1.0"}
        
        # Validate timestamp is recent (within 24 hours)
        if feedback.timestamp:
            time_diff = datetime.utcnow() - feedback.timestamp
            if time_diff > timedelta(hours=24):
                return {"valid": False, "reason": "timestamp is too old (>24 hours)"}
        
        # Check scan_id exists (placeholder - would check against actual scan database)
        # For now, we accept any scan_id
        
        return {"valid": True, "reason": "Feedback is valid"}

    async def get_feedback_by_scan(self, scan_id: str) -> Optional[UserFeedback]:
        """Get feedback for a specific scan.
        
        Args:
            scan_id: Scan ID to lookup
            
        Returns:
            User feedback if exists, None otherwise
        """
        feedback_id = self._scan_feedback_map.get(scan_id)
        if feedback_id:
            return self._feedback_store.get(feedback_id)
        return None

    async def get_feedback_stats(self) -> Dict:
        """Get feedback statistics.
        
        Returns:
            Statistics about collected feedback
        """
        total_count = len(self._feedback_store)
        
        # Count by verdict
        phishing_count = sum(1 for f in self._feedback_store.values() if f.user_verdict)
        legitimate_count = total_count - phishing_count
        
        # Calculate average confidence
        avg_confidence = (
            sum(f.confidence for f in self._feedback_store.values()) / total_count
            if total_count > 0 else 0.0
        )
        
        return {
            "total_feedback": total_count,
            "phishing_verdicts": phishing_count,
            "legitimate_verdicts": legitimate_count,
            "average_confidence": round(avg_confidence, 3),
            "threshold": self._feedback_threshold,
            "ready_for_retraining": total_count >= self._feedback_threshold
        }

    async def get_recent_feedback(self, limit: int = 100) -> List[UserFeedback]:
        """Get recent feedback entries.
        
        Args:
            limit: Maximum number of entries to return
            
        Returns:
            List of recent feedback entries
        """
        feedbacks = list(self._feedback_store.values())
        # Sort by timestamp descending
        feedbacks.sort(key=lambda f: f.timestamp, reverse=True)
        return feedbacks[:limit]

    async def clear_feedback(self) -> Dict:
        """Clear all feedback (used after retraining).
        
        Returns:
            Result of clear operation
        """
        count = len(self._feedback_store)
        self._feedback_store.clear()
        self._scan_feedback_map.clear()
        
        return {
            "status": "success",
            "message": f"Cleared {count} feedback entries"
        }

    def determine_feedback_type(
        self, 
        user_verdict: bool, 
        system_verdict: bool
    ) -> FeedbackType:
        """Determine feedback type based on verdicts.
        
        Args:
            user_verdict: User's verdict (True = phishing)
            system_verdict: System's verdict (True = phishing)
            
        Returns:
            Feedback type classification
        """
        if user_verdict == system_verdict:
            return FeedbackType.CORRECT_DETECTION
        elif user_verdict and not system_verdict:
            return FeedbackType.FALSE_NEGATIVE
        else:
            return FeedbackType.FALSE_POSITIVE


# Global instance
feedback_service = FeedbackService()
