$projectDir = "D:\Desktop\codex\ERPdemo\stone_erp"
$backendScript = Join-Path $projectDir "start_backend.ps1"
$frontendScript = Join-Path $projectDir "start_frontend.ps1"

if (-not (Test-Path $backendScript)) {
    Write-Error "Backend start script not found: $backendScript"
    exit 1
}

if (-not (Test-Path $frontendScript)) {
    Write-Error "Frontend start script not found: $frontendScript"
    exit 1
}

Write-Host "==> Opening backend window"
Start-Process powershell.exe -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$backendScript`"" -WindowStyle Normal

Start-Sleep -Seconds 2

Write-Host "==> Opening frontend window"
Start-Process powershell.exe -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$frontendScript`"" -WindowStyle Normal

Write-Host "==> Start commands sent"
Write-Host "Backend: http://127.0.0.1:8000"
Write-Host "Frontend: http://127.0.0.1:3001"
