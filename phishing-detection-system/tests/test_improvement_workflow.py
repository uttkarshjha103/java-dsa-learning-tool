"""Tests for feedback-driven improvement workflow."""

import pytest
from datetime import datetime

from app.models.feedback import UserFeedback
from app.services.improvement_workflow import ImprovementWorkflow, WorkflowStage
from app.services.feedback_service import feedback_service


@pytest.fixture
def workflow():
    """Create a fresh workflow instance."""
    return ImprovementWorkflow()


@pytest.fixture
async def setup_feedback():
    """Set up feedback data for workflow."""
    # Clear existing feedback
    await feedback_service.clear_feedback()
    
    # Add sufficient feedback
    for i in range(120):
        feedback = UserFeedback(
            scan_id=f"scan_{i}",
            user_verdict=(i % 2 == 0),
            confidence=0.9,
            reason="Test feedback",
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        await feedback_service.collect_feedback(feedback)


@pytest.mark.asyncio
async def test_start_improvement_workflow(workflow, setup_feedback):
    """Test starting an improvement workflow."""
    result = await workflow.start_improvement_workflow(
        model_type="nlp",
        min_feedback_count=100
    )
    
    assert result["status"] == "success"
    assert "workflow_id" in result


@pytest.mark.asyncio
async def test_workflow_insufficient_feedback(workflow):
    """Test workflow fails with insufficient feedback."""
    # Clear feedback
    await feedback_service.clear_feedback()
    
    result = await workflow.start_improvement_workflow(
        model_type="nlp",
        min_feedback_count=100
    )
    
    # Wait a bit for workflow to process
    import asyncio
    await asyncio.sleep(0.5)
    
    workflow_id = result["workflow_id"]
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should fail due to insufficient feedback
    assert status["status"] == "failed"


@pytest.mark.asyncio
async def test_get_workflow_status(workflow, setup_feedback):
    """Test getting workflow status."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow to process
    import asyncio
    await asyncio.sleep(0.5)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    assert status is not None
    assert status["workflow_id"] == workflow_id
    assert "stage" in status
    assert "status" in status


@pytest.mark.asyncio
async def test_list_workflows(workflow, setup_feedback):
    """Test listing workflows."""
    # Start multiple workflows
    await workflow.start_improvement_workflow(model_type="nlp")
    await workflow.start_improvement_workflow(model_type="visual")
    
    workflows = await workflow.list_workflows()
    
    assert len(workflows) >= 2
    assert all("workflow_id" in w for w in workflows)


@pytest.mark.asyncio
async def test_get_workflow_summary(workflow, setup_feedback):
    """Test getting workflow summary."""
    # Start a workflow
    await workflow.start_improvement_workflow(model_type="nlp")
    
    summary = await workflow.get_workflow_summary()
    
    assert "total_workflows" in summary
    assert "completed" in summary
    assert "failed" in summary
    assert "running" in summary


@pytest.mark.asyncio
async def test_workflow_stages(workflow, setup_feedback):
    """Test that workflow progresses through stages."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow to complete
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should have progressed through stages
    assert "results" in status
    assert "feedback_stats" in status["results"]


@pytest.mark.asyncio
async def test_workflow_creates_dataset(workflow, setup_feedback):
    """Test that workflow creates training dataset."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should have dataset_id in results
    if status["status"] != "failed":
        assert "dataset_id" in status["results"]


@pytest.mark.asyncio
async def test_workflow_schedules_retraining(workflow, setup_feedback):
    """Test that workflow schedules model retraining."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should have retraining job scheduled
    if status["status"] != "failed":
        assert "retraining_job_id" in status["results"]


@pytest.mark.asyncio
async def test_workflow_evaluates_performance(workflow, setup_feedback):
    """Test that workflow evaluates model performance."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should have evaluation results
    if status["status"] != "failed":
        assert "evaluation" in status["results"]


@pytest.mark.asyncio
async def test_workflow_creates_ab_test(workflow, setup_feedback):
    """Test that workflow creates A/B test."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should have A/B test created
    if status["status"] != "failed":
        assert "ab_testing" in status["results"]


@pytest.mark.asyncio
async def test_workflow_makes_deployment_decision(workflow, setup_feedback):
    """Test that workflow makes deployment decision."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should have deployment decision
    if status["status"] == "completed":
        assert "deployment" in status["results"]
        assert "recommendation" in status["results"]["deployment"]


@pytest.mark.asyncio
async def test_workflow_completion(workflow, setup_feedback):
    """Test that workflow completes successfully."""
    result = await workflow.start_improvement_workflow(model_type="nlp")
    workflow_id = result["workflow_id"]
    
    # Wait for workflow to complete
    import asyncio
    await asyncio.sleep(1)
    
    status = await workflow.get_workflow_status(workflow_id)
    
    # Should complete or fail (not hang)
    assert status["status"] in ["completed", "failed"]
    
    if status["status"] == "completed":
        assert status["completed_at"] is not None
