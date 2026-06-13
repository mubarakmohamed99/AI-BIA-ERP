# Model Cards

One card per trained model artifact. Inspired by Mitchell et al. (2019) "Model Cards for Model Reporting".

> **Status legend:** ✅ trained · 🟡 stub · ⏳ deferred

---

## 1. Sales XGBoost — `sales_xgboost.pkl` ✅

| Field | Value |
|---|---|
| Algorithm | XGBoost Regressor (gradient-boosted decision trees) |
| Task | Time-series regression — weekly sales per product sub-category |
| Library / Version | xgboost 2.1.1 |
| Source code | `ml/sales_xgboost/train.py` |
| Artifact path | `ml/_artifacts/v1/sales_xgboost.pkl` |
| Artifact size | 1,497,286 bytes (1.43 MB) |
| Artifact SHA256 | `0de4fdabe1ae761dfdb26047cc49dd7ffa679088829e86ddde9d158e8f0a5a63` |
| Training date | 2026-05-07 15:08 EAT |
| Trained on | Kaggle Superstore Sales (see DATASETS.md §2) |
| Target | Weekly USD sales (`Sales` aggregated by `Sub-Category` × ISO-week) |

### Hyperparameters

```python
XGBRegressor(
    n_estimators=400,
    learning_rate=0.05,
    max_depth=6,
    subsample=0.85,
    colsample_bytree=0.85,
    random_state=42,
    tree_method="hist",
)
```

### Features (21)

Calendar — `year, month, day, dow, dayofyear, weekofyear, quarter, is_weekend, is_month_start, is_month_end` · Identity — `store` (sub-category encoded) · Lags — `lag_1, lag_7, lag_14, lag_28` · Rolling — `roll_mean_{7,14,28}, roll_std_{7,14,28}`.

### Validation strategy

`sklearn.TimeSeriesSplit(n_splits=5)` — purely chronological, no leakage.

### Metrics (5-fold CV avg on Superstore weekly aggregates)

| Metric | Value |
|---|---|
| MAE | 1842.85 |
| RMSE | 2688.39 |
| MAPE | 18.64 % |
| R² | **−5.35** ❌ |

### Honest limitations

- **R² is negative.** The model performs *worse* than predicting the global mean. Root cause: Superstore is B2B with extremely heavy-tailed transaction sizes; one large order per quarter dwarfs the rest. Cross-validation folds where train data covers only the early small-volume period predict drastically below later actuals.
- **Recommended fix paths**: (a) log-transform target; (b) clip outliers >99th percentile; (c) swap to a dataset designed for time-series forecasting (Rossmann, Walmart, M5 — all currently locked behind Kaggle competition rules acceptance); (d) train on real Odoo POS / sale_order data once extraction is wired.
- **Do not deploy this model for actual forecasts** until one of the above is applied. The artifact exists primarily to prove the end-to-end pipeline (Kaggle download → feature engineering → train → save → middleware loads → API serves).

### Training run log

`training_runs/2026-05-07T15-08_sales_xgboost_superstore.log`

---

## 2. Maintenance Random Forest — `maintenance_rf.pkl` ✅

| Field | Value |
|---|---|
| Algorithm | Random Forest Classifier |
| Task | Binary classification — predict equipment failure within next observation window |
| Library / Version | scikit-learn 1.5.1 |
| Source code | `ml/maintenance_rf/train.py` |
| Artifact path | `ml/_artifacts/v1/maintenance_rf.pkl` |
| Artifact size | 8,603,488 bytes (8.20 MB) |
| Artifact SHA256 | `c4632dc9ccd1a381a3e144e3063f96e03c0cf3cc64fd4def80e59a49dac963c7` |
| Training date | 2026-05-07 13:35 EAT |
| Trained on | Kaggle AI4I 2020 Predictive Maintenance (see DATASETS.md §1) |
| Target | `Target` — binary failure indicator (3.4 % positive class) |

### Hyperparameters

```python
RandomForestClassifier(
    n_estimators=400,
    max_depth=12,
    min_samples_split=5,
    class_weight="balanced",
    n_jobs=-1,
    random_state=42,
)
```

### Features (5)

`Air temperature [K], Process temperature [K], Rotational speed [rpm], Torque [Nm], Tool wear [min]`

### Validation strategy

Stratified 80/20 hold-out (`train_test_split(test_size=0.2, stratify=y, random_state=42)`).

### Metrics on hold-out (n=2,000)

