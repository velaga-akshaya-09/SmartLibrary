$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ServiceDir = Join-Path $RepoRoot "services\module1-multimodal"
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at $PythonExe. Run Python 3.12 venv setup first."
}

$env:PYTHONPATH = Join-Path $RepoRoot "services"
Set-Location $ServiceDir
Write-Host "Starting Module 1 Multimodal AI Service at http://localhost:8001/docs" -ForegroundColor Cyan
& $PythonExe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
