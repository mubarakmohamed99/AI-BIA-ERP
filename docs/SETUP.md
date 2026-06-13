# Setup Guide

This guide walks you through getting the AI-Powered BIA ERP scaffold running
on a clean Windows 11 laptop in roughly 20 minutes.

## 1. Software prerequisites

| Tool | Purpose | Where to get it |
|------|---------|-----------------|
| Python 3.11 | Middleware + ML | https://www.python.org/downloads/release/python-3119/ |
| Docker Desktop | Odoo + Postgres | https://www.docker.com/products/docker-desktop |
| Git | Version control | https://git-scm.com/download/win |
| VS Code | Editor (recommended) | https://code.visualstudio.com/ |
| Postman / curl | Manual API calls | https://www.postman.com/downloads/ |

> When installing Python, **tick "Add python.exe to PATH"** on the first dialog.

## 2. Verify prerequisites

```powershell
python --version    # 3.11.x
docker --version    # any recent
git --version
```

## 3. First-time bootstrap

```powershell
cd AI-BIA-ERP
copy .env.example .env
# Edit .env — change passwords from defaults!

powershell -ExecutionPolicy Bypass -File .\scripts\INSTALL.ps1
```

The install script:

1. Verifies prerequisites
2. Creates `.venv` and installs all Python packages
3. Pulls Docker images and brings up Odoo + Postgres + pgAdmin

## 4. Initialize Odoo

Open http://localhost:8069 in your browser:

1. Master password: from `ODOO_MASTER_PASSWORD` in `.env`
2. Database name: `bia_dev`
3. Email: `admin@bia.local`  Password: `admin`
4. Demo data: **on** (gives you sample sale_order / stock_move / crm_lead rows)
5. Click **Create database**

Odoo will load all baseline modules automatically.

## 5. Install the custom addon

In the Odoo UI:

1. **Apps** → top-right menu → **Update Apps List** → **Update**
2. Search "AI BIA Connector"
3. Click **Install**

You should now see an "AI BIA" menu item in the top bar.

## 6. Sample data — pick a Kaggle dataset

```powershell
# Drop kaggle.json from your Kaggle account into %USERPROFILE%\.kaggle\
python data\scripts\kaggle_loader.py --dataset rossmann
python data\scripts\kaggle_loader.py --dataset online-retail
python data\scripts\kaggle_loader.py --dataset predictive-maintenance
```

If you don't have a Kaggle account yet, the trainers will fall back to
synthetic data so you can run them anyway.

## 7. Train the three baseline models

```powershell
.\.venv\Scripts\Activate.ps1
python -m ml.sales_xgboost.train
python -m ml.inventory_lstm.train
python -m ml.maintenance_rf.train
```

Each writes a `.pkl` or `.keras` artefact to `ml/_artifacts/v1/`.

## 8. Boot the middleware

```powershell
uvicorn middleware.main:app --reload --port 8000
```

Open http://localhost:8000/docs — you should see the OpenAPI schema for
all four routers.

Test from another terminal:

```powershell
curl -X POST http://localhost:8000/api/v1/auth/token `
  -d "username=admin&password=admin"
# Copy the access_token

curl -X POST http://localhost:8000/api/v1/sales/forecast `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d '{"product_id": 1, "horizon_days": 7}'
```

## 9. Boot the dashboard

In another terminal:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run dashboards\streamlit_app.py
```

Open http://localhost:8501.

## 10. Run tests

```powershell
pytest tests/ -v
```

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `docker compose` not recognised | Open Docker Desktop once, wait for whale icon |
| Port 8069 already in use | Stop existing Odoo, or edit ports in docker-compose.yml |
| `psycopg2` install fails on Windows | We use `psycopg2-binary` — make sure pip got that one |
| Odoo addon doesn't appear | In Apps → Update Apps List, then disable the "Apps" filter |
| `tensorflow` install slow | First install can take 10 min — it's CPU-only by default |
| Kaggle 403 | Re-download `kaggle.json` from your Kaggle account settings |
