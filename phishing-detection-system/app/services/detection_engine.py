"""Main detection engine orchestrator."""

import time
import uuid
from datetime import datetime
from typing import Optional

from app.core.logging import get_logger
from app.models.detection import DetectionResult, Verdict
from app.services.url_analyzer import URLAnalyzer

logger = get_logger(__name__)


class DetectionEngine:
    """Main detection engine for orchestrating analysis."""

    def __init__(self, cache_service, url_analyzer: URLAnalyzer):
        """Initialize detection engine."""
        self.cache = cache_service
        self.url_analyzer = url_analyzer

    async def analyze_url(self, url: str, user_id: str) -> DetectionResult:
        """Analyze URL for phishing."""
        start_time = time.time()
        scan_id = str(uuid.uuid4())

        # Check cache first
        cache_key = self.cache.get_cache_key("url_analysis", url)
        cached_result = await self.cache.get(cache_key)
        if cached_result:
            logger.info(f"Cache hit for URL: {url}")
            return DetectionResult(**cached_result)

        # Perform URL analysis
        url_analysis = await self.url_analyzer.analyze(url)

        # Determine verdict based on analysis
        verdict = self._determine_verdict(url_analysis)
        confidence = url_analysis.confidence
        risk_score = url_analysis.risk_score

        # Create detection result
        analysis_time_ms = int((time.time() - start_time) * 1000)
        result = DetectionResult(
            scan_id=scan_id,
            url=url,
            verdict=verdict,
            confidence=confidence,
            risk_score=risk_score,
            url_analysis=url_analysis,
            recommended_action=self._get_recommended_action(verdict),
            timestamp=datetime.utcnow(),
            analysis_time_ms=analysis_time_ms,
        )

        # Cache result
        await self.cache.set(cache_key, result.model_dump())

        logger.info(
            f"URL analysis completed: {url} - Verdict: {verdict} - Time: {analysis_time_ms}ms"
        )

        return result

    def _determine_verdict(self, url_analysis) -> Verdict:
        """Determine verdict based on analysis results."""
        if url_analysis.is_phishing:
            return Verdict.PHISHING
        elif url_analysis.risk_score > 50:
            return Verdict.SUSPICIOUS
        else:
            return Verdict.LEGITIMATE

    def _get_recommended_action(self, verdict: Verdict) -> str:
        """Get recommended action based on verdict."""
        if verdict == Verdict.PHISHING:
            return "Block access and report to administrator"
        elif verdict == Verdict.SUSPICIOUS:
            return "Proceed with caution and verify domain"
        else:
            return "Safe to proceed"
