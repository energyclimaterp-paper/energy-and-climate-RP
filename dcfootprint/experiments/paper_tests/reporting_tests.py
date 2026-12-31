"""The reporting test under other assumptions (Table D.4), for single operators, and with servers that stay switched on (Section 4.5).

1. The test under every changed range, data choice and level of knowledge about the utilisation, also with the grid side settled but no report.
2. The test with scarcity factors that may be off by up to 25 %, and with up to 68 instead of 17 L per kWh of evaporation from reservoirs. For
   these, single lines of reporting.py are replaced in memory; the file stays as it is.
3. The combined rule if servers whose computing has left keep a part of their electricity, and for single operators, in the account.
With "lists": what is left over 1,000 random lists of sites and with each operator left out.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/reporting_tests.py <India or US> [lists] [processes]
Two to four minutes with 12 processes, "lists" under one.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import types
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import reporting as R, shifting as M

T = str(ROOT / "results" / "paper") + "/"
FACTORS = {"scarcity factors off by up to 25%, separate errors": 3, "scarcity factors off by up to 25%, one error for all": 1}
RESERVOIRS = "reservoirs, 0 to 68 L/kWh"


def bend(kind):
    """share_left with other lines for one assumption."""
    t = open(R.__file__, encoding="utf-8").read()
    def put(old, new):
        nonlocal t
        assert t.count(old) == 1, old; t = t.replace(old, new)
    if kind in FACTORS:                              # F = on site, plants, reservoirs: drawn last, never reported
        put('        def outcomes(U, P, W, E, H, g, side="silent"):', f'        F = rng.uniform(0.75, 1.25, ({FACTORS[kind]}, J, N)) * np.ones((3, 1, 1))\n        def outcomes(U, P, W, E, H, g, side="silent"):')
        put('"scarce water": U * W * on_s + q * (sc[g] * E + sh[g] * H)}', '"scarce water": U * W * on_s * F[0] + q * (sc[g] * E * F[1] + sh[g] * H * F[2])}')
    else:                                            # 1 = 17 L/kWh, so up to 4
        put("H, g = rng.random((J, N)), rng.integers(0, G, (J, N))", "H, g = 4 * rng.random((J, N)), rng.integers(0, G, (J, N))")
        put("h, gt = rng.random((J, 1)), rng.integers(0, G, (J, 1))", "h, gt = 4 * rng.random((J, 1)), rng.integers(0, G, (J, 1))")
    m = types.ModuleType("bent"); m.__file__ = R.__file__; exec(compile(t, "bent", "exec"), m.__dict__)
    R.share_left = m.share_left


def test(job):
    region, group, name, args = job
    if group == "bent":
        bend(name); args = ()
    if group == "data":                              # the account anew from the raw files, then without the operators' own figures
        P.account_under(args[0], region); args = ()
    left = P.reporting(region, P.account_under(P.NO_REPORTS, region), *args, full=False)["left"]
    g = lambda o, side, rep: round(100 * float(left[(o, side, rep)]), 1)
    return {"changed": f"{group}: {name}", "carbon, ratios": g("carbon", "silent", "ratios"), "carbon, totals": g("carbon", "silent", "both totals"),
            "scarce, ratios": g("scarce water", "silent", "ratios"), "scarce, totals": g("scarce water", "silent", "both totals"),
            "scarce, grid side alone": g("scarce water", "reservoir rule", "nothing"), "scarce, grid side and totals": g("scarce water", "reservoir rule", "both totals")}


def lists(region):
    """The shares left for scarce water over other lists of sites."""
    a = P.account_under(P.NO_REPORTS, region); s, power = P.sites_on(region, a); r = R.ranges(region=region)
    want = [("scarce water", "silent", "both totals"), ("scarce water", "reservoir rule", "nothing"), ("scarce water", "reservoir rule", "both totals"), ("carbon", "silent", "both totals"), ("carbon", "silent", "ratios")]
    left = R.share_left(s, power, r); rng, n, who = np.random.default_rng(3), len(s), s["operator"].to_numpy(); w = {o: s[R.BURDEN[o]].to_numpy() for o in ("scarce water", "carbon")}
    of = lambda i: [100 * (left[k].to_numpy()[i] * w[k[0]][i]).sum() / w[k[0]][i].sum() for k in want]
    x, y = np.array([of(rng.integers(0, n, n)) for _ in range(1000)]), np.array([of(np.flatnonzero(who != o)) for o in pd.unique(who)])
    print(region, pd.DataFrame({"all sites": of(np.arange(n)), "lists, 5th percentile": np.quantile(x, .05, axis=0), "95th": np.quantile(x, .95, axis=0), "one operator left out, lowest": y.min(0), "highest": y.max(0)}, index=[", ".join(k) for k in want]).round(1).to_string())


if __name__ == "__main__":
    region = sys.argv[1]
    if "lists" in sys.argv:
        lists(region); sys.exit()
    a = pd.read_parquet(T + f"account_{region.lower()}.parquet"); f = M.fleet(a); own = M.own_sites(f)
    e, x, s, q = f["computing"], M.fill(M.cost(f), f["computing"], f["limit"], P.MOVABLE[0], own), M.scarce(f), f["carbon"]
    for idle in (0, 0.1, 0.3, 0.5):                  # y = what still draws power: the plan, plus a part of what left
        y = x + idle * np.maximum(e - x, 0)
        print(f"{region}, {idle:.0%} of the electricity stays behind: scarce water {100 * ((y * s).sum() / (e * s).sum() - 1):+.2f}%, carbon {100 * ((y * q).sum() / (e * q).sum() - 1):+.2f}%")
    o = pd.DataFrame({"operator": own, "sites": 1, "MW": f["mw"], "s0": (e * s).sum(1), "s1": (x * s).sum(1), "c0": (e * q).sum(1), "c1": (x * q).sum(1)}).groupby("operator").sum()
    o = o[o["sites"] > 1].assign(scarce=lambda d: 100 * (d["s1"] / d["s0"] - 1), carbon=lambda d: 100 * (d["c1"] / d["c0"] - 1), burden_share=lambda d: 100 * d["s0"] / (e * s).sum())
    print(f"{region}: {len(o)} operators with more than one site; scarce water rises for {(o['scarce'] > 1e-6).sum()}, carbon for {(o['carbon'] > 1e-6).sum()}, both for {((o['scarce'] > 1e-6) & (o['carbon'] > 1e-6)).sum()}")
    print(o[["sites", "MW", "burden_share", "scarce", "carbon"]].round(2).sort_values("scarce").to_string(), flush=True)
    variants = {k: v for k, v in P.VARIANTS.items() if region == "India" or not (v[2] or v[3] == "size")}        # the US has one grid case, and no older list
    jobs = [(region, "range", k, v) for k, v in variants.items()] + [(region, "use", k, ({P._USE: {"default": 0.33, "band": b}},)) for k, b in P.USE_KNOWN.items()]
    jobs += [(region, "bent", k, ()) for k in (*FACTORS, RESERVOIRS)] + [(region, "data", k, (c,)) for k, c in (P.DATA_CHOICES if region == "India" else P.US_CHOICES).items()]
    with ProcessPoolExecutor(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 4, max_tasks_per_child=1) as pool:
        t = pd.DataFrame(pool.map(test, jobs)).set_index("changed")
    print(t.to_string()); print(pd.DataFrame({"lowest": t.min(), "with": t.idxmin(), "highest": t.max(), "with ": t.idxmax()}).to_string())
