"""Tests for training data preparation pipeline."""

import pytest
from datetime import datetime

from app.models.feedback import UserFeedback
from app.services.training_data_pipeline import TrainingDataPipeline


@pytest.fixture
def pipeline():
    """Create a fresh training data pipeline instance."""
    return TrainingDataPipeline()


@pytest.fixture
def sample_feedbacks():
    """Create sample feedback data."""
    feedbacks = []
    
    # Add phishing samples
    for i in range(5):
        feedbacks.append(UserFeedback(
            scan_id=f"phishing_scan_{i}",
            user_verdict=True,
            confidence=0.9,
            reason="Suspicious pattern detected",
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        ))
    
    # Add legitimate samples
    for i in range(5):
        feedbacks.append(UserFeedback(
            scan_id=f"legitimate_scan_{i}",
            user_verdict=False,
            confidence=0.85,
            reason="Verified legitimate",
            user_id=f"user_{i+5}",
            timestamp=datetime.utcnow()
        ))
    
    return feedbacks


@pytest.mark.asyncio
async def test_prepare_training_data(pipeline, sample_feedbacks):
    """Test preparing training data from feedback."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    
    assert result["status"] == "success"
    assert "dataset_id" in result
    assert result["total_samples"] == 10
    assert result["phishing_samples"] == 5
    assert result["legitimate_samples"] == 5


@pytest.mark.asyncio
async def test_prepare_training_data_with_confidence_filter(pipeline, sample_feedbacks):
    """Test preparing training data with confidence threshold."""
    # Add low confidence samples
    low_conf_feedback = UserFeedback(
        scan_id="low_conf_scan",
        user_verdict=True,
        confidence=0.5,
        user_id="user_low",
        timestamp=datetime.utcnow()
    )
    sample_feedbacks.append(low_conf_feedback)
    
    result = await pipeline.prepare_training_data(
        sample_feedbacks, 
        min_confidence=0.7
    )
    
    assert result["status"] == "success"
    # Low confidence sample should be filtered out
    assert result["total_samples"] == 10


@pytest.mark.asyncio
async def test_prepare_training_data_no_samples(pipeline):
    """Test preparing training data with no valid samples."""
    # All low confidence
    feedbacks = [
        UserFeedback(
            scan_id=f"scan_{i}",
            user_verdict=True,
            confidence=0.5,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        for i in range(3)
    ]
    
    result = await pipeline.prepare_training_data(feedbacks, min_confidence=0.8)
    
    assert result["status"] == "error"
    assert result["dataset_id"] is None


@pytest.mark.asyncio
async def test_balance_dataset_equal(pipeline):
    """Test dataset balancing with equal classes."""
    phishing = [
        UserFeedback(
            scan_id=f"p_{i}",
            user_verdict=True,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        for i in range(5)
    ]
    
    legitimate = [
        UserFeedback(
            scan_id=f"l_{i}",
            user_verdict=False,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        for i in range(5)
    ]
    
    balanced = pipeline._balance_dataset(phishing, legitimate)
    assert len(balanced) == 10


@pytest.mark.asyncio
async def test_balance_dataset_imbalanced(pipeline):
    """Test dataset balancing with imbalanced classes."""
    phishing = [
        UserFeedback(
            scan_id=f"p_{i}",
            user_verdict=True,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        for i in range(10)
    ]
    
    legitimate = [
        UserFeedback(
            scan_id=f"l_{i}",
            user_verdict=False,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        )
        for i in range(3)
    ]
    
    balanced = pipeline._balance_dataset(phishing, legitimate)
    # Should balance to smaller class
    assert len(balanced) == 6  # 3 phishing + 3 legitimate


@pytest.mark.asyncio
async def test_get_dataset(pipeline, sample_feedbacks):
    """Test retrieving prepared dataset."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    dataset_id = result["dataset_id"]
    
    dataset = await pipeline.get_dataset(dataset_id)
    assert dataset is not None
    assert dataset["dataset_id"] == dataset_id
    assert "samples" in dataset


@pytest.mark.asyncio
async def test_export_dataset_json(pipeline, sample_feedbacks):
    """Test exporting dataset as JSON."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    dataset_id = result["dataset_id"]
    
    export = await pipeline.export_dataset(dataset_id, format="json")
    assert export["status"] == "success"
    assert export["format"] == "json"
    assert "data" in export


@pytest.mark.asyncio
async def test_export_dataset_csv(pipeline, sample_feedbacks):
    """Test exporting dataset as CSV."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    dataset_id = result["dataset_id"]
    
    export = await pipeline.export_dataset(dataset_id, format="csv")
    assert export["status"] == "success"
    assert export["format"] == "csv"
    assert "scan_id,label,confidence" in export["data"]


@pytest.mark.asyncio
async def test_split_dataset(pipeline, sample_feedbacks):
    """Test splitting dataset into train/val/test."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    dataset_id = result["dataset_id"]
    
    split = await pipeline.split_dataset(
        dataset_id,
        train_ratio=0.7,
        val_ratio=0.2,
        test_ratio=0.1
    )
    
    assert split["status"] == "success"
    assert split["train_samples"] == 7
    assert split["val_samples"] == 2
    assert split["test_samples"] == 1


@pytest.mark.asyncio
async def test_split_dataset_invalid_ratios(pipeline, sample_feedbacks):
    """Test splitting dataset with invalid ratios."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    dataset_id = result["dataset_id"]
    
    split = await pipeline.split_dataset(
        dataset_id,
        train_ratio=0.5,
        val_ratio=0.3,
        test_ratio=0.3  # Sum > 1.0
    )
    
    assert split["status"] == "error"


@pytest.mark.asyncio
async def test_get_dataset_stats(pipeline, sample_feedbacks):
    """Test getting dataset statistics."""
    result = await pipeline.prepare_training_data(sample_feedbacks)
    dataset_id = result["dataset_id"]
    
    stats = await pipeline.get_dataset_stats(dataset_id)
    
    assert stats["status"] == "success"
    assert stats["total_samples"] == 10
    assert stats["phishing_samples"] == 5
    assert stats["legitimate_samples"] == 5
    assert stats["class_balance"] == 0.5
    assert "average_confidence" in stats


@pytest.mark.asyncio
async def test_list_datasets(pipeline):
    """Test listing all datasets."""
    # Create multiple balanced datasets
    feedbacks1 = []
    for i in range(3):
        feedbacks1.append(UserFeedback(
            scan_id=f"p1_{i}",
            user_verdict=True,
            confidence=0.9,
            user_id=f"user_{i}",
            timestamp=datetime.utcnow()
        ))
        feedbacks1.append(UserFeedback(
            scan_id=f"l1_{i}",
            user_verdict=False,
            confidence=0.9,
            user_id=f"user_{i+10}",
            timestamp=datetime.utcnow()
        ))
    
    feedbacks2 = []
    for i in range(3):
        feedbacks2.append(UserFeedback(
            scan_id=f"p2_{i}",
            user_verdict=True,
            confidence=0.9,
            user_id=f"user_{i+20}",
            timestamp=datetime.utcnow()
        ))
        feedbacks2.append(UserFeedback(
            scan_id=f"l2_{i}",
            user_verdict=False,
            confidence=0.9,
            user_id=f"user_{i+30}",
            timestamp=datetime.utcnow()
        ))
    
    await pipeline.prepare_training_data(feedbacks1)
    await pipeline.prepare_training_data(feedbacks2)
    
    datasets = await pipeline.list_datasets()
    assert len(datasets) == 2
    assert all("dataset_id" in d for d in datasets)
    assert all("total_samples" in d for d in datasets)
