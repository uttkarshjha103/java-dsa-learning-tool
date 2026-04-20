"""URL Analysis Orchestrator - Coordinates multiple detection engines for <100ms response time."""

import logging
import time
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
import asyncio

from app.models.detection import DetectionResult, Verdict, URLAnalysisResult, ReputationScore
from app.services.url_analyzer import get_url_analyzer
from app.services.domain_reputation_scorer import get_domain_reputation_scorer
from app.services.ssl_validator import get_ssl_validator
from app.services.redirect_detector import get_redirect_detector
from app.services.whois_checker import get_whois_checker
from app.services.threat_intelligence_service import get_threat_intelligence_service
from app.services.cache_service import CacheService
from app.core.config import get_redis_manager

logger = logging.getLogger(__name__)

# Performance thresholds
MAX_ANALYSIS_TIME_MS = 100
CACHE_TTL_SECONDS = 24 * 3600  # 24 hours


class URLAnalysisOrchestrator:
    """
    Orchestrates URL analysis across multiple detection engines.
    
    Ensures <100ms response time through:
    - Parallel execution of detection engines
    - Redis caching of results
    - Timeout handling for slow operations
    - Lazy loading of optional analyses
    """

    def __init__(self):
        """Initialize orchestrator."""
        self.cache_service: Optional[CacheService] = None
        self._initialize_cache()

    def _initialize_cache(self):
        """Initialize cache service."""
        try:
            redis_manager = get_redis_manager()
            if redis_manager and redis_manager.is_connected:
                self.cache_service = CacheService(redis_manager.get_client())
        except Exception as e:
            logger.warning(f"Cache service not available: {e}")

    async def analyze_url(
        self,
        url: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> DetectionResult:
        """
        Analyze URL for phishing with <100ms response time.
        
        Args:
            url: URL to analyze
            user_id: User ID for audit logging
            context: Optional request context
            use_cache: Whether to use cached results
            
        Returns:
            DetectionResult with comprehensive analysis
            
        Raises:
            ValueError: If URL is invalid
        """
        start_time = time.time()
        scan_id = str(uuid.uuid4())

        try:
            # Validate URL
            if not url or not isinstance(url, str):
                raise ValueError("URL must be a non-empty string")

            # Check cache first
            if use_cache and self.cache_service:
                cached_result = await self._get_cached_result(url)
                if cached_result:
                    logger.debug(f"Cache hit for URL: {url}")
                    return cached_result

            # Run parallel analysis engines with timeout
            url_analysis, domain_reputation, threat_matches = await asyncio.wait_for(
                self._run_parallel_analysis(url),
                timeout=0.090  # 90ms timeout to leave 10ms buffer
            )

            # Determine verdict based on aggregated signals
            verdict = self._determine_verdict(
                url_analysis,
                domain_reputation,
                threat_matches
            )

            # Calculate confidence and risk score
            confidence = self._calculate_confidence(
                url_analysis,
                domain_reputation,
                threat_matches
            )

            risk_score = self._calculate_risk_score(
                url_analysis,
                domain_reputation,
                threat_matches
            )

            # Build detection result
            result = DetectionResult(
                scan_id=scan_id,
                url=url,
                verdict=verdict,
                confidence=confidence,
                risk_score=risk_score,
                url_analysis=url_analysis,
                threat_intel_matches=[m.get("source", "unknown") for m in threat_matches],
                recommended_action=self._get_recommended_action(verdict, confidence),
                timestamp=datetime.now(),
                analysis_time_ms=int((time.time() - start_time) * 1000)
            )

            # Verify response time
            if result.analysis_time_ms >= MAX_ANALYSIS_TIME_MS:
                logger.warning(
                    f"Analysis exceeded target time: {result.analysis_time_ms}ms "
                    f"(target: <{MAX_ANALYSIS_TIME_MS}ms)"
                )

            # Cache result
            if self.cache_service:
                await self._cache_result(url, result)

            logger.info(
                f"URL analysis completed: {url} | "
                f"Verdict: {verdict} | "
                f"Confidence: {confidence:.2f} | "
                f"Time: {result.analysis_time_ms}ms"
            )

            return result

        except asyncio.TimeoutError:
            logger.error(f"URL analysis timeout for: {url}")
            # Return result with timeout indicator
            return self._create_timeout_result(
                scan_id, url, start_time
            )
        except ValueError as e:
            logger.error(f"Invalid URL: {url} - {e}")
            raise
        except Exception as e:
            logger.error(f"Error analyzing URL {url}: {e}", exc_info=True)
            # Return result with error indicator
            return self._create_error_result(
                scan_id, url, str(e), start_time
            )

    async def _run_parallel_analysis(
        self,
        url: str
    ) -> tuple:
        """
        Run all detection engines in parallel.
        
        Args:
            url: URL to analyze
            
        Returns:
            Tuple of (url_analysis, domain_reputation, threat_matches)
        """
        try:
            # Create tasks for parallel execution
            url_analyzer = get_url_analyzer()
            domain_scorer = get_domain_reputation_scorer()
            threat_intel_service = await get_threat_intelligence_service()

            # Run in parallel with individual timeouts
            tasks = [
                asyncio.create_task(
                    self._run_with_timeout(
                        url_analyzer.analyze_url(url),
                        timeout=0.040,  # 40ms per engine
                        default=None
                    )
                ),
                asyncio.create_task(
                    self._run_with_timeout(
                        domain_scorer.score_domain(url.split('/')[2] if '://' in url else url),
                        timeout=0.030,  # 30ms for reputation
                        default=ReputationScore(
                            domain=url,
                            score=50.0,
                            is_phishing=False,
                            threat_count=0,
                            sources=[]
                        )
                    )
                ),
                asyncio.create_task(
                    self._run_with_timeout(
                        threat_intel_service.query_url(url),
                        timeout=0.020,  # 20ms for threat intel
                        default=[]
                    )
                ),
            ]

            results = await asyncio.gather(*tasks, return_exceptions=False)
            return results[0], results[1], results[2]

        except Exception as e:
            logger.error(f"Error in parallel analysis: {e}")
            raise

    async def _run_with_timeout(
        self,
        coro,
        timeout: float,
        default: Any = None
    ) -> Any:
        """
        Run coroutine with timeout and default fallback.
        
        Args:
            coro: Coroutine to run
            timeout: Timeout in seconds
            default: Default value if timeout occurs
            
        Returns:
            Result or default value
        """
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            logger.debug(f"Operation timed out after {timeout}s, using default")
            return default
        except Exception as e:
            logger.warning(f"Error in operation: {e}, using default")
            return default

    def _determine_verdict(
        self,
        url_analysis: Optional[Any],
        domain_reputation: Optional[ReputationScore],
        threat_matches: List[Dict[str, Any]]
    ) -> Verdict:
        """
        Determine phishing verdict based on analysis results.
        
        Args:
            url_analysis: URL analysis result
            domain_reputation: Domain reputation score
            threat_matches: Threat intelligence matches
            
        Returns:
            Verdict (PHISHING, LEGITIMATE, or SUSPICIOUS)
        """
        phishing_signals = 0
        total_signals = 0

        # Signal 1: URL analysis
        if url_analysis:
            total_signals += 1
            if url_analysis.is_phishing:
                phishing_signals += 1

        # Signal 2: Domain reputation
        if domain_reputation:
            total_signals += 1
            if domain_reputation.is_phishing or domain_reputation.score > 70:
                phishing_signals += 1

        # Signal 3: Threat intelligence matches
        if threat_matches:
            total_signals += 1
            if len(threat_matches) > 0:
                phishing_signals += 1

        # Decision logic
        if total_signals == 0:
            return Verdict.SUSPICIOUS

        signal_ratio = phishing_signals / total_signals

        if signal_ratio >= 0.7:
            return Verdict.PHISHING
        elif signal_ratio >= 0.4:
            return Verdict.SUSPICIOUS
        else:
            return Verdict.LEGITIMATE

    def _calculate_confidence(
        self,
        url_analysis: Optional[Any],
        domain_reputation: Optional[ReputationScore],
        threat_matches: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate confidence score for verdict.
        
        Args:
            url_analysis: URL analysis result
            domain_reputation: Domain reputation score
            threat_matches: Threat intelligence matches
            
        Returns:
            Confidence score (0-1)
        """
        confidences = []

        if url_analysis:
            # Normalize risk score to confidence
            confidences.append(min(url_analysis.risk_score / 100.0, 1.0))

        if domain_reputation:
            # Normalize reputation score to confidence
            confidences.append(min(domain_reputation.score / 100.0, 1.0))

        if threat_matches:
            # Confidence based on threat match count
            match_confidence = min(len(threat_matches) * 0.3, 1.0)
            confidences.append(match_confidence)

        if not confidences:
            return 0.5  # Default confidence

        return sum(confidences) / len(confidences)

    def _calculate_risk_score(
        self,
        url_analysis: Optional[Any],
        domain_reputation: Optional[ReputationScore],
        threat_matches: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate overall risk score (0-100).
        
        Args:
            url_analysis: URL analysis result
            domain_reputation: Domain reputation score
            threat_matches: Threat intelligence matches
            
        Returns:
            Risk score (0-100)
        """
        scores = []
        weights = []

        if url_analysis:
            scores.append(url_analysis.risk_score)
            weights.append(0.35)

        if domain_reputation:
            scores.append(domain_reputation.score)
            weights.append(0.40)

        if threat_matches:
            # Threat match risk score
            threat_score = min(len(threat_matches) * 20, 100)
            scores.append(threat_score)
            weights.append(0.25)

        if not scores:
            return 0.0

        # Normalize weights
        total_weight = sum(weights)
        normalized_weights = [w / total_weight for w in weights]

        # Calculate weighted average
        risk_score = sum(s * w for s, w in zip(scores, normalized_weights))
        return min(risk_score, 100.0)

    def _get_recommended_action(self, verdict: Verdict, confidence: float) -> str:
        """
        Get recommended action based on verdict and confidence.
        
        Args:
            verdict: Detection verdict
            confidence: Confidence score
            
        Returns:
            Recommended action string
        """
        if verdict == Verdict.PHISHING:
            if confidence > 0.9:
                return "BLOCK - High confidence phishing detected"
            else:
                return "BLOCK - Phishing detected"
        elif verdict == Verdict.SUSPICIOUS:
            if confidence > 0.7:
                return "WARN - Suspicious URL, user should verify"
            else:
                return "CAUTION - Some phishing indicators detected"
        else:
            return "ALLOW - URL appears legitimate"

    async def _get_cached_result(self, url: str) -> Optional[DetectionResult]:
        """
        Get cached analysis result.
        
        Args:
            url: URL to look up
            
        Returns:
            Cached DetectionResult or None
        """
        if not self.cache_service:
            return None

        try:
            cache_key = f"url_analysis:{url}"
            cached_data = await self.cache_service.get(cache_key)
            if cached_data:
                # Reconstruct DetectionResult from cached data
                return DetectionResult(**cached_data)
        except Exception as e:
            logger.warning(f"Error retrieving cached result: {e}")

        return None

    async def _cache_result(self, url: str, result: DetectionResult) -> None:
        """
        Cache analysis result.
        
        Args:
            url: URL analyzed
            result: DetectionResult to cache
        """
        if not self.cache_service:
            return

        try:
            cache_key = f"url_analysis:{url}"
            await self.cache_service.set(
                cache_key,
                result.dict(),
                ttl=CACHE_TTL_SECONDS
            )
        except Exception as e:
            logger.warning(f"Error caching result: {e}")

    def _create_timeout_result(
        self,
        scan_id: str,
        url: str,
        start_time: float
    ) -> DetectionResult:
        """
        Create result for timeout scenario.
        
        Args:
            scan_id: Scan ID
            url: URL analyzed
            start_time: Analysis start time
            
        Returns:
            DetectionResult with timeout indicator
        """
        return DetectionResult(
            scan_id=scan_id,
            url=url,
            verdict=Verdict.SUSPICIOUS,
            confidence=0.5,
            risk_score=50.0,
            url_analysis=None,
            threat_intel_matches=[],
            recommended_action="TIMEOUT - Analysis exceeded time limit, treating as suspicious",
            timestamp=datetime.now(),
            analysis_time_ms=int((time.time() - start_time) * 1000)
        )

    def _create_error_result(
        self,
        scan_id: str,
        url: str,
        error_msg: str,
        start_time: float
    ) -> DetectionResult:
        """
        Create result for error scenario.
        
        Args:
            scan_id: Scan ID
            url: URL analyzed
            error_msg: Error message
            start_time: Analysis start time
            
        Returns:
            DetectionResult with error indicator
        """
        return DetectionResult(
            scan_id=scan_id,
            url=url,
            verdict=Verdict.SUSPICIOUS,
            confidence=0.3,
            risk_score=30.0,
            url_analysis=None,
            threat_intel_matches=[],
            recommended_action=f"ERROR - Analysis failed: {error_msg}",
            timestamp=datetime.now(),
            analysis_time_ms=int((time.time() - start_time) * 1000)
        )


# Global instance
_orchestrator: Optional[URLAnalysisOrchestrator] = None


def get_url_analysis_orchestrator() -> URLAnalysisOrchestrator:
    """Get or create URL analysis orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = URLAnalysisOrchestrator()
    return _orchestrator
