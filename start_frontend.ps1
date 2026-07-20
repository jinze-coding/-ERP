$ErrorActionPreference = "Stop"

$projectDir = $PSScriptRoot
$frontendDir = Join-Path $projectDir "frontend"
$lockFile = Join-Path $frontendDir "package-lock.json"
$nodeModules = Join-Path $frontendDir "node_modules"

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Error "npm was not found. Install Node.js 20 LTS or newer."
    exit 1
}

if (-not (Test-Path $lockFile)) {
    Write-Error "Frontend lock file not found: $lockFile"
    exit 1
}

if (-not (Test-Path $nodeModules)) {
    Write-Error "Frontend dependencies are not installed. Run: Set-Location frontend; npm ci"
    exit 1
}

Set-Location $frontendDir

Write-Host "==> Frontend directory: $frontendDir"
Write-Host "==> Starting Vite dev server: http://127.0.0.1:3001"
npm run dev