| Metric | Value |
|---|---|
| Accuracy | 98.30 % |
| Precision | 79.31 % |
| Recall | 67.65 % |
| F1 | 0.7302 |
| ROC-AUC | **0.9714** |

### Top feature importances

| Rank | Feature | Importance |
|---|---|---|
| 1 | Torque [Nm] | 0.329 |
| 2 | Rotational speed [rpm] | 0.310 |
| 3 | Tool wear [min] | 0.217 |
| 4 | Air temperature [K] | 0.089 |
| 5 | Process temperature [K] | 0.055 |

### Notes

- Class imbalance is preserved (3.4 % failure rate) and addressed via `class_weight="balanced"`.
- Recall of 67.65 % means we miss ~32 % of true failures — a calibrated threshold or a cost-sensitive classifier would improve this.
- Top features match domain intuition: torque + rotation + tool wear are the canonical predictors per the AI4I paper.

### Training run log

`training_runs/2026-05-07T13-35_maintenance_rf_ai4i.log`

---

## 3. Cashflow Prophet — `cashflow_prophet.pkl` ✅

| Field | Value |
|---|---|
| Algorithm | Meta Prophet (additive: trend + Fourier seasonality + holidays) |
| Task | Daily cash inflow + outflow forecasting |
| Library / Version | prophet 1.3.0 |
| Source code | `ml/cashflow_prophet/train.py` |
| Artifact path | `ml/_artifacts/v1/cashflow_prophet.pkl` |
| Artifact size | 210,722 bytes (206 KB) |
| Artifact SHA256 | `a26326fd8da9c455164a0619f670fbbe19f02379a819f59e3e1eeca8c65d8065` |
| Training date | 2026-05-07 15:10 EAT |
| Trained on | Synthetic 3-year cashflow series (1095 days × 2 series) — *no real data yet* |
| Target | Daily inflow + daily outflow (two separate Prophet models bundled) |

### Why two models

Prophet handles a single univariate series at a time. Inflow and outflow have different seasonalities (e.g., outflows spike on payroll days), so they get separate Prophet instances bundled in one `.pkl`.

### Hyperparameters

```python
Prophet(
    yearly_seasonality=True,
    weekly_seasonality=True,
    daily_seasonality=False,
    changepoint_prior_scale=0.05,
    seasonality_prior_scale=10.0,
)
```

### In-sample accuracy (last 30 days)

| Series | MAPE |
|---|---|
| Inflow | 10.6 % |
| Outflow | 15.1 % |

### Honest limitations

- **Trained on synthetic data only.** The synthetic generator includes linear trend, weekly seasonality, yearly seasonality, and Gaussian noise — it's *plausible* but not your business.
- To replace with real data: run `extraction/extractor.py` to pull `account_move` from Odoo's Postgres, transform to `(ds, kind, y)` long format, save as `data/processed/cashflow.parquet`, retrain.
- Prophet's confidence intervals (`yhat_lower`, `yhat_upper`) are bundled but not yet surfaced via the FastAPI response — would be a one-line schema addition.

### Training run log

`training_runs/2026-05-07T15-10_cashflow_prophet_synthetic.log`

---

## 4. CRM Lead Scoring — `crm_rf` 🟡

| Field | Value |
|---|---|
| Status | **Stub** in `middleware/services/ml_orchestrator.py` |
| Why | Originally planned as Random Forest on Odoo `crm_lead`. No `.pkl` artifact yet. The score endpoint runs deterministic heuristics. |
| Next step | Train sklearn RandomForestClassifier on real `crm_lead` data once extraction is wired. |

---

## 5. Inventory LSTM — `inventory_lstm.keras` ⏳

| Field | Value |
|---|---|
| Status | **Deferred** — TensorFlow 2.16.2 not installed (pip install OOM'd on user's machine). |
| Source code | `ml/inventory_lstm/train.py` (ready to run once TF is in) |
| Reactivate path | (a) free 500 MB RAM, (b) `pip install tensorflow==2.16.2`, (c) `python -m ml.inventory_lstm.train`. The `/api/v1/inventory/forecast` route will then succeed. |

---

## 6. Hugging Face zero-shot — `hf_classifier` ⏳

| Field | Value |
|---|---|
| Status | **Deferred** — `transformers` + `torch` install requires ~700 MB on a slow connection. |
| Plan | `valhalla/distilbart-mnli-12-3` (~300 MB) for zero-shot CRM/POS text categorization. |

---

*Generated 2026-05-07. Re-run `scripts/_audit_facts.py` after each retrain to refresh hashes/sizes; update tables here manually.*
