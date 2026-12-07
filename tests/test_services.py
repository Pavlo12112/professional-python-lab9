import pytest

from student_manager.models import Student
from student_manager.services import StudentService


@pytest.fixture
def service() -> StudentService:
    s = StudentService()
    s.add_student(Student("Ivan", "Petrenko", "G1", 90.0))
    s.add_student(Student("Olena", "Koval", "G1", 80.0))
    s.add_student(Student("Taras", "Bondar", "G2", 70.0))
    return s


def test_best_and_search(service):
    assert service.best_student().last_name == "Petrenko"
    assert len(service.find_by_group("G1")) == 2
    assert service.find_by_name("kov")[0].first_name == "Olena"


def test_cache_hit_and_invalidation_on_add(service):
    assert service.cached_group_average("G1") == pytest.approx(85.0)
    service.cached_group_average("G1")
    assert service.cache_info().hits == 1
    service.add_student(Student("Maria", "Shevchuk", "G1", 100.0))
    assert service.cached_group_average("G1") == pytest.approx(90.0)


def test_cache_invalidation_on_gpa_change(service):
    assert service.cached_group_average("G2") == pytest.approx(70.0)
    service.update_gpa(2, 100.0)
    assert service.cached_group_average("G2") == pytest.approx(100.0)


def test_invalid_gpa():
    with pytest.raises(ValueError):
        Student("A", "B", "G", 120.0)
