$ErrorActionPreference = "Stop"

$projectDir = $PSScriptRoot
$backendDir = Join-Path $projectDir "backend"
$pythonCandidates = @(
    (Join-Path $projectDir ".venv\Scripts\python.exe"),
    (Join-Path $backendDir ".venv\Scripts\python.exe")
)
$pythonExe = $pythonCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
$envFile = Join-Path $backendDir ".env"

if (-not $pythonExe) {
    Write-Error "Backend Python virtual environment was not found. Create it with: py -3.11 -m venv .venv"
    exit 1
}

if (-not (Test-Path $envFile) -and [string]::IsNullOrWhiteSpace($env:DB_PASSWORD)) {
    Write-Error "MySQL configuration is missing. Copy backend\.env.example to backend\.env and set the local stone_erp_app password."
    exit 1
}

Set-Location $backendDir

Write-Host "==> Backend directory: $backendDir"
Write-Host "==> Running Django system checks"
& $pythonExe manage.py check
if ($LASTEXITCODE -ne 0) {
    Write-Error "Django system check failed"
    exit $LASTEXITCODE
}

Write-Host "==> Running database migrations"
& $pythonExe manage.py migrate
if ($LASTEXITCODE -ne 0) {
    Write-Error "Database migration failed"
    exit $LASTEXITCODE
}

Write-Host "==> Starting Django dev server: http://127.0.0.1:8000"
& $pythonExe manage.py runserver 127.0.0.1:8000
