"""Would moving part of the computing between sites lower the burden, and what must be known to do it well?

The rule: every month, the part of each site's computing that can move goes to the sites with the lowest burden per unit of
computing that still have room (routing.max_util of their IT power). Burden = scarce water + carbon, each over its average, so
both count the same. Computing moves among an operator's own sites, or, as an upper limit, among all of a country's sites; it
never leaves the country, and among sites of equal burden it stays where it is. It is the 'greedy' rule of routing/lyapunov.py;
the controller there, which also watches each basin's water, is kept as a check (`controller`).

Nobody reports how much of a site's computing can move, so results are given per share that can.

  views        each site-month's carbon and grid water, under every reading of which power plants supply a site, for last
               year's grid, and if the extra power came from the region's coal and gas plants alone
  RULES        what other studies steer by, and the paper's rule with one part left out, for the same sites
  move         what a rule saves; scored on another view than it was planned on, if asked
  at_most      the same sites, but with a limit on the computing that they may take from others
  who_takes    which places take the computing, month by month
  other_lists, other_sites    does each rule's result hold for other lists of sites, and for other possible sites?
  must_know    how much of the best plan's saving a planner reaches with what sites report
  usual        lower PUE and less cooling water on the same yardsticks
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from dcfootprint.reporting import _draw, _pdf, india_readings, ranges
from dcfootprint.settings import params as _cfg_params

THERMAL = ("Coal", "Gas")                     # the plants that follow demand: what an extra kWh comes from
KNOWN = ("nothing", "ratios", "both totals", "grid side", "ratios and grid side")
SAVED = ("scarce water saved %", "carbon saved %", "litres saved %")

# What a rule orders the sites by: the arguments of cost(), {} = the paper's rule. "Scarce water" is each litre times the scarcity
# of the month and of the place where it is used up.
OURS = "scarce water and carbon (the paper's rule)"
RULES = {
    OURS: {},                                                                                       # the idea of Talukder et al. 2026
    # what other studies steer by, and what sites publish
    "carbon": {"water": 0.0},                                                                       # e.g. Sukprasert et al. 2024
    "cooling water in litres (WUE)": {"carbon": 0.0, "count": "litres", "plants": False, "dams": False},
    "litres": {"carbon": 0.0, "count": "litres"},                                                   # e.g. GLB-Water in Li et al. 2024
    "litres and carbon": {"count": "litres"},                                                       # Attenni et al. 2025, there with land use
    "litres by the site's own yearly scarcity, and carbon": {"count": "litres by own scarcity", "over": "highest"},     # WaterWise (Jiang et al. 2025)
    "the power plants' scarce water and carbon, 29 to 71":                                          # GreenDirector (Iglesias Blanco et al. 2026)
        {"water": 0.29, "carbon": 0.71, "cooling": False, "over": "highest"},
    "scarce water": {"carbon": 0.0},                                                                # the most water that can be saved
    # the paper's rule with one part left out or changed
    "without the months": {"yearly": True},
    "without the power plants' water": {"plants": False, "dams": False},
    "without the cooling water": {"cooling": False},
    "without reservoir evaporation": {"dams": False},
    "scarce water and carbon, weighted 29 to 71": {"water": 0.29, "carbon": 0.71},                  # GreenDirector's weights, from the EU's JRC
    "scarce water and carbon, weighted 10 to 90": {"water": 0.10, "carbon": 0.90},
}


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


def own_view(account: pd.DataFrame) -> pd.DataFrame:
    """The account's own carbon and grid water, in the columns of views()."""
    a = account.set_index(["facility_id", "month"])
    litres, dams, scarce, scarce_dams = (a[c] / 1000 for c in ("water_grid_l", "water_grid_hydro_l", "water_scarcity_grid_l_eq", "water_scarcity_grid_hydro_l_eq"))
    return pd.DataFrame({"c": a["carbon_tco2"], "l": litres - dams, "l_h": dams, "s": scarce - scarce_dams, "s_h": scarce_dams})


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
def fleet(account: pd.DataFrame, view: pd.DataFrame | None = None, use: float = 1.0) -> dict:
    """Arrays of sites x 12 months, per MWh of computing: carbon (t); scarce water (m3-eq) and litres (m3), each on site, at the
    power plants and in their reservoirs; the computing itself (MWh), the most a site can take, PUE, and who owns the site.
    `view` = the account's own grid unless given; `use` rescales how hard every site runs."""
    from dcfootprint.account.energy import month_hours
    a = account.set_index(["facility_id", "month"]).sort_index()
    if not a.index.is_unique or (a.groupby(level=0).size() != 12).any():
        raise ValueError("every site needs one row for each of the 12 months")
    v = (own_view(account) if view is None else view).reindex(a.index)
    if v.isna().any().any():
        raise ValueError("the grid view lacks some site-months")
    wide = lambda s: s.unstack().to_numpy(float)
    e, first = wide(a["e_it_mwh"]), a.groupby(level=0).first()
    hours = month_hours(int(pd.to_datetime(account["date"]).dt.year.mode()[0])).set_index("month")["hours"].to_numpy(float)
    per = lambda s: wide(s) / e
    return {"sites": first.index, "operator": first["operator"].to_numpy(), "state": first["state"].to_numpy(), "city": first["city"].to_numpy(),
            "mw": first["capacity_mw"].to_numpy(float), "computing": e * use, "pue": wide(a["pue"]),
            "limit": first["capacity_mw"].to_numpy(float)[:, None] * float(_cfg_params()["routing"]["max_util"]) * hours,
            "own scarcity": np.repeat(wide(a["cf"]).mean(axis=1, keepdims=True), 12, axis=1), "carbon": per(v["c"]),
            "scarce_on": per(a["water_scarcity_onsite_l_eq"]) / 1000, "scarce_grid": per(v["s"]), "scarce_dams": per(v["s_h"]),
            "litres_on": per(a["water_onsite_l"]) / 1000, "litres_grid": per(v["l"]), "litres_dams": per(v["l_h"])}


