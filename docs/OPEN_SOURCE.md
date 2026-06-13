# Open-Source Inventory

Every third-party model, library, and tool the project depends on — for license compliance and audit trail.

> **Convention:** ✅ in active use · 🟡 installed but stubbed · ⏳ planned/deferred

---

## Pretrained / open-weights models

| Model | Source | License | How we use it | Status |
|---|---|---|---|---|
| **Prophet** (Meta) | https://github.com/facebook/prophet | **MIT** | Cashflow forecasting (inflow + outflow). Pretrained Stan backbone with Fourier seasonality; we fit task-specific instances on our data. | ✅ |
| **Hugging Face `valhalla/distilbart-mnli-12-3`** | https://huggingface.co/valhalla/distilbart-mnli-12-3 | **MIT** | Planned for zero-shot text classification of CRM/POS free-text fields. | ⏳ deferred |
| **TabPFN** | https://github.com/PriorLabs/TabPFN | **PBL-1.0** (commercial-OK research) | Considered as a transfer-learning tabular baseline alongside XGBoost. Not yet installed. | ⏳ optional |
| **NeuralProphet** | https://github.com/ourownstory/neural_prophet | **MIT** | Originally referenced in lit review; removed from `requirements.txt` because release 0.9.0 doesn't support Python 3.12. | ⏳ deferred |

---

## ML libraries

| Library | Version | License | Role |
|---|---|---|---|
| xgboost | 2.1.1 | **Apache-2.0** | Sales forecasting (gradient-boosted trees) |
| scikit-learn | 1.5.1 | **BSD-3-Clause** | Random Forest classifier (maintenance), `train_test_split`, `TimeSeriesSplit`, metrics |
| lightgbm | 4.5.0 | **MIT** | Installed for ensembling / future use |
| numpy | 1.26.4 | **BSD-3-Clause** | Tensor / array primitives |
| pandas | 2.2.2 | **BSD-3-Clause** | DataFrame I/O, time-series indexing |
| scipy | 1.13.1 | **BSD-3-Clause** | Statistical functions used inside sklearn / Prophet |
| joblib | 1.4.2 | **BSD-3-Clause** | Pickling model bundles to `.pkl` |
| prophet | 1.3.0 | **MIT** | (also listed above as model) |
| tensorflow | 2.16.2 | **Apache-2.0** | LSTM (deferred — not installed) |

---

## Web / API stack

| Library | Version | License | Role |
|---|---|---|---|
| FastAPI | 0.115.0 | **MIT** | Middleware HTTP framework |
| Uvicorn | 0.30.6 | **BSD-3-Clause** | ASGI server fronting FastAPI |
| Pydantic | 2.9.2 | **MIT** | Request/response validation, settings |
| pydantic-settings | 2.5.2 | **MIT** | `.env` loading |
| python-jose | 3.3.0 | **MIT** | JWT issue/verify |
| passlib | 1.7.4 | **BSD-2-Clause** | Bcrypt password hashing |
| httpx | 0.27.2 | **BSD-3-Clause** | HTTP client (Streamlit → middleware) |

---

## Visualisation / dashboard

| Library | Version | License | Role |
|---|---|---|---|
| Streamlit | 1.38.0 | **Apache-2.0** | Analyst dashboard UI |
| Plotly | 5.24.0 | **MIT** | Interactive charts inside Streamlit |
| Matplotlib | 3.9.2 | **PSF-based** (Matplotlib license) | Static charts, EDA notebooks |
| Seaborn | 0.13.2 | **BSD-3-Clause** | High-level statistical plots |

---

## Database / ERP integration

| Library | Version | License | Role |
|---|---|---|---|
| SQLAlchemy | 2.0.32 | **MIT** | ORM (used sparingly; mostly raw psycopg2) |
| psycopg2-binary | 2.9.9 | **LGPL-3** | Direct Postgres reads from extraction layer |
| OdooRPC | 0.9.0 | **LGPL-3** | XML-RPC + JSON-RPC client (write-back of predictions) |
| **Odoo** (server) | 18 (Docker `odoo:18`) | **LGPL-3** | The ERP system itself |
| **PostgreSQL** | 15 (Docker `postgres:15`) | **PostgreSQL License** (BSD-style) | Underlying database |

---

## Data acquisition

| Library | Version | License | Role |
|---|---|---|---|
| kaggle (CLI + API) | 2.1.2 | **Apache-2.0** | Dataset downloads |
| requests | 2.32.3 | **Apache-2.0** | HTTP client used internally |

---

## Dev / test tooling

| Library | Version | License | Role |
|---|---|---|---|
| pytest | 8.3.3 | **MIT** | Test runner |
| pytest-asyncio | 0.24.0 | **Apache-2.0** | Async test support |
| ruff | 0.6.8 | **MIT** | Linter / formatter |
| ipykernel + jupyter | 6.29.5 / 1.1.1 | **BSD-3-Clause** | Notebooks under `notebooks/` |

---

## In-house code

Everything under the following paths is **original to this project** (LGPL-3 by inheritance from the Odoo addon):

| Path | License | Author |
|---|---|---|
| `middleware/` | **LGPL-3** | Mubarak Ahmed Mohamud (P15/145186/2022) |
| `dashboards/` | **LGPL-3** | Mubarak Ahmed Mohamud |
| `ml/` (the trainers + orchestrator, not the underlying libs) | **LGPL-3** | Mubarak Ahmed Mohamud |
| `extraction/` | **LGPL-3** | Mubarak Ahmed Mohamud |
| `odoo/addons/ai_bia_connector/` | **LGPL-3** | Mubarak Ahmed Mohamud |

---

## License compatibility note

All third-party licenses in this manifest are compatible with the project's chosen LGPL-3 release license. Specifically:
- **MIT, BSD, Apache-2.0** (most permissive) — compatible by absorption.
- **LGPL-3** (Odoo, OdooRPC, psycopg2-binary) — compatible by virtue of being the project's own license.
- **GPL-2.0** (the Superstore dataset) — applies to *that dataset* only; does **not** infect the codebase because datasets are not "linked" with code in the GPL sense.
- **PBL-1.0** (TabPFN, if added later) — research-OK; review before commercial deployment.

---

*Re-audit when adding any new dependency. Run `pip list` then update this file manually.*
