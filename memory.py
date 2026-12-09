"""Measure peak memory two ways: Python objects (tracemalloc) and the whole process (RSS)."""
import resource, sys, time, tracemalloc

def start():
    tracemalloc.start()
    return time.perf_counter()

def report(label: str, started: float) -> None:
    _, python_peak = tracemalloc.get_traced_memory()
    rss_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss_mb = rss_peak / 1e6 if sys.platform == "darwin" else rss_peak / 1e3  # macOS: bytes, Linux: KB
    print(f"{label}: {time.perf_counter() - started:.1f} s | "
          f"Python peak {python_peak / 1e6:.1f} MB | process peak {rss_mb:.0f} MB")