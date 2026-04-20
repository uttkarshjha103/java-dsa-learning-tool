"""Tests for A/B testing framework."""

import pytest

from app.services.ab_testing_framework import (
    ABTestingFramework,
    ModelVariant
)


@pytest.fixture
def framework():
    """Create a fresh A/B testing framework instance."""
    return ABTestingFramework()


@pytest.mark.asyncio
async def test_create_ab_test(framework):
    """Test creating an A/B test."""
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.2
    )
    
    assert result["status"] == "success"
    assert "test_id" in result
    assert result["control_model_id"] == "model_v1"
    assert result["treatment_model_id"] == "model_v2"
    assert result["traffic_split"] == 0.2


@pytest.mark.asyncio
async def test_create_ab_test_invalid_split(framework):
    """Test creating A/B test with invalid traffic split."""
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        await framework.create_ab_test(
            control_model_id="model_v1",
            treatment_model_id="model_v2",
            traffic_split=1.5
        )


@pytest.mark.asyncio
async def test_assign_variant(framework):
    """Test assigning variant to user."""
    # Create test
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Assign variant
    assignment = await framework.assign_variant(test_id)
    
    assert assignment["status"] == "success"
    assert assignment["variant"] in ["control", "treatment"]
    assert assignment["model_id"] in ["model_v1", "model_v2"]


@pytest.mark.asyncio
async def test_assign_variant_consistent(framework):
    """Test consistent variant assignment for same user."""
    # Create test
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Assign variant multiple times for same user
    user_id = "user_123"
    assignment1 = await framework.assign_variant(test_id, user_id=user_id)
    assignment2 = await framework.assign_variant(test_id, user_id=user_id)
    
    # Should get same variant
    assert assignment1["variant"] == assignment2["variant"]


@pytest.mark.asyncio
async def test_record_prediction(framework):
    """Test recording prediction results."""
    # Create test
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Record prediction
    record_result = await framework.record_prediction(
        test_id=test_id,
        variant=ModelVariant.TREATMENT,
        prediction=True,
        ground_truth=True
    )
    
    assert record_result["status"] == "success"
    assert record_result["variant"] == "treatment"


@pytest.mark.asyncio
async def test_get_test_results(framework):
    """Test getting A/B test results."""
    # Create test
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Record some predictions
    # Control: 8/10 correct
    for i in range(10):
        await framework.record_prediction(
            test_id=test_id,
            variant=ModelVariant.CONTROL,
            prediction=True,
            ground_truth=(i < 8)
        )
    
    # Treatment: 9/10 correct
    for i in range(10):
        await framework.record_prediction(
            test_id=test_id,
            variant=ModelVariant.TREATMENT,
            prediction=True,
            ground_truth=(i < 9)
        )
    
    # Get results
    results = await framework.get_test_results(test_id)
    
    assert results["status"] == "success"
    assert results["control_metrics"]["accuracy"] == 0.8
    assert results["treatment_metrics"]["accuracy"] == 0.9
    assert results["winner"] == "treatment"


@pytest.mark.asyncio
async def test_complete_test(framework):
    """Test completing an A/B test."""
    # Create test
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Record some predictions
    await framework.record_prediction(
        test_id=test_id,
        variant=ModelVariant.TREATMENT,
        prediction=True,
        ground_truth=True
    )
    
    # Complete test
    complete_result = await framework.complete_test(test_id, deploy_winner=True)
    
    assert complete_result["status"] == "success"
    assert "winner" in complete_result
    assert complete_result["deployed"] is True


@pytest.mark.asyncio
async def test_cancel_test(framework):
    """Test cancelling an A/B test."""
    # Create test
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Cancel test
    cancel_result = await framework.cancel_test(test_id)
    
    assert cancel_result["status"] == "success"
    
    # Verify test is no longer active
    active_tests = await framework.list_active_tests()
    assert not any(t["test_id"] == test_id for t in active_tests)


@pytest.mark.asyncio
async def test_list_active_tests(framework):
    """Test listing active A/B tests."""
    # Create multiple tests
    await framework.create_ab_test("model_v1", "model_v2", 0.2)
    await framework.create_ab_test("model_v2", "model_v3", 0.3)
    
    active_tests = await framework.list_active_tests()
    
    assert len(active_tests) == 2
    assert all("test_id" in t for t in active_tests)


@pytest.mark.asyncio
async def test_get_framework_stats(framework):
    """Test getting framework statistics."""
    # Create and complete some tests
    result1 = await framework.create_ab_test("model_v1", "model_v2", 0.2)
    result2 = await framework.create_ab_test("model_v2", "model_v3", 0.3)
    
    await framework.complete_test(result1["test_id"])
    
    stats = await framework.get_framework_stats()
    
    assert stats["active_tests"] == 1
    assert stats["completed_tests"] == 1
    assert stats["total_tests"] == 2


@pytest.mark.asyncio
async def test_traffic_split_distribution(framework):
    """Test that traffic split is approximately correct."""
    # Create test with 30% treatment
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.3
    )
    test_id = result["test_id"]
    
    # Assign many users
    treatment_count = 0
    total_assignments = 1000
    
    for i in range(total_assignments):
        assignment = await framework.assign_variant(test_id, user_id=f"user_{i}")
        if assignment["variant"] == "treatment":
            treatment_count += 1
    
    # Check if approximately 30% got treatment (allow 5% margin)
    treatment_ratio = treatment_count / total_assignments
    assert 0.25 <= treatment_ratio <= 0.35


@pytest.mark.asyncio
async def test_false_positive_tracking(framework):
    """Test tracking false positives in A/B test."""
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Record false positive
    await framework.record_prediction(
        test_id=test_id,
        variant=ModelVariant.CONTROL,
        prediction=True,  # Predicted phishing
        ground_truth=False  # Actually legitimate
    )
    
    results = await framework.get_test_results(test_id)
    assert results["control_metrics"]["false_positives"] == 1


@pytest.mark.asyncio
async def test_false_negative_tracking(framework):
    """Test tracking false negatives in A/B test."""
    result = await framework.create_ab_test(
        control_model_id="model_v1",
        treatment_model_id="model_v2",
        traffic_split=0.5
    )
    test_id = result["test_id"]
    
    # Record false negative
    await framework.record_prediction(
        test_id=test_id,
        variant=ModelVariant.TREATMENT,
        prediction=False,  # Predicted legitimate
        ground_truth=True  # Actually phishing
    )
    
    results = await framework.get_test_results(test_id)
    assert results["treatment_metrics"]["false_negatives"] == 1
