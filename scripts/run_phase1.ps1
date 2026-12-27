$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$ServicesDir = Join-Path $RepoRoot "services"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at $PythonExe."
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$env:PYTHONPATH='$ServicesDir'; Set-Location '$ServicesDir\auth-service'; & '$PythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$env:PYTHONPATH='$ServicesDir'; Set-Location '$ServicesDir\module1-multimodal'; & '$PythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload"

Write-Host "Started:" -ForegroundColor Cyan
Write-Host "  Auth & JWT Swagger : http://127.0.0.1:8000/docs"
Write-Host "  Module 1 Swagger   : http://127.0.0.1:8001/docs"
