"""The combined rule against each of the six other steering rules of Table 6, version by version, and where its lead over the closest one comes from: the
weights or the cooling water of the sites (Section 4.4).

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/rule_by_rule.py <India or US>
Under two minutes each.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import shifting as M
if __name__ == "__main__":
    region = sys.argv[1]; a = P.account_under(P.NO_REPORTS, region); v = M.views(a, region)
    names = [k for k in ("the account", "own state", "national grid") if k in v]; G = [M.fleet(a, v[k]) for k in names]; base = G[0]; own = M.own_sites(base); W, C = M.SAVED[0], M.SAVED[1]
    six = ["carbon", "litres and carbon", "cooling water in litres (WUE)", "litres", "litres by the site's own yearly scarcity, and carbon", "the power plants' scarce water and carbon, 29 to 71"]
    rules = {M.OURS: M.RULES[M.OURS], **{k: M.RULES[k] for k in six}, "closest rule with the weights and averages of Eq. 6": {"cooling": False}}; rows = {k: [] for k in rules}
    for real, _ in M.possible(G, region):
        for k, r in rules.items():
            s = M.saved(real, M.fill(M.cost(real, **r), real["computing"], base["limit"], 0.1, own)); rows[k].append((-s[W], -s[C]))
    X = {k: np.array(z) for k, z in rows.items()}; o = X[M.OURS]; t = {}
    for k, z in X.items():
        t[k[:52]] = {"water, %": z[:, 0].mean(), "carbon, %": z[:, 1].mean(), "ours saves more water in % of versions": 100 * (o[:, 0] < z[:, 0] - 1e-9).mean(), "water rises in %": 100 * (z[:, 0] > 1e-9).mean(),
                     "carbon rises in %": 100 * (z[:, 1] > 1e-9).mean(), "both fall in %": 100 * ((z[:, 0] < -1e-9) & (z[:, 1] < -1e-9)).mean()}
    q = pd.DataFrame(t).T; print(region, len(o), "versions\n", q.round(3).to_string()); w = {k: z[:, 0].mean() for k, z in X.items()}; best = min(six, key=lambda k: w[k]); new = w["closest rule with the weights and averages of Eq. 6"]
    print("closest:", best[:40], "| ours over it: %.3f times | lead %.2f points, of which the weights %.0f%%, the cooling water %.0f%%" % (w[M.OURS] / w[best], w[best] - w[M.OURS], 100 * (w[best] - new) / (w[best] - w[M.OURS]), 100 * (new - w[M.OURS]) / (w[best] - w[M.OURS])))