def pick(f: dict, i: np.ndarray) -> dict:
    """The same arrays for some of the sites; a site may come more than once."""
    return {k: v[i] for k, v in f.items()}


def at_most(f: dict, extra: float, sites=slice(None)) -> dict:
    """The same fleet, in which some sites (all unless given) may take at most `extra` on top of the computing that they run in a
    month: 0.25 = a quarter more, 0 = nothing from other sites."""
    limit = f["limit"].copy()
    limit[sites] = np.minimum(limit[sites], (1 + extra) * f["computing"][sites])
    return f | {"limit": limit}


def place(f: dict) -> np.ndarray:
    """Where a site stands: its city, with the state where two states have a city of that name; the state (or country) if no city is known."""
    s = pd.DataFrame({"city": f["city"], "state": f["state"]}, dtype=object)
    states = s.groupby("city")["state"].nunique()
    return np.array([state if pd.isna(city) else f"{city}, {state}" if states[city] > 1 else city for city, state in s.itertuples(index=False)], dtype=object)


def scarce(f: dict) -> np.ndarray:
    return f["scarce_on"] + f["scarce_grid"] + f["scarce_dams"]


def litres(f: dict) -> np.ndarray:
    return f["litres_on"] + f["litres_grid"] + f["litres_dams"]


# who shares its computing with whom: one label per site
def own_sites(f: dict) -> np.ndarray:
    return f["operator"]


def one_pool(f: dict) -> np.ndarray:
    return np.zeros(len(f["sites"]), int)


# --------------------------------------------------------------------------- the rule, and others
def _ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.divide(a, b, out=np.zeros_like(b, dtype=float), where=b > 0)


def fill(cost: np.ndarray, computing: np.ndarray, limit: np.ndarray, share: float, group: np.ndarray) -> np.ndarray:
    """Computing per site and month after the move: `share` of it leaves every site and fills the sites of the same group from the
    lowest cost up. Among sites of equal cost it stays at home as far as there is room. What finds no room raises."""
    leaves = share * computing
    x = computing - leaves
    room = np.maximum(limit - x, 0.0)
    label = np.unique(group, return_inverse=True)[1]
    for m in range(computing.shape[1]):
        o = np.lexsort((cost[:, m], label))
        g, c, r, out = label[o], cost[o, m], room[o, m], leaves[o, m]
        home = np.minimum(out, r)
        new = np.r_[True, (g[1:] != g[:-1]) | (np.diff(c) > 1e-9 * np.abs(c[1:]))]           # a block = a group's sites of equal cost
        b, owner = np.cumsum(new) - 1, g[new]
        rooms, homes = np.bincount(b, r), np.bincount(b, home)
        cheaper = np.cumsum(rooms) - rooms
        cheaper -= np.maximum.accumulate(np.where(np.r_[True, np.diff(owner) > 0], cheaper, 0.0))      # room in the group's cheaper blocks
        took = np.clip(np.bincount(g, out)[owner] - cheaper, 0.0, rooms)
        if not np.isclose(took.sum(), out.sum()):
            raise ValueError("not enough room for the computing that moves")
        stays = np.minimum(took, homes)
        x[o, m] += home * _ratio(stays, homes)[b] + (r - home) * _ratio(took - stays, rooms - homes)[b]
    return x


