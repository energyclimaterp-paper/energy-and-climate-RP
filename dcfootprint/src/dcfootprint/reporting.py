"""What would a report reveal? The paper's central test, on the finished account.

From outside, six things about a site are unknown: how hard it runs, its PUE, its on-site water per IT kWh,
which power plants supply it, how much water those plants use, and how reservoir evaporation is counted. Each
has a range in parameters.yaml, taken from reports or the literature. A report fixes some of them.

  share_left        range of a site's result after a report / range before it, for each set of reported numbers
  one_site          the same on one site, as an example in tonnes and litres: its range before and after each report
  size_limits       what share of the burden lies in sites above each size limit
  totals_only       error for one site when only company, state or country totals are published
  without_place     error for one site that reports both totals but not where it is
  right_sites       would an official who ranks sites by burden pick the right ones?
  what_to_fix       would an official know whether a site's cooling or its power supply comes first?
  laws              the same tests for each existing law (config/laws.csv)
  if_contracts_count  what a rule must also ask for if renewable power bought by contract counts as zero carbon

Everything is relative to the account's own values: 1.0 = the account's assumption. Nothing here is fitted.

The ranges can be made awkward on purpose (experiments/paper_tables.VARIANTS): flat instead of peaked, a listed size
that is itself uncertain, or busy sites that are also more efficient.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.special import ndtr, ndtri

from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params as _cfg_params

REPORTS = ("nothing", "ratios", "electricity", "electricity and PUE", "on-site water", "both totals")
GRID_SIDE = ("silent", "supplying plants", "plants' water use", "reservoir rule")     # each adds to the one before
OUTCOMES = ("carbon", "on-site water", "total water", "scarce water")


# --------------------------------------------------------------------------- ranges
def ranges(facility_type: str = "colocation", p: dict | None = None, region: str | None = None) -> dict[str, tuple]:
    """{unknown: (low, most likely, high)}, relative to the account's value (the tower share is the region's own)."""
    from dcfootprint.account.wue import tower_share
    p = _cfg_params() if p is None else p
    rel = lambda d, mid=None: (d["band"][0] / (mid or d["default"]), 1.0, d["band"][1] / (mid or d["default"]))
    lo, hi = p["water_grid"]["ewif_band"]
    return {"use": rel(p["energy"]["utilisation"]["by_facility_type"][facility_type]),
            "pue": rel(p["energy"]["pue"]["by_facility_type"][facility_type]),
            "water": rel(p["water_onsite"]["tower_share"], tower_share(p, region)), "plants": (lo, 1.0, hi)}


def _draw(rng, r, shape):
    lo, mode, hi = r
    return rng.uniform(lo, hi, shape) if mode is None else rng.triangular(lo, mode, hi, shape)      # None = flat


def _pdf(x, r):
    lo, mode, hi = r
    if mode is None:
        return ((x >= lo) & (x <= hi)) / (hi - lo)
    up = np.where((x >= lo) & (x <= mode), (x - lo) / max(mode - lo, 1e-12), 0.0)
    return np.where((x > mode) & (x <= hi), (hi - x) / max(hi - mode, 1e-12), up)


def _cdf(x, r):
    lo, mode, hi = r
    x = np.clip(x, lo, hi)
    return np.where(x < mode, (x - lo) ** 2 / ((hi - lo) * max(mode - lo, 1e-12)), 1 - (hi - x) ** 2 / ((hi - lo) * max(hi - mode, 1e-12)))


def _ppf(u, r):
    lo, mode, hi = r
    return np.where(u < (mode - lo) / (hi - lo), lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def _pdf_use(x, r):
    """Density of how hard a site runs; with r["size"], times how far its listed size is off (one of those factors)."""
    if "size" not in r:
        return _pdf(x, r["use"])
    size, n = np.unique(np.round(r["size"], 3), return_counts=True)
    return sum(k * _pdf(x / m, r["use"]) / m for m, k in zip(size, n)) / n.sum()


def _scores(x, r):
    return ndtri(np.clip(_cdf(x, r), 1e-9, 1 - 1e-9))


def _link(U, P, r):
    """How likely each pair of use and PUE is when the two are correlated (r["link"], on normal scores)."""
    a, b, c = _scores(U, r["use"]), _scores(P, r["pue"]), r["link"]
    return np.exp((2 * c * a * b - c ** 2 * (a ** 2 + b ** 2)) / (2 * (1 - c ** 2)))


def _width(v: np.ndarray, w: np.ndarray | None = None) -> np.ndarray:
    """5th to 95th percentile range of each row, with weights if given."""
    if w is None:
        return np.subtract(*np.quantile(v, [0.95, 0.05], axis=1))
    o = np.argsort(v, axis=1)
    v, c = np.take_along_axis(v, o, 1), np.cumsum(np.take_along_axis(w, o, 1), axis=1)
    c /= c[:, -1:]
    at = lambda q: v[np.arange(len(v)), np.minimum((c < q).sum(axis=1), v.shape[1] - 1)]
    return at(0.95) - at(0.05)


# --------------------------------------------------------------------------- sites
def site_table(account: pd.DataFrame, readings: dict[str, pd.DataFrame] | None = None) -> tuple[pd.DataFrame, dict]:
    """(one row per site, power side). The power side holds, per reading of 'which grid supplies the site', yearly
    carbon (t), litres and scarce litres (m3), reservoirs kept apart (_h). One reading = the account's own grid."""
    g = account.groupby("facility_id")
    s = g.agg(state=("state", "first"), city=("city", "first"), operator=("operator", "first"), type=("facility_type", "first"),
              mw=("capacity_mw", "first"), mwh=("e_grid_mwh", "sum"), carbon=("carbon_tco2", "sum"), onsite=("water_onsite_l", "sum"),
              onsite_s=("water_scarcity_onsite_l_eq", "sum"), water=("water_phys_l", "sum"), scarce=("water_scarcity_l_eq", "sum"))
    s[["onsite", "onsite_s", "water", "scarce"]] /= 1000.0
    s["total_mw"] = s["mw"] * g["pue"].first()                        # the whole building's power, for limits set on that
    if readings is None:
        a = account.assign(l_h=account["water_grid_hydro_l"], s_h=account["water_scarcity_grid_hydro_l_eq"])
        a["l"], a["s"] = a["water_grid_l"] - a["l_h"], a["water_scarcity_grid_l_eq"] - a["s_h"]
        one = a.groupby("facility_id")[["carbon_tco2", "l", "l_h", "s", "s_h"]].sum().rename(columns={"carbon_tco2": "c"})
        one[["l", "l_h", "s", "s_h"]] /= 1000.0
        readings = {"account": one}
    power = {k: np.column_stack([r[k].reindex(s.index).to_numpy(float) for r in readings.values()]) for k in ("c", "l", "l_h", "s", "s_h")}
    return s, power


