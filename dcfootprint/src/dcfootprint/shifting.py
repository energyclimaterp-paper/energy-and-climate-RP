"""Would moving part of the computing between sites lower the burden, and what must be known to do it well?

The rule: every month, the part of each site's computing that can move goes to the sites with the lowest burden per unit of
computing that still have room (routing.max_util of their IT power). Burden = scarce water + carbon, each over its average, so
both count the same. Computing moves among an operator's own sites, or, as an upper limit, among all of a country's sites; it
never leaves the country. It is the 'greedy' rule of routing/lyapunov.py; the controller there, which also watches each basin's
water, is kept as a check (`controller`).

Nobody reports how much of a site's computing can move, so results are given per share that can (10 % and 30 %).

  views        each site-month's carbon and grid water, under every reading of which power plants supply a site, for last
               year's grid, and if the extra power came from the region's coal and gas plants alone
  move         the rule; scored on another view than it was planned on, if asked
  must_know    how much of the best plan's saving a planner reaches with what sites report
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from dcfootprint.reporting import _draw, _pdf, india_readings, ranges
from dcfootprint.settings import params as _cfg_params

THERMAL = ("Coal", "Gas")                     # the plants that follow demand: what an extra kWh comes from
KNOWN = ("nothing", "ratios", "both totals", "grid side", "ratios and grid side")


# --------------------------------------------------------------------------- the grid side, month by month
def views(account: pd.DataFrame, region: str) -> dict[str, pd.DataFrame]:
    """{view: [facility_id, month] -> c (t CO2), l and l_h (m3), s and s_h (m3-eq); _h = reservoirs}. The first view is the account's own."""
    year = int(_cfg_params()["region_config"][region]["account_year"])
    if region == "India":
        now = india_readings(account, monthly=True)
        out = {"the account": now["regional grid"], "own state": now["own state"], "national grid": now["national grid"],
               "last year's grid": india_readings(account, year - 1, monthly=True)["regional grid"],
               "coal and gas plants only": india_readings(account, monthly=True, only=THERMAL)["regional grid"]}
    else:
        from dcfootprint.geo import join as gj
        from dcfootprint.io import us_grid
        basins = gj.load_aware_basins()
        cf = gj.basin_monthly_cf(basins)
        table = lambda y, only=None: _on_grid(account, us_grid.subregion_month(y, cf, basins, only))
        out = {"the account": table(year), "last year's grid": table(year - 1), "coal and gas plants only": table(year, THERMAL)}
    own = account.set_index(["facility_id", "month"])
    if not np.allclose(out["the account"]["c"].reindex(own.index), own["carbon_tco2"], rtol=1e-9):
        raise ValueError("the first view must be the account itself")
    return out


def _on_grid(account: pd.DataFrame, z: pd.DataFrame) -> pd.DataFrame:
    a = account[["facility_id", "zone_id", "month", "e_grid_mwh"]].merge(z, on=["zone_id", "month"], how="left", validate="many_to_one")
    e = a["e_grid_mwh"]
    d = pd.DataFrame({"facility_id": a["facility_id"], "month": a["month"], "c": e * a["ci_gco2_per_kwh"] / 1000,
                      "l": e * (a["ewif_l_per_mwh"] - a["ewif_hydro_l_per_mwh"]) / 1000, "l_h": e * a["ewif_hydro_l_per_mwh"] / 1000,
                      "s": e * (a["sewif_l_eq_per_mwh"] - a["sewif_hydro_l_eq_per_mwh"]) / 1000, "s_h": e * a["sewif_hydro_l_eq_per_mwh"] / 1000})
    if d.isna().any().any():
        raise ValueError("no grid data for some sites")
    return d.set_index(["facility_id", "month"])


