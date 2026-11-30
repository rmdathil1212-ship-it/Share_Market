"""Save the current market results as the app's starter data (seed_data/), to upload with the code.

Run it before pushing to GitHub:  python make_seed.py
"""
import pandas as pd

from core import latest
from market import SEED

SEED.mkdir(exist_ok=True)
for prefix in ("scan", "rank"):
    saved = latest(prefix)
    if saved is None:
        raise SystemExit(f"No saved {prefix} yet. Run the app on this computer first.")
    table = pd.read_pickle(saved)
    table.to_csv(SEED / f"{prefix}.csv", index=False)
    print(f"seed_data/{prefix}.csv: {len(table)} stocks, prices up to {table['As of'].max():%d %b %Y}")
