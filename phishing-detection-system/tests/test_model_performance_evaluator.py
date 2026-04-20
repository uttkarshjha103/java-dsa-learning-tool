"""Tests for model performance evaluator."""

import pytest

from app.services.model_performance_evaluator import ModelPerformanceEvaluator


@pytest.fixture
def evaluator():
    """Create a fresh evaluator instance."""
    return ModelPerformanceEvaluator()


@pytest.fixture
def sample_predictions():
    """Create sample predictions and ground truth."""
    # 80% accuracy scenario
    predictions = [True] * 8 + [False] * 2 + [True] * 2 + [False] * 8
    ground_truth = [True] * 10 + [False] * 10
    return predictions, ground_truth


@pytest.mark.asyncio
async def test_evaluate_model(evaluator, sample_predictions):
    """Test model evaluation."""
    predictions, ground_truth = sample_predictions
    
    result = await evaluator.evaluate_model(
        model_id="model_v1",
        model_type="nlp",
        predictions=predictions,
        ground_truth=ground_truth
    )
    
    assert result["model_id"] == "model_v1"
    assert result["model_type"] == "nlp"
    assert "metrics" in result
    assert "accuracy" in result["metrics"]
    assert "precision" in result["metrics"]
    assert "recall" in result["metrics"]
    assert "f1_score" in result["metrics"]
    assert "confusion_matrix" in result
    assert result["sample_size"] == 20


@pytest.mark.asyncio
async def test_evaluate_model_perfect_accuracy(evaluator):
    """Test evaluation with perfect accuracy."""
    predictions = [True] * 10 + [False] * 10
    ground_truth = [True] * 10 + [False] * 10
    
    result = await evaluator.evaluate_model(
        model_id="perfect_model",
        model_type="nlp",
        predictions=predictions,
        ground_truth=ground_truth
    )
    
    assert result["metrics"]["accuracy"] == 1.0
    assert result["metrics"]["precision"] == 1.0
    assert result["metrics"]["recall"] == 1.0
    assert result["metrics"]["f1_score"] == 1.0


@pytest.mark.asyncio
async def test_evaluate_model_empty_predictions(evaluator):
    """Test evaluation with empty predictions."""
    with pytest.raises(ValueError, match="empty predictions"):
        await evaluator.evaluate_model(
            model_id="model_v1",
            model_type="nlp",
            predictions=[],
            ground_truth=[]
        )


@pytest.mark.asyncio
async def test_evaluate_model_mismatched_lengths(evaluator):
    """Test evaluation with mismatched prediction/truth lengths."""
    with pytest.raises(ValueError, match="same length"):
        await evaluator.evaluate_model(
            model_id="model_v1",
            model_type="nlp",
            predictions=[True, False],
            ground_truth=[True]
        )


@pytest.mark.asyncio
async def test_set_baseline(evaluator):
    """Test setting baseline metrics."""
    baseline = {
        "accuracy": 0.85,
        "precision": 0.83,
        "recall": 0.82,
        "f1_score": 0.825
    }
    
    result = await evaluator.set_baseline(baseline)
    assert result["status"] == "success"


@pytest.mark.asyncio
async def test_compare_with_baseline(evaluator):
    """Test comparing metrics with baseline."""
    # Set baseline
    baseline = {
        "accuracy": 0.85,
        "precision": 0.83,
        "recall": 0.82,
        "f1_score": 0.825
    }
    await evaluator.set_baseline(baseline)
    
    # Compare with improved metrics
    current = {
        "accuracy": 0.90,
        "precision": 0.88,
        "recall": 0.87,
        "f1_score": 0.875
    }
    
    result = await evaluator.compare_with_baseline(current)
    
    assert result["status"] == "success"
    assert result["improved"] is True
    assert result["recommendation"] == "Deploy new model"
    assert "improvements" in result


@pytest.mark.asyncio
async def test_compare_with_baseline_no_improvement(evaluator):
    """Test comparison when model doesn't improve."""
    baseline = {
        "accuracy": 0.90,
        "precision": 0.88,
        "recall": 0.87,
        "f1_score": 0.875
    }
    await evaluator.set_baseline(baseline)
    
    # Worse metrics
    current = {
        "accuracy": 0.85,
        "precision": 0.83,
        "recall": 0.82,
        "f1_score": 0.825
    }
    
    result = await evaluator.compare_with_baseline(current)
    
    assert result["status"] == "success"
    assert result["improved"] is False
    assert result["recommendation"] == "Keep current model"


