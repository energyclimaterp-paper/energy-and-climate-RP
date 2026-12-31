"""Load shifting by the case of India's grid (Table C.1, lower half) and by the data that a planner has (Table C.2), from the same 600 versions as Table 6.
The planner ranks the sites by the combined rule (Eq. 6) with what the data tell, and the true values of each version judge the plan.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/shifting_versions.py <India or US>
Under a minute each.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import shifting as M
from dcfootprint.reporting import ranges
if __name__ == "__main__":
    region, share = sys.argv[1], 0.1
    a = P.account_under(P.NO_REPORTS, region); v = M.views(a, region)
    names = [k for k in ("the account", "own state", "national grid") if k in v]; G = [M.fleet(a, v[k]) for k in names]
    base, r = G[0], ranges(region=region); own, mean = M.own_sites(base), {k: sum(r[k]) / 3 for k in r}
    guess, rel, W, C = base["scarce_grid"] * mean["plants"] + base["scarce_dams"] * 0.5, lambda x: x / x.mean(), M.SAVED[0], M.SAVED[1]
    plan = lambda c, real: M.saved(real, M.fill(c, real["computing"], base["limit"], share, own))
    rows, known = [], {k: [] for k in ("public data", "ratios", "both totals", "grid side", "all of it")}
    for real, d in M.possible(G, region):
        u, p, w = d["use"], d["pue"], d["water"]; g = next(i for i, x in enumerate(G) if np.allclose(real["carbon"] / p, x["carbon"]))
        for rule in ("carbon", "cooling water in litres (WUE)", M.OURS):
            s = plan(M.cost(real, **M.RULES[rule]), real); rows.append((rule[:24], names[g], -s[W], -s[C]))
        t = M.mean_inverse_use((u * p)[:, 0], (u * w)[:, 0], r)[:, None] * u                      # as in shifting.must_know
        grid = (real["scarce_grid"] + real["scarce_dams"]) / p; ratios = w * base["scarce_on"] + p * guess
        water = {"public data": mean["water"] * base["scarce_on"] + mean["pue"] * guess, "ratios": ratios, "both totals": t * ratios,
                 "grid side": mean["water"] * base["scarce_on"] + mean["pue"] * grid, "all of it": M.scarce(real)}
        carbon = {"public data": mean["pue"] * base["carbon"], "ratios": p * base["carbon"], "both totals": t * p * base["carbon"],
                  "grid side": mean["pue"] * real["carbon"] / p, "all of it": real["carbon"]}
        for k in known: known[k].append(plan(rel(water[k]) + rel(carbon[k]), real)[W])
    x = pd.DataFrame(rows, columns=["rule", "grid", "scarce water, %", "carbon, %"]); q = x.groupby(["rule", "grid"], sort=False)
    print(region, "\n", pd.concat([q.mean(), q["scarce water, %"].agg(lambda z: 100 * (z > 1e-9).mean()).rename("rises in, %")], axis=1).round(3).to_string())
    print(x.groupby("rule", sort=False)[["scarce water, %", "carbon, %"]].mean().round(2).to_string())
    print("planner, scarce water saved, % of the best plan:", {k: round(100 * np.mean(z) / np.mean(known["all of it"]), 1) for k, z in known.items()})
