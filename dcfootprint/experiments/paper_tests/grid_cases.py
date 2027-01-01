"""What both totals leave when one case of India's grid is taken as given (Appendix B.3), and the error for a site whose address is known while the grid
side is open.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/grid_cases.py
About 30 seconds.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import reporting as R
if __name__ == "__main__":
    T, r = str(ROOT / "results" / "paper") + "/", R.ranges(region="India")
    own = pd.read_parquet(T + "account_india.parquet"); a = P.account_under(P.NO_REPORTS)          # as table 04: without the operators' own figures
    grids = R.india_readings(a)
    for name in grids:
        s, p = R.site_table(a, {name: grids[name]}); v = R.average(R.share_left(s, p, r, steps=1), s)
        print(f"{name:14s}", {f"{o}, {k}": round(100 * v[(o, 'silent', k)], 1) for o in ("carbon", "scarce water") for k in ("ratios", "both totals")})
    s, p = R.site_table(own, R.india_readings(own))
    U, Q, W, on, b, b0, m = R._fleet(s, p, r, 6000, 11, list(grids).index("regional grid"))        # b = the grid as it is, b0 = as a non-operator assumes it
    true, guess = U * W * on + U * Q * b, U * W * on + U * Q * b0
    print("average error, weighted by the burden as in table 06b: %.1f %%" % (100 * (np.abs(guess - true).sum(1) / true.sum(1)).mean()))