@pytest.mark.asyncio
async def test_compare_with_baseline_no_baseline(evaluator):
    """Test comparison without baseline set."""
    current = {
        "accuracy": 0.90,
        "precision": 0.88,
        "recall": 0.87,
        "f1_score": 0.875
    }
    
    result = await evaluator.compare_with_baseline(current)
    assert result["status"] == "no_baseline"


@pytest.mark.asyncio
async def test_detect_model_drift(evaluator):
    """Test model drift detection."""
    # Add multiple evaluations with drift
    predictions1 = [True] * 9 + [False] * 1 + [False] * 10
    ground_truth = [True] * 10 + [False] * 10
    
    await evaluator.evaluate_model("model_v1", "nlp", predictions1, ground_truth)
    
    # Worse performance (drift)
    predictions2 = [True] * 7 + [False] * 3 + [True] * 3 + [False] * 7
    await evaluator.evaluate_model("model_v2", "nlp", predictions2, ground_truth)
    
    result = await evaluator.detect_model_drift(drift_threshold=0.05)
    
    assert result["status"] == "success"
    assert "drift_detected" in result
    assert "drift_details" in result


@pytest.mark.asyncio
async def test_detect_model_drift_insufficient_data(evaluator):
    """Test drift detection with insufficient data."""
    result = await evaluator.detect_model_drift()
    assert result["status"] == "insufficient_data"


@pytest.mark.asyncio
async def test_get_performance_trend(evaluator):
    """Test getting performance trend."""
    # Add multiple evaluations
    predictions = [True] * 8 + [False] * 2 + [False] * 10
    ground_truth = [True] * 10 + [False] * 10
    
    for i in range(3):
        await evaluator.evaluate_model(
            f"model_v{i}",
            "nlp",
            predictions,
            ground_truth
        )
    
    result = await evaluator.get_performance_trend(metric="f1_score")
    
    assert result["status"] == "success"
    assert "trend_data" in result
    assert "statistics" in result
    assert len(result["trend_data"]) == 3


@pytest.mark.asyncio
async def test_get_performance_trend_no_data(evaluator):
    """Test getting trend with no data."""
    result = await evaluator.get_performance_trend()
    assert result["status"] == "no_data"


@pytest.mark.asyncio
async def test_get_evaluation_history(evaluator, sample_predictions):
    """Test getting evaluation history."""
    predictions, ground_truth = sample_predictions
    
    # Add evaluations
    await evaluator.evaluate_model("model_v1", "nlp", predictions, ground_truth)
    await evaluator.evaluate_model("model_v2", "visual", predictions, ground_truth)
    
    history = await evaluator.get_evaluation_history()
    assert len(history) == 2


@pytest.mark.asyncio
async def test_get_evaluation_history_filtered(evaluator, sample_predictions):
    """Test getting filtered evaluation history."""
    predictions, ground_truth = sample_predictions
    
    # Add evaluations
    await evaluator.evaluate_model("model_v1", "nlp", predictions, ground_truth)
    await evaluator.evaluate_model("model_v1", "nlp", predictions, ground_truth)
    await evaluator.evaluate_model("model_v2", "visual", predictions, ground_truth)
    
    history = await evaluator.get_evaluation_history(model_id="model_v1")
    assert len(history) == 2
    assert all(e["model_id"] == "model_v1" for e in history)


@pytest.mark.asyncio
async def test_calculate_aggregate_metrics(evaluator, sample_predictions):
    """Test calculating aggregate metrics."""
    predictions, ground_truth = sample_predictions
    
    # Add multiple evaluations
    for i in range(3):
        await evaluator.evaluate_model(
            f"model_v{i}",
            "nlp",
            predictions,
            ground_truth
        )
    
    result = await evaluator.calculate_aggregate_metrics()
    
    assert result["status"] == "success"
    assert result["evaluations_count"] == 3
    assert "aggregate_metrics" in result
    assert "accuracy" in result["aggregate_metrics"]


@pytest.mark.asyncio
async def test_calculate_aggregate_metrics_no_data(evaluator):
    """Test aggregate metrics with no data."""
    result = await evaluator.calculate_aggregate_metrics()
    assert result["status"] == "no_data"
