"""Performance profiling utilities for hot code paths."""

import time
import logging
import functools
from typing import Callable, Dict, Any, Optional
from collections import defaultdict
import asyncio

logger = logging.getLogger(__name__)


class PerformanceProfiler:
    """
    Performance profiler for identifying and optimizing hot code paths.
    
    Features:
    - Function execution time tracking
    - Call count tracking
    - Hot path identification
    - Performance metrics reporting
    """

    def __init__(self):
        """Initialize performance profiler."""
        self.metrics = defaultdict(lambda: {
            "call_count": 0,
            "total_time_ms": 0.0,
            "min_time_ms": float('inf'),
            "max_time_ms": 0.0,
            "avg_time_ms": 0.0,
        })
        self._enabled = True

    def enable(self):
        """Enable profiling."""
        self._enabled = True
        logger.info("Performance profiling enabled")

    def disable(self):
        """Disable profiling."""
        self._enabled = False
        logger.info("Performance profiling disabled")

    def profile(self, func_name: Optional[str] = None):
        """
        Decorator to profile function execution.
        
        Args:
            func_name: Optional custom function name
            
        Returns:
            Decorated function
        """
        def decorator(func: Callable) -> Callable:
            name = func_name or f"{func.__module__}.{func.__name__}"
            
            if asyncio.iscoroutinefunction(func):
                @functools.wraps(func)
                async def async_wrapper(*args, **kwargs):
                    if not self._enabled:
                        return await func(*args, **kwargs)
                    
                    start_time = time.perf_counter()
                    try:
                        result = await func(*args, **kwargs)
                        return result
                    finally:
                        elapsed_ms = (time.perf_counter() - start_time) * 1000
                        self._record_metric(name, elapsed_ms)
                
                return async_wrapper
            else:
                @functools.wraps(func)
                def sync_wrapper(*args, **kwargs):
                    if not self._enabled:
                        return func(*args, **kwargs)
                    
                    start_time = time.perf_counter()
                    try:
                        result = func(*args, **kwargs)
                        return result
                    finally:
                        elapsed_ms = (time.perf_counter() - start_time) * 1000
                        self._record_metric(name, elapsed_ms)
                
                return sync_wrapper
        
        return decorator

    def _record_metric(self, func_name: str, elapsed_ms: float):
        """Record performance metric."""
        metric = self.metrics[func_name]
        
        metric["call_count"] += 1
        metric["total_time_ms"] += elapsed_ms
        metric["min_time_ms"] = min(metric["min_time_ms"], elapsed_ms)
        metric["max_time_ms"] = max(metric["max_time_ms"], elapsed_ms)
        metric["avg_time_ms"] = metric["total_time_ms"] / metric["call_count"]

    def get_metrics(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all performance metrics.
        
        Returns:
            Dictionary of metrics by function name
        """
        return dict(self.metrics)

    def get_hot_paths(self, top_n: int = 10) -> list:
        """
        Get top N hot code paths by total execution time.
        
        Args:
            top_n: Number of hot paths to return
            
        Returns:
            List of (function_name, metrics) tuples
        """
        sorted_metrics = sorted(
            self.metrics.items(),
            key=lambda x: x[1]["total_time_ms"],
            reverse=True
        )
        return sorted_metrics[:top_n]

    def get_slowest_functions(self, top_n: int = 10) -> list:
        """
        Get top N slowest functions by average execution time.
        
        Args:
            top_n: Number of functions to return
            
        Returns:
            List of (function_name, metrics) tuples
        """
        sorted_metrics = sorted(
            self.metrics.items(),
            key=lambda x: x[1]["avg_time_ms"],
            reverse=True
        )
        return sorted_metrics[:top_n]

    def get_most_called_functions(self, top_n: int = 10) -> list:
        """
        Get top N most frequently called functions.
        
        Args:
            top_n: Number of functions to return
            
        Returns:
            List of (function_name, metrics) tuples
        """
        sorted_metrics = sorted(
            self.metrics.items(),
            key=lambda x: x[1]["call_count"],
            reverse=True
        )
        return sorted_metrics[:top_n]

    def generate_report(self) -> str:
        """
        Generate performance profiling report.
        
        Returns:
            Formatted report string
        """
        report_lines = [
            "=" * 80,
            "PERFORMANCE PROFILING REPORT",
            "=" * 80,
            "",
            "HOT CODE PATHS (by total time):",
            "-" * 80,
        ]
        
        for func_name, metrics in self.get_hot_paths(10):
            report_lines.append(
                f"{func_name:50s} | "
                f"Calls: {metrics['call_count']:6d} | "
                f"Total: {metrics['total_time_ms']:8.2f}ms | "
                f"Avg: {metrics['avg_time_ms']:6.2f}ms"
            )
        
        report_lines.extend([
            "",
            "SLOWEST FUNCTIONS (by average time):",
            "-" * 80,
        ])
        
        for func_name, metrics in self.get_slowest_functions(10):
            report_lines.append(
                f"{func_name:50s} | "
                f"Avg: {metrics['avg_time_ms']:8.2f}ms | "
                f"Min: {metrics['min_time_ms']:6.2f}ms | "
                f"Max: {metrics['max_time_ms']:8.2f}ms"
            )
        
        report_lines.extend([
            "",
            "MOST CALLED FUNCTIONS:",
            "-" * 80,
        ])
        
        for func_name, metrics in self.get_most_called_functions(10):
            report_lines.append(
                f"{func_name:50s} | "
                f"Calls: {metrics['call_count']:8d} | "
                f"Total: {metrics['total_time_ms']:10.2f}ms"
            )
        
        report_lines.append("=" * 80)
        
        return "\n".join(report_lines)

    def reset(self):
        """Reset all metrics."""
        self.metrics.clear()
        logger.info("Performance metrics reset")

    def log_report(self):
        """Log performance report."""
        report = self.generate_report()
        logger.info(f"\n{report}")


# Global profiler instance
_profiler: Optional[PerformanceProfiler] = None


def get_profiler() -> PerformanceProfiler:
    """Get or create global profiler instance."""
    global _profiler
    if _profiler is None:
        _profiler = PerformanceProfiler()
    return _profiler


def profile(func_name: Optional[str] = None):
    """
    Convenience decorator for profiling.
    
    Usage:
        @profile()
        async def my_function():
            pass
    """
    profiler = get_profiler()
    return profiler.profile(func_name)


class PerformanceMonitor:
    """Context manager for monitoring code block performance."""

    def __init__(self, name: str, profiler: Optional[PerformanceProfiler] = None):
        """
        Initialize performance monitor.
        
        Args:
            name: Name of the code block
            profiler: Optional profiler instance
        """
        self.name = name
        self.profiler = profiler or get_profiler()
        self.start_time = None

    def __enter__(self):
        """Enter context."""
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context."""
        if self.start_time:
            elapsed_ms = (time.perf_counter() - self.start_time) * 1000
            self.profiler._record_metric(self.name, elapsed_ms)

    async def __aenter__(self):
        """Enter async context."""
        self.start_time = time.perf_counter()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit async context."""
        if self.start_time:
            elapsed_ms = (time.perf_counter() - self.start_time) * 1000
            self.profiler._record_metric(self.name, elapsed_ms)