def cost(f: dict, water: float = 1.0, carbon: float = 1.0, count: str = "scarce water", cooling: bool = True, plants: bool = True,
         dams: bool = True, yearly: bool = False, over: str = "average") -> np.ndarray:
    """What a rule orders the sites by, per MWh of computing: water and carbon by weight, each over its average or over the month's
    highest value. cooling, plants, dams = which water counts. yearly = one value per site for the whole year."""
    kind = {"scarce water": "scarce", "litres": "litres", "litres by own scarcity": "litres"}[count]
    w = cooling * f[kind + "_on"] + plants * f[kind + "_grid"] + dams * f[kind + "_dams"]
    if count == "litres by own scarcity":
        w = w * (1 + f["own scarcity"])
    def rel(x):
        d = np.asarray({"average": x.mean(), "highest": x.max(axis=0)}[over])
        return x / np.where(d > 0, d, 1.0)
    c = water * rel(w) + carbon * rel(f["carbon"])
    if yearly:
        c = np.repeat((c * f["computing"]).sum(axis=1, keepdims=True) / f["computing"].sum(axis=1, keepdims=True), 12, axis=1)
    return c


def saved(f: dict, x: np.ndarray, extra: float = 0.0) -> dict:
    """What a plan `x` saves, in % of the burden before. extra = additional computing for every unit that arrives at another site."""
    y = x + extra * np.maximum(x - f["computing"], 0.0)
    return {k: 100 * (1 - (y * b).sum() / (f["computing"] * b).sum()) for k, b in zip(SAVED, (scarce(f), f["carbon"], litres(f)))}


def move(f: dict, share: float, group: np.ndarray, planned_on: dict | None = None, extra: float = 0.0, **rule) -> dict:
    """What a rule saves. planned_on = another fleet whose costs set the order."""
    s = saved(f, fill(cost(planned_on or f, **rule), f["computing"], f["limit"], share, group), extra)
    return s | {"scarce water saved, million m3-eq": s[SAVED[0]] / 100 * (f["computing"] * scarce(f)).sum() / 1e6}


def who_takes(f: dict, x: np.ndarray, group: np.ndarray) -> pd.DataFrame:
    """Which places take the computing that a plan `x` moves: per group and month those that run more than before, each with its share
    of what arrives. Groups in which nothing changes place are left out."""
    months = [f"month {m + 1}" for m in range(12)]
    change, before = (pd.DataFrame(v, columns=months).groupby([group, place(f)]).sum() for v in (x - f["computing"], f["computing"]))
    rows = {}
    for g, d in change.groupby(level=0):
        total = before.loc[g].to_numpy().sum()
        up = d.droplevel(0).where(lambda v: v > 1e-9 * total, 0.0)
        if up.to_numpy().any():
            here = group == g
            names = lambda v: ", ".join(f"{k} {s:.0%}" for k, s in (v / v.sum()).sort_values(ascending=False, kind="stable").items() if s >= 0.005) if v.any() else ""
            rows[g] = {"sites or countries": int(here.sum()), "it_mw": f["mw"][here].sum(), "changes place, % of its computing": 100 * up.to_numpy().sum() / total,
                       **{m: names(up[m]) for m in months}}
    return pd.DataFrame(rows).T


def by_rule(f: dict, share: float, group: np.ndarray) -> pd.DataFrame:
    """rule -> what it saves on these sites."""
    return pd.DataFrame({k: saved(f, fill(cost(f, **rule), f["computing"], f["limit"], share, group)) for k, rule in RULES.items()}).T


