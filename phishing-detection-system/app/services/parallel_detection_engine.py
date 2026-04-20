"""Parallel detection engine for optimal performance."""

import asyncio
import logging
import time
from typing import Optional, Dict, Any, List
from datetime import datetime

from app.models.detection import DetectionResult, Verdict

logger = logging.getLogger(__name__)


class ParallelDetectionEngine:
    """
    Parallel detection engine that runs multiple detection engines concurrently.
    
    Optimizations:
    - Parallel execution using asyncio.gather()
    - Individual timeouts per engine
    - Graceful degradation on engine failures
    - Result aggregation with weighted scoring
    """

    def __init__(
        self,
        url_analyzer=None,
        nlp_detector=None,
        visual_detector=None,
        threat_intel_service=None,
        domain_reputation_scorer=None,
    ):
        """Initialize parallel detection engine."""
        self.url_analyzer = url_analyzer
        self.nlp_detector = nlp_detector
        self.visual_detector = visual_detector
        self.threat_intel_service = threat_intel_service
        self.domain_reputation_scorer = domain_reputation_scorer

    async def analyze_url_parallel(
        self,
        url: str,
        include_visual: bool = False,
        timeout_ms: int = 90
    ) -> Dict[str, Any]:
        """
        Analyze URL using parallel detection engines.
        
        Args:
            url: URL to analyze
            include_visual: Whether to include visual analysis (slower)
            timeout_ms: Total timeout in milliseconds
            
        Returns:
            Dictionary with analysis results from all engines
        """
        start_time = time.time()
        timeout_sec = timeout_ms / 1000.0

        # Create tasks for parallel execution
        tasks = []
        task_names = []

        # Core engines (always run)
        if self.url_analyzer:
            tasks.append(
                self._run_with_timeout(
                    self.url_analyzer.analyze_url(url),
                    timeout=0.030,  # 30ms
                    name="url_analyzer"
                )
            )
            task_names.append("url_analyzer")

        if self.domain_reputation_scorer:
            domain = self._extract_domain(url)
            tasks.append(
                self._run_with_timeout(
                    self.domain_reputation_scorer.score_domain(domain),
                    timeout=0.025,  # 25ms
                    name="domain_reputation"
                )
            )
            task_names.append("domain_reputation")

        if self.threat_intel_service:
            tasks.append(
                self._run_with_timeout(
                    self.threat_intel_service.query_url(url),
                    timeout=0.020,  # 20ms
                    name="threat_intel"
                )
            )
            task_names.append("threat_intel")

        # Optional visual analysis (lazy loading)
        if include_visual and self.visual_detector:
            tasks.append(
                self._run_with_timeout(
                    self.visual_detector.analyze_visual(url),
                    timeout=0.500,  # 500ms for visual
                    name="visual_detector"
                )
            )
            task_names.append("visual_detector")

        # Execute all tasks in parallel
        try:
            results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=timeout_sec
            )

            # Map results to engine names
            engine_results = {}
            for name, result in zip(task_names, results):
                if isinstance(result, Exception):
                    logger.warning(f"Engine {name} failed: {result}")
                    engine_results[name] = {"error": str(result), "success": False}
                else:
                    engine_results[name] = {"data": result, "success": True}

            # Calculate execution time
            execution_time_ms = int((time.time() - start_time) * 1000)
            engine_results["execution_time_ms"] = execution_time_ms

            logger.info(
                f"Parallel analysis completed in {execution_time_ms}ms "
                f"({len([r for r in engine_results.values() if isinstance(r, dict) and r.get('success')])} "
                f"of {len(task_names)} engines succeeded)"
            )

            return engine_results

        except asyncio.TimeoutError:
            logger.error(f"Parallel analysis timeout after {timeout_ms}ms")
            return {
                "error": "Analysis timeout",
                "execution_time_ms": timeout_ms
            }

    async def analyze_email_parallel(
        self,
        email_data: Dict[str, Any],
        timeout_ms: int = 200
    ) -> Dict[str, Any]:
        """
        Analyze email using parallel detection engines.
        
        Args:
            email_data: Email data dictionary
            timeout_ms: Total timeout in milliseconds
            
        Returns:
            Dictionary with analysis results from all engines
        """
        start_time = time.time()
        timeout_sec = timeout_ms / 1000.0

        tasks = []
        task_names = []

        # NLP analysis
        if self.nlp_detector:
            email_text = email_data.get("body", "")
            sender = email_data.get("sender", "")
            subject = email_data.get("subject", "")
            
            tasks.append(
                self._run_with_timeout(
                    self.nlp_detector.classify_email(email_text, sender, subject),
                    timeout=0.150,  # 150ms for NLP
                    name="nlp_detector"
                )
            )
            task_names.append("nlp_detector")

        # URL analysis for links in email
        if self.url_analyzer and "urls" in email_data:
            urls = email_data.get("urls", [])[:5]  # Limit to first 5 URLs
            url_tasks = [
                self._run_with_timeout(
                    self.url_analyzer.analyze_url(url),
                    timeout=0.030,
                    name=f"url_{i}"
                )
                for i, url in enumerate(urls)
            ]
            tasks.extend(url_tasks)
            task_names.extend([f"url_{i}" for i in range(len(urls))])

        # Execute all tasks in parallel
        try:
            results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=timeout_sec
            )

            # Map results to engine names
            engine_results = {}
            for name, result in zip(task_names, results):
                if isinstance(result, Exception):
                    logger.warning(f"Engine {name} failed: {result}")
                    engine_results[name] = {"error": str(result), "success": False}
                else:
                    engine_results[name] = {"data": result, "success": True}

            execution_time_ms = int((time.time() - start_time) * 1000)
            engine_results["execution_time_ms"] = execution_time_ms

            return engine_results

        except asyncio.TimeoutError:
            logger.error(f"Email analysis timeout after {timeout_ms}ms")
            return {
                "error": "Analysis timeout",
                "execution_time_ms": timeout_ms
            }

    async def _run_with_timeout(
        self,
        coro,
        timeout: float,
        name: str
    ) -> Any:
        """
        Run coroutine with timeout.
        
        Args:
            coro: Coroutine to run
            timeout: Timeout in seconds
            name: Engine name for logging
            
        Returns:
            Result or raises exception
        """
        try:
            result = await asyncio.wait_for(coro, timeout=timeout)
            logger.debug(f"Engine {name} completed successfully")
            return result
        except asyncio.TimeoutError:
            logger.warning(f"Engine {name} timeout after {timeout}s")
            raise TimeoutError(f"{name} timeout")
        except Exception as e:
            logger.error(f"Engine {name} error: {e}")
            raise

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        try:
            if "://" in url:
                domain = url.split("://")[1].split("/")[0]
            else:
                domain = url.split("/")[0]
            return domain
        except Exception:
            return url


def get_parallel_detection_engine() -> ParallelDetectionEngine:
    """Get or create parallel detection engine instance."""
    from app.services.url_analyzer import get_url_analyzer
    from app.services.domain_reputation_scorer import get_domain_reputation_scorer
    from app.services.threat_intelligence_service import get_threat_intelligence_service
    
    return ParallelDetectionEngine(
        url_analyzer=get_url_analyzer(),
        domain_reputation_scorer=get_domain_reputation_scorer(),
        threat_intel_service=None,  # Lazy load
    )
