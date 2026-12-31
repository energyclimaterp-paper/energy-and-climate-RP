"""Load shifting under other assumptions (Table D.5), on the same 600 versions of the sites as Table 6 (seed 17), so that both can be read side by side.
Tables 08g, 08j and 08k hold these tests for the account alone. Change in %, average over the versions.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/shifting_tests.py <India or US> [lists] [processes]
Without "lists": other assumptions and data (without "carbon from Electricity Maps", which has no values for the year before). With it: 1,000 random
lists of sites and each operator left out. Two to six minutes with four processes.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import shifting as M

VIEWS, MAIN, PARTS = ("coal and gas plants only", "last year's grid"), "as in Table 6", 60
CHOICES = {"India": P.DATA_CHOICES, "US": P.US_CHOICES}


def versions(region, setup):
    """The fleets of a setup (one per case of the grid) and who owns the sites."""
    a = P.account_under({**CHOICES[region].get(setup, {}), **P.NO_REPORTS}, region); v = M.views(a, region)
    G = [M.fleet(a, v[k]) for k in ([setup] if setup in VIEWS else [k for k in ("the account", "own state", "national grid") if k in v])]
    return a, G, M.own_sites(G[0])


def run(job):
    region, setup = job; a, G, own = versions(region, setup); W, C = M.SAVED[:2]; out = {}
    shut = P.groundwater(a, G[0]["sites"]).isin(P.SHUT["over-used groundwater"]).to_numpy() if region == "India" else None
    def note(name, real, x, extra=0.0, idle=0.0):
        y = x + idle * np.maximum(real["computing"] - x, 0.0); s = M.saved(real, y if idle else x, extra); out.setdefault(name, []).append((-s[W], -s[C]))
    for real, _ in M.possible(G, region):
        e = real["computing"]; go = lambda f=real, **kw: M.fill(M.cost(real, **kw), e, f["limit"], P.MOVABLE[0], own)
        x = go(); note("combined rule", real, x); note("carbon alone", real, go(water=0.0))
        if setup != MAIN: continue
        for k, t in {"15% more computing": .15, "every job computed twice": 1.0}.items(): note("combined rule, " + k, real, x, extra=t)
        for t in (.1, .2, .3): note(f"combined rule, {t:.0%} of the electricity stays behind", real, x, idle=t)
        for w in (.1, .9): note(f"combined rule, {w:.0%} of the weight on scarce water", real, go(water=w, carbon=1 - w))
        note("combined rule, sites fill up to 65%", real, go(real | {"limit": real["limit"] * .65 / .9}))
        note("combined rule, no site takes more than 10% on top", real, go(M.at_most(real, .1)))
        if shut is not None: note("combined rule, none above over-used groundwater", real, go(M.at_most(real, 0, shut)))
    return pd.DataFrame([{"region": region, "test": f"{setup}: {k}", "scarce water": np.mean(z, 0)[0], "carbon": np.mean(z, 0)[1], "scarce water rises in, % of the versions": 100 * (np.array(z)[:, 0] > 1e-9).mean(),
                          "carbon rises in": 100 * (np.array(z)[:, 1] > 1e-9).mean()} for k, z in out.items()])


def lists(job):
    """Sum over a part of the versions, for every list of sites: scarce water and carbon with the combined rule, scarce water with carbon alone."""
    region, part = job; _, G, own = versions(region, MAIN); n, rng, (W, C) = len(own), np.random.default_rng(3), M.SAVED[:2]
    index = [rng.integers(0, n, n) for _ in range(1000)] + [np.flatnonzero(own != o) for o in pd.unique(own)]; total = np.zeros((len(index), 3)); k = 0
    for j, (real, _) in enumerate(M.possible(G, region)):
        if j % PARTS != part: continue
        k += 1
        for i, at in enumerate(index):
            f = M.pick(real, at); g = own[at]; s, c = (M.saved(f, M.fill(M.cost(f, **kw), f["computing"], f["limit"], P.MOVABLE[0], g)) for kw in ({}, {"water": 0.0}))
            total[i] -= s[W], s[C], c[W]
    return k, total


if __name__ == "__main__":
    region, many = sys.argv[1], "lists" in sys.argv; workers = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 4
    with ProcessPoolExecutor(workers, max_tasks_per_child=1 if not many else None) as pool:
        if many:
            parts = list(pool.map(lists, [(region, p) for p in range(PARTS)])); t = sum(x for _, x in parts) / sum(k for k, _ in parts); names = ("combined rule: scarce water", "combined rule: carbon", "carbon alone: scarce water")
            print(region, pd.DataFrame({"lists, 5th percentile": np.quantile(t[:1000], .05, axis=0), "lists, 95th percentile": np.quantile(t[:1000], .95, axis=0), "lists in which it rises, %": 100 * (t[:1000] > 1e-9).mean(0),
                                        "one operator left out, lowest": t[1000:].min(0), "one operator left out, highest": t[1000:].max(0)}, index=names).round(3).to_string())
        else:
            setups = [MAIN, *VIEWS, *(k for k in CHOICES[region] if k not in ("the account", "carbon from Electricity Maps", "every company at the average water use"))]      # the last is the test's own start
            print(pd.concat(pool.map(run, [(region, k) for k in setups])).round(3).to_string(index=False))