def india_readings(account: pd.DataFrame, year: int | None = None, monthly: bool = False, only: tuple | None = None) -> dict[str, pd.DataFrame]:
    """Three readings of which grid supplies an Indian site: its state's own plants, its regional grid (the
    account's choice) or one national grid. Carbon and water always from the same grid. `year`: another year's fuel mix
    and station emissions, for the same sites and the same power plants. `monthly`: one row per site and month instead of the
    year. `only`: the power comes from plants of these fuels alone (shifting.py: coal and gas follow demand)."""
    from dcfootprint.account.build import charged_ci, grid_tables
    year = year or int(_cfg_params()["region_config"]["India"]["account_year"])
    out = {}
    for name, zone, water in (("own state", "state", "zone"), ("regional grid", "state", "region"), ("national grid", "national", "zone")):
        t = grid_tables(zone, year, "India", water, only)
        ci = charged_ci(t["ci"], "India", year)[0] if name == "regional grid" else t["ci"]
        a = (account[["facility_id", "zone_id", "month", "e_grid_mwh"]]
             .merge(ci[["zone_id", "month", "ci_gco2_per_kwh"]], on=["zone_id", "month"], how="left", validate="many_to_one")
             .merge(t["grid_water"], on=["zone_id", "month"], how="left", validate="many_to_one"))
        e = a["e_grid_mwh"]
        d = pd.DataFrame({"facility_id": a["facility_id"], "month": a["month"], "c": e * a["ci_gco2_per_kwh"] / 1000,
                          "l": e * (a["ewif_l_per_mwh"] - a["ewif_hydro_l_per_mwh"]) / 1000, "l_h": e * a["ewif_hydro_l_per_mwh"] / 1000,
                          "s": e * (a["sewif_l_eq_per_mwh"] - a["sewif_hydro_l_eq_per_mwh"]) / 1000, "s_h": e * a["sewif_hydro_l_eq_per_mwh"] / 1000})
        if d.isna().any().any():
            raise ValueError(f"no grid data for some sites under the reading {name!r}")
        out[name] = d.set_index(["facility_id", "month"]) if monthly else d.drop(columns="month").groupby("facility_id").sum()
    return out


