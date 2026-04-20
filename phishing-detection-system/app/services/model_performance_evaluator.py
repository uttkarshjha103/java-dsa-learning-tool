"""Model performance evaluation metrics service."""

from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum


class MetricType(str, Enum):
    """Performance metric types."""
    ACCURACY = "accuracy"
    PRECISION = "precision"
    RECALL = "recall"
    F1_SCORE = "f1_score"
    FALSE_POSITIVE_RATE = "false_positive_rate"
    FALSE_NEGATIVE_RATE = "false_negative_rate"
    AUC_ROC = "auc_roc"


class ModelPerformanceEvaluator:
    """Service for evaluating model performance metrics."""

    def __init__(self):
        """Initialize performance evaluator."""
        self._evaluation_history: List[Dict] = []
        self._baseline_metrics: Optional[Dict] = None

    async def evaluate_model(
        self,
        model_id: str,
        model_type: str,
        predictions: List[bool],
        ground_truth: List[bool]
    ) -> Dict:
        """Evaluate model performance on test data.
        
        Args:
            model_id: Model identifier
            model_type: Type of model (nlp, visual, combined)
            predictions: Model predictions
            ground_truth: True labels
            
        Returns:
            Evaluation metrics
        """
        if len(predictions) != len(ground_truth):
            raise ValueError("Predictions and ground truth must have same length")
        
        if len(predictions) == 0:
            raise ValueError("Cannot evaluate with empty predictions")
        
        # Calculate confusion matrix
        tp = sum(1 for p, g in zip(predictions, ground_truth) if p and g)
        tn = sum(1 for p, g in zip(predictions, ground_truth) if not p and not g)
        fp = sum(1 for p, g in zip(predictions, ground_truth) if p and not g)
        fn = sum(1 for p, g in zip(predictions, ground_truth) if not p and g)
        
        total = len(predictions)
        
        # Calculate metrics
        accuracy = (tp + tn) / total if total > 0 else 0.0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_score = (
            2 * (precision * recall) / (precision + recall)
            if (precision + recall) > 0 else 0.0
        )
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
        fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
        
        evaluation = {
            "model_id": model_id,
            "model_type": model_type,
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": {
                "accuracy": round(accuracy, 4),
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1_score": round(f1_score, 4),
                "false_positive_rate": round(fpr, 4),
                "false_negative_rate": round(fnr, 4)
            },
            "confusion_matrix": {
                "true_positives": tp,
                "true_negatives": tn,
                "false_positives": fp,
                "false_negatives": fn
            },
            "sample_size": total
        }
        
        # Store in history
        self._evaluation_history.append(evaluation)
        
        return evaluation

    async def compare_with_baseline(
        self,
        current_metrics: Dict,
        baseline_metrics: Optional[Dict] = None
    ) -> Dict:
        """Compare current model metrics with baseline.
        
        Args:
            current_metrics: Current model metrics
            baseline_metrics: Baseline metrics (uses stored baseline if None)
            
        Returns:
            Comparison results
        """
        if baseline_metrics is None:
            baseline_metrics = self._baseline_metrics
        
        if baseline_metrics is None:
            return {
                "status": "no_baseline",
                "message": "No baseline metrics available for comparison"
            }
        
        # Calculate improvements
        improvements = {}
        for metric in ["accuracy", "precision", "recall", "f1_score"]:
            current = current_metrics.get(metric, 0.0)
            baseline = baseline_metrics.get(metric, 0.0)
            improvement = current - baseline
            improvements[metric] = {
                "current": current,
                "baseline": baseline,
                "improvement": round(improvement, 4),
                "improvement_percent": round(improvement * 100, 2)
            }
        
        # Determine if model improved
        f1_improved = improvements["f1_score"]["improvement"] > 0
        accuracy_improved = improvements["accuracy"]["improvement"] > 0
        
        return {
            "status": "success",
            "improved": f1_improved and accuracy_improved,
            "improvements": improvements,
            "recommendation": (
                "Deploy new model" if f1_improved and accuracy_improved
                else "Keep current model"
            )
        }

    async def set_baseline(self, metrics: Dict) -> Dict:
        """Set baseline metrics for comparison.
        
        Args:
            metrics: Baseline metrics
            
        Returns:
            Confirmation
        """
        self._baseline_metrics = metrics
        return {
            "status": "success",
            "message": "Baseline metrics set"
        }

    async def detect_model_drift(
        self,
        recent_evaluations: int = 5,
        drift_threshold: float = 0.05
    ) -> Dict:
        """Detect model performance drift.
        
        Args:
            recent_evaluations: Number of recent evaluations to analyze
            drift_threshold: Threshold for detecting drift (5% default)
            
        Returns:
            Drift detection results
        """
        if len(self._evaluation_history) < 2:
            return {
                "status": "insufficient_data",
                "message": "Need at least 2 evaluations to detect drift"
            }
        
        # Get recent evaluations
        recent = self._evaluation_history[-recent_evaluations:]
        
        if len(recent) < 2:
            return {
                "status": "insufficient_data",
                "message": f"Only {len(recent)} evaluations available"
            }
        
        # Compare first and last
        first_metrics = recent[0]["metrics"]
        last_metrics = recent[-1]["metrics"]
        
        # Calculate drift for key metrics
        drift_detected = False
        drift_details = {}
        
        for metric in ["accuracy", "precision", "recall", "f1_score"]:
            first_val = first_metrics.get(metric, 0.0)
            last_val = last_metrics.get(metric, 0.0)
            drift = abs(first_val - last_val)
            
            drift_details[metric] = {
                "first": first_val,
                "last": last_val,
                "drift": round(drift, 4),
                "drifted": drift > drift_threshold
            }
            
            if drift > drift_threshold:
                drift_detected = True
        
        return {
            "status": "success",
            "drift_detected": drift_detected,
            "drift_threshold": drift_threshold,
            "evaluations_analyzed": len(recent),
            "drift_details": drift_details,
            "recommendation": (
                "Consider retraining model" if drift_detected
                else "Model performance stable"
            )
        }

    async def get_performance_trend(
        self,
        model_type: Optional[str] = None,
        metric: str = "f1_score"
    ) -> Dict:
        """Get performance trend over time.
        
        Args:
            model_type: Filter by model type (optional)
            metric: Metric to analyze
            
        Returns:
            Performance trend data
        """
        evaluations = self._evaluation_history
        
        # Filter by model type if specified
        if model_type:
            evaluations = [e for e in evaluations if e["model_type"] == model_type]
        
        if not evaluations:
            return {
                "status": "no_data",
                "message": "No evaluation data available"
            }
        
        # Extract metric values over time
        trend_data = [
            {
                "timestamp": e["timestamp"],
                "value": e["metrics"].get(metric, 0.0),
                "model_id": e["model_id"]
            }
            for e in evaluations
        ]
        
        # Calculate trend statistics
        values = [d["value"] for d in trend_data]
        avg_value = sum(values) / len(values)
        min_value = min(values)
        max_value = max(values)
        
        # Determine trend direction
        if len(values) >= 2:
            first_half_avg = sum(values[:len(values)//2]) / (len(values)//2)
            second_half_avg = sum(values[len(values)//2:]) / (len(values) - len(values)//2)
            trend_direction = "improving" if second_half_avg > first_half_avg else "declining"
        else:
            trend_direction = "stable"
        
        return {
            "status": "success",
            "metric": metric,
            "model_type": model_type or "all",
            "trend_data": trend_data,
            "statistics": {
                "average": round(avg_value, 4),
                "minimum": round(min_value, 4),
                "maximum": round(max_value, 4),
                "trend_direction": trend_direction
            }
        }

    async def get_evaluation_history(
        self,
        model_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """Get evaluation history.
        
        Args:
            model_id: Filter by model ID (optional)
            limit: Maximum number of evaluations to return
            
        Returns:
            List of evaluations
        """
        evaluations = self._evaluation_history
        
        # Filter by model ID if specified
        if model_id:
            evaluations = [e for e in evaluations if e["model_id"] == model_id]
        
        # Return most recent
        return evaluations[-limit:]

    async def calculate_aggregate_metrics(
        self,
        model_type: Optional[str] = None
    ) -> Dict:
        """Calculate aggregate metrics across evaluations.
        
        Args:
            model_type: Filter by model type (optional)
            
        Returns:
            Aggregate metrics
        """
        evaluations = self._evaluation_history
        
        # Filter by model type if specified
        if model_type:
            evaluations = [e for e in evaluations if e["model_type"] == model_type]
        
        if not evaluations:
            return {
                "status": "no_data",
                "message": "No evaluation data available"
            }
        
        # Calculate averages for each metric
        metrics = ["accuracy", "precision", "recall", "f1_score"]
        aggregates = {}
        
        for metric in metrics:
            values = [e["metrics"].get(metric, 0.0) for e in evaluations]
            aggregates[metric] = {
                "average": round(sum(values) / len(values), 4),
                "minimum": round(min(values), 4),
                "maximum": round(max(values), 4)
            }
        
        return {
            "status": "success",
            "model_type": model_type or "all",
            "evaluations_count": len(evaluations),
            "aggregate_metrics": aggregates
        }


# Global instance
model_performance_evaluator = ModelPerformanceEvaluator()
