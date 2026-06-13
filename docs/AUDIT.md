# Audit Index

> Everything in this project, where it lives, and what's trustworthy. Start here.

---

## What's running right now

| Service | URL | Status | Source |
|---|---|---|---|
| Odoo 18 ERP | http://localhost:8069 | ✅ | Docker container `bia_odoo` |
| PostgreSQL 15 | localhost:5432 | ✅ | Docker container `bia_postgres` |
| FastAPI middleware | http://localhost:8000 (docs at `/docs`) | ✅ | `middleware/main.py` |
| Streamlit dashboard | http://localhost:8501 | ✅ | `dashboards/streamlit_app.py` |
| pgAdmin | http://localhost:5050 | ⚠️ restart loop | (not blocking) |

---

## Trained models

See **[MODEL_CARDS.md](MODEL_CARDS.md)** for full details.

| Model | Status | Trained on real data? | Trustworthy for production? |
|---|---|---|---|
| Sales XGBoost | ✅ trained | ✅ Superstore | ❌ Negative R² — see model card §1 |
| Maintenance RF | ✅ trained | ✅ AI4I 2020 | ✅ ROC-AUC 0.97 |
| Cashflow Prophet | ✅ trained | ❌ Synthetic only | ⚠️ Pipeline only — needs real `account_move` data |
| CRM RF | 🟡 stub | n/a | n/a |
| Inventory LSTM | ⏳ deferred (TF not installed) | n/a | n/a |
| HF zero-shot | ⏳ deferred (slow connection) | n/a | n/a |

---

## Datasets

See **[DATASETS.md](DATASETS.md)** for SHA256 hashes, schemas, and licenses.

| Dataset | Source | License | Used by |
|---|---|---|---|
| AI4I 2020 Predictive Maintenance | Kaggle `shivamb/...` | CC0-1.0 | Maintenance RF |
| Superstore Sales | Kaggle `rohitsahoo/sales-forecasting` | GPL-2.0 | Sales XGBoost |
| Synthetic cashflow | In-memory (seed 42) | n/a | Cashflow Prophet |

---

## Open-source models / libraries

See **[OPEN_SOURCE.md](OPEN_SOURCE.md)** for full inventory and license compatibility analysis.

Active third-party trained models: **Prophet** (Meta, MIT).
Active third-party libraries: 50+ (xgboost, sklearn, FastAPI, Streamlit, pandas, numpy, …).

---

## Source code map

```
AI-BIA-ERP/
├─ middleware/                     ← FastAPI source (in-house, LGPL-3)
│  ├─ main.py                       app entrypoint
│  ├─ auth.py                       JWT issuance + verification
│  ├─ config.py                     pydantic-settings .env loader
│  ├─ routers/                      auth, sales, inventory, crm, accounting
│  ├─ schemas/                      pydantic request/response models
│  └─ services/
│     ├─ ml_orchestrator.py         loads .pkl bundles, runs predictions
│     └─ odoo_client.py             OdooRPC wrapper for write-back
│
├─ ml/                             ← all ML code (in-house, LGPL-3)
│  ├─ common/                       feature engineering, metrics
│  ├─ sales_xgboost/train.py        XGBoost trainer
│  ├─ maintenance_rf/train.py       Random Forest trainer
│  ├─ cashflow_prophet/train.py     Prophet trainer (NEW)
│  ├─ inventory_lstm/train.py       LSTM trainer (deferred)
│  └─ _artifacts/v1/                serialised models — see MODEL_CARDS.md
│
├─ dashboards/streamlit_app.py     ← Analyst dashboard (in-house, LGPL-3)
│
├─ extraction/                     ← Odoo Postgres → DataFrames (in-house, LGPL-3)
│  ├─ extractor.py                  raw SQL queries
│  ├─ preprocess.py                 feature shaping
│  └─ scheduled_job.py              periodic extraction
│
├─ odoo/addons/ai_bia_connector/   ← Odoo addon (in-house, LGPL-3)
│  ├─ __manifest__.py
│  ├─ models/ai_predictions.py      ai.bia.prediction record
│  ├─ controllers/api.py            HTTP endpoints inside Odoo
│  ├─ data/ir_cron.xml              daily extraction trigger
│  ├─ views/                        list + form + menu
│  └─ security/ir.model.access.csv
│
├─ data/
│  ├─ raw/                          downloaded Kaggle datasets
│  │  ├─ predictive_maintenance/
│  │  └─ superstore/
│  ├─ processed/                    extracted Odoo features (TBD)
│  └─ scripts/kaggle_loader.py      Kaggle download wrapper
│
├─ docs/                           ← THIS DIRECTORY
│  ├─ AUDIT.md                      ← you are here
│  ├─ MODEL_CARDS.md                model-by-model details
│  ├─ DATASETS.md                   dataset provenance
│  ├─ OPEN_SOURCE.md                third-party inventory
│  ├─ SETUP.md                      environment setup walkthrough
│  └─ audit_facts.json              machine-readable hashes / sizes
│
├─ training_runs/                  ← timestamped trainer logs
│  ├─ 2026-05-07T13-35_maintenance_rf_ai4i.log
│  ├─ 2026-05-07T15-08_sales_xgboost_superstore.log
│  └─ 2026-05-07T15-10_cashflow_prophet_synthetic.log
│
├─ scripts/                        ← helper batch files + audit script
│  ├─ INSTALL.ps1                   one-shot environment bootstrap
│  ├─ _audit_facts.py               regenerates hashes/sizes
│  └─ _*.bat                        background install/training launchers
│
├─ tests/test_smoke.py             ← pytest smoke tests
├─ notebooks/01_eda_sales.ipynb    ← EDA Jupyter notebook
├─ docker-compose.yml              ← Odoo + Postgres + pgAdmin stack
├─ requirements.txt                 pinned Python deps
├─ .env.example                     template
├─ NEXT_STEPS.md                    deferred roadmap items
└─ README.md                        project overview
```

