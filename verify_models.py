# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# VERIFICATION SCRIPT. Checks that all trained model files load correctly.
# === END OVERVIEW ===

"""Quick verification that all 5 trained models load + show their metrics."""
from __future__ import annotations
import json
from pathlib import Path

import joblib

art = Path("ml/_artifacts/v1")

print("=" * 70)
print(" VERIFICATION OF 5 TRAINED MODELS")
print("=" * 70)

models = [
    ("1. sales_xgboost (XGBoost Regressor)",     art / "sales_xgboost.pkl",    "pkl"),
    ("2. crm_xgboost (XGBoost Classifier)",      art / "crm_xgboost.pkl",      "pkl"),
    ("3. maintenance_rf (Random Forest)",        art / "maintenance_rf.pkl",   "pkl"),
    ("4. cashflow_prophet (Prophet)",            art / "cashflow_prophet.pkl", "pkl"),
    ("5. inventory_lstm (LSTM)",                 art / "inventory_lstm.keras", "keras"),
]

for name, path, kind in models:
    print()
    print(name)
    if not path.exists():
        print(f"   ! MISSING: {path}")
        continue
    size_kb = path.stat().st_size / 1024
    if size_kb >= 1024:
        print(f"   file: {path}  ({size_kb / 1024:.2f} MB)")
    else:
        print(f"   file: {path}  ({size_kb:.1f} KB)")
    try:
        if kind == "pkl":
            obj = joblib.load(path)
            if isinstance(obj, dict):
                keys = list(obj.keys())
                print(f"   keys: {keys}")
                for k in ("metrics_test", "metrics_cv_avg", "metrics"):
                    if k in obj:
                        print(f"   {k}: {obj[k]}")
                        break
            else:
                print(f"   type: {type(obj).__name__}")
        else:
            import tensorflow as tf
            mdl = tf.keras.models.load_model(path)
            print(f"   layers: {len(mdl.layers)}")
            print(f"   parameters: {mdl.count_params():,}")
            scaler_path = art / "inventory_lstm_scaler.pkl"
            if scaler_path.exists():
                sc = joblib.load(scaler_path)
                print(f"   scaler keys: {list(sc.keys())}")
                if "metrics" in sc:
                    print(f"   metrics: {sc['metrics']}")
        print("   STATUS: LOADS OK")
    except Exception as e:
        print(f"   ERROR: {e}")

print()
print("=" * 70)
print(" PER-MODEL ARTIFACT FOLDERS")
print("=" * 70)
for sub in sorted(art.iterdir()):
    if sub.is_dir():
        files = list(sub.iterdir())
        plots = [f.name for f in files if f.suffix == ".png"]
        print(f"   {sub.name}/  : {len(files)} files, {len(plots)} plot(s)")
        for p in plots:
            print(f"      - {p}")

print()
print("=" * 70)
print(" TOP-LEVEL REGISTRY + REPORT")
print("=" * 70)
registry = art / "model_registry.json"
report = art / "TRAINING_REPORT.md"
print(f"   {registry}: {'EXISTS' if registry.exists() else 'MISSING'}")
print(f"   {report}: {'EXISTS' if report.exists() else 'MISSING'}")
print()
print(" ALL DONE.")
