# `training_runs/`

One file per model retraining — timestamped, immutable, append-only.

## Naming

```
YYYY-MM-DDThh-mm_<trainer>_<dataset_short>.log
```

e.g. `2026-05-07T13-35_maintenance_rf_ai4i.log`.

## Contents (per file)

- Header: dataset SHA256, library versions, random seed, output artifact SHA256.
- Body: raw stdout from the trainer.
- Footer: an "Outcome" section summarising whether it should be trusted for production use.

## How to add new entries

```cmds
:: Capture the run automatically
mkdir training_runs 2>nul
.venv\Scripts\python.exe -m ml.<trainer>.train > training_runs\<timestamp>_<trainer>_<dataset>.log 2>&1

:: Then update docs/MODEL_CARDS.md and docs/audit_facts.json
.venv\Scripts\python.exe scripts\_audit_facts.py
```

## Retention

Never delete or rewrite an existing file — these are the audit trail. Always create a new timestamped file.
