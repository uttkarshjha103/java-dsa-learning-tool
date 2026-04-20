"""Model versioning and rollback mechanism."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4


class ModelStatus(str, Enum):
    """Model deployment status."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"
    ROLLED_BACK = "rolled_back"


class ModelVersion:
    """Model version representation."""
    
    def __init__(
        self,
        version_id: str,
        model_type: str,
        version_number: str,
        created_at: datetime
    ):
        self.version_id = version_id
        self.model_type = model_type
        self.version_number = version_number
        self.created_at = created_at
        self.status = ModelStatus.DEVELOPMENT
        self.deployed_at: Optional[datetime] = None
        self.archived_at: Optional[datetime] = None
        
        # Metadata
        self.metrics: Optional[Dict] = None
        self.training_dataset_id: Optional[str] = None
        self.description: Optional[str] = None
        self.tags: List[str] = []


class ModelVersioning:
    """Service for model versioning and rollback."""

    def __init__(self):
        """Initialize model versioning service."""
        self._versions: Dict[str, ModelVersion] = {}
        self._production_models: Dict[str, str] = {}  # model_type -> version_id
        self._version_history: List[Dict] = []

    async def create_version(
        self,
        model_type: str,
        version_number: Optional[str] = None,
        metrics: Optional[Dict] = None,
        training_dataset_id: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict:
        """Create a new model version.
        
        Args:
            model_type: Type of model (nlp, visual, combined)
            version_number: Version number (auto-generated if None)
            metrics: Model performance metrics
            training_dataset_id: Dataset used for training
            description: Version description
            
        Returns:
            Created version information
        """
        # Generate version number if not provided
        if version_number is None:
            existing_versions = [
                v for v in self._versions.values()
                if v.model_type == model_type
            ]
            version_number = f"v{len(existing_versions) + 1}.0.0"
        
        version_id = str(uuid4())
        
        version = ModelVersion(
            version_id=version_id,
            model_type=model_type,
            version_number=version_number,
            created_at=datetime.utcnow()
        )
        
        version.metrics = metrics
        version.training_dataset_id = training_dataset_id
        version.description = description
        
        self._versions[version_id] = version
        
        return {
            "status": "success",
            "version_id": version_id,
            "model_type": model_type,
            "version_number": version_number,
            "created_at": version.created_at.isoformat()
        }

    async def deploy_version(
        self,
        version_id: str,
        environment: ModelStatus = ModelStatus.PRODUCTION
    ) -> Dict:
        """Deploy a model version to an environment.
        
        Args:
            version_id: Version identifier
            environment: Target environment
            
        Returns:
            Deployment result
        """
        version = self._versions.get(version_id)
        if not version:
            return {
                "status": "error",
                "message": f"Version {version_id} not found"
            }
        
        # Archive current production version if deploying to production
        if environment == ModelStatus.PRODUCTION:
            current_prod = self._production_models.get(version.model_type)
            if current_prod and current_prod != version_id:
                await self._archive_version(current_prod)
            
            self._production_models[version.model_type] = version_id
        
        # Update version status
        old_status = version.status
        version.status = environment
        version.deployed_at = datetime.utcnow()
        
        # Record in history
        self._version_history.append({
            "action": "deploy",
            "version_id": version_id,
            "model_type": version.model_type,
            "version_number": version.version_number,
            "from_status": old_status.value,
            "to_status": environment.value,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return {
            "status": "success",
            "message": f"Version {version.version_number} deployed to {environment.value}",
            "version_id": version_id,
            "environment": environment.value
        }

    async def rollback_to_version(
        self,
        model_type: str,
        version_id: str
    ) -> Dict:
        """Rollback to a previous model version.
        
        Args:
            model_type: Type of model
            version_id: Version to rollback to
            
        Returns:
            Rollback result
        """
        version = self._versions.get(version_id)
        if not version:
            return {
                "status": "error",
                "message": f"Version {version_id} not found"
            }
        
        if version.model_type != model_type:
            return {
                "status": "error",
                "message": f"Version is for {version.model_type}, not {model_type}"
            }
        
        # Get current production version
        current_prod_id = self._production_models.get(model_type)
        current_prod = self._versions.get(current_prod_id) if current_prod_id else None
        
        # Mark current as rolled back
        if current_prod:
            current_prod.status = ModelStatus.ROLLED_BACK
        
        # Deploy the rollback version
        version.status = ModelStatus.PRODUCTION
        version.deployed_at = datetime.utcnow()
        self._production_models[model_type] = version_id
        
        # Record in history
        self._version_history.append({
            "action": "rollback",
            "version_id": version_id,
            "model_type": model_type,
            "version_number": version.version_number,
            "from_version": current_prod.version_number if current_prod else None,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return {
            "status": "success",
            "message": f"Rolled back to version {version.version_number}",
            "version_id": version_id,
            "version_number": version.version_number,
            "previous_version": current_prod.version_number if current_prod else None
        }

    async def _archive_version(self, version_id: str) -> None:
        """Archive a model version.
        
        Args:
            version_id: Version to archive
        """
        version = self._versions.get(version_id)
        if version:
            version.status = ModelStatus.ARCHIVED
            version.archived_at = datetime.utcnow()

    async def get_version(self, version_id: str) -> Optional[Dict]:
        """Get version details.
        
        Args:
            version_id: Version identifier
            
        Returns:
            Version details if found
        """
        version = self._versions.get(version_id)
        if not version:
            return None
        
        return {
            "version_id": version.version_id,
            "model_type": version.model_type,
            "version_number": version.version_number,
            "status": version.status.value,
            "created_at": version.created_at.isoformat(),
            "deployed_at": version.deployed_at.isoformat() if version.deployed_at else None,
            "metrics": version.metrics,
            "training_dataset_id": version.training_dataset_id,
            "description": version.description,
            "tags": version.tags
        }

    async def list_versions(
        self,
        model_type: Optional[str] = None,
        status: Optional[ModelStatus] = None
    ) -> List[Dict]:
        """List model versions.
        
        Args:
            model_type: Filter by model type
            status: Filter by status
            
        Returns:
            List of versions
        """
        versions = list(self._versions.values())
        
        # Apply filters
        if model_type:
            versions = [v for v in versions if v.model_type == model_type]
        
        if status:
            versions = [v for v in versions if v.status == status]
        
        # Sort by created_at descending
        versions.sort(key=lambda v: v.created_at, reverse=True)
        
        return [
            {
                "version_id": v.version_id,
                "model_type": v.model_type,
                "version_number": v.version_number,
                "status": v.status.value,
                "created_at": v.created_at.isoformat()
            }
            for v in versions
        ]

    async def get_production_version(self, model_type: str) -> Optional[Dict]:
        """Get current production version for a model type.
        
        Args:
            model_type: Type of model
            
        Returns:
            Production version details if exists
        """
        version_id = self._production_models.get(model_type)
        if not version_id:
            return None
        
        return await self.get_version(version_id)

    async def compare_versions(
        self,
        version_id_1: str,
        version_id_2: str
    ) -> Dict:
        """Compare two model versions.
        
        Args:
            version_id_1: First version ID
            version_id_2: Second version ID
            
        Returns:
            Comparison results
        """
        v1 = self._versions.get(version_id_1)
        v2 = self._versions.get(version_id_2)
        
        if not v1 or not v2:
            return {
                "status": "error",
                "message": "One or both versions not found"
            }
        
        # Compare metrics if available
        metric_comparison = {}
        if v1.metrics and v2.metrics:
            for metric in ["accuracy", "precision", "recall", "f1_score"]:
                val1 = v1.metrics.get(metric, 0.0)
                val2 = v2.metrics.get(metric, 0.0)
                metric_comparison[metric] = {
                    f"{v1.version_number}": val1,
                    f"{v2.version_number}": val2,
                    "difference": round(val2 - val1, 4)
                }
        
        return {
            "status": "success",
            "version_1": {
                "version_id": v1.version_id,
                "version_number": v1.version_number,
                "status": v1.status.value
            },
            "version_2": {
                "version_id": v2.version_id,
                "version_number": v2.version_number,
                "status": v2.status.value
            },
            "metric_comparison": metric_comparison
        }

    async def get_version_history(self, limit: int = 50) -> List[Dict]:
        """Get version deployment history.
        
        Args:
            limit: Maximum number of history entries
            
        Returns:
            Version history
        """
        return self._version_history[-limit:]

    async def tag_version(self, version_id: str, tag: str) -> Dict:
        """Add a tag to a version.
        
        Args:
            version_id: Version identifier
            tag: Tag to add
            
        Returns:
            Result
        """
        version = self._versions.get(version_id)
        if not version:
            return {
                "status": "error",
                "message": f"Version {version_id} not found"
            }
        
        if tag not in version.tags:
            version.tags.append(tag)
        
        return {
            "status": "success",
            "message": f"Tag '{tag}' added to version {version.version_number}"
        }


# Global instance
model_versioning = ModelVersioning()
