"""Lazy loading visual analyzer for performance optimization."""

import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class LazyVisualAnalyzer:
    """
    Lazy loading visual analyzer that defers expensive visual analysis.
    
    Features:
    - On-demand visual analysis
    - Background processing
    - Result caching
    - Timeout handling
    """

    def __init__(
        self,
        screenshot_service=None,
        cnn_detector=None,
        logo_detector=None,
        cache_service=None,
    ):
        """Initialize lazy visual analyzer."""
        self.screenshot_service = screenshot_service
        self.cnn_detector = cnn_detector
        self.logo_detector = logo_detector
        self.cache_service = cache_service
        
        # Background tasks
        self._background_tasks = set()

    async def analyze_visual_lazy(
        self,
        url: str,
        priority: str = "low",
        timeout: int = 30,
    ) -> Optional[Dict[str, Any]]:
        """
        Perform visual analysis with lazy loading.
        
        Args:
            url: URL to analyze
            priority: Priority level (high, medium, low)
            timeout: Timeout in seconds
            
        Returns:
            Visual analysis result or None if not ready
        """
        # Check cache first
        if self.cache_service:
            cache_key = f"visual_analysis:{url}"
            cached = await self.cache_service.get(cache_key)
            if cached:
                logger.debug(f"Visual analysis cache hit: {url}")
                return cached
        
        # For low priority, return None and schedule background analysis
        if priority == "low":
            logger.info(f"Scheduling background visual analysis: {url}")
            self._schedule_background_analysis(url)
            return None
        
        # For high/medium priority, perform analysis now
        try:
            result = await asyncio.wait_for(
                self._perform_visual_analysis(url),
                timeout=timeout
            )
            
            # Cache result
            if self.cache_service and result:
                await self.cache_service.set(
                    f"visual_analysis:{url}",
                    result,
                    ttl=86400  # 24 hours
                )
            
            return result
            
        except asyncio.TimeoutError:
            logger.warning(f"Visual analysis timeout: {url}")
            return {
                "error": "timeout",
                "message": "Visual analysis exceeded timeout"
            }
        except Exception as e:
            logger.error(f"Visual analysis error: {url} - {e}")
            return {
                "error": "analysis_failed",
                "message": str(e)
            }

    async def get_visual_analysis_status(self, url: str) -> Dict[str, Any]:
        """
        Get status of visual analysis for URL.
        
        Args:
            url: URL to check
            
        Returns:
            Status dictionary
        """
        if self.cache_service:
            cache_key = f"visual_analysis:{url}"
            cached = await self.cache_service.get(cache_key)
            
            if cached:
                return {
                    "status": "completed",
                    "result": cached
                }
        
        # Check if background task is running
        # (In production, would check task queue/status)
        return {
            "status": "pending",
            "message": "Visual analysis not yet completed"
        }

    def _schedule_background_analysis(self, url: str) -> None:
        """
        Schedule visual analysis as background task.
        
        Args:
            url: URL to analyze
        """
        task = asyncio.create_task(self._background_visual_analysis(url))
        
        # Keep reference to prevent garbage collection
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    async def _background_visual_analysis(self, url: str) -> None:
        """
        Perform visual analysis in background.
        
        Args:
            url: URL to analyze
        """
        try:
            logger.info(f"Starting background visual analysis: {url}")
            
            result = await self._perform_visual_analysis(url)
            
            # Cache result
            if self.cache_service and result:
                await self.cache_service.set(
                    f"visual_analysis:{url}",
                    result,
                    ttl=86400
                )
            
            logger.info(f"Background visual analysis completed: {url}")
            
        except Exception as e:
            logger.error(f"Background visual analysis failed: {url} - {e}")

    async def _perform_visual_analysis(self, url: str) -> Dict[str, Any]:
        """
        Perform actual visual analysis.
        
        Args:
            url: URL to analyze
            
        Returns:
            Visual analysis result
        """
        result = {
            "url": url,
            "timestamp": datetime.utcnow().isoformat(),
            "screenshot_captured": False,
            "fake_login_detected": False,
            "logo_misuse_detected": False,
            "visual_similarity_score": 0.0,
        }
        
        try:
            # Capture screenshot
            if self.screenshot_service:
                screenshot = await self.screenshot_service.capture_screenshot(url)
                result["screenshot_captured"] = screenshot is not None
                
                if screenshot:
                    # Run CNN detection
                    if self.cnn_detector:
                        cnn_result = await self.cnn_detector.detect_fake_login(screenshot)
                        result["fake_login_detected"] = cnn_result.get("is_fake_login", False)
                        result["fake_login_confidence"] = cnn_result.get("confidence", 0.0)
                    
                    # Run logo detection
                    if self.logo_detector:
                        logo_result = await self.logo_detector.detect_logo_misuse(screenshot)
                        result["logo_misuse_detected"] = logo_result.get("misuse_detected", False)
                        result["logo_confidence"] = logo_result.get("confidence", 0.0)
            
            result["analysis_completed"] = True
            
        except Exception as e:
            logger.error(f"Visual analysis error: {e}")
            result["error"] = str(e)
            result["analysis_completed"] = False
        
        return result

    async def batch_analyze_visual(
        self,
        urls: list,
        max_concurrent: int = 3,
        timeout_per_url: int = 30,
    ) -> Dict[str, Any]:
        """
        Analyze multiple URLs with concurrency control.
        
        Args:
            urls: List of URLs to analyze
            max_concurrent: Maximum concurrent analyses
            timeout_per_url: Timeout per URL
            
        Returns:
            Dictionary mapping URLs to results
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def analyze_with_semaphore(url):
            async with semaphore:
                return await self.analyze_visual_lazy(
                    url,
                    priority="medium",
                    timeout=timeout_per_url
                )
        
        # Create tasks
        tasks = [analyze_with_semaphore(url) for url in urls]
        
        # Execute with gather
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Map results to URLs
        result_map = {}
        for url, result in zip(urls, results):
            if isinstance(result, Exception):
                result_map[url] = {"error": str(result)}
            else:
                result_map[url] = result
        
        return result_map

    async def cleanup_background_tasks(self) -> None:
        """Wait for all background tasks to complete."""
        if self._background_tasks:
            logger.info(f"Waiting for {len(self._background_tasks)} background tasks")
            await asyncio.gather(*self._background_tasks, return_exceptions=True)
            logger.info("All background tasks completed")


def get_lazy_visual_analyzer(
    screenshot_service=None,
    cnn_detector=None,
    logo_detector=None,
    cache_service=None,
) -> LazyVisualAnalyzer:
    """Get lazy visual analyzer instance."""
    return LazyVisualAnalyzer(
        screenshot_service=screenshot_service,
        cnn_detector=cnn_detector,
        logo_detector=logo_detector,
        cache_service=cache_service,
    )
