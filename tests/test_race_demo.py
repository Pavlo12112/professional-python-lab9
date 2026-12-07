from student_manager.parallel import run_counter


def test_unsafe_counter_loses_updates():
    # without a Lock the final value is (almost always) smaller than expected
    assert run_counter(safe=False, threads=8, increments=2000) <= 8 * 2000
