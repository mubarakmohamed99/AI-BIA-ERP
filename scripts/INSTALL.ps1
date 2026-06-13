$ErrorActionPreference = "Stop"

function Write-Header($text) {
    Write-Host "`n$($('-' * 60))`n $text`n$($('-' * 60))" -ForegroundColor Cyan
}

function Test-Tool($name, $cmd, $url) {
    Write-Host "`n[checking] $name ..." -NoNewline
    try {
        $v = & $cmd --version 2>&1 | Select-Object -First 1
        Write-Host " OK ($v)" -ForegroundColor Green
        return $true
    } catch {
        Write-Host " MISSING" -ForegroundColor Red
        Write-Host "  Get it here: $url" -ForegroundColor Yellow
        return $false
    }
}

Write-Header "AI-Powered BIA in ERP — Setup"

$p = Test-Tool "Python" "python" "https://www.python.org/downloads/"
$d = Test-Tool "Docker" "docker" "https://www.docker.com/products/docker-desktop"
$g = Test-Tool "Git" "git" "https://git-scm.com/"

if (-not ($p -and $d -and $g)) {
    Write-Host "`nPlease install missing tools and restart." -ForegroundColor Red
    exit 1
}

Write-Header "Environment Setup"
$root = Split-Path -Parent $PSScriptRoot
if ($root) { Set-Location $root }

if (-not (Test-Path ".venv")) {
    Write-Host "Creating Virtual Env..."
    python -m venv .venv
}

Write-Host "Installing requirements..."
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

Write-Header "Docker Stack"
docker compose pull
docker compose up -d

Write-Host "Waiting 20s..."
Start-Sleep -Seconds 20
docker compose ps

Write-Header "SETUP COMPLETE"
Write-Host "1. Access Odoo: http://localhost:8069" -ForegroundColor Green
Write-Host "2. Train: python -m ml.sales_xgboost.train" -ForegroundColor Green
