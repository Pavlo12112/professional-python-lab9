import numpy as np
import pytest

from student_manager.analytics import (
    calculate_scores_numpy,
    calculate_scores_sequential,
    generate_grades,
    generate_students,
    group_averages_numpy,
    group_averages_python,
    statistics_numpy,
    statistics_python,
)
from student_manager.parallel import (
    calculate_scores_processes,
    calculate_scores_threads,
    load_files_sequential,
    load_files_threads,
    run_counter,
    statistics_processes,
    write_student_files,
)


def test_numpy_statistics():
    values = [70.0, 80.0, 90.0, 100.0]
    p, n = statistics_python(values), statistics_numpy(values)
    for key in p:
        assert n[key] == pytest.approx(p[key])


def test_group_averages_numpy_matches_python():
    students = generate_students(2000)
    expected = group_averages_python(students)
    got = group_averages_numpy(
        np.array([s.group for s in students]),
        np.array([s.gpa for s in students]),
    )
    assert got.keys() == expected.keys()
    for g in expected:
        assert got[g] == pytest.approx(expected[g])


def test_scores_all_implementations_equal():
    grades = generate_grades(200)
    seq = calculate_scores_sequential(grades)
    assert calculate_scores_threads(grades, workers=2) == seq
    assert calculate_scores_processes(grades, workers=2, chunksize=20) == seq
    assert calculate_scores_numpy(grades).tolist() == pytest.approx(seq)


def test_statistics_processes():
    values = generate_grades(5000)
    p, m = statistics_python(values), statistics_processes(values, workers=2)
    for key in p:
        assert m[key] == pytest.approx(p[key])


def test_threaded_loading(tmp_path):
    paths = write_student_files(tmp_path, files=4, rows=50)
    assert load_files_threads(paths, workers=4) == load_files_sequential(paths)


def test_lock_prevents_race_condition():
    assert run_counter(safe=True, threads=4, increments=300) == 4 * 300
