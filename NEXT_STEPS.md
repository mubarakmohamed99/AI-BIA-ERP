# What's main / what to do next

## What you have right now

A complete, runnable scaffold for your **AI-Powered BIA in ERP Systems** project,
mapped 1:1 to the architecture in your report:

| Layer of the architecture diagram | Where it lives in this repo |
|-----------------------------------|------------------------------|
| Base Layer (Odoo + PostgreSQL)    | `docker-compose.yml`, `odoo/config/odoo.conf` |
| Custom Odoo Addon                 | `odoo/addons/ai_bia_connector/` |
| Extraction Layer (PG → DataFrame) | `extraction/extractor.py`, `preprocess.py`, `scheduled_job.py` |
| Middleware Layer (FastAPI)        | `middleware/` (4 routers, JWT auth, schemas) |
| Intelligence Layer (ML)           | `ml/sales_xgboost`, `ml/inventory_lstm`, `ml/maintenance_rf` |
| Insights Layer (Dashboards)       | `dashboards/streamlit_app.py` |
| Data bootstrap                    | `data/scripts/kaggle_loader.py` |

## What "main is left" — your immediate path

**Step 1 (today, 30 min):**
```powershell
cd AI-BIA-ERP
copy .env.example .env
powershell -ExecutionPolicy Bypass -File .\scripts\INSTALL.ps1
```
That installs Python deps and brings Odoo/Postgres/pgAdmin up via Docker.

**Step 2 (today, 10 min):** Open http://localhost:8069 and create database `bia_dev`
with demo data turned **on**. Then Apps → Update Apps List → install **AI BIA Connector**.

**Step 3 (today, 5 min):** Train the three models on synthetic data so the middleware works end-to-end:
```powershell
.\.venv\Scripts\Activate.ps1
python -m ml.sales_xgboost.train
python -m ml.inventory_lstm.train
python -m ml.maintenance_rf.train
```

**Step 4 (today, 2 min):** Boot the middleware + dashboard:
```powershell
# Terminal 1
uvicorn middleware.main:app --reload --port 8000

# Terminal 2
streamlit run dashboards\streamlit_app.py
```

By the end of step 4 you have a working demo you can show the panel.

## What's still ahead (per your Gantt)

These are deferred — design choices left for later sprints:

1. **Real Kaggle data wiring** — drop `kaggle.json` into `%USERPROFILE%\.kaggle\` and run
   `python data\scripts\kaggle_loader.py --dataset all`. The loaders are already coded.
2. **Inference using stored data** — `ml_orchestrator.predict_sales` currently uses synthetic
   features. Wire it to read the last N days from `data/processed/sales_features.parquet`.
3. **Write-back to Odoo** — `OdooClient.write_prediction()` is implemented; call it from each
   router after generating a forecast so predictions appear in the AI BIA → Predictions menu.
4. **NeuralProphet for cash flow** — the lit review specifically calls this out for
   `Odoo 18`. Currently the cashflow endpoint is a deterministic stub. Add a trainer at
   `ml/cashflow_neuralprophet/train.py`.
5. **HR analytics module** — Random Forest for employee turnover, mentioned in the report
   scope. Not scaffolded yet — add `ml/hr_rf/` mirroring the maintenance pipeline.
6. **Hugging Face NLP for HR** — pretrained transformer for employee feedback NLP.
7. **CI/CD** — add `.github/workflows/test.yml` running pytest on push.
8. **Containerize the middleware** — `middleware/Dockerfile` for cloud deployment.
9. **RBAC integration** — currently the role list is hardcoded in `middleware/auth.py`.
   Replace with lookups against `res.users` via `OdooClient`.
10. **Panel deck** — your `AI_Powered_BIA_ERP_Ppt_Updated.pptx.pdf` is the master.
    After your demo runs, refresh the screenshots in the deck.

## How the pieces talk

```
            ┌────────────────────────────┐
            │ Streamlit dashboard :8501  │  ← human user
            └──────────────┬─────────────┘
                           │ HTTP + JWT
                           ▼
            ┌────────────────────────────┐
            │ FastAPI middleware  :8000  │
            │  /api/v1/sales/forecast    │
            │  /api/v1/inventory/forecast│
            │  /api/v1/crm/score         │
            │  /api/v1/accounting/cashflow│
            └─────┬──────────────────┬───┘
                  │                  │
        odoorpc / │                  │  joblib / keras
        json-rpc  │                  │  load_model()
                  ▼                  ▼
        ┌──────────────────┐  ┌───────────────────┐
        │ Odoo 18  :8069   │  │ ml/_artifacts/v1/ │
        │ ai_bia_connector │  │ sales_xgboost.pkl │
        │ ai.bia.prediction│  │ inventory_lstm.k. │
        └──────────────────┘  │ maintenance_rf.pkl│
                  │           └───────────────────┘
                  ▼
        ┌──────────────────┐
        │ PostgreSQL :5432 │  ← extractor.py reads from here
        └──────────────────┘
```

## Files I'd open first in VS Code

Order matters — these get you oriented fastest:

1. `README.md`              ← you're 80% there after reading this
2. `docker-compose.yml`     ← what Docker brings up
3. `extraction/extractor.py` ← see what Odoo data is pulled
4. `middleware/main.py`     ← entry point for the API
5. `ml/sales_xgboost/train.py` ← the training pattern repeated for LSTM and RF
6. `dashboards/streamlit_app.py` ← user-facing demo

## If anything breaks

Check `docs/SETUP.md` — has a troubleshooting table at the bottom covering all the
gotchas I anticipated. If a real error comes up, paste the traceback back to me and
I'll point at the fix.
