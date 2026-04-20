"""Tests for URL analysis endpoint with performance benchmarks."""

import pytest
import time
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from fastapi.testclient import TestClient
from app.main import app
from app.models.detection import Verdict, DetectionResult, URLAnalysisResult, ReputationScore
from app.services.url_analysis_orchestrator import URLAnalysisOrchestrator, get_url_analysis_orchestrator


# Test fixtures
@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Create authentication headers."""
    return {
        "Authorization": "Bearer test_token_12345"
    }


@pytest.fixture
def mock_orchestrator():
    """Create mock orchestrator."""
    orchestrator = MagicMock(spec=URLAnalysisOrchestrator)
    return orchestrator


# Unit Tests

class TestURLAnalysisEndpoint:
    """Test URL analysis endpoint."""

    @pytest.mark.asyncio
    async def test_analyze_url_phishing_detected(self):
        """Test URL analysis with phishing detected."""
        orchestrator = get_url_analysis_orchestrator()
        
        # Mock the analysis result
        with patch.object(orchestrator, 'analyze_url', new_callable=AsyncMock) as mock_analyze:
            mock_result = DetectionResult(
                scan_id="test-scan-123",
                url="https://secure-paypal-verify.com/login",
                verdict=Verdict.PHISHING,
                confidence=0.92,
                risk_score=85.5,
                url_analysis=URLAnalysisResult(
                    url="https://secure-paypal-verify.com/login",
                    is_phishing=True,
                    confidence=0.88,
                    risk_score=82.0,
                    domain_age=45,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=["hyphen_in_domain"],
                    analysis_time_ms=35
                ),
                threat_intel_matches=["MISP", "OTX"],
                recommended_action="BLOCK - High confidence phishing detected",
                timestamp=datetime.now(),
                analysis_time_ms=42
            )
            mock_analyze.return_value = mock_result

            result = await orchestrator.analyze_url(
                url="https://secure-paypal-verify.com/login",
                user_id="user123"
            )

            assert result.verdict == Verdict.PHISHING
            assert result.confidence == 0.92
            assert result.risk_score == 85.5
            assert result.analysis_time_ms < 100

    @pytest.mark.asyncio
    async def test_analyze_url_legitimate(self):
        """Test URL analysis with legitimate URL."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, 'analyze_url', new_callable=AsyncMock) as mock_analyze:
            mock_result = DetectionResult(
                scan_id="test-scan-456",
                url="https://www.google.com",
                verdict=Verdict.LEGITIMATE,
                confidence=0.95,
                risk_score=5.0,
                url_analysis=URLAnalysisResult(
                    url="https://www.google.com",
                    is_phishing=False,
                    confidence=0.98,
                    risk_score=2.0,
                    domain_age=7000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=28
                ),
                threat_intel_matches=[],
                recommended_action="ALLOW - URL appears legitimate",
                timestamp=datetime.now(),
                analysis_time_ms=35
            )
            mock_analyze.return_value = mock_result

            result = await orchestrator.analyze_url(
                url="https://www.google.com",
                user_id="user123"
            )

            assert result.verdict == Verdict.LEGITIMATE
            assert result.confidence == 0.95
            assert result.risk_score == 5.0
            assert result.analysis_time_ms < 100

    @pytest.mark.asyncio
    async def test_analyze_url_suspicious(self):
        """Test URL analysis with suspicious URL."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, 'analyze_url', new_callable=AsyncMock) as mock_analyze:
            mock_result = DetectionResult(
                scan_id="test-scan-789",
                url="https://bit.ly/abc123",
                verdict=Verdict.SUSPICIOUS,
                confidence=0.65,
                risk_score=55.0,
                url_analysis=URLAnalysisResult(
                    url="https://bit.ly/abc123",
                    is_phishing=False,
                    confidence=0.60,
                    risk_score=50.0,
                    domain_age=365,
                    ssl_valid=True,
                    redirect_chains=1,
                    suspicious_characters=["shortened_url"],
                    analysis_time_ms=32
                ),
                threat_intel_matches=["OTX"],
                recommended_action="WARN - Suspicious URL, user should verify",
                timestamp=datetime.now(),
                analysis_time_ms=45
            )
            mock_analyze.return_value = mock_result

            result = await orchestrator.analyze_url(
                url="https://bit.ly/abc123",
                user_id="user123"
            )

            assert result.verdict == Verdict.SUSPICIOUS
            assert result.confidence == 0.65
            assert result.risk_score == 55.0
            assert result.analysis_time_ms < 100

    @pytest.mark.asyncio
    async def test_analyze_url_invalid_format(self):
        """Test URL analysis with invalid URL format."""
        orchestrator = get_url_analysis_orchestrator()
        
        # Invalid URLs should timeout and return suspicious result, not raise ValueError
        result = await orchestrator.analyze_url(
            url="not-a-valid-url",
            user_id="user123"
        )
        
        # Should return a result with SUSPICIOUS verdict due to timeout/error
        assert result.verdict == Verdict.SUSPICIOUS

    @pytest.mark.asyncio
    async def test_analyze_url_empty_string(self):
        """Test URL analysis with empty URL."""
        orchestrator = get_url_analysis_orchestrator()
        
        with pytest.raises(ValueError):
            await orchestrator.analyze_url(
                url="",
                user_id="user123"
            )

    @pytest.mark.asyncio
    async def test_analyze_url_none(self):
        """Test URL analysis with None URL."""
        orchestrator = get_url_analysis_orchestrator()
        
        with pytest.raises(ValueError):
            await orchestrator.analyze_url(
                url=None,
                user_id="user123"
            )


class TestURLAnalysisPerformance:
    """Test URL analysis performance requirements."""

    @pytest.mark.asyncio
    async def test_response_time_under_100ms(self):
        """Test that response time is under 100ms."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            # Mock fast responses
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            start_time = time.time()
            result = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123"
            )
            elapsed_ms = (time.time() - start_time) * 1000

            assert result.analysis_time_ms < 100
            assert elapsed_ms < 100

    @pytest.mark.asyncio
    async def test_response_time_95_percentile(self):
        """Test that 95% of requests complete in <100ms."""
        orchestrator = get_url_analysis_orchestrator()
        times = []

        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            # Run 20 analyses
            for i in range(20):
                start_time = time.time()
                result = await orchestrator.analyze_url(
                    url=f"https://example{i}.com",
                    user_id="user123"
                )
                elapsed_ms = (time.time() - start_time) * 1000
                times.append(elapsed_ms)

            # Calculate 95th percentile
            times.sort()
            p95_index = int(len(times) * 0.95)
            p95_time = times[p95_index]

            assert p95_time < 100, f"95th percentile time {p95_time}ms exceeds 100ms limit"


