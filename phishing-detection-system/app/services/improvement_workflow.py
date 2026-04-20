"""Feedback-driven model improvement workflow orchestrator."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4

from app.services.feedback_service import feedback_service
from app.services.training_data_pipeline import training_data_pipeline
from app.services.model_retraining_scheduler import (
    model_retraining_scheduler,
    ModelType
)
from app.services.model_performance_evaluator import model_performance_evaluator
from app.services.ab_testing_framework import ab_testing_framework
from app.services.model_versioning import model_versioning, ModelStatus


class WorkflowStage(str, Enum):
    """Improvement workflow stages."""
    FEEDBACK_COLLECTION = "feedback_collection"
    DATA_PREPARATION = "data_preparation"
    MODEL_RETRAINING = "model_retraining"
    PERFORMANCE_EVALUATION = "performance_evaluation"
    AB_TESTING = "ab_testing"
    DEPLOYMENT = "deployment"
    COMPLETED = "completed"
    FAILED = "failed"


class ImprovementWorkflow:
    """Orchestrates the complete feedback-driven improvement workflow."""

    def __init__(self):
        """Initialize improvement workflow."""
        self._workflows: Dict[str, Dict] = {}

    async def start_improvement_workflow(
        self,
        model_type: str = "nlp",
        min_feedback_count: int = 100,
        min_confidence: float = 0.7
    ) -> Dict:
        """Start a complete improvement workflow.
        
        Args:
            model_type: Type of model to improve
            min_feedback_count: Minimum feedback required
            min_confidence: Minimum confidence for training data
            
        Returns:
            Workflow initiation result
        """
        workflow_id = str(uuid4())
        
        workflow = {
            "workflow_id": workflow_id,
            "model_type": model_type,
            "stage": WorkflowStage.FEEDBACK_COLLECTION,
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": None,
            "status": "running",
            "results": {},
            "config": {
                "min_feedback_count": min_feedback_count,
                "min_confidence": min_confidence
            }
        }
        
        self._workflows[workflow_id] = workflow
        
        # Start the workflow
        await self._execute_workflow(workflow_id)
        
        return {
            "status": "success",
            "workflow_id": workflow_id,
            "message": "Improvement workflow started"
        }

    async def _execute_workflow(self, workflow_id: str) -> None:
        """Execute the improvement workflow stages.
        
        Args:
            workflow_id: Workflow identifier
        """
        workflow = self._workflows[workflow_id]
        
        try:
            # Stage 1: Check feedback collection
            feedback_result = await self._stage_feedback_collection(workflow)
            if not feedback_result["success"]:
                workflow["stage"] = WorkflowStage.FAILED
                workflow["status"] = "failed"
                workflow["error"] = feedback_result["message"]
                return
            
            # Stage 2: Prepare training data
            workflow["stage"] = WorkflowStage.DATA_PREPARATION
            data_result = await self._stage_data_preparation(workflow)
            if not data_result["success"]:
                workflow["stage"] = WorkflowStage.FAILED
                workflow["status"] = "failed"
                workflow["error"] = data_result["message"]
                return
            
            # Stage 3: Retrain model
            workflow["stage"] = WorkflowStage.MODEL_RETRAINING
            retrain_result = await self._stage_model_retraining(workflow)
            if not retrain_result["success"]:
                workflow["stage"] = WorkflowStage.FAILED
                workflow["status"] = "failed"
                workflow["error"] = retrain_result["message"]
                return
            
            # Stage 4: Evaluate performance
            workflow["stage"] = WorkflowStage.PERFORMANCE_EVALUATION
            eval_result = await self._stage_performance_evaluation(workflow)
            if not eval_result["success"]:
                workflow["stage"] = WorkflowStage.FAILED
                workflow["status"] = "failed"
                workflow["error"] = eval_result["message"]
                return
            
            # Stage 5: A/B testing
            workflow["stage"] = WorkflowStage.AB_TESTING
            ab_result = await self._stage_ab_testing(workflow)
            workflow["results"]["ab_testing"] = ab_result
            
            # Stage 6: Deployment decision
            workflow["stage"] = WorkflowStage.DEPLOYMENT
            deploy_result = await self._stage_deployment(workflow)
            workflow["results"]["deployment"] = deploy_result
            
            # Complete workflow
            workflow["stage"] = WorkflowStage.COMPLETED
            workflow["status"] = "completed"
            workflow["completed_at"] = datetime.utcnow().isoformat()
            
        except Exception as e:
            workflow["stage"] = WorkflowStage.FAILED
            workflow["status"] = "failed"
            workflow["error"] = str(e)

    async def _stage_feedback_collection(self, workflow: Dict) -> Dict:
        """Stage 1: Validate feedback collection.
        
        Args:
            workflow: Workflow state
            
        Returns:
            Stage result
        """
        stats = await feedback_service.get_feedback_stats()
        min_required = workflow["config"]["min_feedback_count"]
        
        if stats["total_feedback"] < min_required:
            return {
                "success": False,
                "message": f"Insufficient feedback: {stats['total_feedback']}/{min_required}"
            }
        
        workflow["results"]["feedback_stats"] = stats
        return {"success": True}

    async def _stage_data_preparation(self, workflow: Dict) -> Dict:
        """Stage 2: Prepare training data from feedback.
        
        Args:
            workflow: Workflow state
            
        Returns:
            Stage result
        """
        # Get recent feedback
        feedbacks = await feedback_service.get_recent_feedback(limit=1000)
        
        # Prepare training dataset
        min_confidence = workflow["config"]["min_confidence"]
        result = await training_data_pipeline.prepare_training_data(
            feedbacks,
            min_confidence=min_confidence
        )
        
        if result["status"] != "success":
            return {
                "success": False,
                "message": result.get("message", "Data preparation failed")
            }
        
        workflow["results"]["dataset_id"] = result["dataset_id"]
        workflow["results"]["training_samples"] = result["total_samples"]
        
        return {"success": True}

    async def _stage_model_retraining(self, workflow: Dict) -> Dict:
        """Stage 3: Retrain model with new data.
        
        Args:
            workflow: Workflow state
            
        Returns:
            Stage result
        """
        dataset_id = workflow["results"]["dataset_id"]
        model_type_str = workflow["model_type"]
        
        # Map string to ModelType enum
        model_type = ModelType.NLP if model_type_str == "nlp" else ModelType.VISUAL
        
        # Schedule retraining
        result = await model_retraining_scheduler.schedule_retraining(
            model_type=model_type,
            dataset_id=dataset_id,
            delay_seconds=0
        )
        
        if result["status"] != "success":
            return {
                "success": False,
                "message": "Failed to schedule retraining"
            }
        
        workflow["results"]["retraining_job_id"] = result["job_id"]
        
        return {"success": True}

    async def _stage_performance_evaluation(self, workflow: Dict) -> Dict:
        """Stage 4: Evaluate retrained model performance.
        
        Args:
            workflow: Workflow state
            
        Returns:
            Stage result
        """
        # Mock evaluation (in real implementation, would evaluate actual model)
        new_model_id = f"model_{workflow['model_type']}_new"
        
        # Simulate predictions for evaluation
        predictions = [True] * 9 + [False] * 1 + [False] * 10
        ground_truth = [True] * 10 + [False] * 10
        
        evaluation = await model_performance_evaluator.evaluate_model(
            model_id=new_model_id,
            model_type=workflow["model_type"],
            predictions=predictions,
            ground_truth=ground_truth
        )
        
        workflow["results"]["evaluation"] = evaluation
        
        # Compare with baseline if available
        comparison = await model_performance_evaluator.compare_with_baseline(
            evaluation["metrics"]
        )
        workflow["results"]["baseline_comparison"] = comparison
        
        return {"success": True}

    async def _stage_ab_testing(self, workflow: Dict) -> Dict:
        """Stage 5: Set up A/B testing for new model.
        
        Args:
            workflow: Workflow state
            
        Returns:
            Stage result
        """
        current_model_id = f"model_{workflow['model_type']}_current"
        new_model_id = f"model_{workflow['model_type']}_new"
        
        # Create A/B test
        ab_test = await ab_testing_framework.create_ab_test(
            control_model_id=current_model_id,
            treatment_model_id=new_model_id,
            traffic_split=0.1,  # 10% to new model
            test_name=f"workflow_{workflow['workflow_id']}_ab_test"
        )
        
        return {
            "success": True,
            "test_id": ab_test["test_id"]
        }

    async def _stage_deployment(self, workflow: Dict) -> Dict:
        """Stage 6: Make deployment decision.
        
        Args:
            workflow: Workflow state
            
        Returns:
            Stage result
        """
        evaluation = workflow["results"]["evaluation"]
        comparison = workflow["results"].get("baseline_comparison", {})
        
        # Decide whether to deploy based on improvement
        should_deploy = comparison.get("improved", False)
        
        if should_deploy:
            # Create new version
            version_result = await model_versioning.create_version(
                model_type=workflow["model_type"],
                metrics=evaluation["metrics"],
                training_dataset_id=workflow["results"]["dataset_id"],
                description=f"Workflow {workflow['workflow_id']} improvement"
            )
            
            # Deploy to staging first
            await model_versioning.deploy_version(
                version_result["version_id"],
                environment=ModelStatus.STAGING
            )
            
            return {
                "success": True,
                "deployed": True,
                "version_id": version_result["version_id"],
                "environment": "staging",
                "recommendation": "Monitor A/B test results before production deployment"
            }
        else:
            return {
                "success": True,
                "deployed": False,
                "recommendation": "Model did not improve, keeping current version"
            }

    async def get_workflow_status(self, workflow_id: str) -> Optional[Dict]:
        """Get workflow status.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Workflow status if found
        """
        return self._workflows.get(workflow_id)

    async def list_workflows(self, limit: int = 50) -> List[Dict]:
        """List recent workflows.
        
        Args:
            limit: Maximum number to return
            
        Returns:
            List of workflow summaries
        """
        workflows = list(self._workflows.values())
        workflows.sort(
            key=lambda w: w["started_at"],
            reverse=True
        )
        
        return [
            {
                "workflow_id": w["workflow_id"],
                "model_type": w["model_type"],
                "stage": w["stage"],
                "status": w["status"],
                "started_at": w["started_at"]
            }
            for w in workflows[:limit]
        ]

    async def get_workflow_summary(self) -> Dict:
        """Get summary of all workflows.
        
        Returns:
            Workflow summary statistics
        """
        total = len(self._workflows)
        completed = sum(
            1 for w in self._workflows.values()
            if w["status"] == "completed"
        )
        failed = sum(
            1 for w in self._workflows.values()
            if w["status"] == "failed"
        )
        running = sum(
            1 for w in self._workflows.values()
            if w["status"] == "running"
        )
        
        return {
            "total_workflows": total,
            "completed": completed,
            "failed": failed,
            "running": running
        }


# Global instance
improvement_workflow = ImprovementWorkflow()
