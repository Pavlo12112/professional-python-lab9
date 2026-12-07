# Student Manager - lab 9 (profiling and optimization), variant 1

Everything in one command (PowerShell, from this folder):

    powershell -ExecutionPolicy Bypass -File .\run_all.ps1

It creates .venv, installs dependencies, runs pytest, cProfile/tracemalloc and the benchmark
(logs go to `logs\`), then builds `benchmarks\results\Lab9_report.docx` from YOUR measurements.

Manual steps:

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -e ".[dev]" python-docx
    pytest -v
    python -m student_manager.profiling
    python benchmarks/benchmark.py            # ~5 min; --quick for a fast check
    python benchmarks/make_report.py

Screenshots: put `pytest.png`, `profiling.png`, `benchmark.png` into `benchmarks\results\screenshots\`
and they are inserted into the report (otherwise the text logs from `logs\` are used).