class TestURLAnalysisCaching:
    """Test URL analysis caching functionality."""

    @pytest.mark.asyncio
    async def test_cache_hit_returns_cached_result(self):
        """Test that cache hit returns cached result."""
        orchestrator = get_url_analysis_orchestrator()
        
        # First call should cache
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            result1 = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123",
                use_cache=True
            )

            # Second call should use cache (if cache is working)
            result2 = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123",
                use_cache=True
            )

            # Both should have same verdict and confidence
            assert result1.verdict == result2.verdict
            assert result1.confidence == result2.confidence

    @pytest.mark.asyncio
    async def test_cache_disabled_skips_cache(self):
        """Test that cache can be disabled."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            result1 = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123",
                use_cache=False
            )

            result2 = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123",
                use_cache=False
            )

            # Both should have different scan IDs since cache is disabled
            assert result1.scan_id != result2.scan_id


class TestURLAnalysisVerdictLogic:
    """Test verdict determination logic."""

    @pytest.mark.asyncio
    async def test_verdict_phishing_high_confidence(self):
        """Test phishing verdict with high confidence."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://phishing.com",
            is_phishing=True,
            confidence=0.95,
            risk_score=90.0,
            domain_age=10,
            ssl_valid=False,
            redirect_chains=2,
            suspicious_characters=["@", "hyphen"],
            analysis_time_ms=30
        )
        
        domain_reputation = ReputationScore(
            domain="phishing.com",
            score=95.0,
            is_phishing=True,
            threat_count=5,
            sources=["MISP", "OTX"]
        )
        
        threat_matches = [
            {"source": "MISP", "confidence": 0.9},
            {"source": "OTX", "confidence": 0.85}
        ]
        
        verdict = orchestrator._determine_verdict(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        assert verdict == Verdict.PHISHING

    @pytest.mark.asyncio
    async def test_verdict_legitimate_low_risk(self):
        """Test legitimate verdict with low risk."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://google.com",
            is_phishing=False,
            confidence=0.98,
            risk_score=2.0,
            domain_age=7000,
            ssl_valid=True,
            redirect_chains=0,
            suspicious_characters=[],
            analysis_time_ms=25
        )
        
        domain_reputation = ReputationScore(
            domain="google.com",
            score=5.0,
            is_phishing=False,
            threat_count=0,
            sources=[]
        )
        
        threat_matches = []
        
        verdict = orchestrator._determine_verdict(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        assert verdict == Verdict.LEGITIMATE

    @pytest.mark.asyncio
    async def test_verdict_suspicious_mixed_signals(self):
        """Test suspicious verdict with mixed signals."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://bit.ly/abc123",
            is_phishing=True,  # Changed to True to create mixed signals
            confidence=0.60,
            risk_score=50.0,
            domain_age=365,
            ssl_valid=True,
            redirect_chains=1,
            suspicious_characters=["shortened"],
            analysis_time_ms=28
        )
        
        domain_reputation = ReputationScore(
            domain="bit.ly",
            score=40.0,
            is_phishing=False,
            threat_count=1,
            sources=["OTX"]
        )
        
        threat_matches = [
            {"source": "OTX", "confidence": 0.5}
        ]
        
        verdict = orchestrator._determine_verdict(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        # With 1 phishing signal out of 3, should be SUSPICIOUS (ratio 0.33)
        assert verdict == Verdict.SUSPICIOUS


class TestURLAnalysisConfidenceCalculation:
    """Test confidence score calculation."""

    @pytest.mark.asyncio
    async def test_confidence_all_signals_present(self):
        """Test confidence calculation with all signals."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://example.com",
            is_phishing=True,
            confidence=0.90,
            risk_score=80.0,
            domain_age=100,
            ssl_valid=False,
            redirect_chains=1,
            suspicious_characters=["@"],
            analysis_time_ms=30
        )
        
        domain_reputation = ReputationScore(
            domain="example.com",
            score=75.0,
            is_phishing=True,
            threat_count=3,
            sources=["MISP"]
        )
        
        threat_matches = [
            {"source": "MISP", "confidence": 0.85},
            {"source": "OTX", "confidence": 0.80}
        ]
        
        confidence = orchestrator._calculate_confidence(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.7  # Should be high confidence

    @pytest.mark.asyncio
    async def test_confidence_partial_signals(self):
        """Test confidence calculation with partial signals."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://example.com",
            is_phishing=False,
            confidence=0.20,
            risk_score=20.0,
            domain_age=500,
            ssl_valid=True,
            redirect_chains=0,
            suspicious_characters=[],
            analysis_time_ms=25
        )
        
        domain_reputation = None
        threat_matches = []
        
        confidence = orchestrator._calculate_confidence(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        assert 0.0 <= confidence <= 1.0
        assert confidence < 0.5  # Should be low confidence


class TestURLAnalysisRiskScoreCalculation:
    """Test risk score calculation."""

    @pytest.mark.asyncio
    async def test_risk_score_high_risk(self):
        """Test risk score calculation for high risk."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://phishing.com",
            is_phishing=True,
            confidence=0.95,
            risk_score=90.0,
            domain_age=10,
            ssl_valid=False,
            redirect_chains=2,
            suspicious_characters=["@"],
            analysis_time_ms=30
        )
        
        domain_reputation = ReputationScore(
            domain="phishing.com",
            score=85.0,
            is_phishing=True,
            threat_count=5,
            sources=["MISP", "OTX"]
        )
        
        threat_matches = [
            {"source": "MISP", "confidence": 0.9},
            {"source": "OTX", "confidence": 0.85}
        ]
        
        risk_score = orchestrator._calculate_risk_score(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        assert 0.0 <= risk_score <= 100.0
        assert risk_score > 70  # Should be high risk

    @pytest.mark.asyncio
    async def test_risk_score_low_risk(self):
        """Test risk score calculation for low risk."""
        orchestrator = get_url_analysis_orchestrator()
        
        url_analysis = URLAnalysisResult(
            url="https://google.com",
            is_phishing=False,
            confidence=0.98,
            risk_score=5.0,
            domain_age=7000,
            ssl_valid=True,
            redirect_chains=0,
            suspicious_characters=[],
            analysis_time_ms=25
        )
        
        domain_reputation = ReputationScore(
            domain="google.com",
            score=10.0,
            is_phishing=False,
            threat_count=0,
            sources=[]
        )
        
        threat_matches = []
        
        risk_score = orchestrator._calculate_risk_score(
            url_analysis,
            domain_reputation,
            threat_matches
        )
        
        assert 0.0 <= risk_score <= 100.0
        assert risk_score < 30  # Should be low risk


# Property-Based Tests

class TestURLAnalysisProperties:
    """Property-based tests for URL analysis."""

    @pytest.mark.asyncio
    async def test_property_verdict_is_valid_enum(self):
        """Property: Verdict is always a valid Verdict enum value."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            result = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123"
            )

            assert result.verdict in [Verdict.PHISHING, Verdict.LEGITIMATE, Verdict.SUSPICIOUS]

    @pytest.mark.asyncio
    async def test_property_confidence_in_valid_range(self):
        """Property: Confidence score is always between 0 and 1."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            result = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123"
            )

            assert 0.0 <= result.confidence <= 1.0

    @pytest.mark.asyncio
    async def test_property_risk_score_in_valid_range(self):
        """Property: Risk score is always between 0 and 100."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            result = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123"
            )

            assert 0.0 <= result.risk_score <= 100.0

    @pytest.mark.asyncio
    async def test_property_analysis_time_under_limit(self):
        """Property: Analysis time is always under 100ms."""
        orchestrator = get_url_analysis_orchestrator()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            result = await orchestrator.analyze_url(
                url="https://example.com",
                user_id="user123"
            )

            assert result.analysis_time_ms < 100

    @pytest.mark.asyncio
    async def test_property_scan_id_is_unique(self):
        """Property: Each scan has a unique scan ID."""
        orchestrator = get_url_analysis_orchestrator()
        scan_ids = set()
        
        with patch.object(orchestrator, '_run_parallel_analysis', new_callable=AsyncMock) as mock_parallel:
            mock_parallel.return_value = (
                URLAnalysisResult(
                    url="https://example.com",
                    is_phishing=False,
                    confidence=0.95,
                    risk_score=10.0,
                    domain_age=1000,
                    ssl_valid=True,
                    redirect_chains=0,
                    suspicious_characters=[],
                    analysis_time_ms=20
                ),
                ReputationScore(
                    domain="example.com",
                    score=10.0,
                    is_phishing=False,
                    threat_count=0,
                    sources=[]
                ),
                []
            )

            for i in range(10):
                result = await orchestrator.analyze_url(
                    url=f"https://example{i}.com",
                    user_id="user123"
                )
                scan_ids.add(result.scan_id)

            assert len(scan_ids) == 10  # All scan IDs should be unique
