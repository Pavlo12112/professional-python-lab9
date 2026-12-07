from __future__ import annotations

from student_manager.models import Student
from student_manager.services import StudentService


def main() -> None:
    service = StudentService()
    service.add_student(Student("Ivan", "Petrenko", "FeP-33", 91.5))
    service.add_student(Student("Olena", "Koval", "FeP-33", 84.0))
    service.add_student(Student("Taras", "Bondar", "FeP-31", 77.2))
    print("Best:", service.best_student())
    print("FeP-33 average:", service.cached_group_average("FeP-33"))
    service.add_student(Student("Maria", "Shevchuk", "FeP-33", 99.0))
    print("After add:", service.cached_group_average("FeP-33"))


if __name__ == "__main__":
    main()
