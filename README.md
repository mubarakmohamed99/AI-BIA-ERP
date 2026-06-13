# AI-Powered BIA in ERP Systems

**Author:** Mubarak Ahmed Mohamud — P15/145186/2022
**Institution:** University of Nairobi, Dept. of Computing & Informatics
**Project:** BSc Computer Science Final Project

Integrates machine learning (XGBoost, LSTM, Random Forest) with **Odoo 18** through a
FastAPI middleware to deliver predictive analytics for Kenyan MSMEs.

---

## Architecture

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Base Layer  │───▶│  Middleware  │───▶│ Intelligence │───▶│   Insights   │
│   Odoo 18    │    │   FastAPI    │    │  ML Stack    │    │  Streamlit   │
│ + PostgreSQL │    │ JSON / XMLRPC│    │ XGB·LSTM·RF  │    │  Dashboards  │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
```

| Layer        | Tech                              | Where it lives             |
| ------------ | --------------------------------- | -------------------------- |
| Base         | Odoo 18 + PostgreSQL 15           | `odoo/`, `docker-compose.yml` |
| Extraction   | Python · psycopg2 · pandas        | `extraction/`              |
| Middleware   | FastAPI · Pydantic · Uvicorn      | `middleware/`              |
| ML Engine    | XGBoost · TensorFlow · scikit-learn | `ml/`                    |
| Dashboards   | Streamlit + Plotly                | `dashboards/`              |
| Odoo Addon   | Python · XML · JSON-RPC           | `odoo/addons/ai_bia_connector/` |
| Data         | Kaggle retail datasets            | `data/`                    |

---

## Quick Start (Windows, 10 minutes)

### 1. Prerequisites

You need to install three things on your Windows machine. The PowerShell script automates the
prerequisite checks:

```powershell
cd AI-BIA-ERP
powershell -ExecutionPolicy Bypass -File .\scripts\INSTALL.ps1
```

Required:
- **Python 3.11** — https://www.python.org/downloads/release/python-3119/
  (tick "Add python.exe to PATH" during install)
- **Docker Desktop** — https://www.docker.com/products/docker-desktop
- **Git** — https://git-scm.com/download/win
- **VS Code** (optional but recommended) — https://code.visualstudio.com/

### 2. Spin up Odoo + PostgreSQL

```powershell
copy .env.example .env
docker compose up -d
```

This starts:
- Odoo 18 on http://localhost:8069
- PostgreSQL 15 on `localhost:5432`
- pgAdmin on http://localhost:5050

First run, open http://localhost:8069 → create database `bia_dev` → master password
is in `.env`.

### 3. Set up Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Pull a Kaggle dataset (sales bootstrap)

```powershell
# Drop your kaggle.json credentials in %USERPROFILE%\.kaggle\
python data\scripts\kaggle_loader.py --dataset rossmann
```

### 5. Train the three baseline models

```powershell
python -m ml.sales_xgboost.train
python -m ml.inventory_lstm.train
python -m ml.maintenance_rf.train
```

### 6. Start the middleware + dashboards

```powershell
# Terminal 1 — FastAPI
uvicorn middleware.main:app --reload --port 8000

# Terminal 2 — Streamlit
streamlit run dashboards/streamlit_app.py
```

API docs: http://localhost:8000/docs
Dashboards: http://localhost:8501

### 7. Install the Odoo addon

`odoo/addons/ai_bia_connector/` is auto-mounted by docker-compose.
In Odoo: **Apps → Update Apps List → search "AI BIA Connector" → Install**.

---

## Project Structure

```
AI-BIA-ERP/
├── README.md                    ← this file
├── docker-compose.yml           ← Odoo + Postgres + pgAdmin
├── .env.example
├── requirements.txt
├── scripts/
│   └── INSTALL.ps1              ← Windows prerequisite checker
├── odoo/
│   ├── config/odoo.conf
│   └── addons/ai_bia_connector/ ← custom Odoo module
├── extraction/                  ← PostgreSQL → DataFrame
├── middleware/                  ← FastAPI app
├── ml/                          ← XGBoost, LSTM, Random Forest
│   ├── sales_xgboost/
│   ├── inventory_lstm/
│   ├── maintenance_rf/
│   └── common/
├── data/
│   ├── raw/                     ← downloaded Kaggle data (gitignored)
│   ├── processed/
│   └── scripts/kaggle_loader.py
├── notebooks/                   ← EDA + experimentation
├── dashboards/streamlit_app.py
├── tests/
└── docs/
```

---

## Sprint mapping (per project Gantt)

| Sprint | Window         | Deliverable                                |
| ------ | -------------- | ------------------------------------------ |
| S1     | Sep–Oct 2025   | Elicitation, dataset collection            |
| S2     | Nov 2025       | System design (this scaffold)              |
| S3     | Dec 2025–Mar 2026 | Implementation: ML training + middleware |
| S4     | Apr 2026       | Model retraining, UI improvements          |
| S5     | May 2026       | Deployment, panel presentation             |

---

## License

Educational. Free to extend for the project. Odoo is LGPL-3.
