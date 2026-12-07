from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Student:
    first_name: str
    last_name: str
    group: str
    gpa: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.gpa <= 100.0:
            raise ValueError("gpa must be in range 0..100")
