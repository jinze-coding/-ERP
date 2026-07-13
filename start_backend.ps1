$backendDir = "D:\Desktop\codex\ERPdemo\stone_erp\backend"
$pythonExe = Join-Path $backendDir ".venv\Scripts\python.exe"
$envFile = Join-Path $backendDir ".env"

if (-not (Test-Path $pythonExe)) {
    Write-Error "Backend Python not found: $pythonExe"
    exit 1
}

if (-not (Test-Path $envFile) -and [string]::IsNullOrWhiteSpace($env:DB_PASSWORD)) {
    Write-Error "MySQL configuration is missing. Copy backend\.env.example to backend\.env and set the local stone_erp_app password."
    exit 1
}

Set-Location $backendDir

Write-Host "==> Backend directory: $backendDir"
Write-Host "==> Running database migrations"
& $pythonExe manage.py migrate
if ($LASTEXITCODE -ne 0) {
    Write-Error "Database migration failed"
    exit $LASTEXITCODE
}

Write-Host "==> Starting Django dev server: http://127.0.0.1:8000"
& $pythonExe manage.py runserver 127.0.0.1:8000