# --------------------------------------------------------------------------- test 1: which numbers?
def _known(rep: str, U, P, W, u, p, w, r, err):
    """Samples of (use, PUE, water) that agree with a report, and their weights. err = the report's own error. (For both
    totals an exact weight would also hold 1/q; it changes no share by more than 0.0003.)"""
    e1, e2 = err
    q, on = u * p * e1, u * w * e2                                    # the two totals, as reported
    if rep == "nothing":
        return U, P, W, None
    if rep == "ratios":
        return U, p * e1, w * e2, None
    if rep == "electricity":
        return q / P, P, W, _pdf_use(q / P, r) / P
    if rep == "electricity and PUE":                                  # their quotient tells how hard the site runs
        return q / (p * e2), p * e2, W, None
    if rep == "on-site water":
        ok = np.maximum(W, 1e-9)
        return on / ok, P, W, _pdf_use(on / ok, r) / ok
    return q / P, P, on * P / q, _pdf_use(q / P, r) * _pdf(on * P / q, r["water"])


def share_left(sites: pd.DataFrame, power: dict, r: dict, error: float = 0.05, truths: int = 250, samples: int = 600,
               seed: int = 1, steps: int = len(GRID_SIDE)) -> pd.DataFrame:
    """Per site: the 5-95 % range of each outcome after a report, as a share of the range before it.
    Columns (outcome, grid side, report). `error` = a report's own 95 % error (0.05 = +-5 %). Sites with the
    same make-up (same city or grid, basin and type) share one run; every make-up has its own random draws.
    r may also hold "size" (factors by which a listed size can be off) or "link" (correlation of use and PUE).
    `steps` = how many steps of the grid side to go through (1 = only while it is silent, which is four times as fast)."""
    G = power["c"].shape[1]
    unit = np.column_stack([sites["onsite"], sites["onsite_s"], *(power[k] for k in ("c", "l", "l_h", "s", "s_h"))]) / sites["mwh"].to_numpy(float)[:, None]
    kinds = pd.Series([tuple(np.round(x, 9)) for x in unit], index=sites.index)
    out = {}
    for i, kind in enumerate(dict.fromkeys(kinds)):
        rng = np.random.default_rng([seed, i])
        on, on_s = kind[0], kind[1]
        c, li, lh, sc, sh = np.array(kind[2:]).reshape(5, G)
        J, N = truths, samples
        U, P, W, E = (_draw(rng, r[k], (J, N)) for k in ("use", "pue", "water", "plants"))
        H, g = rng.random((J, N)), rng.integers(0, G, (J, N))         # any share of reservoir water, equally likely
        u, p, w, e = (_draw(rng, r[k], (J, 1)) for k in ("use", "pue", "water", "plants"))
        h, gt = rng.random((J, 1)), rng.integers(0, G, (J, 1))
        err = 1.0 + rng.normal(0.0, error / 1.96, (2, J, N))
        if "size" in r:
            U, u = U * rng.choice(r["size"], (J, N)), u * rng.choice(r["size"], (J, 1))
        if "link" in r:
            p = _ppf(ndtr(r["link"] * _scores(u, r["use"]) + np.sqrt(1 - r["link"] ** 2) * rng.standard_normal((J, 1))), r["pue"])
        known = {rep: _known(rep, U, P, W, u, p, w, r, err) for rep in REPORTS}
        if "link" in r:
            known = {rep: (a, b, d, _link(a, b, r) * (1.0 if wt is None else wt)) for rep, (a, b, d, wt) in known.items()}

        def outcomes(U, P, W, E, H, g, side="silent"):
            q = U * P                                                # carbon stops changing once the plants are known,
            v = {"total water": U * W * on + q * (li[g] * E + lh[g] * H), "scarce water": U * W * on_s + q * (sc[g] * E + sh[g] * H)}
            if side in ("silent", "supplying plants"):
                v["carbon"] = q * c[g]
            if side == "silent":                                     # and on-site water never depends on the grid side
                v["on-site water"] = U * W * on
            return v
        before = {k: _width(v, known["nothing"][3]).mean() for k, v in outcomes(U, P, W, E, H, g).items()}
        sides = {"silent": (E, H, g), "supplying plants": (E, H, gt), "plants' water use": (e, H, gt), "reservoir rule": (e, h, gt)}
        row = {}
        for side in GRID_SIDE[:steps]:
            for rep in REPORTS:
                u_, p_, w_, wt = known[rep]
                if wt is not None:
                    keep = wt.sum(axis=1) > 0
                for k, v in outcomes(u_, p_, w_, *sides[side], side).items():
                    v = np.broadcast_to(v, (J, N))
                    row[(k, side, rep)] = (_width(v) if wt is None else _width(v[keep], wt[keep])).mean() / before[k]
        for rep in REPORTS:
            row |= {("on-site water", s, rep): row[("on-site water", "silent", rep)] for s in GRID_SIDE[1:steps]}
            row |= {("carbon", s, rep): row[("carbon", "supplying plants", rep)] for s in GRID_SIDE[2:steps]}
        out[kind] = row
    t = pd.DataFrame([out[k] for k in kinds], index=sites.index)
    t.columns = pd.MultiIndex.from_tuples(t.columns, names=["outcome", "grid side", "report"])
    return t


