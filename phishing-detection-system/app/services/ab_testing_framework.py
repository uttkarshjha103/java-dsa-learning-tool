"""A/B testing framework for model deployment."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4
import random


class ABTestStatus(str, Enum):
    """A/B test status."""
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ModelVariant(str, Enum):
    """Model variant for A/B testing."""
    CONTROL = "control"  # Current production model
    TREATMENT = "treatment"  # New model being tested


class ABTest:
    """A/B test representation."""
    
    def __init__(
        self,
        test_id: str,
        control_model_id: str,
        treatment_model_id: str,
        traffic_split: float,
        start_time: datetime
    ):
        self.test_id = test_id
        self.control_model_id = control_model_id
        self.treatment_model_id = treatment_model_id
        self.traffic_split = traffic_split  # % of traffic to treatment
        self.start_time = start_time
        self.end_time: Optional[datetime] = None
        self.status = ABTestStatus.ACTIVE
        
        # Metrics tracking
        self.control_metrics = {
            "requests": 0,
            "correct_predictions": 0,
            "false_positives": 0,
            "false_negatives": 0
        }
        self.treatment_metrics = {
            "requests": 0,
            "correct_predictions": 0,
            "false_positives": 0,
            "false_negatives": 0
        }


class ABTestingFramework:
    """Framework for A/B testing model deployments."""

    def __init__(self):
        """Initialize A/B testing framework."""
        self._active_tests: Dict[str, ABTest] = {}
        self._completed_tests: List[ABTest] = []

    async def create_ab_test(
        self,
        control_model_id: str,
        treatment_model_id: str,
        traffic_split: float = 0.1,
        test_name: Optional[str] = None
    ) -> Dict:
        """Create a new A/B test.
        
        Args:
            control_model_id: Current production model ID
            treatment_model_id: New model to test
            traffic_split: Percentage of traffic to treatment (0.0-1.0)
            test_name: Optional test name
            
        Returns:
            Created test information
        """
        if not (0.0 <= traffic_split <= 1.0):
            raise ValueError("traffic_split must be between 0.0 and 1.0")
        
        test_id = test_name or f"ab_test_{uuid4().hex[:8]}"
        
        test = ABTest(
            test_id=test_id,
            control_model_id=control_model_id,
            treatment_model_id=treatment_model_id,
            traffic_split=traffic_split,
            start_time=datetime.utcnow()
        )
        
        self._active_tests[test_id] = test
        
        return {
            "status": "success",
            "test_id": test_id,
            "control_model_id": control_model_id,
            "treatment_model_id": treatment_model_id,
            "traffic_split": traffic_split,
            "start_time": test.start_time.isoformat()
        }

    async def assign_variant(
        self,
        test_id: str,
        user_id: Optional[str] = None
    ) -> Dict:
        """Assign a user to a variant (control or treatment).
        
        Args:
            test_id: A/B test identifier
            user_id: User identifier (optional, for consistent assignment)
            
        Returns:
            Assigned variant information
        """
        test = self._active_tests.get(test_id)
        if not test:
            return {
                "status": "error",
                "message": f"Test {test_id} not found or not active"
            }
        
        # Determine variant assignment
        if user_id:
            # Consistent assignment based on user_id hash
            hash_val = hash(user_id) % 100
            variant = (
                ModelVariant.TREATMENT 
                if hash_val < (test.traffic_split * 100)
                else ModelVariant.CONTROL
            )
        else:
            # Random assignment
            variant = (
                ModelVariant.TREATMENT
                if random.random() < test.traffic_split
                else ModelVariant.CONTROL
            )
        
        model_id = (
            test.treatment_model_id 
            if variant == ModelVariant.TREATMENT
            else test.control_model_id
        )
        
        return {
            "status": "success",
            "test_id": test_id,
            "variant": variant.value,
            "model_id": model_id
        }

    async def record_prediction(
        self,
        test_id: str,
        variant: ModelVariant,
        prediction: bool,
        ground_truth: Optional[bool] = None
    ) -> Dict:
        """Record a prediction result for A/B test metrics.
        
        Args:
            test_id: A/B test identifier
            variant: Which variant made the prediction
            prediction: Model prediction
            ground_truth: True label (if available)
            
        Returns:
            Recording confirmation
        """
        test = self._active_tests.get(test_id)
        if not test:
            return {
                "status": "error",
                "message": f"Test {test_id} not found or not active"
            }
        
        # Select metrics dict
        metrics = (
            test.treatment_metrics 
            if variant == ModelVariant.TREATMENT
            else test.control_metrics
        )
        
        # Update metrics
        metrics["requests"] += 1
        
        if ground_truth is not None:
            if prediction == ground_truth:
                metrics["correct_predictions"] += 1
            elif prediction and not ground_truth:
                metrics["false_positives"] += 1
            elif not prediction and ground_truth:
                metrics["false_negatives"] += 1
        
        return {
            "status": "success",
            "test_id": test_id,
            "variant": variant.value
        }

    async def get_test_results(self, test_id: str) -> Dict:
        """Get current results of an A/B test.
        
        Args:
            test_id: A/B test identifier
            
        Returns:
            Test results and metrics
        """
        test = self._active_tests.get(test_id)
        if not test:
            # Check completed tests
            test = next(
                (t for t in self._completed_tests if t.test_id == test_id),
                None
            )
        
        if not test:
            return {
                "status": "error",
                "message": f"Test {test_id} not found"
            }
        
        # Calculate accuracy for each variant
        control_accuracy = (
            test.control_metrics["correct_predictions"] / 
            test.control_metrics["requests"]
            if test.control_metrics["requests"] > 0 else 0.0
        )
        
        treatment_accuracy = (
            test.treatment_metrics["correct_predictions"] / 
            test.treatment_metrics["requests"]
            if test.treatment_metrics["requests"] > 0 else 0.0
        )
        
        # Determine winner
        if treatment_accuracy > control_accuracy:
            winner = "treatment"
            improvement = treatment_accuracy - control_accuracy
        elif control_accuracy > treatment_accuracy:
            winner = "control"
            improvement = control_accuracy - treatment_accuracy
        else:
            winner = "tie"
            improvement = 0.0
        
        return {
            "status": "success",
            "test_id": test_id,
            "test_status": test.status.value,
            "control_model_id": test.control_model_id,
            "treatment_model_id": test.treatment_model_id,
            "control_metrics": {
                **test.control_metrics,
                "accuracy": round(control_accuracy, 4)
            },
            "treatment_metrics": {
                **test.treatment_metrics,
                "accuracy": round(treatment_accuracy, 4)
            },
            "winner": winner,
            "improvement": round(improvement, 4),
            "recommendation": (
                f"Deploy {winner} model" if winner != "tie"
                else "Continue testing"
            )
        }

    async def complete_test(
        self,
        test_id: str,
        deploy_winner: bool = False
    ) -> Dict:
        """Complete an A/B test.
        
        Args:
            test_id: A/B test identifier
            deploy_winner: Whether to deploy the winning model
            
        Returns:
            Completion result
        """
        test = self._active_tests.get(test_id)
        if not test:
            return {
                "status": "error",
                "message": f"Test {test_id} not found or not active"
            }
        
        # Get final results
        results = await self.get_test_results(test_id)
        
        # Mark as completed
        test.status = ABTestStatus.COMPLETED
        test.end_time = datetime.utcnow()
        
        # Move to completed tests
        self._completed_tests.append(test)
        del self._active_tests[test_id]
        
        return {
            "status": "success",
            "message": f"Test {test_id} completed",
            "winner": results["winner"],
            "deployed": deploy_winner,
            "deployed_model_id": (
                test.treatment_model_id if results["winner"] == "treatment"
                else test.control_model_id if results["winner"] == "control"
                else None
            ) if deploy_winner else None
        }

    async def cancel_test(self, test_id: str) -> Dict:
        """Cancel an active A/B test.
        
        Args:
            test_id: A/B test identifier
            
        Returns:
            Cancellation result
        """
        test = self._active_tests.get(test_id)
        if not test:
            return {
                "status": "error",
                "message": f"Test {test_id} not found or not active"
            }
        
        test.status = ABTestStatus.CANCELLED
        test.end_time = datetime.utcnow()
        
        # Move to completed tests
        self._completed_tests.append(test)
        del self._active_tests[test_id]
        
        return {
            "status": "success",
            "message": f"Test {test_id} cancelled"
        }

    async def list_active_tests(self) -> List[Dict]:
        """List all active A/B tests.
        
        Returns:
            List of active tests
        """
        return [
            {
                "test_id": test.test_id,
                "control_model_id": test.control_model_id,
                "treatment_model_id": test.treatment_model_id,
                "traffic_split": test.traffic_split,
                "start_time": test.start_time.isoformat(),
                "status": test.status.value
            }
            for test in self._active_tests.values()
        ]

    async def get_framework_stats(self) -> Dict:
        """Get A/B testing framework statistics.
        
        Returns:
            Framework statistics
        """
        return {
            "active_tests": len(self._active_tests),
            "completed_tests": len(self._completed_tests),
            "total_tests": len(self._active_tests) + len(self._completed_tests)
        }


# Global instance
ab_testing_framework = ABTestingFramework()
