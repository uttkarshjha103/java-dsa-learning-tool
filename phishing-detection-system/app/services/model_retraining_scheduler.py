"""Model retraining scheduler for continuous learning."""

from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4
import asyncio


class RetrainingStatus(str, Enum):
    """Retraining job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ModelType(str, Enum):
    """Model types for retraining."""
    NLP = "nlp"
    VISUAL = "visual"
    COMBINED = "combined"


class RetrainingJob:
    """Retraining job representation."""
    
    def __init__(
        self,
        job_id: str,
        model_type: ModelType,
        dataset_id: str,
        scheduled_at: datetime
    ):
        self.job_id = job_id
        self.model_type = model_type
        self.dataset_id = dataset_id
        self.scheduled_at = scheduled_at
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.status = RetrainingStatus.PENDING
        self.result: Optional[Dict] = None
        self.error: Optional[str] = None


class ModelRetrainingScheduler:
    """Scheduler for model retraining jobs."""

    def __init__(self):
        """Initialize retraining scheduler."""
        self._jobs: Dict[str, RetrainingJob] = {}
        self._weekly_schedule_enabled = False
        self._feedback_threshold = 100
        self._last_retrain_time: Optional[datetime] = None

    async def schedule_retraining(
        self,
        model_type: ModelType,
        dataset_id: str,
        delay_seconds: int = 0
    ) -> Dict:
        """Schedule a model retraining job.
        
        Args:
            model_type: Type of model to retrain
            dataset_id: Dataset to use for retraining
            delay_seconds: Delay before starting (0 = immediate)
            
        Returns:
            Scheduled job information
        """
        job_id = str(uuid4())
        scheduled_at = datetime.utcnow() + timedelta(seconds=delay_seconds)
        
        job = RetrainingJob(
            job_id=job_id,
            model_type=model_type,
            dataset_id=dataset_id,
            scheduled_at=scheduled_at
        )
        
        self._jobs[job_id] = job
        
        # Start job if immediate
        if delay_seconds == 0:
            asyncio.create_task(self._execute_job(job_id))
        
        return {
            "status": "success",
            "job_id": job_id,
            "model_type": model_type.value,
            "dataset_id": dataset_id,
            "scheduled_at": scheduled_at.isoformat()
        }

    async def schedule_weekly_retraining(
        self,
        model_type: ModelType,
        day_of_week: int = 0,  # 0 = Monday
        hour: int = 2  # 2 AM
    ) -> Dict:
        """Schedule weekly retraining.
        
        Args:
            model_type: Type of model to retrain
            day_of_week: Day of week (0=Monday, 6=Sunday)
            hour: Hour of day (0-23)
            
        Returns:
            Schedule configuration
        """
        self._weekly_schedule_enabled = True
        
        # Calculate next run time
        now = datetime.utcnow()
        days_ahead = day_of_week - now.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        
        next_run = now + timedelta(days=days_ahead)
        next_run = next_run.replace(hour=hour, minute=0, second=0, microsecond=0)
        
        return {
            "status": "success",
            "message": "Weekly retraining scheduled",
            "model_type": model_type.value,
            "day_of_week": day_of_week,
            "hour": hour,
            "next_run": next_run.isoformat()
        }

    async def trigger_threshold_retraining(
        self,
        feedback_count: int,
        dataset_id: str
    ) -> Dict:
        """Trigger retraining when feedback threshold is met.
        
        Args:
            feedback_count: Current feedback count
            dataset_id: Dataset prepared from feedback
            
        Returns:
            Trigger result
        """
        if feedback_count < self._feedback_threshold:
            return {
                "status": "skipped",
                "message": f"Threshold not met ({feedback_count}/{self._feedback_threshold})",
                "triggered": False
            }
        
        # Schedule retraining for both models
        nlp_job = await self.schedule_retraining(
            ModelType.NLP,
            dataset_id,
            delay_seconds=0
        )
        
        visual_job = await self.schedule_retraining(
            ModelType.VISUAL,
            dataset_id,
            delay_seconds=60  # Delay visual by 1 minute
        )
        
        self._last_retrain_time = datetime.utcnow()
        
        return {
            "status": "success",
            "message": "Retraining triggered",
            "triggered": True,
            "nlp_job_id": nlp_job["job_id"],
            "visual_job_id": visual_job["job_id"]
        }

    async def _execute_job(self, job_id: str) -> None:
        """Execute a retraining job.
        
        Args:
            job_id: Job identifier
        """
        job = self._jobs.get(job_id)
        if not job:
            return
        
        try:
            job.status = RetrainingStatus.RUNNING
            job.started_at = datetime.utcnow()
            
            # Simulate retraining (placeholder)
            await asyncio.sleep(2)  # Simulate training time
            
            # Mock result
            job.result = {
                "model_type": job.model_type.value,
                "dataset_id": job.dataset_id,
                "accuracy": 0.95,
                "precision": 0.93,
                "recall": 0.94,
                "f1_score": 0.935
            }
            
            job.status = RetrainingStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            
        except Exception as e:
            job.status = RetrainingStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.utcnow()

    async def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get status of a retraining job.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job status information
        """
        job = self._jobs.get(job_id)
        if not job:
            return None
        
        return {
            "job_id": job.job_id,
            "model_type": job.model_type.value,
            "dataset_id": job.dataset_id,
            "status": job.status.value,
            "scheduled_at": job.scheduled_at.isoformat(),
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "result": job.result,
            "error": job.error
        }

    async def cancel_job(self, job_id: str) -> Dict:
        """Cancel a pending retraining job.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Cancellation result
        """
        job = self._jobs.get(job_id)
        if not job:
            return {
                "status": "error",
                "message": f"Job {job_id} not found"
            }
        
        if job.status != RetrainingStatus.PENDING:
            return {
                "status": "error",
                "message": f"Cannot cancel job in {job.status.value} status"
            }
        
        job.status = RetrainingStatus.CANCELLED
        job.completed_at = datetime.utcnow()
        
        return {
            "status": "success",
            "message": f"Job {job_id} cancelled"
        }

    async def list_jobs(
        self,
        status: Optional[RetrainingStatus] = None,
        limit: int = 50
    ) -> List[Dict]:
        """List retraining jobs.
        
        Args:
            status: Filter by status (optional)
            limit: Maximum number of jobs to return
            
        Returns:
            List of job summaries
        """
        jobs = list(self._jobs.values())
        
        # Filter by status if specified
        if status:
            jobs = [j for j in jobs if j.status == status]
        
        # Sort by scheduled time descending
        jobs.sort(key=lambda j: j.scheduled_at, reverse=True)
        
        # Limit results
        jobs = jobs[:limit]
        
        return [
            {
                "job_id": j.job_id,
                "model_type": j.model_type.value,
                "status": j.status.value,
                "scheduled_at": j.scheduled_at.isoformat(),
                "completed_at": j.completed_at.isoformat() if j.completed_at else None
            }
            for j in jobs
        ]

    async def get_scheduler_stats(self) -> Dict:
        """Get scheduler statistics.
        
        Returns:
            Scheduler statistics
        """
        total_jobs = len(self._jobs)
        
        status_counts = {}
        for status in RetrainingStatus:
            count = sum(1 for j in self._jobs.values() if j.status == status)
            status_counts[status.value] = count
        
        return {
            "total_jobs": total_jobs,
            "status_counts": status_counts,
            "weekly_schedule_enabled": self._weekly_schedule_enabled,
            "feedback_threshold": self._feedback_threshold,
            "last_retrain_time": (
                self._last_retrain_time.isoformat() 
                if self._last_retrain_time else None
            )
        }

    def set_feedback_threshold(self, threshold: int) -> None:
        """Set feedback threshold for triggering retraining.
        
        Args:
            threshold: New threshold value
        """
        self._feedback_threshold = threshold


# Global instance
model_retraining_scheduler = ModelRetrainingScheduler()
