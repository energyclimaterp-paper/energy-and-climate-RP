"""How far the scarce water per kWh differs from site to site in India, and what the ten sites with the most of it account for (Section 4.1), in all three
cases of the grid.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/single_sites.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import pandas as pd
from dcfootprint import reporting as R
a = pd.read_parquet(ROOT / "results" / "paper" / "account_india.parquet"); g = R.india_readings(a); x = a.groupby("facility_id")[["e_grid_mwh", "water_scarcity_onsite_l_eq"]].sum()
for n, v in g.items():
    s = x.water_scarcity_onsite_l_eq + 1000 * (v["s"].reindex(x.index) + v["s_h"].reindex(x.index)); r = s / x.e_grid_mwh / 1000; t = s.sort_values(ascending=False)
    print(f"{n:14s} total {s.sum()/1e9:.0f} million m3-eq | per kWh by site {r.min():.0f} to {r.max():.0f} L-eq, {r.max()/r.min():.1f} times | ten sites: {100*t.head(10).sum()/s.sum():.0f}% of the scarce water with {100*x.e_grid_mwh.loc[t.index[:10]].sum()/x.e_grid_mwh.sum():.0f}% of the electricity")