def one_site(sites: pd.DataFrame, power: dict, r: dict, left: pd.DataFrame, own: int = 0, min_mw: float = 10.0, error: float = 0.05,
             samples: int = 400_000, seed: int = 1) -> pd.DataFrame:
    """An example for the reader: the site of at least `min_mw` whose shares left (`left`, from share_left) lie closest to the
    average of all sites; the largest if several do. What could its yearly carbon (kt), on-site water (million litres) and scarce water
    (million m3-eq) be before and after each report, if it really runs at the most likely values and on grid reading `own`?"""
    want = [(o, side, rep) for o in ("carbon", "scarce water") for side in ("silent", "supplying plants") for rep in ("ratios", "both totals")]
    gap = pd.DataFrame({w: (left[w] - average(left, sites)[w]).abs() for w in want}).max(axis=1)[sites["mw"] >= min_mw].round(3)
    best = gap[gap == gap.min()].index
    i = sites["mw"].reindex(best).idxmax()
    k, s, G = sites.index.get_loc(i), sites.loc[i], power["c"].shape[1]
    c, sc, sh = (power[x][k] for x in ("c", "s", "s_h"))
    rng, shape = np.random.default_rng(seed), (1, samples)
    U, P, W, E = (_draw(rng, r[x], shape) for x in ("use", "pue", "water", "plants"))
    H, g, known = rng.random(shape), rng.integers(0, G, shape), np.full(shape, own)
    err = 1.0 + rng.normal(0.0, error / 1.96, (2, *shape))
    sides = {"": (E, H, g), ", and which plants supply it": (E, H, known), ", and the whole grid side": (np.ones(shape), np.ones(shape), known)}
    rows, first = [], {}
    for rep in REPORTS:
        u, p, w, wt = _known(rep, U, P, W, 1.0, 1.0, 1.0, r, err)
        for side, (e, h, q) in sides.items():
            if side and rep != "both totals":
                continue
            row = {"site": i, "it_mw": s["mw"], "it reports": rep + side}
            for name, v in (("carbon, kt", u * p * c[q] / 1e3), ("on-site water, million L", u * w * s["onsite"] / 1e3),
                            ("scarce water, million m3-eq", (u * w * s["onsite_s"] + u * p * (sc[q] * e + sh[q] * h)) / 1e6)):
                v = np.broadcast_to(v, shape)[0]
                if wt is None:
                    lo, hi = np.quantile(v, [0.05, 0.95])
                else:
                    o = np.argsort(v)
                    t = np.cumsum(wt[0][o])
                    lo, hi = v[o][np.searchsorted(t, [0.05 * t[-1], 0.95 * t[-1]])]
                first.setdefault(name, hi - lo)
                row |= {f"{name}, from": lo, f"{name}, to": hi, f"{name}, range left": (hi - lo) / first[name]}
            rows.append(row)
    return pd.DataFrame(rows)


