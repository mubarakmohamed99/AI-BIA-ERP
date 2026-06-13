# Datasets

Provenance, license, and integrity hashes for every dataset used in this project.

---

## 1. AI4I 2020 Predictive Maintenance ✅

| Field | Value |
|---|---|
| Source | Kaggle — `shivamb/machine-predictive-maintenance-classification` |
| Source URL | https://www.kaggle.com/datasets/shivamb/machine-predictive-maintenance-classification |
| Original publication | Matzka, S. (2020) "Explainable Artificial Intelligence for Predictive Maintenance Applications" *3rd International Conference on Artificial Intelligence for Industries (AI4I)* |
| License | **CC0-1.0** (public domain) |
| Local path | `data/raw/predictive_maintenance/predictive_maintenance.csv` |
| File size | 531,014 bytes (519 KB) |
| SHA256 | `9f0ede0b6fc33edacccfa1924e6430f92bd33ecce6e895543cd228c3a55ff10b` |
| Downloaded | 2026-05-07 13:30 EAT |
| Downloaded by | `kaggle datasets download -d shivamb/machine-predictive-maintenance-classification --unzip` |
| Rows | 10,000 |
| Columns | 10 |
| Target column | `Target` (binary failure 0/1, 3.39 % positive) |

### Schema

| Column | Type | Description |
|---|---|---|
| UDI | int | Unique device identifier |
| Product ID | str | Product code (M=medium, L=low, H=high quality) |
| Type | str | Quality type, derived from Product ID prefix |
| Air temperature [K] | float | Ambient temperature in Kelvin |
| Process temperature [K] | float | Process temperature, ~10 K above air |
| Rotational speed [rpm] | int | Tool rotation speed |
| Torque [Nm] | float | Applied torque |
| Tool wear [min] | int | Cumulative tool minutes |
| Target | int | 0 = no failure, 1 = failure |
| Failure Type | str | (multiclass) failure mode if Target=1 |

### Used by
- `ml/maintenance_rf/train.py` → `maintenance_rf.pkl` (see MODEL_CARDS.md §2)

### Notes
- Class is imbalanced — 339 failures / 10,000 rows.
- Multiclass `Failure Type` is deliberately excluded from features in the binary classifier; could be repurposed for a multiclass model.

---

## 2. Superstore Sales (Kaggle) ✅

| Field | Value |
|---|---|
| Source | Kaggle — `rohitsahoo/sales-forecasting` |
| Source URL | https://www.kaggle.com/datasets/rohitsahoo/sales-forecasting |
| Original | Tableau public Superstore sample (US B2B office products distributor, fictionalised) |
| License | **GPL-2.0** |
| Local path | `data/raw/superstore/train.csv` |
| File size | 2,129,689 bytes (2.03 MB) |
| SHA256 | `dbb0f167b27ccf02d7ff8cb0446a9abc6dbc3522e83cf9daa6939801acfdd196` |
| Downloaded | 2026-05-07 15:05 EAT |
| Downloaded by | `kaggle datasets download -d rohitsahoo/sales-forecasting --unzip` |
| Rows | 9,800 |
| Columns | 18 |
| Target column | `Sales` (USD) |
| Date range | 2015 → 2018 (4 years, daily granularity but irregular) |

### Schema (key columns)

| Column | Type | Description |
|---|---|---|
| Order Date | str (DD/MM/YYYY) | When order was placed |
| Ship Date | str (DD/MM/YYYY) | When order shipped |
| Customer ID | str | Customer identifier |
| Segment | str | Consumer / Corporate / Home Office |
| Region | str | West / East / Central / South (4 unique values) |
| Category | str | Furniture / Office Supplies / Technology |
| Sub-Category | str | 17 unique values (Phones, Chairs, Storage, …) |
| Sales | float | Order line total in USD |

### Used by
- `ml/sales_xgboost/train.py` → `sales_xgboost.pkl` (see MODEL_CARDS.md §1)

### Pre-processing applied at training time
- Parse `Order Date` with format `%d/%m/%Y`.
- Drop rows where date parse failed.
- Aggregate to **weekly** (Mon-anchored) sales per `Sub-Category`.
- 17 sub-categories × ~209 weeks = 2,686 effective rows after aggregation.

### Why we chose this over Rossmann
Rossmann Store Sales is a Kaggle *competition* dataset; the API requires the user to first click "I Understand and Accept" on the competition page — both Kaggle accounts attempted hit HTTP 403. Superstore is a public *dataset* (no acceptance required) so the loader works for any account with a `kaggle.json`.

### Honest caveat
Superstore is **not ideal for time-series forecasting** — order distribution is heavy-tailed and the model trained on it has negative R² (see MODEL_CARDS.md §1 — Limitations). Listed here for reproducibility, not as a recommendation.

---

## 3. Synthetic cashflow generator 🟡

| Field | Value |
|---|---|
| Source | In-memory generator in `ml/cashflow_prophet/train.py::_synthetic` |
| Seed | `numpy.random.default_rng(42)` (deterministic) |
| Span | 3 years (2023-01-01 → 2025-12-31), daily |
| Series | 2 (`inflow`, `outflow`) × 1,095 days = 2,190 rows |
| Components | linear growth + weekday/weekend factor + sine yearly seasonality + Gaussian noise |

### Used by
- `ml/cashflow_prophet/train.py` → `cashflow_prophet.pkl` (see MODEL_CARDS.md §3)

### To replace with real data
1. Implement `extraction/extractor.py::extract_cashflow()` to pull `account_move.line` rows from Postgres.
2. Save as `data/processed/cashflow.parquet` with columns `(ds, kind, y)`.
3. Re-run `python -m ml.cashflow_prophet.train` — the loader picks up the parquet file automatically.

---

## Datasets *referenced* but not downloaded

The following are listed in `data/scripts/kaggle_loader.py` but require Kaggle competition rules acceptance (HTTP 403 without it):

| Name | Kaggle ID | Status | Why |
|---|---|---|---|
| Rossmann Store Sales | `rossmann-store-sales` (competition) | ⏳ blocked | Rules acceptance required |
| Walmart Store Sales Forecasting | `walmart-recruiting-store-sales-forecasting` (competition) | ⏳ blocked | Rules acceptance required |

To unblock either: visit the competition page → bottom → "I Understand and Accept" → re-run the loader.

---

## Synthetic generators retained as fallback

If a real dataset is missing at training time, each `train.py` falls back to an in-memory synthetic generator with `random_state=42` for reproducibility. These are:

| Trainer | Synthetic generator | Used as |
|---|---|---|
| `ml/sales_xgboost/train.py` | `_synthetic_sales(n_stores=10, days=730)` | Fallback only |
| `ml/maintenance_rf/train.py` | `_synthetic(n=5000)` | Fallback only |
| `ml/cashflow_prophet/train.py` | `_synthetic(days=1095)` | **Currently in use** |
| `ml/inventory_lstm/train.py` | (deferred — TF not installed) | n/a |

Synthetic data is for **pipeline validation only**, not for the actual business decisions surfaced in dashboards.

---

*Hashes regenerated by `scripts/_audit_facts.py`. Re-run after any dataset refresh.*
