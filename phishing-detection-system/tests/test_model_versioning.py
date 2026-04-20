"""Tests for model versioning and rollback."""

import pytest

from app.services.model_versioning import ModelVersioning, ModelStatus


@pytest.fixture
def versioning():
    """Create a fresh versioning service instance."""
    return ModelVersioning()


@pytest.mark.asyncio
async def test_create_version(versioning):
    """Test creating a model version."""
    result = await versioning.create_version(
        model_type="nlp",
        metrics={"accuracy": 0.95, "f1_score": 0.93},
        description="Initial NLP model"
    )
    
    assert result["status"] == "success"
    assert "version_id" in result
    assert result["model_type"] == "nlp"
    assert result["version_number"] == "v1.0.0"


@pytest.mark.asyncio
async def test_create_version_auto_increment(versioning):
    """Test auto-incrementing version numbers."""
    # Create first version
    await versioning.create_version(model_type="nlp")
    
    # Create second version
    result = await versioning.create_version(model_type="nlp")
    
    assert result["version_number"] == "v2.0.0"


@pytest.mark.asyncio
async def test_deploy_version(versioning):
    """Test deploying a version."""
    # Create version
    create_result = await versioning.create_version(model_type="nlp")
    version_id = create_result["version_id"]
    
    # Deploy to production
    deploy_result = await versioning.deploy_version(
        version_id,
        environment=ModelStatus.PRODUCTION
    )
    
    assert deploy_result["status"] == "success"
    assert deploy_result["environment"] == "production"


@pytest.mark.asyncio
async def test_get_production_version(versioning):
    """Test getting current production version."""
    # Create and deploy version
    create_result = await versioning.create_version(model_type="nlp")
    version_id = create_result["version_id"]
    await versioning.deploy_version(version_id, ModelStatus.PRODUCTION)
    
    # Get production version
    prod_version = await versioning.get_production_version("nlp")
    
    assert prod_version is not None
    assert prod_version["version_id"] == version_id
    assert prod_version["status"] == "production"


@pytest.mark.asyncio
async def test_rollback_to_version(versioning):
    """Test rolling back to a previous version."""
    # Create and deploy v1
    v1_result = await versioning.create_version(model_type="nlp")
    v1_id = v1_result["version_id"]
    await versioning.deploy_version(v1_id, ModelStatus.PRODUCTION)
    
    # Create and deploy v2
    v2_result = await versioning.create_version(model_type="nlp")
    v2_id = v2_result["version_id"]
    await versioning.deploy_version(v2_id, ModelStatus.PRODUCTION)
    
    # Rollback to v1
    rollback_result = await versioning.rollback_to_version("nlp", v1_id)
    
    assert rollback_result["status"] == "success"
    assert rollback_result["version_id"] == v1_id
    
    # Verify v1 is now production
    prod_version = await versioning.get_production_version("nlp")
    assert prod_version["version_id"] == v1_id


@pytest.mark.asyncio
async def test_rollback_wrong_model_type(versioning):
    """Test rollback with wrong model type."""
    # Create NLP version
    result = await versioning.create_version(model_type="nlp")
    version_id = result["version_id"]
    
    # Try to rollback visual model to NLP version
    rollback_result = await versioning.rollback_to_version("visual", version_id)
    
    assert rollback_result["status"] == "error"


@pytest.mark.asyncio
async def test_get_version(versioning):
    """Test getting version details."""
    # Create version with metrics
    metrics = {"accuracy": 0.95, "precision": 0.93}
    create_result = await versioning.create_version(
        model_type="nlp",
        metrics=metrics,
        description="Test version"
    )
    version_id = create_result["version_id"]
    
    # Get version
    version = await versioning.get_version(version_id)
    
    assert version is not None
    assert version["version_id"] == version_id
    assert version["metrics"] == metrics
    assert version["description"] == "Test version"