def if_contracts_count(r: dict, share: tuple, error: float = 0.05, truths: int = 1000, samples: int = 2000, seed: int = 1) -> pd.DataFrame:
    """One site's carbon under two rules for renewable power bought by contract: left out (the account's rule: the site
    still draws on the same grid) or counted as zero carbon (what companies do). The grid that supplies the site is
    settled, so how hard it runs, its PUE and its contracted share (anywhere in `share`, equally likely) are unknown.
    Gives the 5-95 % range left after each report, as a share of the range before any report under the same rule."""
    rng, J, N = np.random.default_rng(seed), truths, samples
    U, P, W = (_draw(rng, r[k], (J, N)) for k in ("use", "pue", "water"))
    u, p, w = (_draw(rng, r[k], (J, 1)) for k in ("use", "pue", "water"))
    H, h = rng.uniform(*share, (J, N)), rng.uniform(*share, (J, 1))
    err = 1.0 + rng.normal(0.0, error / 1.96, (3, J, N))
    out = {}
    for rule, before, after in (("contracts left out", 0.0 * H, 0.0 * H), ("contracts count, share not reported", H, H),
                                ("contracts count, share reported", H, np.clip(h * err[2], 0.0, 1.0))):
        whole = _width(U * P * (1.0 - before)).mean()
        for rep in REPORTS:
            u_, p_, _, wt = _known(rep, U, P, W, u, p, w, r, err[:2])
            v = np.broadcast_to(u_ * p_ * (1.0 - after), (J, N))
            keep = slice(None) if wt is None else wt.sum(axis=1) > 0
            out[(rep, rule)] = _width(v[keep], None if wt is None else wt[keep]).mean() / whole
    return pd.Series(out).unstack().reindex(REPORTS)[list(dict.fromkeys(k[1] for k in out))].rename_axis("report")


BURDEN = {"carbon": "carbon", "on-site water": "onsite", "total water": "water", "scarce water": "scarce"}
BURDEN_NAME = {v: k for k, v in BURDEN.items()}


def average(left: pd.DataFrame, sites: pd.DataFrame) -> pd.Series:
    """All sites together: each outcome weighted by the sites' shares of that same outcome, as in laws()."""
    return pd.Series({k: float((left[k] * sites[BURDEN[k[0]]]).sum() / sites[BURDEN[k[0]]].sum()) for k in left.columns}).rename_axis(left.columns.names)


