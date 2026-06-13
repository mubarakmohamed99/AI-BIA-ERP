"""Quick inspection of the Superstore sales CSV."""
from pathlib import Path
import pandas as pd

for p in Path("data/raw/superstore").iterdir():
    print(f"-- {p.name} --")
    if p.suffix == ".csv":
        df = pd.read_csv(p, encoding="latin-1")
        print("SHAPE:", df.shape)
        print("COLS :", list(df.columns))
        print(df.head(3).to_string())
        print()
