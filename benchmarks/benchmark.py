"""Benchmark framework: runs experiments, saves CSV, prints tables, draws charts.

Run from project root:   python benchmarks/benchmark.py [--quick]
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import tempfile
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from student_manager.analytics import (  # noqa: E402
    calculate_scores_numpy, calculate_scores_sequential, generate_grades,
    generate_students, group_averages_numpy, group_averages_python,
    search_by_group_python, statistics_numpy, statistics_python,
)
from student_manager.parallel import (  # noqa: E402
    calculate_scores_processes, calculate_scores_threads, load_files_sequential,
    load_files_threads, run_counter, statistics_processes, write_student_files,
)
from student_manager.profiling import measure_memory  # noqa: E402
from student_manager.services import StudentService  # noqa: E402

RESULTS = ROOT / "benchmarks" / "results"


def timeit_repeated(func, *args, repeats: int = 5) -> tuple[list[float], float]:
    """Return (all run times, peak MB of one separate traced run)."""
    times = []
    for _ in range(repeats):
        start = perf_counter()
        func(*args)
        times.append(perf_counter() - start)
    _, _, peak = measure_memory(func, *args)
    return times, peak


def close(a, b) -> bool:
    if isinstance(a, dict):
        return all(abs(a[k] - b[k]) < 1e-6 for k in a)
    return bool(np.allclose(a, b))


def run(sizes_scores, sizes_stats, workers_list, repeats) -> list[dict]:
    rows: list[dict] = []

    def record(exp, size, method, workers, times, peak, baseline):
        m = mean(times)
        rows.append({"experiment": exp, "data_size": size, "method": method,
                     "workers": workers,
                     **{f"run{i+1}": round(t, 6) for i, t in enumerate(times)},
                     "mean_s": round(m, 6), "peak_mem_mb": round(peak, 2),
                     "speedup": round(baseline / m, 2)})
        print(f"{exp:11} n={size:>9} {method:16} w={workers!s:>2}  mean={m:9.4f}s  x{baseline/m:7.2f}")

    # 1) CPU-bound: per-student score
    for n in sizes_scores:
        grades = generate_grades(n)
        expected = calculate_scores_sequential(grades)
        t, p = timeit_repeated(calculate_scores_sequential, grades, repeats=repeats)
        base = mean(t)
        record("cpu_score", n, "python_loops", 1, t, p, base)
        for w in workers_list:
            for name, fn in (("threads", calculate_scores_threads),
                             ("processes", calculate_scores_processes)):
                assert close(fn(grades, w), expected), f"{name} wrong result"
                t, p = timeit_repeated(fn, grades, w, repeats=repeats)
                record("cpu_score", n, name, w, t, p, base)
        assert close(calculate_scores_numpy(grades), expected)
        t, p = timeit_repeated(calculate_scores_numpy, grades, repeats=repeats)
        record("cpu_score", n, "numpy", "-", t, p, base)

    # 2) statistics: avg/min/max/std
    for n in sizes_stats:
        grades = generate_grades(n)
        expected = statistics_python(grades)
        t, p = timeit_repeated(statistics_python, grades, repeats=repeats)
        base = mean(t)
        record("statistics", n, "python_loops", 1, t, p, base)
        assert close(statistics_numpy(grades), expected)
        t, p = timeit_repeated(statistics_numpy, grades, repeats=repeats)
        record("statistics", n, "numpy_from_list", "-", t, p, base)
        arr = np.asarray(grades)
        t, p = timeit_repeated(statistics_numpy, arr, repeats=repeats)
        record("statistics", n, "numpy_array", "-", t, p, base)
        for w in (2, 4):
            assert close(statistics_processes(grades, w), expected)
            t, p = timeit_repeated(statistics_processes, grades, w, repeats=repeats)
            record("statistics", n, "processes", w, t, p, base)

    # 3) group averages + search by group
    for n in sizes_stats:
        students = generate_students(n)
        groups = np.array([s.group for s in students])
        gpas = np.array([s.gpa for s in students])
        t, p = timeit_repeated(group_averages_python, students, repeats=repeats)
        base = mean(t)
        record("group_avg", n, "python_loops", 1, t, p, base)
        t, p = timeit_repeated(group_averages_numpy, groups, gpas, repeats=repeats)
        record("group_avg", n, "numpy", "-", t, p, base)
        t, p = timeit_repeated(search_by_group_python, students, "FeP-33", repeats=repeats)
        record("search_group", n, "python_loops", 1, t, p, 1 * mean(t))

    # 4) I/O-bound: loading several files (latency simulates slow source)
    with tempfile.TemporaryDirectory() as tmp:
        paths = write_student_files(Path(tmp), files=16, rows=5000)
        for latency in (0.0, 0.05):
            exp = f"io_lat{int(latency*1000)}ms"
            t, p = timeit_repeated(load_files_sequential, paths, latency, repeats=repeats)
            base = mean(t)
            record(exp, 16 * 5000, "sequential", 1, t, p, base)
            for w in (2, 4, 8):
                t, p = timeit_repeated(load_files_threads, paths, w, latency, repeats=repeats)
                record(exp, 16 * 5000, "threads", w, t, p, base)

    # 5) caching
    n = sizes_stats[-1] if len(sizes_stats) else 100_000
    service = StudentService()
    for s in generate_students(n):
        service._students.append(s)
    t, p = timeit_repeated(service.group_average, "FeP-33", repeats=repeats)
    base = mean(t)
    record("cache", n, "uncached", 1, t, p, base)
    service.cached_group_average("FeP-33")  # warm up
    t, p = timeit_repeated(service.cached_group_average, "FeP-33", repeats=repeats)
    record("cache", n, "warm_cache", 1, t, p, base)
    print("cache_info:", service.cache_info())
    before = service.cached_group_average("FeP-33")
    idx = next(i for i, st in enumerate(service._students) if st.group == "FeP-33")
    service.update_gpa(idx, 100.0)
    after = service.cached_group_average("FeP-33")
    print(f"invalidation: avg before={before:.4f}, after update_gpa={after:.4f}, "
          f"expected={service.group_average('FeP-33'):.4f}")

    # 6) race condition
    print("race: expected", 8 * 2000, "unsafe =", run_counter(False), "safe =", run_counter(True))
    return rows


def save_csv(rows: list[dict]) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "benchmark_results.csv"
    fields = sorted({k for r in rows for k in r},
                    key=lambda k: (k not in ("experiment", "data_size", "method", "workers"), k))
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return path


def make_charts(rows: list[dict]) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed - charts skipped (pip install matplotlib)")
        return
    cpu = [r for r in rows if r["experiment"] == "cpu_score"]
    if not cpu:
        return
    nmax = max(r["data_size"] for r in cpu)
    sel = [r for r in cpu if r["data_size"] == nmax]
    labels = [f'{r["method"]}\nw={r["workers"]}' for r in sel]
    plt.figure(figsize=(10, 5))
    plt.bar(labels, [r["mean_s"] for r in sel])
    plt.ylabel("mean time, s"); plt.title(f"Execution time, n={nmax}")
    plt.xticks(fontsize=7); plt.tight_layout()
    plt.savefig(RESULTS / "execution_time.png", dpi=150); plt.close()
    plt.figure(figsize=(7, 4))
    for method in ("threads", "processes"):
        pts = [(r["workers"], r["speedup"]) for r in sel if r["method"] == method]
        plt.plot(*zip(*pts), marker="o", label=method)
    plt.axhline(1.0, ls="--", c="gray"); plt.xlabel("workers"); plt.ylabel("speedup")
    plt.title(f"Speedup vs workers, n={nmax}"); plt.legend(); plt.tight_layout()
    plt.savefig(RESULTS / "speedup.png", dpi=150); plt.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="small sizes, 3 repeats")
    parser.add_argument("--score-sizes", default="10000,50000,100000")
    parser.add_argument("--stat-sizes", default="10000,100000,1000000")
    parser.add_argument("--workers", default="1,2,4,8")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    print("CPU count:", os.cpu_count())
    if args.quick:
        rows = run([2_000, 10_000], [10_000, 100_000], [1, 2, 4], 3)
    else:
        ints = lambda text: [int(x) for x in text.split(",")]  # noqa: E731
        rows = run(ints(args.score_sizes), ints(args.stat_sizes), ints(args.workers), args.repeats)
    print("saved:", save_csv(rows))
    make_charts(rows)
