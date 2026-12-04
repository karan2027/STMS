# One-Click Launcher for STMS (AI Engine + Backend + Frontend)
$ErrorActionPreference = "SilentlyContinue"

Write-Host "Cleaning up any existing listeners on ports 8000, 5000, 3000, 3001..." -ForegroundColor Yellow
foreach ($port in @(8000, 5000, 3000, 3001)) {
    $pids = (netstat -ano | Select-String "LISTENING" | Select-String ":$port\s") | ForEach-Object {
        ($_ -split "\s+")[-1]
    } | Select-Object -Unique
    foreach ($p in $pids) {
        if ($p -and $p -ne "0") {
            Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
        }
    }
}
Start-Sleep -Seconds 1

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting AI Engine + SUMO Service (port 8000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\ai-engine'; python main.py --server --port 8000"

Write-Host "Starting Node.js Backend API (port 5000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; npm start"

Write-Host "Starting React Frontend Dashboard (port 3000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm run dev"

Write-Host "`nAll 3 STMS services launched! Open http://localhost:3000/sumo-simulation" -ForegroundColor Green
