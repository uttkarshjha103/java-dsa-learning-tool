"""Tests for threat feed scheduler."""

import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.threat_feed_scheduler import (
    ThreatFeedScheduler,
    get_threat_feed_scheduler,
    set_threat_feed_scheduler,
)


@pytest.fixture
def mock_threat_intelligence_service():
    """Create a mock threat intelligence service."""
    service = AsyncMock()
    service.sync_threat_feeds = AsyncMock(
        return_value={
            "timestamp": datetime.now().isoformat(),
            "sources": {
                "MISP": {"status": "success", "indicators_synced": 10},
                "OTX": {"status": "success", "indicators_synced": 15},
            },
            "total_indicators": 25,
            "errors": [],
        }
    )
    service._sync_misp_feed = AsyncMock(
        return_value={
            "status": "success",
            "indicators_synced": 10,
            "last_sync": datetime.now().isoformat(),
        }
    )
    service._sync_otx_feed = AsyncMock(
        return_value={
            "status": "success",
            "indicators_synced": 15,
            "last_sync": datetime.now().isoformat(),
        }
    )
    return service


@pytest.fixture
def scheduler(mock_threat_intelligence_service):
    """Create a scheduler instance."""
    return ThreatFeedScheduler(
        threat_intelligence_service=mock_threat_intelligence_service,
        misp_sync_interval_hours=6,
        otx_sync_interval_hours=6,
        enable_on_startup=False,
    )


class TestThreatFeedSchedulerInitialization:
    """Test scheduler initialization."""

    def test_scheduler_initialization(self, mock_threat_intelligence_service):
        """Test scheduler initializes with correct parameters."""
        scheduler = ThreatFeedScheduler(
            threat_intelligence_service=mock_threat_intelligence_service,
            misp_sync_interval_hours=12,
            otx_sync_interval_hours=8,
            enable_on_startup=False,
        )

        assert scheduler.threat_intelligence_service == mock_threat_intelligence_service
        assert scheduler.misp_sync_interval_hours == 12
        assert scheduler.otx_sync_interval_hours == 8
        assert scheduler.is_running is False
        assert scheduler.enable_on_startup is False

    def test_scheduler_default_intervals(self, mock_threat_intelligence_service):
        """Test scheduler uses default intervals."""
        scheduler = ThreatFeedScheduler(
            threat_intelligence_service=mock_threat_intelligence_service
        )

        assert scheduler.misp_sync_interval_hours == 6
        assert scheduler.otx_sync_interval_hours == 6

    def test_scheduler_sync_stats_initialization(self, scheduler):
        """Test sync statistics are initialized correctly."""
        assert scheduler.sync_stats["total_syncs"] == 0
        assert scheduler.sync_stats["successful_syncs"] == 0
        assert scheduler.sync_stats["failed_syncs"] == 0
        assert scheduler.sync_stats["last_sync_time"] is None
        assert scheduler.sync_stats["misp_syncs"] == 0
        assert scheduler.sync_stats["otx_syncs"] == 0
        assert scheduler.sync_stats["total_indicators_synced"] == 0


class TestThreatFeedSchedulerStartStop:
    """Test scheduler start and stop operations."""

    @pytest.mark.asyncio
    async def test_scheduler_start(self, scheduler):
        """Test scheduler starts successfully."""
        await scheduler.start()
        assert scheduler.is_running is True
        await scheduler.stop()

    @pytest.mark.asyncio
    async def test_scheduler_stop(self, scheduler):
        """Test scheduler stops successfully."""
        await scheduler.start()
        assert scheduler.is_running is True
        await scheduler.stop()
        assert scheduler.is_running is False

    @pytest.mark.asyncio
    async def test_scheduler_start_when_already_running(self, scheduler):
        """Test starting scheduler when already running."""
        await scheduler.start()
        # Try to start again
        await scheduler.start()
        assert scheduler.is_running is True
        await scheduler.stop()

    @pytest.mark.asyncio
    async def test_scheduler_stop_when_not_running(self, scheduler):
        """Test stopping scheduler when not running."""
        # Should not raise exception
        await scheduler.stop()
        assert scheduler.is_running is False


