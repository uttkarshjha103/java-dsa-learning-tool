"""Training data preparation pipeline for model retraining."""

from datetime import datetime
from typing import Dict, List, Optional, Tuple
from uuid import uuid4
import json

from app.models.feedback import FeedbackType, UserFeedback


class TrainingDataPipeline:
    """Pipeline for preparing training datasets from user feedback."""

    def __init__(self):
        """Initialize training data pipeline."""
        self._prepared_datasets: Dict[str, Dict] = {}

    async def prepare_training_data(
        self, 
        feedbacks: List[UserFeedback],
        min_confidence: float = 0.7
    ) -> Dict:
        """Prepare training dataset from feedback batch.
        
        Args:
            feedbacks: List of user feedback entries
            min_confidence: Minimum confidence threshold for inclusion
            
        Returns:
            Prepared training dataset with metadata
        """
        # Filter by confidence
        filtered_feedbacks = [
            f for f in feedbacks 
            if f.confidence >= min_confidence
        ]
        
        if not filtered_feedbacks:
            return {
                "status": "error",
                "message": "No feedback meets minimum confidence threshold",
                "dataset_id": None
            }
        
        # Separate by verdict
        phishing_samples = [f for f in filtered_feedbacks if f.user_verdict]
        legitimate_samples = [f for f in filtered_feedbacks if not f.user_verdict]
        
        # Balance dataset
        balanced_samples = self._balance_dataset(phishing_samples, legitimate_samples)
        
        # Create dataset
        dataset_id = f"dataset_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:6]}"
        dataset = {
            "dataset_id": dataset_id,
            "created_at": datetime.utcnow().isoformat(),
            "total_samples": len(balanced_samples),
            "phishing_samples": sum(1 for s in balanced_samples if s.user_verdict),
            "legitimate_samples": sum(1 for s in balanced_samples if not s.user_verdict),
            "min_confidence": min_confidence,
            "samples": [self._format_sample(f) for f in balanced_samples]
        }
        
        # Store dataset
        self._prepared_datasets[dataset_id] = dataset
        
        return {
            "status": "success",
            "message": "Training dataset prepared successfully",
            "dataset_id": dataset_id,
            "total_samples": dataset["total_samples"],
            "phishing_samples": dataset["phishing_samples"],
            "legitimate_samples": dataset["legitimate_samples"]
        }

    def _balance_dataset(
        self, 
        phishing_samples: List[UserFeedback],
        legitimate_samples: List[UserFeedback]
    ) -> List[UserFeedback]:
        """Balance dataset to prevent class imbalance.
        
        Args:
            phishing_samples: Phishing feedback samples
            legitimate_samples: Legitimate feedback samples
            
        Returns:
            Balanced list of samples
        """
        phishing_count = len(phishing_samples)
        legitimate_count = len(legitimate_samples)
        
        # Use the smaller count as target
        target_count = min(phishing_count, legitimate_count)
        
        # If one class is empty, return all samples
        if target_count == 0:
            return phishing_samples + legitimate_samples
        
        # Balance by taking equal samples from each class
        balanced = (
            phishing_samples[:target_count] + 
            legitimate_samples[:target_count]
        )
        
        return balanced

    def _format_sample(self, feedback: UserFeedback) -> Dict:
        """Format feedback into training sample.
        
        Args:
            feedback: User feedback entry
            
        Returns:
            Formatted training sample
        """
        return {
            "scan_id": feedback.scan_id,
            "label": "phishing" if feedback.user_verdict else "legitimate",
            "confidence": feedback.confidence,
            "reason": feedback.reason,
            "timestamp": feedback.timestamp.isoformat()
        }

    async def get_dataset(self, dataset_id: str) -> Optional[Dict]:
        """Get prepared dataset by ID.
        
        Args:
            dataset_id: Dataset identifier
            
        Returns:
            Dataset if exists, None otherwise
        """
        return self._prepared_datasets.get(dataset_id)

    async def export_dataset(
        self, 
        dataset_id: str,
        format: str = "json"
    ) -> Dict:
        """Export dataset in specified format.
        
        Args:
            dataset_id: Dataset identifier
            format: Export format (json, csv)
            
        Returns:
            Export result with data
        """
        dataset = await self.get_dataset(dataset_id)
        if not dataset:
            return {
                "status": "error",
                "message": f"Dataset {dataset_id} not found"
            }
        
        if format == "json":
            return {
                "status": "success",
                "format": "json",
                "data": json.dumps(dataset, indent=2)
            }
        elif format == "csv":
            # Convert to CSV format
            csv_lines = ["scan_id,label,confidence,reason,timestamp"]
            for sample in dataset["samples"]:
                reason = (sample.get("reason") or "").replace(",", ";")
                csv_lines.append(
                    f"{sample['scan_id']},{sample['label']},"
                    f"{sample['confidence']},{reason},{sample['timestamp']}"
                )
            return {
                "status": "success",
                "format": "csv",
                "data": "\n".join(csv_lines)
            }
        else:
            return {
                "status": "error",
                "message": f"Unsupported format: {format}"
            }

    async def split_dataset(
        self,
        dataset_id: str,
        train_ratio: float = 0.8,
        val_ratio: float = 0.1,
        test_ratio: float = 0.1
    ) -> Dict:
        """Split dataset into train/validation/test sets.
        
        Args:
            dataset_id: Dataset identifier
            train_ratio: Training set ratio
            val_ratio: Validation set ratio
            test_ratio: Test set ratio
            
        Returns:
            Split dataset information
        """
        # Validate ratios
        if abs(train_ratio + val_ratio + test_ratio - 1.0) > 0.01:
            return {
                "status": "error",
                "message": "Ratios must sum to 1.0"
            }
        
        dataset = await self.get_dataset(dataset_id)
        if not dataset:
            return {
                "status": "error",
                "message": f"Dataset {dataset_id} not found"
            }
        
        samples = dataset["samples"]
        total = len(samples)
        
        # Calculate split indices
        train_end = int(total * train_ratio)
        val_end = train_end + int(total * val_ratio)
        
        # Split samples
        train_samples = samples[:train_end]
        val_samples = samples[train_end:val_end]
        test_samples = samples[val_end:]
        
        return {
            "status": "success",
            "dataset_id": dataset_id,
            "total_samples": total,
            "train_samples": len(train_samples),
            "val_samples": len(val_samples),
            "test_samples": len(test_samples),
            "splits": {
                "train": train_samples,
                "validation": val_samples,
                "test": test_samples
            }
        }

    async def get_dataset_stats(self, dataset_id: str) -> Dict:
        """Get statistics for a dataset.
        
        Args:
            dataset_id: Dataset identifier
            
        Returns:
            Dataset statistics
        """
        dataset = await self.get_dataset(dataset_id)
        if not dataset:
            return {
                "status": "error",
                "message": f"Dataset {dataset_id} not found"
            }
        
        samples = dataset["samples"]
        
        # Calculate statistics
        phishing_count = sum(1 for s in samples if s["label"] == "phishing")
        legitimate_count = len(samples) - phishing_count
        avg_confidence = sum(s["confidence"] for s in samples) / len(samples)
        
        return {
            "status": "success",
            "dataset_id": dataset_id,
            "total_samples": len(samples),
            "phishing_samples": phishing_count,
            "legitimate_samples": legitimate_count,
            "class_balance": round(phishing_count / len(samples), 3),
            "average_confidence": round(avg_confidence, 3),
            "created_at": dataset["created_at"]
        }

    async def list_datasets(self) -> List[Dict]:
        """List all prepared datasets.
        
        Returns:
            List of dataset summaries
        """
        summaries = []
        for dataset_id, dataset in self._prepared_datasets.items():
            summaries.append({
                "dataset_id": dataset_id,
                "created_at": dataset["created_at"],
                "total_samples": dataset["total_samples"],
                "phishing_samples": dataset["phishing_samples"],
                "legitimate_samples": dataset["legitimate_samples"]
            })
        return summaries


# Global instance
training_data_pipeline = TrainingDataPipeline()
