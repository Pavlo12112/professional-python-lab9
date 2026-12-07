"""Baseline (Python loops) and NumPy implementations of student analytics."""
from __future__ import annotations

import math
import random
from collections import defaultdict

import numpy as np

from student_manager.models import Student

GROUPS = [f"FeP-{n}" for n in range(11, 41)]  # 30 groups


# ---------------------------------------------------------------- data
def generate_students(count: int, seed: int = 42) -> list[Student]:
    rng = random.Random(seed)
    return [
        Student(
            first_name=f"Name{i}",
            last_name=f"Surname{i}",
            group=rng.choice(GROUPS),
            gpa=round(rng.uniform(60.0, 100.0), 2),
        )
        for i in range(count)
    ]


def generate_grades(count: int, seed: int = 42) -> list[float]:
    rng = random.Random(seed)
    return [rng.uniform(60.0, 100.0) for _ in range(count)]


# ---------------------------------------------------------- baseline
def search_by_group_python(students: list[Student], group: str) -> list[Student]:
    result = []
    for student in students:
        if student.group == group:
            result.append(student)
    return result


def statistics_python(values: list[float]) -> dict[str, float]:
    count = len(values)
    average = sum(values) / count
    minimum = min(values)
    maximum = max(values)
    variance = sum((v - average) ** 2 for v in values) / count
    return {
        "average": average,
        "minimum": minimum,
        "maximum": maximum,
        "std": math.sqrt(variance),
    }


def group_averages_python(students: list[Student]) -> dict[str, float]:
    sums: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    for student in students:
        sums[student.group] += student.gpa
        counts[student.group] += 1
    return {group: sums[group] / counts[group] for group in sums}


def ranking_python(students: list[Student], top: int = 10) -> list[tuple[str, float]]:
    ordered = sorted(students, key=lambda s: s.gpa, reverse=True)
    return [(f"{s.first_name} {s.last_name}", s.gpa) for s in ordered[:top]]


# CPU-bound per-student computation (independent for every value)
def grade_score(grade: float, iterations: int = 100) -> float:
    value = grade
    for _ in range(iterations):
        value = (
            math.sin(value) ** 2
            + math.cos(value) ** 2
            + math.sqrt(abs(value) + 1)
        )
    return value


def calculate_scores_sequential(grades: list[float]) -> list[float]:
    return [grade_score(g) for g in grades]


# ------------------------------------------------------------- NumPy
def statistics_numpy(values: list[float] | np.ndarray) -> dict[str, float]:
    array = np.asarray(values, dtype=np.float64)
    return {
        "average": float(array.mean()),
        "minimum": float(array.min()),
        "maximum": float(array.max()),
        "std": float(array.std()),
    }


def group_averages_numpy(groups: np.ndarray, gpas: np.ndarray) -> dict[str, float]:
    unique, inverse = np.unique(groups, return_inverse=True)
    sums = np.bincount(inverse, weights=gpas)
    counts = np.bincount(inverse)
    return {str(g): float(s / c) for g, s, c in zip(unique, sums, counts)}


def calculate_scores_numpy(grades: list[float] | np.ndarray, iterations: int = 100) -> np.ndarray:
    value = np.asarray(grades, dtype=np.float64)
    for _ in range(iterations):
        value = np.sin(value) ** 2 + np.cos(value) ** 2 + np.sqrt(np.abs(value) + 1)
    return value
