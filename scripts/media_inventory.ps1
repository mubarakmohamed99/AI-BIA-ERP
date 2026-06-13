# =====================================================================
# media_inventory.ps1  —  scans for media + documents on this machine
# =====================================================================
# Read-only. Produces a CSV you review BEFORE anything moves or deletes.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\scripts\media_inventory.ps1
#
# Output:
#   .\scripts\reports\media_inventory_YYYYMMDD.csv
#
# Columns:
#   FullPath, Folder, Name, Extension, Category, SizeMB, LastWriteTime, IsOneDriveSynced
# =====================================================================

$ErrorActionPreference = "SilentlyContinue"
$out = Join-Path $PSScriptRoot "reports"
if (-not (Test-Path $out)) { New-Item -ItemType Directory -Path $out | Out-Null }

# Where to scan — your three biggest hotspots
$roots = @(
    "$env:USERPROFILE\Documents",
    "$env:USERPROFILE\Desktop",
    "$env:USERPROFILE\Downloads",
    "$env:USERPROFILE\Pictures",
    "$env:USERPROFILE\Videos",
    "$env:USERPROFILE\OneDrive\Documents",
    "$env:USERPROFILE\OneDrive\Desktop",
    "$env:USERPROFILE\OneDrive\Pictures"
)

# What to scan for, grouped by category
$ext = @{
    "Document"     = @(".pdf",".docx",".doc",".pptx",".ppt",".xlsx",".xls",".odt",".ods",".odp",".txt",".rtf")
    "Image"        = @(".jpg",".jpeg",".png",".gif",".bmp",".tiff",".tif",".heic",".webp",".svg",".raw",".cr2",".nef")
    "Video"        = @(".mp4",".mov",".avi",".mkv",".wmv",".flv",".webm",".m4v",".mpg",".mpeg",".3gp")
    "Audio"        = @(".mp3",".wav",".flac",".aac",".ogg",".m4a",".wma")
}

# Skip the project folder itself
$skipPatterns = @(
    "*\AI-BIA-ERP\*",
    "*\.venv\*",
    "*\node_modules\*",
    "*\__pycache__\*",
    "*\.git\*"
)

function Should-Skip($path) {
    foreach ($p in $skipPatterns) { if ($path -like $p) { return $true } }
    return $false
}

function Categorize($extension) {
    foreach ($cat in $ext.Keys) {
        if ($ext[$cat] -contains $extension.ToLower()) { return $cat }
    }
    return $null
}

Write-Host "Scanning $($roots.Count) folders... this can take 1-3 minutes." -ForegroundColor Cyan

$results = New-Object System.Collections.ArrayList
$count = 0

foreach ($root in $roots) {
    if (-not (Test-Path $root)) { continue }
    Write-Host "  scanning $root" -ForegroundColor DarkGray

    Get-ChildItem -Path $root -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
        if (Should-Skip $_.FullName) { return }
        $cat = Categorize $_.Extension
        if (-not $cat) { return }

        $isOneDrive = $_.FullName -like "*\OneDrive\*"
        $row = [PSCustomObject]@{
            FullPath         = $_.FullName
            Folder           = $_.DirectoryName
            Name             = $_.Name
            Extension        = $_.Extension.ToLower()
            Category         = $cat
            SizeMB           = [math]::Round($_.Length / 1MB, 2)
            LastWriteTime    = $_.LastWriteTime.ToString("yyyy-MM-dd")
            IsOneDriveSynced = $isOneDrive
        }
        [void]$results.Add($row)
        $count++
        if ($count % 500 -eq 0) { Write-Host "    ...$count files indexed" -ForegroundColor DarkGray }
    }
}

# Sort biggest first so the human eye lands on the heavy files
$sorted = $results | Sort-Object -Property SizeMB -Descending

$csvPath = Join-Path $out ("media_inventory_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".csv")
$sorted | Export-Csv -NoTypeInformation -Path $csvPath

# Summary
$totalGB = [math]::Round(($sorted | Measure-Object -Sum SizeMB).Sum / 1024, 2)
$byCat = $sorted | Group-Object Category | Select-Object Name, Count, @{n="GB";e={[math]::Round(($_.Group | Measure-Object -Sum SizeMB).Sum / 1024, 2)}}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host " Inventory complete:  $count files,  $totalGB GB" -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
$byCat | Format-Table -AutoSize
Write-Host ""
Write-Host "CSV written to:" -ForegroundColor Yellow
Write-Host "  $csvPath" -ForegroundColor Yellow
Write-Host ""
Write-Host "Open it in Excel, sort by SizeMB, mark a 'Action' column with KEEP / MOVE / DELETE." -ForegroundColor Cyan
Write-Host "Then re-run with -Apply to act on the marked rows." -ForegroundColor Cyan
