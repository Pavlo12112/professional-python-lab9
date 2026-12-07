# One-click run: venv -> install -> tests -> profiling -> benchmark -> report.
# Usage (PowerShell, from the project folder):
#   powershell -ExecutionPolicy Bypass -File .\run_all.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\Activate.ps1
python -m pip install -q -e ".[dev]" python-docx
New-Item -ItemType Directory -Force logs | Out-Null
Write-Host "== pytest ==" -ForegroundColor Cyan
pytest -v 2>&1 | Tee-Object -FilePath logs\pytest.txt
Write-Host "== cProfile + tracemalloc ==" -ForegroundColor Cyan
python -m student_manager.profiling 2>&1 | Tee-Object -FilePath logs\profiling.txt
Write-Host "== benchmark (a few minutes) ==" -ForegroundColor Cyan
python benchmarks/benchmark.py 2>&1 | Tee-Object -FilePath logs\benchmark.txt
Write-Host "== report ==" -ForegroundColor Cyan
python benchmarks/make_report.py
Write-Host "DONE: benchmarks\results\Lab9_report.docx" -ForegroundColor Green
