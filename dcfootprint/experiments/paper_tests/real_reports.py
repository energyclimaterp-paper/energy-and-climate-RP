"""The reporting test with the real reports of CtrlS (2023-24) and STT GDC (2024-25) (Section 4.2, Appendix B.2).

Same ranges and functions as for the 105 sites (reporting.py). Only step 2 differs: the reported figures are real instead of simulated. All sites of an
operator count as one, with the IT power in service and the hours of the reporting year, and the grids and river basins of the sites open in that year.
Beside it a second calculation, which weights all versions by how well they fit the report.
Both reports also inform the averages of the account, so this is no independent validation.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/real_reports.py
About half a minute. Writes results/paper/tests/real_reports.csv.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np, pandas as pd, paper_tables as P
from dcfootprint import reporting as R
from dcfootprint.validation.reported import load_reported

N, SIGMA, OUT = 1_000_000, .05 / 1.96, []
LATER = {"stt gdc": ["in-stt-chennai-7-siruseri", "in-stt-noida-2"], "ctrls": []}          # opened after the reporting year (config/reported_footprints.csv)
r, a, o, rep = R.ranges(region="India"), P.account_under(P.NO_REPORTS), P.operator_figures(), load_reported()
grids = R.india_readings(a); names = list(grids); use0, pue0 = P.default(P._USE), P.default(P._PUE)


def middle(y, w=None):
    if w is None: return np.quantile(y, [.05, .95])
    i = np.argsort(y); t = np.cumsum(w[i]); return y[i][np.searchsorted(t, [.05 * t[-1], .95 * t[-1]])]


for op in ("ctrls", "stt gdc"):
    f = o.loc[op]; x = a[a.operator.str.lower().str.contains(op, regex=False) & ~a.facility_id.isin(LATER[op])]; ids = x.facility_id.unique()
    it0 = f.it_mw * f.hours * use0 / 1000; k = it0 * 1000 / x.e_it_mwh.sum()                # GWh at the most likely utilisation; from the list of 2026 to the reporting year
    on, on_s = x.water_onsite_l.sum() * k / 1e6, x.water_scarcity_onsite_l_eq.sum() * k / 1e9
    c, s, sh = (np.array([grids[g].loc[grids[g].index.isin(ids), q].sum() * k for g in names]) for q in ("c", "s", "s_h")); c, s, sh = c / 1e3, s / 1e6, sh / 1e6
    u0, p0, w0 = f.it_GWh / it0, f.GWh / f.it_GWh / pue0, (f.water_ML / f.it_GWh) / (on / it0)
    v = dict(zip(rep[rep.operator_match == op].metric, rep[rep.operator_match == op].value.astype(float)))
    p1 = v.get("pue", p0 * pue0) / pue0                                                      # the PUE as published (CtrlS: 1.466, its two totals give 1.502), as in the account
    rng = np.random.default_rng(1); one = (1, N)
    U, Q, W, E = (R._draw(rng, r[z], one) for z in ("use", "pue", "water", "plants")); H, g = rng.random(one), rng.integers(0, 3, one); err = 1 + rng.normal(0, SIGMA, (2, *one))
    outcomes = lambda u, p, w: {"electricity (GWh)": u * p * it0 * pue0, "on-site water (million L)": u * w * on, "carbon (kt)": u * p * c[g], "scarce water (million m3-eq)": u * w * on_s + u * p * (s[g] * E + sh[g] * H)}
    real = {"electricity (GWh)": f.GWh, "on-site water (million L)": f.water_ML} | ({"carbon (kt)": v["scope12_tco2"] / 1000} if op == "ctrls" else {})   # STT GDC's carbon is after its contracts
    fit = lambda ratio: np.exp(-.5 * ((ratio - 1) / SIGMA) ** 2)[0]                          # how well a version fits the reported figure
    second = {"ratios": fit(p1 / Q) * fit(w0 / np.maximum(W, 1e-9)), "both totals": fit(u0 * p0 / (U * Q)) * fit(u0 * w0 / np.maximum(U * W, 1e-9))}
    prior = {n: np.broadcast_to(y, one)[0] for n, y in outcomes(U, Q, W).items()}; r0 = {n: np.ptp(middle(y)) for n, y in prior.items()}
    for what in ("nothing", "ratios", "electricity", "on-site water", "both totals"):
        u, p, w, wt = R._known(what, U, Q, W, u0, p1 if what == "ratios" else p0, w0, r, err); wt = None if wt is None else np.broadcast_to(wt, one)[0]
        for n, y in outcomes(u, p, w).items():
            lo, hi = middle(np.broadcast_to(y, one)[0], wt)
            OUT.append(dict(operator=op, sites=len(ids), it_mw=f.it_mw, report=what, outcome=n, low=lo, high=hi, left_pct=100 * (hi - lo) / r0[n],
                            left_pct_second=100 * np.ptp(middle(prior[n], second[what])) / r0[n] if what in second else np.nan, reported=real.get(n, np.nan)))
    n1 = [i for i in ids]; tot = np.array([grids[z].loc[n1, "c"].sum() for z in names]); each = np.array([grids[z].loc[n1, "c"] for z in names]); e = x.groupby("facility_id").e_it_mwh.sum().loc[n1]
    print(f"{op}: {len(ids)} sites, {f.it_mw} MW, utilisation {u0 * use0:.2f}, PUE {p1 * pue0:.2f} as published and {p0 * pue0:.2f} from the totals, WUE {f.water_ML / f.it_GWh:.2f} | carbon, highest over lowest of the three supply cases: together +{100 * (tot.max() / tot.min() - 1):.0f}%, single sites +{100 * np.average(each.max(0) / each.min(0) - 1, weights=e):.0f}%")
t = pd.DataFrame(OUT); t["inside"] = np.where(t.reported.isna(), "", ((t.low <= t.reported) & (t.reported <= t.high)).map({True: "yes", False: "no"})); t["over_high_pct"] = np.where(t.inside == "no", 100 * (t.reported / t.high - 1), np.nan)
(ROOT / "results" / "paper" / "tests").mkdir(exist_ok=True)
t.round(2).to_csv(ROOT / "results" / "paper" / "tests" / "real_reports.csv", index=False); print(t.round(1).to_string(index=False))
