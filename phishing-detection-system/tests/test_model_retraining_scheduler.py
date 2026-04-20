"""Tests for model retraining scheduler."""

import pytest
import asyncio
from datetime import datetime

from app.services.model_retraining_scheduler import (
    ModelRetrainingScheduler,
    ModelType,
    RetrainingStatus
)


@pytest.fixture
def scheduler():
    """Create a fresh scheduler instance."""
    return ModelRetrainingScheduler()


@pytest.mark.asyncio
async def test_schedule_immediate_retraining(scheduler):
    """Test scheduling immediate retraining."""
    result = await scheduler.schedule_retraining(
        ModelType.NLP,
        "dataset_123",
        delay_seconds=0
    )
    
    assert result["status"] == "success"
    assert "job_id" in result
    assert result["model_type"] == "nlp"
    assert result["dataset_id"] == "dataset_123"


@pytest.mark.asyncio
async def test_schedule_delayed_retraining(scheduler):
    """Test scheduling delayed retraining."""
    result = await scheduler.schedule_retraining(
        ModelType.VISUAL,
        "dataset_456",
        delay_seconds=60
    )
    
    assert result["status"] == "success"
    assert "job_id" in result
    
    # Check job status
    job_status = await scheduler.get_job_status(result["job_id"])
    assert job_status["status"] == "pending"


@pytest.mark.asyncio
async def test_schedule_weekly_retraining(scheduler):
    """Test scheduling weekly retraining."""
    result = await scheduler.schedule_weekly_retraining(
        ModelType.NLP,
        day_of_week=0,  # Monday
        hour=2
    )
    
    assert result["status"] == "success"
    assert result["model_type"] == "nlp"
    assert result["day_of_week"] == 0
    assert result["hour"] == 2
    assert "next_run" in result


@pytest.mark.asyncio
async def test_trigger_threshold_retraining_below_threshold(scheduler):
    """Test threshold retraining when below threshold."""
    result = await scheduler.trigger_threshold_retraining(
        feedback_count=50,
        dataset_id="dataset_789"
    )
    
    assert result["status"] == "skipped"
    assert result["triggered"] is False


@pytest.mark.asyncio
async def test_trigger_threshold_retraining_meets_threshold(scheduler):
    """Test threshold retraining when threshold is met."""
    result = await scheduler.trigger_threshold_retraining(
        feedback_count=100,
        dataset_id="dataset_789"
    )
    
    assert result["status"] == "success"
    assert result["triggered"] is True
    assert "nlp_job_id" in result
    assert "visual_job_id" in result


@pytest.mark.asyncio
async def test_get_job_status(scheduler):
    """Test getting job status."""
    # Schedule a job
    result = await scheduler.schedule_retraining(
        ModelType.NLP,
        "dataset_123",
        delay_seconds=0
    )
    job_id = result["job_id"]
    
    # Wait for job to complete
    await asyncio.sleep(3)
    
    # Get status
    status = await scheduler.get_job_status(job_id)
    assert status is not None
    assert status["job_id"] == job_id
    assert status["status"] == "completed"
    assert status["result"] is not None


@pytest.mark.asyncio
async def test_get_job_status_not_found(scheduler):
    """Test getting status of non-existent job."""
    status = await scheduler.get_job_status("nonexistent_job")
    assert status is None


@pytest.mark.asyncio
async def test_cancel_pending_job(scheduler):
    """Test cancelling a pending job."""
    # Schedule a delayed job
    result = await scheduler.schedule_retraining(
        ModelType.VISUAL,
        "dataset_456",
        delay_seconds=300  # 5 minutes
    )
    job_id = result["job_id"]
    
    # Cancel it
    cancel_result = await scheduler.cancel_job(job_id)
    assert cancel_result["status"] == "success"
    
    # Verify status
    status = await scheduler.get_job_status(job_id)
    assert status["status"] == "cancelled"


@pytest.mark.asyncio
async def test_cancel_running_job(scheduler):
    """Test cancelling a running job (should fail)."""
    # Schedule immediate job
    result = await scheduler.schedule_retraining(
        ModelType.NLP,
        "dataset_123",
        delay_seconds=0
    )
    job_id = result["job_id"]
    
    # Wait a bit for job to start
    await asyncio.sleep(0.5)
    
    # Try to cancel (should fail)
    cancel_result = await scheduler.cancel_job(job_id)
    assert cancel_result["status"] == "error"


@pytest.mark.asyncio
async def test_list_jobs(scheduler):
    """Test listing jobs."""
    # Schedule multiple jobs
    await scheduler.schedule_retraining(ModelType.NLP, "dataset_1", delay_seconds=0)
    await scheduler.schedule_retraining(ModelType.VISUAL, "dataset_2", delay_seconds=60)
    await scheduler.schedule_retraining(ModelType.COMBINED, "dataset_3", delay_seconds=120)
    
    # List all jobs
    jobs = await scheduler.list_jobs()
    assert len(jobs) == 3
    assert all("job_id" in j for j in jobs)


@pytest.mark.asyncio
async def test_list_jobs_filtered_by_status(scheduler):
    """Test listing jobs filtered by status."""
    # Schedule jobs
    await scheduler.schedule_retraining(ModelType.NLP, "dataset_1", delay_seconds=0)
    await scheduler.schedule_retraining(ModelType.VISUAL, "dataset_2", delay_seconds=60)
    
    # Wait for first job to complete
    await asyncio.sleep(3)
    
    # List completed jobs
    completed_jobs = await scheduler.list_jobs(status=RetrainingStatus.COMPLETED)
    assert len(completed_jobs) >= 1
    assert all(j["status"] == "completed" for j in completed_jobs)


@pytest.mark.asyncio
async def test_get_scheduler_stats(scheduler):
    """Test getting scheduler statistics."""
    # Schedule some jobs
    await scheduler.schedule_retraining(ModelType.NLP, "dataset_1", delay_seconds=0)
    await scheduler.schedule_retraining(ModelType.VISUAL, "dataset_2", delay_seconds=60)
    
    stats = await scheduler.get_scheduler_stats()
    
    assert stats["total_jobs"] == 2
    assert "status_counts" in stats
    assert stats["feedback_threshold"] == 100
    assert "weekly_schedule_enabled" in stats


@pytest.mark.asyncio
async def test_set_feedback_threshold(scheduler):
    """Test setting feedback threshold."""
    scheduler.set_feedback_threshold(200)
    
    stats = await scheduler.get_scheduler_stats()
    assert stats["feedback_threshold"] == 200


@pytest.mark.asyncio
async def test_job_execution_result(scheduler):
    """Test that job execution produces results."""
    result = await scheduler.schedule_retraining(
        ModelType.NLP,
        "dataset_123",
        delay_seconds=0
    )
    job_id = result["job_id"]
    
    # Wait for completion
    await asyncio.sleep(3)
    
    status = await scheduler.get_job_status(job_id)
    assert status["result"] is not None
    assert "accuracy" in status["result"]
    assert "precision" in status["result"]
    assert "recall" in status["result"]
    assert "f1_score" in status["result"]
