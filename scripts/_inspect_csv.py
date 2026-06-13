"""Quick inspection of downloaded Kaggle CSVs."""
import sys
from pathlib import Path
import pandas as pd

paths = [
    Path("data/raw/predictive_maintenance/predictive_maintenance.csv"),
    Path("data/raw/predictive_maintenance/ai4i2020.csv"),
]
for p in paths:
    if not p.exists():
        print(f"-- {p}: MISSING --")
        continue
    df = pd.read_csv(p)
    print(f"-- {p} --")
    print("SHAPE:", df.shape)
    print("COLS :", list(df.columns))
    print("HEAD:")
    print(df.head(3).to_string())
    print()