# --------------------------------------------------------------------------- test 2: which sites?
def size_limits(sites: pd.DataFrame, limits=(0.3, 0.5, 1, 2, 5, 10, 25, 50, 75, 100)) -> pd.DataFrame:
    rows = []
    for x in limits:
        k = sites["mw"] >= x
        rows.append({"limit_mw": x, "sites": int(k.sum()), "share_of_sites": k.mean(), "power": sites["mw"][k].sum() / sites["mw"].sum(),
                     **{c: sites[c][k].sum() / sites[c].sum() for c in ("carbon", "onsite", "scarce")}})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- tests 3 and 4: detail, and decisions
def _fleet(sites, power, r, draws, seed, default_reading, outcome="scarce water"):
    """Many possible fleets: use, PUE and water differ by site; the grid side is the same for the whole country, and every
    reading of the grid comes up equally often. Burden = use x water x a + use x PUE x b (carbon has no on-site part)."""
    rng = np.random.default_rng(seed)
    n, G = len(sites), power["c"].shape[1]
    U, P, W = (_draw(rng, r[k], (draws, n)) for k in ("use", "pue", "water"))
    E, H, g = _draw(rng, r["plants"], (draws, 1)), rng.random((draws, 1)), rng.permutation(np.arange(draws) % G)
    mean = {k: sum(r[k]) / 3 for k in r}
    if outcome == "carbon":
        return U, P, W, np.zeros(n), power["c"][:, g].T, power["c"][:, default_reading], mean
    a = sites["onsite_s"].to_numpy(float)
    b = power["s"][:, g].T * E + power["s_h"][:, g].T * H                       # what the grid really is
    b0 = power["s"][:, default_reading] * mean["plants"] + power["s_h"][:, default_reading] * 0.5   # what an outsider assumes
    return U, P, W, a, b, b0, mean


def _alike(owner: pd.Series, degree: float, r: tuple, draws: int, seed: int) -> np.ndarray:
    """Draws for all sites when a share `degree` of the differences between sites are differences between companies."""
    rng, code = np.random.default_rng(seed), pd.factorize(owner)[0]
    z = np.sqrt(degree) * rng.standard_normal((draws, code.max() + 1))[:, code] + np.sqrt(1 - degree) * rng.standard_normal((draws, len(code)))
    return _ppf(ndtr(z), r)


def totals_only(sites: pd.DataFrame, power: dict, r: dict, groups: dict[str, pd.Series], draws: int = 2000, seed: int = 7,
                default_reading: int = 0, alike: float = 0.0) -> pd.Series:
    """Typical error of ONE site's scarce water when only totals are published and have to be shared out by size
    (the grid side taken as known, so the error is the lack of site detail alone). `alike`: how much of the difference
    between sites is the company's (0 = a company's sites resemble one another no more than any two sites)."""
    U, P, W, a, b, _, m = _fleet(sites, power, r, draws, seed, default_reading)
    if alike:
        U, P, W = (_alike(sites["operator"], alike, r[k], draws, seed + i) for i, k in enumerate(("use", "pue", "water"), 1))
    mw, w = sites["mw"].to_numpy(float), (sites["scarce"] / sites["scarce"].sum()).to_numpy()
    q, on = mw * U * P, mw * U * W
    truth = on * a / mw + q * b / mw
    err = lambda est: float((np.abs(est / truth - 1).mean(axis=0) * w).sum())
    out = {"nothing": err(m["use"] * m["water"] * a + m["use"] * m["pue"] * b)}
    for name, key in groups.items():
        T = pd.get_dummies(pd.Series(key).fillna("?")).to_numpy(float).T
        share = mw / (T.T @ (T @ mw))
        out[name] = err((on @ T.T @ T) * share * a / mw + (q @ T.T @ T) * share * b / mw)
    return pd.Series(out | {"each site": 0.0})


