"""Quick check what ML packages are installed in the project venv."""
mods = [
    "xgboost", "sklearn", "tensorflow", "keras",
    "prophet", "neuralprophet", "joblib", "matplotlib",
    "seaborn", "requests", "pandas", "numpy",
]
for m in mods:
    try:
        mod = __import__(m)
        v = getattr(mod, "__version__", "?")
        print(f"OK  {m:18s} {v}")
    except ImportError as e:
        print(f"MISS {m:18s} ({e})")
