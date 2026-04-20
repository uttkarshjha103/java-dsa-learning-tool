"""Threat feed synchronization scheduler service."""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)


class ThreatFeedScheduler:
    """Manages scheduled synchronization of threat feeds from MISP and OTX."""

    def __init__(
        self,
        threat_intelligence_service: Optional[Any] = None,
        misp_sync_interval_hours: int = 6,
        otx_sync_interval_hours: int = 6,
        enable_on_startup: bool = True,
    ):
        """
        Initialize threat feed scheduler.

        Args:
            threat_intelligence_service: ThreatIntelligenceService instance
            misp_sync_interval_hours: Hours between MISP syncs (default: 6)
            otx_sync_interval_hours: Hours between OTX syncs (default: 6)
            enable_on_startup: Whether to start scheduler on initialization
        """
        self.threat_intelligence_service = threat_intelligence_service
        self.misp_sync_interval_hours = misp_sync_interval_hours
        self.otx_sync_interval_hours = otx_sync_interval_hours
        self.enable_on_startup = enable_on_startup

        # Initialize scheduler
        self.scheduler = AsyncIOScheduler()
        self.is_running = False

        # Sync statistics
        self.sync_stats = {
            "total_syncs": 0,
            "successful_syncs": 0,
            "failed_syncs": 0,
            "last_sync_time": None,
            "last_sync_result": None,
            "last_error": None,
            "misp_syncs": 0,
            "otx_syncs": 0,
            "total_indicators_synced": 0,
        }

        # Job IDs
        self.misp_job_id = "threat_feed_sync_misp"
        self.otx_job_id = "threat_feed_sync_otx"
        self.health_check_job_id = "threat_feed_health_check"

    async def start(self) -> None:
        """Start the threat feed scheduler."""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return

        try:
            # Schedule MISP sync
            self.scheduler.add_job(
                self._sync_misp_wrapper,
                IntervalTrigger(hours=self.misp_sync_interval_hours),
                id=self.misp_job_id,
                name="MISP Threat Feed Sync",
                replace_existing=True,
                max_instances=1,
            )
            logger.info(
                f"Scheduled MISP sync every {self.misp_sync_interval_hours} hours"
            )

            # Schedule OTX sync
            self.scheduler.add_job(
                self._sync_otx_wrapper,
                IntervalTrigger(hours=self.otx_sync_interval_hours),
                id=self.otx_job_id,
                name="OTX Threat Feed Sync",
                replace_existing=True,
                max_instances=1,
            )
            logger.info(
                f"Scheduled OTX sync every {self.otx_sync_interval_hours} hours"
            )

            # Schedule health check
            self.scheduler.add_job(
                self._health_check_wrapper,
                IntervalTrigger(minutes=5),
                id=self.health_check_job_id,
                name="Threat Feed Scheduler Health Check",
                replace_existing=True,
                max_instances=1,
            )
            logger.info("Scheduled health check every 5 minutes")

            # Start scheduler
            self.scheduler.start()
            self.is_running = True
            logger.info("Threat feed scheduler started successfully")

            # Run initial sync if enabled
            if self.enable_on_startup:
                logger.info("Running initial threat feed sync on startup")
                await self.sync_all_feeds()

        except Exception as e:
            logger.error(f"Failed to start threat feed scheduler: {e}")
            self.sync_stats["last_error"] = str(e)
            raise

    async def stop(self) -> None:
        """Stop the threat feed scheduler."""
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return

        try:
            self.scheduler.shutdown(wait=True)
            self.is_running = False
            logger.info("Threat feed scheduler stopped successfully")
        except Exception as e:
            logger.error(f"Error stopping threat feed scheduler: {e}")
            raise

    async def sync_all_feeds(self) -> Dict[str, Any]:
        """
        Manually trigger synchronization of all threat feeds.

        Returns:
            Dictionary with sync results
        """
        if not self.threat_intelligence_service:
            logger.error("Threat intelligence service not configured")
            return {
                "status": "error",
                "error": "Threat intelligence service not configured",
            }

        try:
            logger.info("Starting manual threat feed sync")
            result = await self.threat_intelligence_service.sync_threat_feeds()
            self.sync_stats["last_sync_time"] = datetime.now().isoformat()
            self.sync_stats["last_sync_result"] = result
            self.sync_stats["successful_syncs"] += 1
            self.sync_stats["total_syncs"] += 1

            # Update indicator count
            total_indicators = result.get("total_indicators", 0)
            self.sync_stats["total_indicators_synced"] += total_indicators

            logger.info(f"Threat feed sync completed: {result}")
            return result

        except Exception as e:
            logger.error(f"Error during threat feed sync: {e}")
            self.sync_stats["failed_syncs"] += 1
            self.sync_stats["total_syncs"] += 1
            self.sync_stats["last_error"] = str(e)
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    async def _sync_misp_wrapper(self) -> None:
        """Wrapper for MISP sync job."""
        try:
            logger.info("Starting scheduled MISP threat feed sync")
            if self.threat_intelligence_service:
                result = await self.threat_intelligence_service._sync_misp_feed()
                self.sync_stats["misp_syncs"] += 1
                self.sync_stats["last_sync_time"] = datetime.now().isoformat()
                indicators = result.get("indicators_synced", 0)
                self.sync_stats["total_indicators_synced"] += indicators
                logger.info(f"MISP sync completed: {result}")
            else:
                logger.warning("Threat intelligence service not available for MISP sync")
        except Exception as e:
            logger.error(f"Error in MISP sync job: {e}")
            self.sync_stats["last_error"] = f"MISP sync error: {str(e)}"

    async def _sync_otx_wrapper(self) -> None:
        """Wrapper for OTX sync job."""
        try:
            logger.info("Starting scheduled OTX threat feed sync")
            if self.threat_intelligence_service:
                result = await self.threat_intelligence_service._sync_otx_feed()
                self.sync_stats["otx_syncs"] += 1
                self.sync_stats["last_sync_time"] = datetime.now().isoformat()
                indicators = result.get("indicators_synced", 0)
                self.sync_stats["total_indicators_synced"] += indicators
                logger.info(f"OTX sync completed: {result}")
            else:
                logger.warning("Threat intelligence service not available for OTX sync")
        except Exception as e:
            logger.error(f"Error in OTX sync job: {e}")
            self.sync_stats["last_error"] = f"OTX sync error: {str(e)}"

    async def _health_check_wrapper(self) -> None:
        """Wrapper for health check job."""
        try:
            health = self.get_health_status()
            if health["status"] != "healthy":
                logger.warning(f"Scheduler health check failed: {health}")
            else:
                logger.debug("Scheduler health check passed")
        except Exception as e:
            logger.error(f"Error in health check job: {e}")

    def get_health_status(self) -> Dict[str, Any]:
        """
        Get scheduler health status.

        Returns:
            Dictionary with health status information
        """
        jobs = self.scheduler.get_jobs() if self.is_running else []

        return {
            "status": "healthy" if self.is_running else "stopped",
            "is_running": self.is_running,
            "scheduled_jobs": len(jobs),
            "jobs": [
                {
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": job.next_run_time.isoformat()
                    if job.next_run_time
                    else None,
                }
                for job in jobs
            ],
            "sync_stats": self.sync_stats,
        }

    def get_sync_statistics(self) -> Dict[str, Any]:
        """
        Get threat feed synchronization statistics.

        Returns:
            Dictionary with sync statistics
        """
        return {
            "timestamp": datetime.now().isoformat(),
            "stats": self.sync_stats,
            "scheduler_running": self.is_running,
            "misp_interval_hours": self.misp_sync_interval_hours,
            "otx_interval_hours": self.otx_sync_interval_hours,
        }

    def update_sync_intervals(
        self,
        misp_interval_hours: Optional[int] = None,
        otx_interval_hours: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Update sync intervals for threat feeds.

        Args:
            misp_interval_hours: New MISP sync interval in hours
            otx_interval_hours: New OTX sync interval in hours

        Returns:
            Dictionary with updated configuration
        """
        if misp_interval_hours is not None:
            self.misp_sync_interval_hours = misp_interval_hours
            if self.is_running:
                try:
                    self.scheduler.reschedule_job(
                        self.misp_job_id,
                        trigger=IntervalTrigger(hours=misp_interval_hours),
                    )
                    logger.info(f"Updated MISP sync interval to {misp_interval_hours} hours")
                except Exception as e:
                    logger.error(f"Error updating MISP sync interval: {e}")

        if otx_interval_hours is not None:
            self.otx_sync_interval_hours = otx_interval_hours
            if self.is_running:
                try:
                    self.scheduler.reschedule_job(
                        self.otx_job_id,
                        trigger=IntervalTrigger(hours=otx_interval_hours),
                    )
                    logger.info(f"Updated OTX sync interval to {otx_interval_hours} hours")
                except Exception as e:
                    logger.error(f"Error updating OTX sync interval: {e}")

        return {
            "misp_interval_hours": self.misp_sync_interval_hours,
            "otx_interval_hours": self.otx_sync_interval_hours,
        }

    async def pause(self) -> None:
        """Pause the scheduler (pause all jobs)."""
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return

        try:
            self.scheduler.pause()
            logger.info("Threat feed scheduler paused")
        except Exception as e:
            logger.error(f"Error pausing scheduler: {e}")

    async def resume(self) -> None:
        """Resume the scheduler (resume all jobs)."""
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return

        try:
            self.scheduler.resume()
            logger.info("Threat feed scheduler resumed")
        except Exception as e:
            logger.error(f"Error resuming scheduler: {e}")


# Global scheduler instance
_scheduler_instance: Optional[ThreatFeedScheduler] = None


def get_threat_feed_scheduler() -> Optional[ThreatFeedScheduler]:
    """Get the global threat feed scheduler instance."""
    return _scheduler_instance


def set_threat_feed_scheduler(scheduler: ThreatFeedScheduler) -> None:
    """Set the global threat feed scheduler instance."""
    global _scheduler_instance
    _scheduler_instance = scheduler
