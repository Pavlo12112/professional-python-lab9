"""StudentService: base features of lab 1 + cached group statistics."""
from __future__ import annotations

from functools import lru_cache

from student_manager.models import Student


class StudentService:
    def __init__(self) -> None:
        self._students: list[Student] = []
        self._version = 0  # bumped on every change -> new cache key

    # ---- base features
    def add_student(self, student: Student) -> None:
        self._students.append(student)
        self._invalidate()

    def list_students(self) -> list[Student]:
        return list(self._students)

    def find_by_name(self, query: str) -> list[Student]:
        q = query.lower()
        return [s for s in self._students
                if q in s.first_name.lower() or q in s.last_name.lower()]

    def find_by_group(self, group: str) -> list[Student]:
        return [s for s in self._students if s.group == group]

    def best_student(self) -> Student:
        if not self._students:
            raise ValueError("no students")
        return max(self._students, key=lambda s: s.gpa)

    def update_gpa(self, index: int, gpa: float) -> None:
        if not 0.0 <= gpa <= 100.0:
            raise ValueError("gpa must be in range 0..100")
        self._students[index].gpa = gpa
        self._invalidate()

    # ---- group statistics (uncached / cached)
    def group_average(self, group: str) -> float:
        """Uncached: scans all students every call."""
        values = [s.gpa for s in self._students if s.group == group]
        if not values:
            raise ValueError(f"group {group!r} is empty")
        return sum(values) / len(values)

    def cached_group_average(self, group: str) -> float:
        return self._cached_average(group, self._version)

    # ---- cache handling
    def _invalidate(self) -> None:
        self._version += 1  # old keys are never requested again
        self._cached_average.cache_clear()  # also free the memory

    @lru_cache(maxsize=128)  # noqa: B019 - single service instance in this lab
    def _cached_average(self, group: str, version: int) -> float:
        return self.group_average(group)

    def cache_info(self):
        return self._cached_average.cache_info()
