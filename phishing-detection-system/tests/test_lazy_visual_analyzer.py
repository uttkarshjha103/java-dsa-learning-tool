"""Tests for lazy visual analyzer."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from app.services.lazy_visual_analyzer import LazyVisualAnalyzer


@pytest.mark.asyncio
async def test_lazy_analysis_cache_hit():
    """Test lazy analysis with cache hit."""
    cache_service = AsyncMock()
    cache_service.get = AsyncMock(return_value={"cached": True})
    
    analyzer = LazyVisualAnalyzer(cache_service=cache_service)
    
    # Analyze with cache hit
    result = await analyzer.analyze_visual_lazy("https://example.com", priority="high")
    
    assert result == {"cached": True}
    cache_service.get.assert_called_once()


@pytest.mark.asyncio
async def test_lazy_analysis_low_priority():
    """Test lazy analysis with low priority (background)."""
    analyzer = LazyVisualAnalyzer()
    
    # Low priority should return None and schedule background
    result = await analyzer.analyze_visual_lazy("https://example.com", priority="low")
    
    assert result is None
    
    # Give background task time to start
    await asyncio.sleep(0.1)
    
    # Cleanup
    await analyzer.cleanup_background_tasks()


@pytest.mark.asyncio
async def test_lazy_analysis_high_priority():
    """Test lazy analysis with high priority (immediate)."""
    screenshot_service = AsyncMock()
    screenshot_service.capture_screenshot = AsyncMock(return_value={"image": "data"})
    
    cnn_detector = AsyncMock()
    cnn_detector.detect_fake_login = AsyncMock(return_value={
        "is_fake_login": False,
        "confidence": 0.2
    })
    
    cache_service = AsyncMock()
    cache_service.get = AsyncMock(return_value=None)
    cache_service.set = AsyncMock()
    
    analyzer = LazyVisualAnalyzer(
        screenshot_service=screenshot_service,
        cnn_detector=cnn_detector,
        cache_service=cache_service
    )
    
    # High priority should analyze immediately
    result = await analyzer.analyze_visual_lazy("https://example.com", priority="high")
    
    assert result is not None
    assert "screenshot_captured" in result
    assert result["screenshot_captured"] is True
    
    # Should cache result
    cache_service.set.assert_called_once()


@pytest.mark.asyncio
async def test_lazy_analysis_timeout():
    """Test lazy analysis with timeout."""
    screenshot_service = AsyncMock()
    
    async def slow_capture(url):
        await asyncio.sleep(10)  # Simulate slow operation
        return {"image": "data"}
    
    screenshot_service.capture_screenshot = slow_capture
    
    analyzer = LazyVisualAnalyzer(screenshot_service=screenshot_service)
    
    # Should timeout
    result = await analyzer.analyze_visual_lazy(
        "https://example.com",
        priority="high",
        timeout=1
    )
    
    assert result is not None
    assert "error" in result
    assert result["error"] == "timeout"


@pytest.mark.asyncio
async def test_get_visual_analysis_status():
    """Test getting visual analysis status."""
    cache_service = AsyncMock()
    cache_service.get = AsyncMock(return_value={"completed": True})
    
    analyzer = LazyVisualAnalyzer(cache_service=cache_service)
    
    # Get status
    status = await analyzer.get_visual_analysis_status("https://example.com")
    
    assert status["status"] == "completed"
    assert "result" in status


@pytest.mark.asyncio
async def test_get_visual_analysis_status_pending():
    """Test getting status for pending analysis."""
    cache_service = AsyncMock()
    cache_service.get = AsyncMock(return_value=None)
    
    analyzer = LazyVisualAnalyzer(cache_service=cache_service)
    
    # Get status
    status = await analyzer.get_visual_analysis_status("https://example.com")
    
    assert status["status"] == "pending"


@pytest.mark.asyncio
async def test_batch_analyze_visual():
    """Test batch visual analysis with concurrency control."""
    screenshot_service = AsyncMock()
    screenshot_service.capture_screenshot = AsyncMock(return_value={"image": "data"})
    
    cache_service = AsyncMock()
    cache_service.get = AsyncMock(return_value=None)
    cache_service.set = AsyncMock()
    
    analyzer = LazyVisualAnalyzer(
        screenshot_service=screenshot_service,
        cache_service=cache_service
    )
    
    # Batch analyze
    urls = [
        "https://example1.com",
        "https://example2.com",
        "https://example3.com",
    ]
    
    results = await analyzer.batch_analyze_visual(urls, max_concurrent=2)
    
    assert len(results) == 3
    assert "https://example1.com" in results
    assert "https://example2.com" in results
    assert "https://example3.com" in results


@pytest.mark.asyncio
async def test_perform_visual_analysis():
    """Test performing visual analysis."""
    screenshot_service = AsyncMock()
    screenshot_service.capture_screenshot = AsyncMock(return_value={"image": "data"})
    
    cnn_detector = AsyncMock()
    cnn_detector.detect_fake_login = AsyncMock(return_value={
        "is_fake_login": True,
        "confidence": 0.95
    })
    
    logo_detector = AsyncMock()
    logo_detector.detect_logo_misuse = AsyncMock(return_value={
        "misuse_detected": False,
        "confidence": 0.1
    })
    
    analyzer = LazyVisualAnalyzer(
        screenshot_service=screenshot_service,
        cnn_detector=cnn_detector,
        logo_detector=logo_detector
    )
    
    # Perform analysis
    result = await analyzer._perform_visual_analysis("https://example.com")
    
    assert result["screenshot_captured"] is True
    assert result["fake_login_detected"] is True
    assert result["fake_login_confidence"] == 0.95
    assert result["logo_misuse_detected"] is False
    assert result["analysis_completed"] is True


@pytest.mark.asyncio
async def test_background_task_cleanup():
    """Test background task cleanup."""
    analyzer = LazyVisualAnalyzer()
    
    # Schedule multiple background tasks
    for i in range(3):
        analyzer._schedule_background_analysis(f"https://example{i}.com")
    
    # Should have 3 background tasks
    assert len(analyzer._background_tasks) > 0
    
    # Cleanup
    await analyzer.cleanup_background_tasks()
    
    # All tasks should be done
    assert all(task.done() for task in analyzer._background_tasks)
