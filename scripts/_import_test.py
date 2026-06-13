"""Quick smoke test — print which imports work."""
import sys
print(f"Python: {sys.version}")

modules = [
    "pandas", "numpy", "sklearn", "xgboost",
    "matplotlib", "seaborn", "joblib", "scipy",
]
for m in modules:
    try:
        mod = __import__(m)
        print(f"  ok  {m}  {getattr(mod, '__version__', '?')}")
    except Exception as exc:
        print(f"  FAIL {m}: {type(exc).__name__}: {exc}")

# Try the trainer-specific import
print()
print("Trying ml.maintenance_rf import chain:")
try:
    from ml.common import ReportWriter, classification_metrics
    print("  ok  ml.common")
except Exception as exc:
    print(f"  FAIL ml.common: {exc}")

try:
    from sklearn.ensemble import RandomForestClassifier
    print("  ok  sklearn.ensemble.RandomForestClassifier")
except Exception as exc:
    print(f"  FAIL sklearn.ensemble: {exc}")
