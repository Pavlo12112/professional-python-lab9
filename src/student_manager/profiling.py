"""cProfile and tracemalloc helpers."""
from __future__ import annotations

import cProfile
import io
import pstats
import tracemalloc
from collections.abc import Callable

from student_manager.analytics import (
    generate_students,
    group_averages_python,
    ranking_python,
    search_by_group_python,
    statistics_python,
)


def profile_function(func: Callable, *args, top: int = 15, sort: str = "cumulative") -> str:
    profiler = cProfile.Profile()
    profiler.enable()
    func(*args)
    profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats(sort).print_stats(top)
    return stream.getvalue()


def measure_memory(func: Callable, *args) -> tuple[object, float, float]:
    """Return (result, current MB, peak MB) of Python-allocated memory."""
    tracemalloc.start()
    result = func(*args)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, current / 1024 / 1024, peak / 1024 / 1024


def top_memory_lines(func: Callable, *args, limit: int = 10) -> list[str]:
    tracemalloc.start()
    func(*args)
    snapshot = tracemalloc.take_snapshot()
    tracemalloc.stop()
    return [str(s) for s in snapshot.statistics("lineno")[:limit]]


def analytics_pipeline(students: list) -> dict:
    """Whole 'analytics of all students' scenario - what we profile.
    Test data is generated BEFORE profiling, so only analytics is measured."""
    gpas = [s.gpa for s in students]
    return {
        "search": len(search_by_group_python(students, "FeP-33")),
        "groups": group_averages_python(students),
        "stats": statistics_python(gpas),
        "ranking": ranking_python(students, 10),
    }


if __name__ == "__main__":
    data = generate_students(100_000)
    print(profile_function(analytics_pipeline, data))
    _, cur, peak = measure_memory(analytics_pipeline, data)
    print(f"Current: {cur:.2f} MB, Peak: {peak:.2f} MB")
    for line in top_memory_lines(analytics_pipeline, data):
        print(line)