# --------------------------------------------------------------------------- sites x months
def fleet(account: pd.DataFrame, view: pd.DataFrame, use: float = 1.0) -> dict:
    """Arrays of sites x 12 months, per MWh of computing: carbon (t), on-site and grid scarce water (m3-eq), litres (m3); the
    computing itself (MWh), the most a site can take, and who owns it. `use` rescales how hard every site runs."""
    from dcfootprint.account.energy import month_hours
    a = account.set_index(["facility_id", "month"]).sort_index()
    if not a.index.is_unique or (a.groupby(level=0).size() != 12).any():
        raise ValueError("every site needs one row for each of the 12 months")
    v = view.reindex(a.index)
    if v.isna().any().any():
        raise ValueError("the grid view lacks some site-months")
    wide = lambda s: s.unstack().to_numpy(float)
    e, first = wide(a["e_it_mwh"]), a.groupby(level=0).first()
    hours = month_hours(int(pd.to_datetime(account["date"]).dt.year.mode()[0])).set_index("month")["hours"].to_numpy(float)
    per = lambda s: wide(s) / e
    return {"sites": first.index, "operator": first["operator"].to_numpy(), "state": first["state"].to_numpy(), "city": first["city"].to_numpy(),
            "mw": first["capacity_mw"].to_numpy(float), "computing": e * use,
            "limit": first["capacity_mw"].to_numpy(float)[:, None] * float(_cfg_params()["routing"]["max_util"]) * hours,
            "carbon": per(v["c"]), "scarce_on": per(a["water_scarcity_onsite_l_eq"]) / 1000, "scarce_grid": per(v["s"]), "scarce_dams": per(v["s_h"]),
            "litres": per(a["water_onsite_l"]) / 1000 + per(v["l"] + v["l_h"])}


def scarce(f: dict) -> np.ndarray:
    return f["scarce_on"] + f["scarce_grid"] + f["scarce_dams"]


def own_sites(f: dict) -> list[np.ndarray]:
    return [np.flatnonzero(f["operator"] == o) for o in pd.unique(f["operator"])]


def one_pool(f: dict) -> list[np.ndarray]:
    return [np.arange(len(f["sites"]))]


def fill(cost: np.ndarray, computing: np.ndarray, limit: np.ndarray, share: float, groups: list[np.ndarray]) -> np.ndarray:
    """Computing per site and month after the move: `share` of it leaves every site and fills its group's sites from the
    lowest cost up. What finds no room stays unplaced, which raises."""
    x = (1 - share) * computing
    for g in groups:
        order = np.argsort(cost[g], axis=0, kind="stable")
        room = np.take_along_axis(np.maximum(limit[g] - x[g], 0.0), order, axis=0)
        pool = share * computing[g].sum(axis=0)
        if (pool > room.sum(axis=0) * (1 + 1e-9)).any():
            raise ValueError("not enough room for the computing that moves")
        added = np.zeros_like(room)
        np.put_along_axis(added, order, np.clip(pool - (np.cumsum(room, axis=0) - room), 0.0, room), axis=0)
        x[g] += added
    return x


def cost(f: dict, water: float = 1.0, carbon: float = 1.0, yearly: bool = False) -> np.ndarray:
    """Burden per MWh of computing: scarce water and carbon, each over its average. yearly = one value per site for the whole year."""
    s = scarce(f)
    c = water * s / s.mean() + carbon * f["carbon"] / f["carbon"].mean()
    if yearly:
        c = np.repeat((c * f["computing"]).sum(axis=1, keepdims=True) / f["computing"].sum(axis=1, keepdims=True), 12, axis=1)
    return c


def move(f: dict, share: float, groups: list[np.ndarray], planned_on: dict | None = None, **weights) -> dict:
    """What the rule saves, in % of the burden before. planned_on = another fleet whose costs set the order."""
    x = fill(cost(planned_on or f, **weights), f["computing"], f["limit"], share, groups)
    before, after = ({"scarce water": (y * scarce(f)).sum(), "carbon": (y * f["carbon"]).sum(), "litres": (y * f["litres"]).sum()} for y in (f["computing"], x))
    return {f"{k} saved %": 100 * (1 - after[k] / before[k]) for k in before} | {"scarce water saved, million m3-eq": (before["scarce water"] - after["scarce water"]) / 1e6}


