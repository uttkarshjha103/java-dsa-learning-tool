"""Tests for parallel detection engine."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.parallel_detection_engine import ParallelDetectionEngine


@pytest.mark.asyncio
async def test_parallel_url_analysis():
    """Test parallel URL analysis with multiple engines."""
    # Mock engines
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={"is_phishing": False, "risk_score": 20})
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={"score": 30, "is_phishing": False})
    
    threat_intel = AsyncMock()
    threat_intel.query_url = AsyncMock(return_value=[])
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer,
        threat_intel_service=threat_intel
    )
    
    # Run analysis
    result = await engine.analyze_url_parallel("https://example.com")
    
    # Verify all engines were called
    url_analyzer.analyze_url.assert_called_once()
    domain_scorer.score_domain.assert_called_once()
    threat_intel.query_url.assert_called_once()
    
    # Verify results
    assert "url_analyzer" in result
    assert "domain_reputation" in result
    assert "threat_intel" in result
    assert "execution_time_ms" in result
    assert result["url_analyzer"]["success"] is True
    assert result["execution_time_ms"] < 100  # Should be fast


@pytest.mark.asyncio
async def test_parallel_analysis_with_timeout():
    """Test parallel analysis handles timeouts gracefully."""
    # Mock slow engine
    url_analyzer = AsyncMock()
    async def slow_analyze(url):
        await asyncio.sleep(1.0)  # Simulate slow operation
        return {"is_phishing": False}
    url_analyzer.analyze_url = slow_analyze
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={"score": 30})
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer
    )
    
    # Run analysis with short timeout
    result = await engine.analyze_url_parallel("https://example.com", timeout_ms=50)
    
    # Should timeout
    assert "error" in result or "url_analyzer" in result


@pytest.mark.asyncio
async def test_parallel_analysis_with_engine_failure():
    """Test parallel analysis handles engine failures gracefully."""
    # Mock failing engine
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(side_effect=Exception("Engine error"))
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={"score": 30})
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer
    )
    
    # Run analysis
    result = await engine.analyze_url_parallel("https://example.com")
    
    # Should handle failure gracefully
    assert "url_analyzer" in result
    assert result["url_analyzer"]["success"] is False
    assert "error" in result["url_analyzer"]
    
    # Other engines should still succeed
    assert "domain_reputation" in result
    assert result["domain_reputation"]["success"] is True


@pytest.mark.asyncio
async def test_parallel_email_analysis():
    """Test parallel email analysis."""
    # Mock NLP detector
    nlp_detector = AsyncMock()
    nlp_detector.classify_email = AsyncMock(return_value={
        "is_phishing": True,
        "confidence": 0.85
    })
    
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={"is_phishing": False})
    
    # Create engine
    engine = ParallelDetectionEngine(
        nlp_detector=nlp_detector,
        url_analyzer=url_analyzer
    )
    
    # Email data
    email_data = {
        "body": "Urgent: Verify your account",
        "sender": "phishing@evil.com",
        "subject": "Account Verification",
        "urls": ["https://evil.com/verify"]
    }
    
    # Run analysis
    result = await engine.analyze_email_parallel(email_data)
    
    # Verify engines were called
    nlp_detector.classify_email.assert_called_once()
    url_analyzer.analyze_url.assert_called_once()
    
    # Verify results
    assert "nlp_detector" in result
    assert "url_0" in result
    assert result["nlp_detector"]["success"] is True


@pytest.mark.asyncio
async def test_parallel_analysis_performance():
    """Test that parallel execution is faster than sequential."""
    # Mock engines with delays
    async def delayed_analyze(url):
        await asyncio.sleep(0.02)  # 20ms delay
        return {"is_phishing": False}
    
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = delayed_analyze
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = delayed_analyze
    
    threat_intel = AsyncMock()
    threat_intel.query_url = delayed_analyze
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer,
        threat_intel_service=threat_intel
    )
    
    # Run analysis
    result = await engine.analyze_url_parallel("https://example.com")
    
    # Parallel execution should be < 60ms (3 engines * 20ms would be 60ms sequential)
    # With parallel execution, should be ~20ms + overhead
    assert result["execution_time_ms"] < 50  # Allow some overhead
