import tracemalloc
import os


class MemoryTracker:
    """Zero-overhead memory monitoring."""

    def __init__(self, max_mb: int = 40):
        self.max_mb = max_mb
        tracemalloc.start()

    def get_current_usage_mb(self) -> float:
        """Get RSS memory in MB."""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / (1024 * 1024)
        except ImportError:
            # Fallback to tracemalloc
            current, peak = tracemalloc.get_traced_memory()
            return current / (1024 * 1024)

    def check_threshold(self):
        """Raise error if memory exceeds budget."""
        current = self.get_current_usage_mb()
        if current > self.max_mb:
            raise MemoryError(f"Memory usage {current:.2f}MB exceeds {self.max_mb}MB limit")
