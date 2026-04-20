"""Tests for performance profiler."""

import pytest
import asyncio
import time
from app.services.performance_profiler import PerformanceProfiler, PerformanceMonitor, profile


def test_profiler_initialization():
    """Test profiler initialization."""
    profiler = PerformanceProfiler()
    
    assert profiler._enabled is True
    assert len(profiler.metrics) == 0


def test_profiler_enable_disable():
    """Test enabling and disabling profiler."""
    profiler = PerformanceProfiler()
    
    profiler.disable()
    assert profiler._enabled is False
    
    profiler.enable()
    assert profiler._enabled is True


def test_profile_sync_function():
    """Test profiling synchronous function."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("test_func")
    def test_function():
        time.sleep(0.01)  # 10ms
        return "result"
    
    # Call function
    result = test_function()
    
    assert result == "result"
    
    # Check metrics
    metrics = profiler.get_metrics()
    assert "test_func" in metrics
    assert metrics["test_func"]["call_count"] == 1
    assert metrics["test_func"]["avg_time_ms"] >= 10  # At least 10ms


@pytest.mark.asyncio
async def test_profile_async_function():
    """Test profiling asynchronous function."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("async_test_func")
    async def async_test_function():
        await asyncio.sleep(0.01)  # 10ms
        return "async_result"
    
    # Call function
    result = await async_test_function()
    
    assert result == "async_result"
    
    # Check metrics
    metrics = profiler.get_metrics()
    assert "async_test_func" in metrics
    assert metrics["async_test_func"]["call_count"] == 1
    assert metrics["async_test_func"]["avg_time_ms"] >= 10


def test_multiple_calls():
    """Test profiling multiple function calls."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("multi_call_func")
    def test_function():
        time.sleep(0.001)
        return "result"
    
    # Call multiple times
    for _ in range(5):
        test_function()
    
    # Check metrics
    metrics = profiler.get_metrics()
    assert metrics["multi_call_func"]["call_count"] == 5
    assert metrics["multi_call_func"]["total_time_ms"] > 0


def test_get_hot_paths():
    """Test getting hot code paths."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("slow_func")
    def slow_function():
        time.sleep(0.02)
    
    @profiler.profile("fast_func")
    def fast_function():
        time.sleep(0.001)
    
    # Call functions
    slow_function()
    slow_function()
    fast_function()
    
    # Get hot paths
    hot_paths = profiler.get_hot_paths(top_n=2)
    
    assert len(hot_paths) == 2
    assert hot_paths[0][0] == "slow_func"  # Slowest should be first


def test_get_slowest_functions():
    """Test getting slowest functions."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("very_slow")
    def very_slow_function():
        time.sleep(0.03)
    
    @profiler.profile("somewhat_slow")
    def somewhat_slow_function():
        time.sleep(0.01)
    
    # Call functions
    very_slow_function()
    somewhat_slow_function()
    
    # Get slowest
    slowest = profiler.get_slowest_functions(top_n=2)
    
    assert len(slowest) == 2
    assert slowest[0][0] == "very_slow"


def test_get_most_called_functions():
    """Test getting most called functions."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("frequent_func")
    def frequent_function():
        pass
    
    @profiler.profile("rare_func")
    def rare_function():
        pass
    
    # Call functions
    for _ in range(10):
        frequent_function()
    
    rare_function()
    
    # Get most called
    most_called = profiler.get_most_called_functions(top_n=2)
    
    assert len(most_called) == 2
    assert most_called[0][0] == "frequent_func"
    assert most_called[0][1]["call_count"] == 10


def test_generate_report():
    """Test generating performance report."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("test_func")
    def test_function():
        time.sleep(0.001)
    
    # Call function
    test_function()
    
    # Generate report
    report = profiler.generate_report()
    
    assert "PERFORMANCE PROFILING REPORT" in report
    assert "HOT CODE PATHS" in report
    assert "SLOWEST FUNCTIONS" in report
    assert "MOST CALLED FUNCTIONS" in report
    assert "test_func" in report


def test_reset_metrics():
    """Test resetting metrics."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("test_func")
    def test_function():
        pass
    
    # Call function
    test_function()
    
    # Verify metrics exist
    assert len(profiler.get_metrics()) > 0
    
    # Reset
    profiler.reset()
    
    # Verify metrics cleared
    assert len(profiler.get_metrics()) == 0


def test_performance_monitor_sync():
    """Test performance monitor context manager (sync)."""
    profiler = PerformanceProfiler()
    
    with PerformanceMonitor("test_block", profiler):
        time.sleep(0.01)
    
    # Check metrics
    metrics = profiler.get_metrics()
    assert "test_block" in metrics
    assert metrics["test_block"]["call_count"] == 1


@pytest.mark.asyncio
async def test_performance_monitor_async():
    """Test performance monitor context manager (async)."""
    profiler = PerformanceProfiler()
    
    async with PerformanceMonitor("async_test_block", profiler):
        await asyncio.sleep(0.01)
    
    # Check metrics
    metrics = profiler.get_metrics()
    assert "async_test_block" in metrics
    assert metrics["async_test_block"]["call_count"] == 1


def test_profiler_disabled():
    """Test that profiling doesn't record when disabled."""
    profiler = PerformanceProfiler()
    profiler.disable()
    
    @profiler.profile("disabled_func")
    def test_function():
        time.sleep(0.001)
    
    # Call function
    test_function()
    
    # Metrics should be empty
    assert len(profiler.get_metrics()) == 0


def test_min_max_tracking():
    """Test min and max time tracking."""
    profiler = PerformanceProfiler()
    
    @profiler.profile("variable_time_func")
    def test_function(sleep_time):
        time.sleep(sleep_time)
    
    # Call with different times
    test_function(0.001)  # 1ms
    test_function(0.005)  # 5ms
    test_function(0.003)  # 3ms
    
    # Check min/max
    metrics = profiler.get_metrics()
    assert metrics["variable_time_func"]["min_time_ms"] >= 1
    assert metrics["variable_time_func"]["max_time_ms"] >= 5
    assert metrics["variable_time_func"]["min_time_ms"] < metrics["variable_time_func"]["max_time_ms"]
