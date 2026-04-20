"""Load testing and performance benchmarking tests."""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from app.services.parallel_detection_engine import ParallelDetectionEngine
from app.services.url_analysis_orchestrator import URLAnalysisOrchestrator


@pytest.mark.asyncio
async def test_url_analysis_response_time():
    """Test URL analysis meets <100ms response time requirement."""
    # Mock services
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={
        "is_phishing": False,
        "risk_score": 20,
        "confidence": 0.8
    })
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={
        "score": 30,
        "is_phishing": False
    })
    
    threat_intel = AsyncMock()
    threat_intel.query_url = AsyncMock(return_value=[])
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer,
        threat_intel_service=threat_intel
    )
    
    # Measure response time
    start_time = time.perf_counter()
    result = await engine.analyze_url_parallel("https://example.com")
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Verify response time
    assert elapsed_ms < 100, f"Response time {elapsed_ms}ms exceeds 100ms target"
    assert result["execution_time_ms"] < 100


@pytest.mark.asyncio
async def test_concurrent_url_analysis():
    """Test concurrent URL analysis performance."""
    # Mock services
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={
        "is_phishing": False,
        "risk_score": 20
    })
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={
        "score": 30,
        "is_phishing": False
    })
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer
    )
    
    # Test concurrent requests
    urls = [f"https://example{i}.com" for i in range(10)]
    
    start_time = time.perf_counter()
    tasks = [engine.analyze_url_parallel(url) for url in urls]
    results = await asyncio.gather(*tasks)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Verify all completed
    assert len(results) == 10
    
    # Average time per request should be reasonable
    avg_time_per_request = elapsed_ms / 10
    assert avg_time_per_request < 150, f"Average time {avg_time_per_request}ms too high"


@pytest.mark.asyncio
async def test_high_load_url_analysis():
    """Test URL analysis under high load (100 concurrent requests)."""
    # Mock services with minimal delay
    url_analyzer = AsyncMock()
    
    async def fast_analyze(url):
        await asyncio.sleep(0.001)  # 1ms
        return {"is_phishing": False, "risk_score": 20}
    
    url_analyzer.analyze_url = fast_analyze
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={"score": 30})
    
    # Create engine
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer
    )
    
    # Test 100 concurrent requests
    urls = [f"https://example{i}.com" for i in range(100)]
    
    start_time = time.perf_counter()
    tasks = [engine.analyze_url_parallel(url) for url in urls]
    results = await asyncio.gather(*tasks)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Verify all completed
    assert len(results) == 100
    
    # Total time should be reasonable (parallel execution)
    assert elapsed_ms < 5000, f"High load test took {elapsed_ms}ms (too slow)"
    
    # Calculate throughput
    throughput = 100 / (elapsed_ms / 1000)  # requests per second
    assert throughput > 20, f"Throughput {throughput} req/s too low"


@pytest.mark.asyncio
async def test_email_analysis_response_time():
    """Test email analysis meets <500ms response time requirement."""
    # Mock NLP detector
    nlp_detector = AsyncMock()
    nlp_detector.classify_email = AsyncMock(return_value={
        "is_phishing": False,
        "confidence": 0.85
    })
    
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={
        "is_phishing": False,
        "risk_score": 20
    })
    
    # Create engine
    engine = ParallelDetectionEngine(
        nlp_detector=nlp_detector,
        url_analyzer=url_analyzer
    )
    
    # Email data
    email_data = {
        "body": "Test email content",
        "sender": "test@example.com",
        "subject": "Test Subject",
        "urls": ["https://example.com"]
    }
    
    # Measure response time
    start_time = time.perf_counter()
    result = await engine.analyze_email_parallel(email_data)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Verify response time
    assert elapsed_ms < 500, f"Email analysis {elapsed_ms}ms exceeds 500ms target"


@pytest.mark.asyncio
async def test_cache_performance():
    """Test cache hit performance."""
    from app.services.optimized_cache_strategy import OptimizedCacheStrategy
    
    # Mock Redis client
    redis_mock = AsyncMock()
    
    # Simulate fast cache hits
    import json
    redis_mock.get = AsyncMock(return_value=json.dumps({"cached": True}))
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Measure cache get performance
    start_time = time.perf_counter()
    for _ in range(100):
        await cache.get("test_key")
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Cache operations should be very fast
    avg_time = elapsed_ms / 100
    assert avg_time < 1, f"Cache get too slow: {avg_time}ms per operation"


