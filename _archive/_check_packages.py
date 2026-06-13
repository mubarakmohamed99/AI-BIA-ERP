"""Quick venv inventory."""
import sys, importlib.util as u

print("Python:", sys.version.split()[0])
mods = [
    "xgboost", "sklearn", "tensorflow", "keras", "prophet", "neuralprophet",
    "pandas", "numpy", "matplotlib", "joblib", "seaborn",
    "kaggle", "kagglehub",
]
for m in mods:
    spec = u.find_spec(m)
    if spec is None:
        print(f"  {m}: MISSING")
    else:
        try:
            ver = getattr(__import__(m), "__version__", "?")
        except Exception as e:
            ver = f"(import error: {e})"
        print(f"  {m}: OK  {ver}")
