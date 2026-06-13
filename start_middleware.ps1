# start_middleware.ps1
# Restart the AI BIA middleware (FastAPI on :8000) in its own window.
# Safe to run anytime — kills any old instance, starts a fresh one.

$ErrorActionPreference = "Continue"
$Proj = "C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP"
Set-Location $Proj

Write-Host "=== AI BIA Middleware launcher ===" -ForegroundColor Cyan

# 1. Kill any existing uvicorn on :8000
$existing = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Stopping existing process on :8000 (PID $($existing.OwningProcess))..." -ForegroundColor Yellow
    $existing | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 2
} else {
    Write-Host "Port 8000 is free." -ForegroundColor Green
}

# 2. Launch uvicorn in a new minimized window with DB env vars baked in
Write-Host "Starting middleware..." -ForegroundColor Cyan
$cmd = "cd /d `"$Proj`" && " +
       "set `"DB_HOST=127.0.0.1`" && set `"DB_PORT=5432`" && " +
       "set `"DB_USER=odoo`" && set `"DB_PASSWORD=odoo_dev_password_change_me`" && " +
       "set `"DB_NAME=bia_dev`" && " +
       ".\.venv\Scripts\python.exe -m uvicorn middleware.main:app --host 0.0.0.0 --port 8000"
Start-Process -FilePath "cmd.exe" -ArgumentList "/k", $cmd -WindowStyle Minimized

# 3. Wait and verify
Write-Host "Waiting for middleware to come up..." -ForegroundColor Cyan
$ok = $false
for ($i = 1; $i -le 20; $i++) {
    Start-Sleep -Seconds 2
    try {
        $h = Invoke-RestMethod -Uri http://127.0.0.1:8000/healthz -TimeoutSec 2
        $ok = $true
        break
    } catch {
        Write-Host ("  ...still starting ({0}s)" -f ($i * 2)) -ForegroundColor DarkGray
    }
}

if ($ok) {
    Write-Host ""
    Write-Host "Middleware is UP on http://localhost:8000" -ForegroundColor Green
    Write-Host "Odoo can now reach it at http://host.docker.internal:8000" -ForegroundColor Green
    Write-Host ""
    Write-Host "(A minimized cmd window is running the server. Close that window to stop it.)" -ForegroundColor DarkGray
} else {
    Write-Host ""
    Write-Host "Middleware did NOT come up within 40 seconds." -ForegroundColor Red
    Write-Host "Open the minimized cmd window to see the error message." -ForegroundColor Yellow
}