def without_place(sites: pd.DataFrame, groups: dict[str, pd.Series]) -> pd.DataFrame:
    """Typical error of one site's carbon and scarce water when it reports both totals, but only its group (country or
    state) is known: the group's average carbon, power-plant water and scarcity per unit then have to stand in."""
    s, rows = sites.assign(offsite_s=sites["scarce"] - sites["onsite_s"]), {}
    for name, key in groups.items():
        g = s.groupby(pd.Series(key, index=s.index))[["mwh", "onsite", "carbon", "onsite_s", "offsite_s"]].transform("sum")
        guess = {"carbon": s["mwh"] * g["carbon"] / g["mwh"],
                 "scarce": s["mwh"] * g["offsite_s"] / g["mwh"] + s["onsite"] * (g["onsite_s"] / g["onsite"]).fillna(0.0)}
        rows[name] = {BURDEN_NAME[k]: float(((v / s[k] - 1).abs() * s[k]).sum() / s[k].sum()) for k, v in guess.items()}
    return pd.DataFrame(rows).T


def right_sites(sites: pd.DataFrame, power: dict, r: dict, reports: dict[str, np.ndarray] | None = None, top: int = 10,
                draws: int = 6000, seed: int = 11, default_reading: int = 0, grid_settled: bool = False,
                outcome: str = "scarce water", listed: np.ndarray | None = None) -> pd.DataFrame:
    """An official wants the `top` sites with the largest burden (`outcome`: scarce water or carbon) and ranks them by the
    best estimate the reports allow. reports = {name: one entry of REPORTS per site}. grid_settled: the official knows
    the power side. listed: real over listed size, if the official only has a list whose sizes are off by such factors;
    a total makes the size unnecessary, a ratio doesn't. Gives right_sites = share of the true top sites found, reached =
    the burden of the sites picked over that of the true top, and the chance of naming the right state first."""
    U, P, W, a, b, b0, m = _fleet(sites, power, r, draws, seed, default_reading, outcome)
    b0 = b if grid_settled else b0
    truth = U * W * a + U * P * b
    n = len(sites)
    grid = np.linspace(1e-3, r["use"][2] * max(r["pue"][2], r["water"][2]), 400)
    rng = np.random.default_rng(0)

    def expected_use(other):                                                     # E[use | use x other = total]
        s = np.maximum(_draw(rng, r[other], 4000), 1e-9)
        w = _pdf(grid[:, None] / s, r["use"]) / s
        return np.where(w.sum(1) > 0, (w * grid[:, None] / s).sum(1) / np.maximum(w.sum(1), 1e-300), m["use"])
    by_pue, by_water = expected_use("pue"), expected_use("water")
    est = {"nothing": np.broadcast_to(m["use"] * (m["water"] * a + m["pue"] * b0), truth.shape), "ratios": m["use"] * (W * a + P * b0),
           "electricity": np.interp(U * P, grid, by_pue) * m["water"] * a + U * P * b0, "electricity and PUE": U * m["water"] * a + U * P * b0,
           "on-site water": U * W * a + np.interp(U * W, grid, by_water) * m["pue"] * b0, "both totals": U * W * a + U * P * b0}
    if listed is not None:
        off = np.random.default_rng(seed + 1).choice(listed, truth.shape)
        est["nothing"], est["ratios"] = est["nothing"] / off, est["ratios"] / off
    reports = {k: np.full(n, k) for k in REPORTS} if reports is None else reports
    best = np.argsort(-truth, axis=1)[:, :top]
    st = pd.get_dummies(sites["state"]).to_numpy(float)
    first = (truth @ st).argmax(axis=1)
    rows = {}
    for name, rep in reports.items():
        x = np.select([rep == k for k in REPORTS], [est[k] for k in REPORTS])
        pick = np.argsort(-x, axis=1)[:, :top]
        hit = (pick[:, :, None] == best[:, None, :]).any(axis=2).mean()
        reached = np.take_along_axis(truth, pick, 1).sum(axis=1) / np.take_along_axis(truth, best, 1).sum(axis=1)
        rows[name] = {"right_sites": float(hit), "reached": float(reached.mean()),
                      "right_state_first": float(((x @ st).argmax(axis=1) == first).mean())}
    return pd.DataFrame(rows).T


