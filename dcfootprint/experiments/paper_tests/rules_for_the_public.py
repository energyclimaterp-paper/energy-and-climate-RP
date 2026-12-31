"""What each reporting rule leaves of the uncertainty for the public, for carbon emissions as well (Table 5). Table 09_laws_india.csv gives it for scarce
water only. The authority's columns are printed beside it and have to equal that table.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/rules_for_the_public.py
About a minute.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import reporting as R
if __name__ == "__main__":
    a = P.account_under(P.NO_REPORTS, "India"); r = R.ranges(region="India"); grids = R.india_readings(a)
    sites, power = R.site_table(a, grids); left = R.share_left(sites, power, r, error=0.05); T = R.load_laws(); rows = {}
    def leaves(rule, outcome, above, below):
        hit = R.caught(sites, rule); l = left[(outcome, "silent", above)].where(hit, left[(outcome, "silent", below)]); w = sites[R.BURDEN[outcome]]
        return round(100 * float((l * w).sum() / w.sum()), 2)
    for _, x in T.iterrows():
        rows[x["rule"][:46]] = {"carbon, authority": leaves(x, "carbon", x["reports"], x["below_limit"]), "carbon, public": leaves(x, "carbon", x["public_sees"], "nothing"),
                                "scarce, authority": leaves(x, "scarce water", x["reports"], x["below_limit"]), "scarce, public": leaves(x, "scarce water", x["public_sees"], "nothing"), "published": x["public_sees"]}
    t = pd.DataFrame(rows).T; print(t.to_string())
    old = pd.read_csv(ROOT / "results" / "paper" / "09_laws_india.csv"); num = lambda c: t[c].astype(float).to_numpy()
    print("equal to table 09:", np.allclose(num("carbon, authority"), 100 - 100 * old.carbon, atol=.006), np.allclose(num("scarce, authority"), 100 - 100 * old.scarce, atol=.006), np.allclose(num("scarce, public"), 100 - 100 * old.scarce_public, atol=.006))