class TestThreatFeedSynchronization:
    """Test threat feed synchronization."""

    @pytest.mark.asyncio
    async def test_sync_all_feeds(self, scheduler):
        """Test manual sync of all feeds."""
        result = await scheduler.sync_all_feeds()

        # Result should be the raw response from sync_threat_feeds
        assert result["total_indicators"] == 25
        assert "MISP" in result["sources"]
        assert "OTX" in result["sources"]

    @pytest.mark.asyncio
    async def test_sync_all_feeds_updates_stats(self, scheduler):
        """Test sync updates statistics."""
        await scheduler.sync_all_feeds()

        assert scheduler.sync_stats["total_syncs"] == 1
        assert scheduler.sync_stats["successful_syncs"] == 1
        assert scheduler.sync_stats["total_indicators_synced"] == 25
        assert scheduler.sync_stats["last_sync_time"] is not None

    @pytest.mark.asyncio
    async def test_sync_all_feeds_without_service(self):
        """Test sync fails gracefully without service."""
        scheduler = ThreatFeedScheduler(
            threat_intelligence_service=None,
            enable_on_startup=False,
        )

        result = await scheduler.sync_all_feeds()

        assert result["status"] == "error"
        assert "not configured" in result["error"]

    @pytest.mark.asyncio
    async def test_sync_all_feeds_with_error(self, scheduler):
        """Test sync handles errors gracefully."""
        scheduler.threat_intelligence_service.sync_threat_feeds = AsyncMock(
            side_effect=Exception("API Error")
        )

        result = await scheduler.sync_all_feeds()

        assert result["status"] == "error"
        assert "API Error" in result["error"]
        assert scheduler.sync_stats["failed_syncs"] == 1
        assert scheduler.sync_stats["total_syncs"] == 1


class TestSchedulerJobs:
    """Test scheduler job execution."""

    @pytest.mark.asyncio
    async def test_misp_sync_job(self, scheduler):
        """Test MISP sync job wrapper."""
        await scheduler._sync_misp_wrapper()

        scheduler.threat_intelligence_service._sync_misp_feed.assert_called_once()
        assert scheduler.sync_stats["misp_syncs"] == 1
        assert scheduler.sync_stats["total_indicators_synced"] == 10

    @pytest.mark.asyncio
    async def test_otx_sync_job(self, scheduler):
        """Test OTX sync job wrapper."""
        await scheduler._sync_otx_wrapper()

        scheduler.threat_intelligence_service._sync_otx_feed.assert_called_once()
        assert scheduler.sync_stats["otx_syncs"] == 1
        assert scheduler.sync_stats["total_indicators_synced"] == 15

    @pytest.mark.asyncio
    async def test_health_check_job(self, scheduler):
        """Test health check job wrapper."""
        # Should not raise exception
        await scheduler._health_check_wrapper()

    @pytest.mark.asyncio
    async def test_misp_sync_job_with_error(self, scheduler):
        """Test MISP sync job handles errors."""
        scheduler.threat_intelligence_service._sync_misp_feed = AsyncMock(
            side_effect=Exception("MISP Error")
        )

        await scheduler._sync_misp_wrapper()

        assert "MISP sync error" in scheduler.sync_stats["last_error"]


class TestSchedulerHealthStatus:
    """Test scheduler health status."""

    @pytest.mark.asyncio
    async def test_health_status_when_running(self, scheduler):
        """Test health status when scheduler is running."""
        await scheduler.start()

        health = scheduler.get_health_status()

        assert health["status"] == "healthy"
        assert health["is_running"] is True
        assert "scheduled_jobs" in health
        assert "jobs" in health
        assert "sync_stats" in health

        await scheduler.stop()

    def test_health_status_when_stopped(self, scheduler):
        """Test health status when scheduler is stopped."""
        health = scheduler.get_health_status()

        assert health["status"] == "stopped"
        assert health["is_running"] is False

    @pytest.mark.asyncio
    async def test_health_status_includes_job_info(self, scheduler):
        """Test health status includes job information."""
        await scheduler.start()

        health = scheduler.get_health_status()
        jobs = health["jobs"]

        # Should have at least 3 jobs (MISP, OTX, health check)
        assert len(jobs) >= 3

        job_ids = [job["id"] for job in jobs]
        assert scheduler.misp_job_id in job_ids
        assert scheduler.otx_job_id in job_ids
        assert scheduler.health_check_job_id in job_ids

        await scheduler.stop()


class TestSchedulerStatistics:
    """Test scheduler statistics."""

    @pytest.mark.asyncio
    async def test_sync_statistics(self, scheduler):
        """Test sync statistics retrieval."""
        await scheduler.sync_all_feeds()

        stats = scheduler.get_sync_statistics()

        assert "timestamp" in stats
        assert "stats" in stats
        assert "scheduler_running" in stats
        assert "misp_interval_hours" in stats
        assert "otx_interval_hours" in stats
        assert stats["stats"]["total_syncs"] == 1

    @pytest.mark.asyncio
    async def test_statistics_accumulation(self, scheduler):
        """Test statistics accumulate over multiple syncs."""
        await scheduler.sync_all_feeds()
        await scheduler.sync_all_feeds()

        stats = scheduler.get_sync_statistics()

        assert stats["stats"]["total_syncs"] == 2
        assert stats["stats"]["successful_syncs"] == 2
        assert stats["stats"]["total_indicators_synced"] == 50


