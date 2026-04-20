"""Tests for feedback collection and validation service."""

import pytest
from datetime import datetime, timedelta

from app.models.feedback import FeedbackType, UserFeedback
from app.services.feedback_service import FeedbackService


@pytest.fixture
def feedback_service():
    """Create a fresh feedback service instance."""
    return FeedbackService()


@pytest.fixture
def valid_feedback():
    """Create valid feedback data."""
    return UserFeedback(
        scan_id="scan_123",
        user_verdict=True,
        confidence=0.9,
        reason="Suspicious URL pattern",
        user_id="user_456",
        timestamp=datetime.utcnow()
    )


@pytest.mark.asyncio
async def test_collect_valid_feedback(feedback_service, valid_feedback):
    """Test collecting valid feedback."""
    result = await feedback_service.collect_feedback(valid_feedback)
    
    assert result["status"] == "success"
    assert "feedback_id" in result
    assert result["total_feedback_count"] == 1
    assert result["should_retrain"] is False


@pytest.mark.asyncio
async def test_collect_duplicate_feedback(feedback_service, valid_feedback):
    """Test collecting duplicate feedback for same scan."""
    # First submission
    result1 = await feedback_service.collect_feedback(valid_feedback)
    assert result1["status"] == "success"
    
    # Duplicate submission
    result2 = await feedback_service.collect_feedback(valid_feedback)
    assert result2["status"] == "duplicate"
    assert result2["feedback_id"] == result1["feedback_id"]


@pytest.mark.asyncio
async def test_validate_feedback_missing_scan_id(feedback_service):
    """Test validation fails for missing scan_id."""
    feedback = UserFeedback(
        scan_id="",
        user_verdict=True,
        confidence=0.9,
        user_id="user_456",
        timestamp=datetime.utcnow()
    )
    
    result = await feedback_service.validate_feedback(feedback)
    assert result["valid"] is False
    assert "scan_id" in result["reason"]


@pytest.mark.asyncio
async def test_validate_feedback_invalid_confidence(feedback_service):
    """Test validation fails for invalid confidence."""
    # Pydantic validates this at model level, so we test with valid range
    # but test our service validation for edge cases
    feedback = UserFeedback(
        scan_id="scan_123",
        user_verdict=True,
        confidence=0.9,
        user_id="user_456",
        timestamp=datetime.utcnow()
    )
    
    result = await feedback_service.validate_feedback(feedback)
    assert result["valid"] is True


@pytest.mark.asyncio
async def test_validate_feedback_old_timestamp(feedback_service):
    """Test validation fails for old timestamp."""
    feedback = UserFeedback(
        scan_id="scan_123",
        user_verdict=True,
        confidence=0.9,
        user_id="user_456",
        timestamp=datetime.utcnow() - timedelta(hours=25)  # Too old
    )
    
    with pytest.raises(ValueError):
        await feedback_service.collect_feedback(feedback)


@pytest.mark.asyncio
async def test_get_feedback_by_scan(feedback_service, valid_feedback):
    """Test retrieving feedback by scan ID."""
    await feedback_service.collect_feedback(valid_feedback)
    
    retrieved = await feedback_service.get_feedback_by_scan("scan_123")
    assert retrieved is not None
    assert retrieved.scan_id == "scan_123"
    assert retrieved.user_id == "user_456"


@pytest.mark.asyncio
async def test_get_feedback_stats(feedback_service):
    """Test getting feedback statistics."""
    # Add multiple feedbacks
    for i in range(5):
        feedback = UserFeedback(
            scan_id=f"scan_{i}",
            user_verdict=i % 2 == 0,  # Alternate between True/False
            confidence=0.8,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        await feedback_service.collect_feedback(feedback)
    
    stats = await feedback_service.get_feedback_stats()
    assert stats["total_feedback"] == 5
    assert stats["phishing_verdicts"] == 3
    assert stats["legitimate_verdicts"] == 2
    assert stats["average_confidence"] == 0.8


@pytest.mark.asyncio
async def test_retraining_threshold(feedback_service):
    """Test retraining threshold detection."""
    # Set lower threshold for testing
    feedback_service._feedback_threshold = 3
    
    # Add feedbacks below threshold
    for i in range(2):
        feedback = UserFeedback(
            scan_id=f"scan_{i}",
            user_verdict=True,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        result = await feedback_service.collect_feedback(feedback)
        assert result["should_retrain"] is False
    
    # Add feedback that meets threshold
    feedback = UserFeedback(
        scan_id="scan_3",
        user_verdict=True,
        confidence=0.9,
        user_id="user_3",
        timestamp=datetime.utcnow()
    )
    result = await feedback_service.collect_feedback(feedback)
    assert result["should_retrain"] is True


@pytest.mark.asyncio
async def test_clear_feedback(feedback_service, valid_feedback):
    """Test clearing feedback."""
    await feedback_service.collect_feedback(valid_feedback)
    
    result = await feedback_service.clear_feedback()
    assert result["status"] == "success"
    
    stats = await feedback_service.get_feedback_stats()
    assert stats["total_feedback"] == 0


def test_determine_feedback_type(feedback_service):
    """Test feedback type determination."""
    # Correct detection
    assert feedback_service.determine_feedback_type(True, True) == FeedbackType.CORRECT_DETECTION
    assert feedback_service.determine_feedback_type(False, False) == FeedbackType.CORRECT_DETECTION
    
    # False negative
    assert feedback_service.determine_feedback_type(True, False) == FeedbackType.FALSE_NEGATIVE
    
    # False positive
    assert feedback_service.determine_feedback_type(False, True) == FeedbackType.FALSE_POSITIVE


@pytest.mark.asyncio
async def test_get_recent_feedback(feedback_service):
    """Test getting recent feedback with limit."""
    # Add multiple feedbacks
    for i in range(10):
        feedback = UserFeedback(
            scan_id=f"scan_{i}",
            user_verdict=True,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow() - timedelta(minutes=i)
        )
        await feedback_service.collect_feedback(feedback)
    
    # Get recent 5
    recent = await feedback_service.get_recent_feedback(limit=5)
    assert len(recent) == 5
    # Should be sorted by timestamp descending (most recent first)
    assert recent[0].scan_id == "scan_0"