---

## Reproducing the project from scratch

```cmd
:: 1. Clone (or copy this directory)
cd AI-BIA-ERP

:: 2. Create the .env file
copy .env.example .env

:: 3. Install Python deps (use scripts/_install_helper.bat for resilient slow-connection install)
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt

:: 4. Bring up Odoo + Postgres + pgAdmin
docker compose up -d

:: 5. Pull datasets (after dropping kaggle.json into %USERPROFILE%\.kaggle\)
.venv\Scripts\kaggle.exe datasets download -d shivamb/machine-predictive-maintenance-classification -p data/raw/predictive_maintenance --unzip
.venv\Scripts\kaggle.exe datasets download -d rohitsahoo/sales-forecasting -p data/raw/superstore --unzip

:: 6. Train all models
.venv\Scripts\python.exe -m ml.maintenance_rf.train
.venv\Scripts\python.exe -m ml.sales_xgboost.train
.venv\Scripts\python.exe -m ml.cashflow_prophet.train

:: 7. Boot the API + dashboard
.venv\Scripts\python.exe -m uvicorn middleware.main:app --port 8000
.venv\Scripts\python.exe -m streamlit run dashboards\streamlit_app.py

:: 8. Refresh audit hashes
.venv\Scripts\python.exe scripts\_audit_facts.py
```

---

## What I (the user) should distrust

These are honest gaps you should be ready to discuss in any defense / review:

1. **Sales model has negative R² on Superstore** — pipeline works, model's untrustworthy. Either retrain after log-transform/clipping or swap dataset.
2. **Cashflow runs on synthetic data** — Prophet is real, the data isn't. Wire `extraction/extractor.py` to `account_move` to fix.
3. **CRM lead scoring is a stub** — `predict_lead()` in `ml_orchestrator.py` uses heuristics, not a trained model.
4. **Inventory LSTM is deferred** — TF not installed because of memory pressure.
5. **No hyperparameter search** — defaults used everywhere; would benefit from `optuna` / `GridSearchCV`.
6. **No formal hold-out test set on Maintenance RF** — only train/val split; a true test set would be more defensible.
7. **pgAdmin is in a restart loop** — non-blocking but should be diagnosed (likely port collision or env var).

---

## What's strong / defensible

1. **End-to-end working pipeline** from Kaggle download → feature engineering → train → save → middleware → API → dashboard.
2. **Real data on at least one model** (Maintenance RF) with strong metrics (ROC-AUC 0.97).
3. **Open-source attribution complete** — every dependency licensed and listed.
4. **Reproducibility** — fixed random seed (42), pinned versions, SHA256 hashes for every dataset and artifact.
5. **Architecture mirrors the report's design diagram 1:1.**
6. **Honest documentation** — limitations called out per model card.

---

*Last refreshed: 2026-05-07. Run `.venv\Scripts\python.exe scripts\_audit_facts.py` after any dataset/model change to update `docs/audit_facts.json`, then update tables in this file manually.*
