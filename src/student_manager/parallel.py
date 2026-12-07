"""Threading / multiprocessing experiments."""
from __future__ import annotations

import csv
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Lock, Thread

from student_manager.analytics import grade_score, statistics_python


# --------------------------------------------------- CPU-bound scoring
def calculate_scores_threads(grades: list[float], workers: int = 4) -> list[float]:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(grade_score, grades))


def calculate_scores_processes(
    grades: list[float], workers: int = 4, chunksize: int = 500
) -> list[float]:
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(grade_score, grades, chunksize=chunksize))


# ------------------------------------------ statistics in processes
def _partial(values: list[float]) -> tuple[int, float, float, float, float]:
    return (len(values), sum(values), min(values), max(values),
            sum(v * v for v in values))


def statistics_processes(values: list[float], workers: int = 4) -> dict[str, float]:
    size = (len(values) + workers - 1) // workers
    chunks = [values[i:i + size] for i in range(0, len(values), size)]
    with ProcessPoolExecutor(max_workers=workers) as executor:
        parts = list(executor.map(_partial, chunks))
    n = sum(p[0] for p in parts)
    total = sum(p[1] for p in parts)
    sq = sum(p[4] for p in parts)
    mean = total / n
    variance = max(sq / n - mean * mean, 0.0)
    return {
        "average": mean,
        "minimum": min(p[2] for p in parts),
        "maximum": max(p[3] for p in parts),
        "std": variance ** 0.5,
    }


# ------------------------------------------------------ I/O-bound part
def write_student_files(directory: Path, files: int, rows: int, seed: int = 1) -> list[Path]:
    import random
    rng = random.Random(seed)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for n in range(files):
        path = directory / f"students_{n}.csv"
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            for i in range(rows):
                writer.writerow([f"N{n}_{i}", f"S{n}_{i}", f"FeP-{rng.randint(11, 40)}",
                                 round(rng.uniform(60, 100), 2)])
        paths.append(path)
    return paths


def load_file(path: Path, latency: float = 0.0) -> list[float]:
    """Read one students file; `latency` simulates slow disk/network source."""
    if latency:
        time.sleep(latency)  # sleep releases the GIL, like real I/O waiting
    with path.open(encoding="utf-8", newline="") as fh:
        return [float(row[3]) for row in csv.reader(fh)]


def load_files_sequential(paths: list[Path], latency: float = 0.0) -> list[list[float]]:
    return [load_file(p, latency) for p in paths]


def load_files_threads(paths: list[Path], workers: int = 8, latency: float = 0.0) -> list[list[float]]:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(lambda p: load_file(p, latency), paths))


# ------------------------------------------- race condition + Lock
class Counter:
    def __init__(self) -> None:
        self.value = 0
        self._lock = Lock()

    def unsafe_increment(self) -> None:
        current = self.value          # read
        time.sleep(0)                 # force thread switch between read and write
        self.value = current + 1      # write

    def safe_increment(self) -> None:
        with self._lock:
            current = self.value
            time.sleep(0)
            self.value = current + 1


def run_counter(safe: bool, threads: int = 8, increments: int = 2000) -> int:
    counter = Counter()
    method = counter.safe_increment if safe else counter.unsafe_increment

    def work() -> None:
        for _ in range(increments):
            method()

    pool = [Thread(target=work) for _ in range(threads)]
    for t in pool:
        t.start()
    for t in pool:
        t.join()
    return counter.value