@pytest.mark.asyncio
async def test_batch_cache_performance():
    """Test batch cache operations performance."""
    from app.services.optimized_cache_strategy import OptimizedCacheStrategy
    
    # Mock Redis client
    redis_mock = AsyncMock()
    
    import json
    redis_mock.mget = AsyncMock(return_value=[
        json.dumps({"key": f"value{i}"}) for i in range(100)
    ])
    
    cache = OptimizedCacheStrategy(redis_mock)
    
    # Measure batch get performance
    keys = [f"key_{i}" for i in range(100)]
    
    start_time = time.perf_counter()
    result = await cache.mget(keys)
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Batch operation should be fast
    assert elapsed_ms < 50, f"Batch cache get too slow: {elapsed_ms}ms"
    assert len(result) == 100


@pytest.mark.asyncio
async def test_parallel_engine_scalability():
    """Test parallel engine scales with number of engines."""
    # Mock engines with delays
    async def delayed_analyze(url):
        await asyncio.sleep(0.01)  # 10ms
        return {"is_phishing": False}
    
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = delayed_analyze
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = delayed_analyze
    
    threat_intel = AsyncMock()
    threat_intel.query_url = delayed_analyze
    
    # Create engine with 3 parallel engines
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer,
        threat_intel_service=threat_intel
    )
    
    # Measure parallel execution
    start_time = time.perf_counter()
    result = await engine.analyze_url_parallel("https://example.com")
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    
    # Parallel execution should be ~10ms (not 30ms sequential)
    # Allow some overhead
    assert elapsed_ms < 25, f"Parallel execution not efficient: {elapsed_ms}ms"


@pytest.mark.asyncio
async def test_throughput_benchmark():
    """Benchmark system throughput."""
    # Mock fast services
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={
        "is_phishing": False,
        "risk_score": 20
    })
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={
        "score": 30
    })
    
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer
    )
    
    # Measure throughput over 1 second
    request_count = 0
    start_time = time.perf_counter()
    
    while (time.perf_counter() - start_time) < 1.0:
        await engine.analyze_url_parallel(f"https://example{request_count}.com")
        request_count += 1
    
    elapsed = time.perf_counter() - start_time
    throughput = request_count / elapsed
    
    # Should handle at least 50 requests per second
    assert throughput >= 50, f"Throughput {throughput:.2f} req/s below target"


@pytest.mark.asyncio
async def test_memory_efficiency():
    """Test memory efficiency under load."""
    import sys
    
    # Mock services
    url_analyzer = AsyncMock()
    url_analyzer.analyze_url = AsyncMock(return_value={
        "is_phishing": False,
        "risk_score": 20
    })
    
    domain_scorer = AsyncMock()
    domain_scorer.score_domain = AsyncMock(return_value={"score": 30})
    
    engine = ParallelDetectionEngine(
        url_analyzer=url_analyzer,
        domain_reputation_scorer=domain_scorer
    )
    
    # Process many requests
    urls = [f"https://example{i}.com" for i in range(1000)]
    
    # Measure memory before
    import gc
    gc.collect()
    
    # Process requests
    tasks = [engine.analyze_url_parallel(url) for url in urls]
    results = await asyncio.gather(*tasks)
    
    # Verify all completed
    assert len(results) == 1000
    
    # Memory should be released after processing
    gc.collect()
    # Note: Actual memory measurement would require psutil or similar


def test_performance_benchmark_report():
    """Generate performance benchmark report."""
    from app.services.performance_profiler import PerformanceProfiler
    
    profiler = PerformanceProfiler()
    
    # Simulate some metrics
    profiler._record_metric("url_analysis", 45.0)
    profiler._record_metric("url_analysis", 50.0)
    profiler._record_metric("url_analysis", 48.0)
    
    profiler._record_metric("domain_reputation", 25.0)
    profiler._record_metric("domain_reputation", 28.0)
    
    # Generate report
    report = profiler.generate_report()
    
    assert "PERFORMANCE PROFILING REPORT" in report
    assert "url_analysis" in report
    assert "domain_reputation" in report
