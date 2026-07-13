$frontendDir = "D:\Desktop\codex\ERPdemo\stone_erp\frontend"

Set-Location $frontendDir

Write-Host "==> Frontend directory: $frontendDir"
Write-Host "==> Starting Vite dev server: http://127.0.0.1:3001"
npm run dev
