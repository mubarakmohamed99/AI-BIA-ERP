"""Live demo: load each trained model and run a prediction."""
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

print("="*60)
print(" 1. MAINTENANCE RANDOM FOREST — predict failure")
print("="*60)
mb = joblib.load("ml/_artifacts/v1/maintenance_rf.pkl")
model = mb["model"]
print(f"   Library / Algo : {type(model).__module__}.{type(model).__name__}")
print(f"   Features       : {mb['feature_cols']}")
print(f"   Validation     : {mb['metrics']}")
sample = pd.DataFrame([{
    "Air temperature [K]":     298.5,
    "Process temperature [K]": 309.0,
    "Rotational speed [rpm]":  1200,   # low rpm
    "Torque [Nm]":             65.0,   # high torque
    "Tool wear [min]":         220,    # heavy wear
}])
prob = model.predict_proba(sample[mb["feature_cols"]])[0, 1]
print(f"   Sample input   : low RPM + high torque + worn tool")
print(f"   -> P(failure)   : {prob:.3f}  ({'FAIL' if prob > 0.5 else 'OK'})")
print()

print("="*60)
print(" 2. SALES XGBOOST — forecast next-week sales")
print("="*60)
sb = joblib.load("ml/_artifacts/v1/sales_xgboost.pkl")
print(f"   Library / Algo : {type(sb['model']).__module__}.{type(sb['model']).__name__}")
print(f"   CV avg metrics : {sb['metrics_cv_avg']}")
print(f"   Feature count  : {len(sb['feature_cols'])}")
# realistic feature row (sub-category 5, mid-year, mid-month)
row = {c: 0.0 for c in sb["feature_cols"]}
row.update({"store": 5, "year": 2026, "month": 5, "day": 14, "dow": 3,
            "dayofyear": 134, "weekofyear": 20, "quarter": 2,
            "is_weekend": 0, "is_month_start": 0, "is_month_end": 0,
            "lag_1": 5000, "lag_7": 4800, "lag_14": 4900, "lag_28": 5200,
            "roll_mean_7": 4900, "roll_mean_14": 5000, "roll_mean_28": 5050,
            "roll_std_7": 600, "roll_std_14": 700, "roll_std_28": 800})
X = pd.DataFrame([row])[sb["feature_cols"]]
yhat = sb["model"].predict(X)[0]
print(f"   -> forecast     : ${yhat:,.0f} (next week)")
print()

print("="*60)
print(" 3. CASHFLOW PROPHET — 14-day inflow + outflow forecast")
print("="*60)
cb = joblib.load("ml/_artifacts/v1/cashflow_prophet.pkl")
print(f"   Library        : {cb['library']} {cb['library_version']}")
print(f"   In-sample MAPE : {cb['metrics_30d_mape']}")
future = pd.DataFrame({"ds": pd.date_range("2026-05-08", periods=14, freq="D")})
inf  = cb["inflow_model"].predict(future)
out  = cb["outflow_model"].predict(future)
total_in  = inf["yhat"].clip(lower=0).sum()
total_out = out["yhat"].clip(lower=0).sum()
print(f"   -> 14-day inflow  : ${total_in:>10,.0f}")
print(f"   -> 14-day outflow : ${total_out:>10,.0f}")
print(f"   -> 14-day NET     : ${total_in - total_out:>10,.0f}")