def other_lists(f: dict, share: float, draws: int = 1000, seed: int = 3) -> pd.DataFrame:
    """Every rule on other lists of sites, computing moving among own sites: 1,000 lists redrawn from the real one, and each operator
    left out in turn. (rule, burden) -> the range of what it saves."""
    rng, n = np.random.default_rng(seed), len(f["sites"])
    run = lambda i: (lambda g: by_rule(g, share, own_sites(g)).stack())(pick(f, i))
    redrawn = pd.concat([run(rng.integers(0, n, n)) for _ in range(draws)], axis=1)
    without = pd.concat([run(np.flatnonzero(f["operator"] != o)) for o in pd.unique(f["operator"])], axis=1)
    return pd.DataFrame({"redrawn lists, 5th percentile": redrawn.quantile(0.05, axis=1), "redrawn lists, 95th percentile": redrawn.quantile(0.95, axis=1),
                         "redrawn lists in which it rises": (redrawn < -1e-9).mean(axis=1),
                         "one operator left out, lowest": without.min(axis=1), "one operator left out, highest": without.max(axis=1)})


def controller(account: pd.DataFrame, share: float, weights: tuple = (0.01, 1.0, 100.0)) -> pd.DataFrame:
    """The same question put to the Lyapunov controller of routing/lyapunov.py, to its simple rule and to a plan with perfect
    knowledge (one pool, this year's grid known, steady demand). Saved, in % of the burden before. `weights` = the controller's V:
    how much the burden counts against the basins' water debt."""
    from dcfootprint.routing import lyapunov
    a = account.assign(ci_hat=account["ci_gco2_per_kwh"])
    run = {v: lyapunov.compare(a, seeds=1, legal=False, overrides={"flexible_share": share, "demand_noise": 0.0, "V": v}).set_index("policy") for v in weights}
    rows = {"the simple rule": run[weights[0]].loc["greedy"], **{f"the Lyapunov controller, V = {v:g}": t.loc["lyapunov"] for v, t in run.items()},
            "a perfect plan": run[weights[0]].loc["oracle"]}
    names = {"scarcity_saving_pct_vs_status_quo": SAVED[0], "carbon_saving_pct_vs_status_quo": SAVED[1], "peak_basin_queue_m3": "highest water debt of a basin, m3"}
    return pd.DataFrame(rows).T[list(names)].rename(columns=names).astype(float)


# --------------------------------------------------------------------------- what must be known
def mean_inverse_use(q: np.ndarray, w: np.ndarray, r: dict, points: int = 400) -> np.ndarray:
    """E[1 / use | use x PUE = q, use x water = w]: what both totals say about the burden per unit of computing."""
    lo, _, hi = r["use"]
    u = lo + (hi - lo) * (np.arange(points) + 0.5) / points
    p = _pdf(u, r["use"]) * _pdf(q[:, None] / u, r["pue"]) * _pdf(w[:, None] / u, r["water"]) / u ** 2
    return (p / u).sum(axis=1) / p.sum(axis=1)


def possible(fleets: list[dict], region: str, own: int = 0, draws: int = 600, seed: int = 17):
    """Many possible fleets as in reporting.right_sites: use, PUE and water differ by site; the plants' water, the reservoir rule and
    the reading of the grid (`fleets`, equally likely; `own` = the one a planner assumes) are the same for all. Yields each fleet as
    it really is, and the factors behind it."""
    rng, r, base = np.random.default_rng(seed), ranges(region=region), fleets[own]
    use, pue, water = (_draw(rng, r[k], (draws, len(base["sites"]))) for k in ("use", "pue", "water"))
    plants, dams, which = _draw(rng, r["plants"], draws), rng.random(draws), rng.permutation(np.arange(draws) % len(fleets))
    for i in range(draws):
        g, u, p, w = fleets[which[i]], use[i][:, None], pue[i][:, None], water[i][:, None]
        real = base | {"computing": base["computing"] * u, "carbon": p * g["carbon"], "pue": p * base["pue"]}
        for k in ("scarce", "litres"):
            real |= {k + "_on": w * base[k + "_on"], k + "_grid": p * plants[i] * g[k + "_grid"], k + "_dams": p * dams[i] * g[k + "_dams"]}
        yield real, {"use": u, "pue": p, "water": w}