class TestSchedulerIntervalUpdate:
    """Test updating sync intervals."""

    @pytest.mark.asyncio
    async def test_update_misp_interval(self, scheduler):
        """Test updating MISP sync interval."""
        result = scheduler.update_sync_intervals(misp_interval_hours=12)

        assert result["misp_interval_hours"] == 12
        assert scheduler.misp_sync_interval_hours == 12

    @pytest.mark.asyncio
    async def test_update_otx_interval(self, scheduler):
        """Test updating OTX sync interval."""
        result = scheduler.update_sync_intervals(otx_interval_hours=8)

        assert result["otx_interval_hours"] == 8
        assert scheduler.otx_sync_interval_hours == 8

    @pytest.mark.asyncio
    async def test_update_both_intervals(self, scheduler):
        """Test updating both intervals."""
        result = scheduler.update_sync_intervals(
            misp_interval_hours=12,
            otx_interval_hours=8,
        )

        assert result["misp_interval_hours"] == 12
        assert result["otx_interval_hours"] == 8

    @pytest.mark.asyncio
    async def test_update_intervals_when_running(self, scheduler):
        """Test updating intervals when scheduler is running."""
        await scheduler.start()

        result = scheduler.update_sync_intervals(misp_interval_hours=12)

        assert result["misp_interval_hours"] == 12
        assert scheduler.misp_sync_interval_hours == 12

        await scheduler.stop()


class TestSchedulerPauseResume:
    """Test scheduler pause and resume."""

    @pytest.mark.asyncio
    async def test_pause_scheduler(self, scheduler):
        """Test pausing scheduler."""
        await scheduler.start()
        await scheduler.pause()
        # Scheduler should still be running but jobs paused
        assert scheduler.is_running is True
        await scheduler.stop()

    @pytest.mark.asyncio
    async def test_resume_scheduler(self, scheduler):
        """Test resuming scheduler."""
        await scheduler.start()
        await scheduler.pause()
        await scheduler.resume()
        assert scheduler.is_running is True
        await scheduler.stop()

    @pytest.mark.asyncio
    async def test_pause_when_not_running(self, scheduler):
        """Test pausing when not running."""
        # Should not raise exception
        await scheduler.pause()


class TestGlobalSchedulerInstance:
    """Test global scheduler instance management."""

    def test_set_and_get_scheduler(self, scheduler):
        """Test setting and getting global scheduler instance."""
        set_threat_feed_scheduler(scheduler)
        retrieved = get_threat_feed_scheduler()
        assert retrieved == scheduler

    def test_get_scheduler_when_not_set(self):
        """Test getting scheduler when not set."""
        set_threat_feed_scheduler(None)
        retrieved = get_threat_feed_scheduler()
        assert retrieved is None


class TestSchedulerInitialSync:
    """Test initial sync on startup."""

    @pytest.mark.asyncio
    async def test_initial_sync_on_startup_enabled(self, mock_threat_intelligence_service):
        """Test initial sync runs when enabled."""
        scheduler = ThreatFeedScheduler(
            threat_intelligence_service=mock_threat_intelligence_service,
            enable_on_startup=True,
        )

        await scheduler.start()

        # Should have called sync_threat_feeds during startup
        assert scheduler.sync_stats["total_syncs"] >= 1

        await scheduler.stop()

    @pytest.mark.asyncio
    async def test_initial_sync_on_startup_disabled(self, mock_threat_intelligence_service):
        """Test initial sync doesn't run when disabled."""
        scheduler = ThreatFeedScheduler(
            threat_intelligence_service=mock_threat_intelligence_service,
            enable_on_startup=False,
        )

        await scheduler.start()

        # Should not have called sync_threat_feeds during startup
        assert scheduler.sync_stats["total_syncs"] == 0

        await scheduler.stop()


class TestSchedulerErrorHandling:
    """Test scheduler error handling."""

    @pytest.mark.asyncio
    async def test_scheduler_handles_service_error(self, scheduler):
        """Test scheduler handles service errors gracefully."""
        scheduler.threat_intelligence_service.sync_threat_feeds = AsyncMock(
            side_effect=Exception("Service Error")
        )

        result = await scheduler.sync_all_feeds()

        assert result["status"] == "error"
        assert scheduler.sync_stats["failed_syncs"] == 1

    @pytest.mark.asyncio
    async def test_scheduler_continues_after_error(self, scheduler):
        """Test scheduler continues after error."""
        scheduler.threat_intelligence_service.sync_threat_feeds = AsyncMock(
            side_effect=Exception("Service Error")
        )

        await scheduler.sync_all_feeds()
        assert scheduler.sync_stats["failed_syncs"] == 1

        # Reset mock to succeed
        scheduler.threat_intelligence_service.sync_threat_feeds = AsyncMock(
            return_value={
                "timestamp": datetime.now().isoformat(),
                "sources": {},
                "total_indicators": 0,
                "errors": [],
            }
        )

        await scheduler.sync_all_feeds()
        assert scheduler.sync_stats["successful_syncs"] == 1
