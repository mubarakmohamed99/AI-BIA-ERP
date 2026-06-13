# Disk cleanup + Google Drive migration workflow

Two audit scripts live in this folder. Both are **read-only** — they produce CSVs you
review in Excel before anything is deleted or moved.

```
┌──────────────────────────────┐
│ 1. media_inventory.ps1       │  scans for photos, videos, docs
└──────────────┬───────────────┘
               │ produces:  reports/media_inventory_YYYYMMDD.csv
               ▼
┌──────────────────────────────┐
│ 2. You review CSV in Excel   │  add an Action column: KEEP / MOVE / DELETE
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│ 3. Tell Claude "process the  │  Claude uploads MOVE rows to Google Drive,
│    cleanup csv"              │  shows DELETE list for final per-batch sign-off
└──────────────────────────────┘

┌──────────────────────────────┐
│ A. disk_audit.ps1            │  scans installed programs
└──────────────┬───────────────┘
               │ produces:  reports/disk_audit_YYYYMMDD.csv
               ▼
┌──────────────────────────────┐
│ B. You review in Excel       │  filter by Recommendation = FLAG-BLOAT / FLAG-OLD
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│ C. Settings → Apps → Installed apps                    │
│    Uninstall programs you flagged (UAC prompts each)   │
└──────────────────────────────┘
```

## Run them

```powershell
cd $env:USERPROFILE\OneDrive\Desktop\AI-BIA-ERP

# Media inventory (~ 1-3 minutes)
powershell -ExecutionPolicy Bypass -File .\scripts\media_inventory.ps1

# Disk / installed-program audit (~ 30 seconds)
powershell -ExecutionPolicy Bypass -File .\scripts\disk_audit.ps1
```

CSVs land in `scripts/reports/`.

## What the recommendation column means

| Tag | Meaning | Suggested action |
|-----|---------|-----------------|
| `KEEP-CORE`         | Windows / drivers / runtimes | Leave alone |
| `KEEP-PROJECT`      | Python / Docker / Git / VS Code | Leave alone — needed for AI-BIA-ERP |
| `FLAG-BLOAT`        | Known crapware / OEM trial / casual games | Safe to uninstall |
| `FLAG-OLD`          | Installed >24 months ago | Investigate, uninstall if unused |
| `FLAG-DUPE-BROWSER` | You have multiple browsers | Pick one to keep |
| `REVIEW`            | Default — your call | Decide individually |

## Why I won't auto-uninstall

Uninstallers on Windows require admin elevation (UAC pop-up) that no automation
agent can dismiss for you. They can also break dependencies — e.g. removing
"Microsoft Visual C++ Redistributable" silently kills any other program built
against it. Per-program manual uninstall is the only safe path.

## Why I won't bulk-delete media files without per-batch sign-off

Even if you marked DELETE in the spreadsheet, I'll show you the actual delete
list (with paths and total GB) and require an explicit "yes" before pulling
the trigger. Files in OneDrive folders that get deleted ALSO disappear from
your OneDrive cloud — so the safety check matters.

## Two things to remember

1. **Your Desktop is OneDrive-synced** — the path is `C:\Users\ADMIN\OneDrive\Desktop`.
   Anything you delete there is removed from OneDrive cloud too. Make sure your
   Google Drive copy is in place first.

2. **Project files are excluded** — the inventory script skips `AI-BIA-ERP\`,
   `.venv\`, `node_modules\`, `__pycache__\`, and `.git\`. Your project work
   won't be uploaded or touched.