def controller(account: pd.DataFrame, share: float) -> pd.DataFrame:
    """The same question put to the Lyapunov controller of routing/lyapunov.py, to its simple rule and to a plan with perfect
    knowledge (one pool, this year's grid known, steady demand). Saved, in % of the burden before."""
    from dcfootprint.routing import lyapunov
    a = account.assign(ci_hat=account["ci_gco2_per_kwh"])
    t = lyapunov.compare(a, seeds=1, legal=False, overrides={"flexible_share": share, "demand_noise": 0.0}).set_index("policy")
    return t.loc[["greedy", "lyapunov", "oracle"], ["scarcity_saving_pct_vs_status_quo", "carbon_saving_pct_vs_status_quo", "peak_basin_queue_m3"]].set_axis(
        ["scarce water saved %", "carbon saved %", "highest water debt of a basin, m3"], axis=1)


# --------------------------------------------------------------------------- what must be known
def mean_inverse_use(q: np.ndarray, w: np.ndarray, r: dict, points: int = 400) -> np.ndarray:
    """E[1 / use | use x PUE = q, use x water = w]: what both totals say about the burden per unit of computing."""
    lo, _, hi = r["use"]
    u = lo + (hi - lo) * (np.arange(points) + 0.5) / points
    p = _pdf(u, r["use"]) * _pdf(q[:, None] / u, r["pue"]) * _pdf(w[:, None] / u, r["water"]) / u ** 2
    return (p / u).sum(axis=1) / p.sum(axis=1)


def must_know(fleets: list[dict], share: float, own: int = 0, draws: int = 600, seed: int = 17, region: str = "India") -> pd.DataFrame:
    """Many possible fleets as in reporting.right_sites: use, PUE and water differ by site; the plants' water, the reservoir rule and
    the reading of the grid (`fleets`, equally likely; `own` = the one a planner assumes) are the same for all. A planner orders
    the sites by the scarce water per unit of computing that it can work out, and the sites fill up in that order."""
    rng, r = np.random.default_rng(seed), ranges(region=region)
    base, n, G = fleets[own], len(fleets[own]["sites"]), len(fleets)
    use, pue, water = (_draw(rng, r[k], (draws, n)) for k in ("use", "pue", "water"))
    plants, dams, which = _draw(rng, r["plants"], draws), rng.random(draws), rng.permutation(np.arange(draws) % G)
    mean = {k: sum(r[k]) / 3 for k in r}
    guess = base["scarce_grid"] * mean["plants"] + base["scarce_dams"] * 0.5
    out = {(who, k): [] for who in ("own sites", "one pool") for k in KNOWN}
    for i in range(draws):
        grid = fleets[which[i]]["scarce_grid"] * plants[i] + fleets[which[i]]["scarce_dams"] * dams[i]
        p, w = pue[i][:, None], water[i][:, None]
        real, computing = w * base["scarce_on"] + p * grid, base["computing"] * use[i][:, None]
        totals = mean_inverse_use(use[i] * pue[i], use[i] * water[i], r)[:, None] * use[i][:, None]
        seen = {"nothing": mean["water"] * base["scarce_on"] + mean["pue"] * guess, "ratios": w * base["scarce_on"] + p * guess,
                "both totals": totals * (w * base["scarce_on"] + p * guess), "grid side": mean["water"] * base["scarce_on"] + mean["pue"] * grid,
                "ratios and grid side": real}
        before = (computing * real).sum()
        for who, groups in (("own sites", own_sites(base)), ("one pool", one_pool(base))):
            for k, c in seen.items():
                out[(who, k)].append(100 * (1 - (fill(c, computing, base["limit"], share, groups) * real).sum() / before))
    t = pd.DataFrame({k: {"scarce water saved %": np.mean(v), "5th percentile": np.quantile(v, 0.05), "95th percentile": np.quantile(v, 0.95),
                          "draws in which it backfires": np.mean(np.array(v) < 0)} for k, v in out.items()}).T.rename_axis(["who shares", "a planner knows"])
    t["share of the best plan"] = t["scarce water saved %"] / t["scarce water saved %"].groupby(level=0).transform("max")
    return t