@pytest.mark.asyncio
async def test_list_versions(versioning):
    """Test listing versions."""
    # Create multiple versions
    await versioning.create_version(model_type="nlp")
    await versioning.create_version(model_type="nlp")
    await versioning.create_version(model_type="visual")
    
    # List all versions
    all_versions = await versioning.list_versions()
    assert len(all_versions) == 3
    
    # List NLP versions only
    nlp_versions = await versioning.list_versions(model_type="nlp")
    assert len(nlp_versions) == 2
    assert all(v["model_type"] == "nlp" for v in nlp_versions)


@pytest.mark.asyncio
async def test_list_versions_by_status(versioning):
    """Test listing versions filtered by status."""
    # Create and deploy versions
    v1_result = await versioning.create_version(model_type="nlp")
    await versioning.deploy_version(v1_result["version_id"], ModelStatus.PRODUCTION)
    
    v2_result = await versioning.create_version(model_type="nlp")
    # v2 stays in development
    
    # List production versions
    prod_versions = await versioning.list_versions(status=ModelStatus.PRODUCTION)
    assert len(prod_versions) == 1
    assert prod_versions[0]["status"] == "production"


@pytest.mark.asyncio
async def test_compare_versions(versioning):
    """Test comparing two versions."""
    # Create two versions with different metrics
    v1_result = await versioning.create_version(
        model_type="nlp",
        metrics={"accuracy": 0.90, "f1_score": 0.88}
    )
    v1_id = v1_result["version_id"]
    
    v2_result = await versioning.create_version(
        model_type="nlp",
        metrics={"accuracy": 0.95, "f1_score": 0.93}
    )
    v2_id = v2_result["version_id"]
    
    # Compare versions
    comparison = await versioning.compare_versions(v1_id, v2_id)
    
    assert comparison["status"] == "success"
    assert "metric_comparison" in comparison
    assert comparison["metric_comparison"]["accuracy"]["difference"] == 0.05


@pytest.mark.asyncio
async def test_get_version_history(versioning):
    """Test getting version history."""
    # Create and deploy version
    result = await versioning.create_version(model_type="nlp")
    version_id = result["version_id"]
    await versioning.deploy_version(version_id, ModelStatus.PRODUCTION)
    
    # Get history
    history = await versioning.get_version_history()
    
    assert len(history) > 0
    assert history[0]["action"] == "deploy"
    assert history[0]["version_id"] == version_id


@pytest.mark.asyncio
async def test_tag_version(versioning):
    """Test tagging a version."""
    # Create version
    result = await versioning.create_version(model_type="nlp")
    version_id = result["version_id"]
    
    # Add tag
    tag_result = await versioning.tag_version(version_id, "stable")
    
    assert tag_result["status"] == "success"
    
    # Verify tag was added
    version = await versioning.get_version(version_id)
    assert "stable" in version["tags"]


@pytest.mark.asyncio
async def test_archive_on_new_deployment(versioning):
    """Test that old production version is archived on new deployment."""
    # Deploy v1
    v1_result = await versioning.create_version(model_type="nlp")
    v1_id = v1_result["version_id"]
    await versioning.deploy_version(v1_id, ModelStatus.PRODUCTION)
    
    # Deploy v2 (should archive v1)
    v2_result = await versioning.create_version(model_type="nlp")
    v2_id = v2_result["version_id"]
    await versioning.deploy_version(v2_id, ModelStatus.PRODUCTION)
    
    # Check v1 is archived
    v1_details = await versioning.get_version(v1_id)
    assert v1_details["status"] == "archived"


@pytest.mark.asyncio
async def test_version_with_training_dataset(versioning):
    """Test creating version with training dataset reference."""
    result = await versioning.create_version(
        model_type="nlp",
        training_dataset_id="dataset_123"
    )
    version_id = result["version_id"]
    
    version = await versioning.get_version(version_id)
    assert version["training_dataset_id"] == "dataset_123"
