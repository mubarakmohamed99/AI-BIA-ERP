# start_streamlit.ps1
# Restart the AI BIA Streamlit dashboard (on :8501) in its own window.
# Safe to run anytime — kills any old instance, starts a fresh one.

$ErrorActionPreference = "Continue"
$Proj = "C:\Users\ADMIN\OneDrive\Desktop\AI-BIA-ERP"
Set-Location $Proj

Write-Host "=== AI BIA Streamlit launcher ===" -ForegroundColor Cyan

# 1. Kill anything on :8501
$existing = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Stopping existing process on :8501 (PID $($existing.OwningProcess))..." -ForegroundColor Yellow
    $existing | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 2
} else {
    Write-Host "Port 8501 is free." -ForegroundColor Green
}

# 2. Launch streamlit in a new minimized cmd window
Write-Host "Starting Streamlit..." -ForegroundColor Cyan
$cmd = "cd /d `"$Proj`" && " +
       ".\.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py " +
       "--server.port 8501 --server.headless true --browser.gatherUsageStats false"
Start-Process -FilePath "cmd.exe" -ArgumentList "/k", $cmd -WindowStyle Minimized

# 3. Wait and verify
Write-Host "Waiting for Streamlit to come up..." -ForegroundColor Cyan
$ok = $false
for ($i = 1; $i -le 20; $i++) {
    Start-Sleep -Seconds 2
    try {
        $h = Invoke-WebRequest -Uri http://127.0.0.1:8501 -TimeoutSec 2 -UseBasicParsing
        if ($h.StatusCode -eq 200) { $ok = $true; break }
    } catch {
        Write-Host ("  ...still starting ({0}s)" -f ($i * 2)) -ForegroundColor DarkGray
    }
}

if ($ok) {
    Write-Host ""
    Write-Host "Streamlit is UP on http://localhost:8501" -ForegroundColor Green
    Write-Host ""
    Write-Host "(A minimized cmd window is running it. Close that window to stop it.)" -ForegroundColor DarkGray
} else {
    Write-Host ""
    Write-Host "Streamlit did NOT come up within 40 seconds." -ForegroundColor Red
    Write-Host "Open the minimized cmd window to see the error message." -ForegroundColor Yellow
}