def what_to_fix(sites: pd.DataFrame, power: dict, r: dict, draws: int = 6000, seed: int = 13, default_reading: int = 0) -> pd.DataFrame:
    """Does a site's scarce water come mainly from its own cooling or from its power supply? Share of the sites an official
    judges rightly after each report. How hard a site runs cancels out, so here the ratios tell as much as the totals."""
    _, P, W, a, b, b0, m = _fleet(sites, power, r, draws, seed, default_reading)
    truth, rows = W * a > P * b, {}
    for side, grid in (("grid silent", b0), ("grid settled", b)):
        calls = {"nothing": m["water"] * a > m["pue"] * grid, "ratios": W * a > P * grid, "both totals": W * a > P * grid}
        rows[side] = {k: float((np.broadcast_to(v, truth.shape) == truth).mean()) for k, v in calls.items()}
    return pd.DataFrame(rows).assign(**{"sites where cooling really leads": float(truth.mean())})


# --------------------------------------------------------------------------- test 5: the laws
def load_laws(path=None) -> pd.DataFrame:
    """config/laws.csv: one row per rule, coded from its official text (source_url)."""
    t = pd.read_csv(path or _repo_root() / "dcfootprint" / "config" / "laws.csv")
    for c in ("reports", "below_limit", "public_sees"):
        if not t[c].isin(REPORTS).all():
            raise ValueError(f"laws.csv: {c} must be one of {REPORTS}")
    if not t["asks_contract_share"].isin(["yes", "no"]).all() or not t["limit_basis"].isin(["IT", "total"]).all():
        raise ValueError("laws.csv: asks_contract_share must be yes or no, limit_basis IT or total")
    if t["source_url"].fillna("").str.strip().eq("").any():
        raise ValueError("laws.csv: every rule needs a source_url")
    return t


def caught(sites: pd.DataFrame, rule: pd.Series) -> pd.Series:
    """Sites at or above a rule's size limit, which counts either IT power or the whole building's (limit_basis)."""
    return (sites["total_mw"] if rule.get("limit_basis") == "total" else sites["mw"]) >= rule["limit_mw"]


def laws(sites: pd.DataFrame, power: dict, r: dict, left: pd.DataFrame, table: pd.DataFrame, default_reading: int = 0) -> pd.DataFrame:
    """Each rule applied to this list of sites: how much of today's uncertainty it removes for the authority that
    receives the reports, with the grid side silent and settled, and how many of the ten heaviest sites it finds."""
    rep = {row["rule"]: np.where(caught(sites, row), row["reports"], row["below_limit"]) for _, row in table.iterrows()}
    found = {s: right_sites(sites, power, r, rep, default_reading=default_reading, grid_settled=s) for s in (False, True)}
    rows = []
    for _, row in table.iterrows():
        above_limit = caught(sites, row)
        def gain(outcome, side, above, below):
            l = left[(outcome, side, above)].where(above_limit, left[(outcome, side, below)])
            w = sites[BURDEN[outcome]]
            return 1.0 - float((l * w).sum() / w.sum())
        both = (row["reports"], row["below_limit"])
        rows.append({"rule": row["rule"], "limit_mw": row["limit_mw"], "limit_basis": row.get("limit_basis", "IT"), "sites": int(above_limit.sum()),
                     "carbon": gain("carbon", "silent", *both), "onsite": gain("on-site water", "silent", *both),
                     "scarce": gain("scarce water", "silent", *both), "scarce_grid_settled": gain("scarce water", "reservoir rule", *both),
                     "scarce_public": gain("scarce water", "silent", row["public_sees"], "nothing"),
                     "right_sites": found[False].loc[row["rule"], "right_sites"], "reached": found[False].loc[row["rule"], "reached"],
                     "right_sites_grid_settled": found[True].loc[row["rule"], "right_sites"],
                     "asks_contract_share": row.get("asks_contract_share", "")})
    return pd.DataFrame(rows)