def other_sites(fleets: list[dict], share: float, region: str, **kw) -> pd.DataFrame:
    """Every rule on many possible fleets, each planned with the real values of what it looks at. (rule, burden) -> what it saves."""
    t = pd.concat([by_rule(real, share, own_sites(real)).stack() for real, _ in possible(fleets, region, **kw)], axis=1)
    return pd.DataFrame({"possible sites, average": t.mean(axis=1), "possible sites, 5th percentile": t.quantile(0.05, axis=1),
                         "possible sites, 95th percentile": t.quantile(0.95, axis=1), "possible sites for which it rises": (t < -1e-9).mean(axis=1)})


def must_know(fleets: list[dict], share: float, own: int = 0, region: str = "India", **kw) -> pd.DataFrame:
    """A planner orders the sites of each possible fleet by the scarce water per unit of computing that it can work out from the
    reports, and the sites fill up in that order; the saving is scored in the fleet as it really is."""
    r, base = ranges(region=region), fleets[own]
    mean = {k: sum(r[k]) / 3 for k in r}
    guess = base["scarce_grid"] * mean["plants"] + base["scarce_dams"] * 0.5
    out = {(who, k): [] for who in ("own sites", "one pool") for k in KNOWN}
    for real, d in possible(fleets, region, own, **kw):
        u, p, w = d["use"], d["pue"], d["water"]
        ratios, grid = w * base["scarce_on"] + p * guess, (real["scarce_grid"] + real["scarce_dams"]) / p
        totals = mean_inverse_use((u * p)[:, 0], (u * w)[:, 0], r)[:, None] * u
        seen = {"nothing": mean["water"] * base["scarce_on"] + mean["pue"] * guess, "ratios": ratios, "both totals": totals * ratios,
                "grid side": mean["water"] * base["scarce_on"] + mean["pue"] * grid, "ratios and grid side": scarce(real)}
        for who, group in (("own sites", own_sites(base)), ("one pool", one_pool(base))):
            for k, c in seen.items():
                out[(who, k)].append(saved(real, fill(c, real["computing"], base["limit"], share, group))[SAVED[0]])
    t = pd.DataFrame({k: {"scarce water saved %": np.mean(v), "5th percentile": np.quantile(v, 0.05), "95th percentile": np.quantile(v, 0.95),
                          "draws in which it backfires": np.mean(np.array(v) < -1e-9)} for k, v in out.items()}).T.rename_axis(["who shares", "a planner knows"])
    t["share of the best plan"] = t["scarce water saved %"] / t["scarce water saved %"].groupby(level=0).transform("max")
    return t


# --------------------------------------------------------------------------- the usual measures, on the same yardsticks
def usual(f: dict, share: float, pue_limits: tuple, wue_limit: float) -> pd.DataFrame:
    """What the usual measures would save if every site took them, next to moving `share` of the computing among own sites. Two rows
    are worked out: the cut in PUE that saves as much scarce water as moving does, and the rise in PUE at which doing without
    cooling water saves none."""
    e, off, pue = f["computing"], f["scarce_grid"] + f["scarce_dams"], f["pue"]
    total, carbon = (e * scarce(f)).sum(), (e * f["carbon"]).sum()
    def row(new_pue=pue, cooling=1.0) -> dict:
        k = new_pue / pue
        return {SAVED[0]: 100 * (1 - (e * (cooling * f["scarce_on"] + k * off)).sum() / total), SAVED[1]: 100 * (1 - (e * k * f["carbon"]).sum() / carbon)}
    moved = move(f, share, own_sites(f))
    per_point = (e * off / pue).sum()                                                     # scarce water for each 1.0 of PUE
    same, gone = moved[SAVED[0]] / 100 * total / per_point, (e * f["scarce_on"]).sum() / per_point
    wue = (e * f["litres_on"]).sum(axis=1, keepdims=True) / e.sum(axis=1, keepdims=True)
    rows = {f"{share:.0%} of the computing moves among own sites": {k: moved[k] for k in SAVED[:2]}, f"PUE lower by {same:.2f} at every site": row(pue - same)}
    rows |= {f"PUE at most {x} at every site": row(np.minimum(pue, x)) for x in pue_limits}
    rows |= {f"cooling water at most {wue_limit} L per kWh at every site": row(cooling=np.minimum(1.0, wue_limit / np.maximum(wue, 1e-12))),
             "no water for cooling, PUE unchanged": row(cooling=0.0), f"no water for cooling, PUE higher by {gone:.2f}": row(pue + gone, 0.0)}
    return pd.DataFrame(rows).T
