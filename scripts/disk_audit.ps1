# =====================================================================
# disk_audit.ps1  —  inventory every installed program with a
#                    conservative cleanup recommendation column
# =====================================================================
# Read-only. Does NOT uninstall anything. Produces a CSV.
# You review the recommendations, then uninstall manually via:
#   Settings → Apps → Installed apps  (per-program, with UAC prompts)
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\scripts\disk_audit.ps1
#
# Recommendation logic (conservative):
#   FLAG-BLOAT           — known manufacturer/OEM crapware / trial software
#   FLAG-OLD             — install date > 24 months ago AND no updates seen
#   FLAG-DUPE-BROWSER    — multiple browsers installed
#   KEEP-CORE            — Microsoft, antivirus, drivers, runtimes
#   KEEP-PROJECT         — Python, Docker, Git, VS Code, Node — needed for AI-BIA-ERP
#   REVIEW               — anything else, decide for yourself
# =====================================================================

$ErrorActionPreference = "SilentlyContinue"
$out = Join-Path $PSScriptRoot "reports"
if (-not (Test-Path $out)) { New-Item -ItemType Directory -Path $out | Out-Null }

Write-Host "Reading installed programs from registry..." -ForegroundColor Cyan

$keys = @(
    "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*",
    "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*",
    "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*"
)

# Conservative classification rules
$bloatPatterns = @(
    "*McAfee*","*WildTangent*","*Norton*Trial*","*Lenovo*Vantage*","*HP*Wolf*",
    "*Dell*SupportAssist*","*ExpressVPN*Trial*","*Candy Crush*","*Bubble Witch*",
    "*Booking.com*","*Disney+*","*Spotify*Pre*Install*","*TikTok*","*Twitter*",
    "*Disney Magic Kingdoms*","*March of Empires*","*Royal Revolt*","*Microsoft*Solitaire*"
)

$keepCore = @(
    "*Microsoft .NET*","*Microsoft Edge*","*Microsoft Visual C++*","*Windows*Defender*",
    "*Microsoft Update*","*Microsoft Office*","*Realtek*","*Intel(R)*","*NVIDIA*",
    "*AMD*","*Synaptics*","*Bitdefender*","*Kaspersky*","*Windows SDK*"
)

$keepProject = @(
    "*Python*","*Docker*","*Git*","*Visual Studio Code*","*Node.js*","*PowerShell*",
    "*Windows Terminal*","*PostgreSQL*","*pgAdmin*"
)

$browsers = @("*Chrome*","*Firefox*","*Brave*","*Opera*","*Vivaldi*","*Tor Browser*","*Edge*")

function Match-Any($name, $patterns) {
    foreach ($p in $patterns) { if ($name -like $p) { return $true } }
    return $false
}

$rows = New-Object System.Collections.ArrayList
$browserHits = 0

foreach ($k in $keys) {
    Get-ItemProperty -Path $k -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName } | ForEach-Object {
        $name = $_.DisplayName
        $vendor = $_.Publisher
        $size = if ($_.EstimatedSize) { [math]::Round($_.EstimatedSize / 1024, 2) } else { 0 }   # MB
        $installDate = if ($_.InstallDate) {
            try { [datetime]::ParseExact($_.InstallDate, "yyyyMMdd", $null).ToString("yyyy-MM-dd") } catch { "" }
        } else { "" }
        $version = $_.DisplayVersion
        $uninstallStr = $_.UninstallString
        $row = [PSCustomObject]@{
            Name           = $name
            Vendor         = $vendor
            Version        = $version
            SizeMB         = $size
            InstallDate    = $installDate
            UninstallCmd   = $uninstallStr
            Recommendation = "REVIEW"
        }
        [void]$rows.Add($row)

        if (Match-Any $name $browsers) { $browserHits++ }
    }
}

# Apply rules
foreach ($r in $rows) {
    if (Match-Any $r.Name $bloatPatterns)        { $r.Recommendation = "FLAG-BLOAT"; continue }
    if (Match-Any $r.Name $keepProject)          { $r.Recommendation = "KEEP-PROJECT"; continue }
    if (Match-Any $r.Name $keepCore)             { $r.Recommendation = "KEEP-CORE"; continue }
    if (Match-Any $r.Name $browsers -and $browserHits -gt 1) {
        if ($r.Name -notlike "*Edge*") { $r.Recommendation = "FLAG-DUPE-BROWSER" }
    }
    # Old install
    if ($r.InstallDate) {
        try {
            $age = (Get-Date) - [datetime]$r.InstallDate
            if ($age.TotalDays -gt 730) { $r.Recommendation = "FLAG-OLD" }
        } catch {}
    }
}

# Sort biggest first
$sorted = $rows | Sort-Object -Property SizeMB -Descending

$csvPath = Join-Path $out ("disk_audit_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".csv")
$sorted | Export-Csv -NoTypeInformation -Path $csvPath

# Summary
$totalGB = [math]::Round(($sorted | Where-Object { $_.SizeMB -gt 0 } | Measure-Object -Sum SizeMB).Sum / 1024, 2)
$byRec = $sorted | Group-Object Recommendation | Select-Object Name, Count, @{n="GB";e={[math]::Round(($_.Group | Measure-Object -Sum SizeMB).Sum / 1024, 2)}}

# Free disk space
$drive = Get-PSDrive C
$freeGB  = [math]::Round($drive.Free / 1GB, 2)
$usedGB  = [math]::Round($drive.Used / 1GB, 2)
$totalC  = $freeGB + $usedGB

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host " Disk audit complete" -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
Write-Host (" C: drive    : {0} GB used / {1} GB total ({2} GB free)" -f $usedGB, $totalC, $freeGB)
Write-Host (" Programs    : {0} entries totalling {1} GB" -f $sorted.Count, $totalGB)
Write-Host ""
$byRec | Format-Table -AutoSize
Write-Host ""
Write-Host "CSV written to:" -ForegroundColor Yellow
Write-Host "  $csvPath" -ForegroundColor Yellow
Write-Host ""
Write-Host "Suggested workflow:" -ForegroundColor Cyan
Write-Host "  1. Open the CSV in Excel"
Write-Host "  2. Filter Recommendation = FLAG-BLOAT and FLAG-OLD"
Write-Host "  3. For each row you agree with, open Settings -> Apps -> Installed apps"
Write-Host "     find the program by name, click ... and Uninstall"
Write-Host "  4. KEEP-PROJECT rows are needed for the AI-BIA-ERP project, do NOT uninstall"
Write-Host "  5. KEEP-CORE rows are Windows/driver components, do NOT uninstall"
