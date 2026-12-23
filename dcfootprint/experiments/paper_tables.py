"""Every results table of the paper, from one command:

    PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tables.py

Stages: 1 accounts (India, US, EU) -> 2 check against operators' reports -> 3 what a report reveals
-> 4 decisions that need the missing numbers -> 5 laws -> 6 robustness -> 7 tables.

Writes dcfootprint/results/paper/: one CSV per table, RESULTS.md, the three accounts and run_manifest.json.
Any failure stops the run, and nothing is read from an earlier run.
"""
from __future__ import annotations

import copy
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from dcfootprint import reporting as R
from dcfootprint import settings
from dcfootprint.io.facilities import _repo_root

OUT = _repo_root() / "dcfootprint" / "results" / "paper"
REGIONS = ("India", "US", "EU")
FOUR_STATES = ["Tamil Nadu", "Karnataka", "Maharashtra", "Uttar Pradesh"]

# What an outsider assumes without any report: the values of round 7 (45 % use, cooling towers at every site).
ASSUMED = {"use": 0.45, "tower_share": 1.0}

# EU first technical report (2025): Table 15, sites per size class as (MW from, MW to, sites); Table 22, reported IT MW.
EU_CLASSES = [(0.1, 0.5, 101), (0.5, 1, 140), (1, 2, 185), (2, 10, 217), (10, np.inf, 55)]
EU_MW = 3738.86

# Settings swept in the decision tables.
USE_LEVELS = (0.15, 0.25, 0.31, 0.45, 0.55)
RENEWABLE_CREDITS = (1.0, 0.5, 0.0)
TOWER_SHARES = (0.0, 0.48, 1.0)

# The central test again under other choices: name -> (changed settings, reporting error, grid readings).
_USE = "energy.utilisation.by_facility_type.colocation"
_PUE = "energy.pue.by_facility_type.colocation"
_TOWER = "water_onsite.tower_share"
_PLANTS = "water_grid.ewif_band"
VARIANTS = {
    "as in the paper": ({}, 0.05, None),
    "perfect reports": ({}, 0.0, None),
    "reports off by 10%": ({}, 0.10, None),
    "only two grid readings": ({}, 0.05, ("own state", "regional grid")),
    "round 7's assumed ranges": ({_USE: {"default": 0.31, "band": [0.207, 0.448]},           # 0.30-0.65 around 0.45, rescaled
                                  _PUE: {"default": 1.6, "band": [1.4, 1.9]},
                                  _TOWER: {"default": 0.48, "band": [0.177, 0.632]},          # 0.7-2.5 around 1.9, rescaled
                                  _PLANTS: [0.8, 1.2]}, 0.05, None),
    "wider use level (10-70%)": ({_USE: {"default": 0.31, "band": [0.10, 0.70]}}, 0.05, None),
}


def with_settings(changes: dict) -> None:
    """Make this process use parameters.yaml plus `changes` ({"dotted.name": value}), validated as usual."""
    p = copy.deepcopy(settings.params())
    for name, value in changes.items():
        *path, last = name.split(".")
        section = p
        for key in path:
            section = section[key]
        if last not in section:
            raise KeyError(f"no such setting: {name}")
        section[last] = value
    f = Path(tempfile.mkdtemp()) / "parameters.yaml"
    f.write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True), encoding="utf-8")
    settings.config_path = lambda: f
    settings.params()


def default(dotted: str) -> float:
    d = settings.params()
    for key in dotted.split("."):
        d = d[key]
    return float(d["default"])


# =========================================================================== 1 accounts
def account(region: str) -> pd.DataFrame:
    """One region's account, built from the raw data. Every site must have twelve months."""
    if region == "EU":
        from dcfootprint.account.eu import country_month_account
        return country_month_account()
    from dcfootprint.account.build import facility_month_account
    if region == "India":
        from dcfootprint.geo.join import assign_zone_and_basin
        from dcfootprint.io import facilities
        f = _repo_root() / "dcfootprint" / "outputs" / "interim" / "facilities_geocoded.parquet"
        f.parent.mkdir(parents=True, exist_ok=True)
        assign_zone_and_basin(facilities.build()).to_parquet(f)
    a = facility_month_account(region=region)
    months = a.groupby("facility_id")["month"].nunique()
    if len(a) == 0 or not (months == 12).all():
        raise ValueError(f"{region}: every site needs 12 months; got {months.value_counts().to_dict()}")
    return a


# =========================================================================== 2 check
def check(a: pd.DataFrame) -> pd.DataFrame:
    """India's three reporting operators: what we would assume without reports, this account, and their reports."""
    from dcfootprint.validation.reported import compare
    c = compare(a)
    c = c[c["metric"].isin(["electricity_mwh", "water_withdrawal_m3", "water_consumption_m3"])].copy()
    power = c["metric"].eq("electricity_mwh")
    use, tower = ASSUMED["use"] / default(_USE), ASSUMED["tower_share"] / default(_TOWER)
    c["number"] = np.where(power, "electricity (GWh)", "on-site water (million L)")
    c["assumed"] = c["model"] * np.where(power, use, use * tower)
    t = c[["number", "operator", "n_model_facilities", "model_mw", "reported_mw", "assumed", "model", "reported"]].copy()
    t[["assumed", "model", "reported"]] /= 1000
    total = t.groupby("number")[["n_model_facilities", "model_mw", "assumed", "model", "reported"]].sum().reset_index()
    t = pd.concat([t, total.assign(operator="together")], ignore_index=True).sort_values(["number", "operator"], ignore_index=True)
    size = (t["model_mw"] / t["reported_mw"]).where(t["reported_mw"].notna(), 1.0)          # our list's MW against the company's
    return t.assign(assumed_over_reported=t["assumed"] / t["reported"] / size,
                    account_over_reported=t["model"] / t["reported"] / size)


# =========================================================================== 3 and 5 the reporting test and the laws
def reporting(region: str, a: pd.DataFrame, changes: dict | None = None, error: float = 0.05,
              readings: tuple | None = None, full: bool = True) -> dict:
    """The central test for one region; with `full`, also the level of detail, the right sites and the laws."""
    if changes:
        with_settings(changes)
    r = R.ranges()
    if region == "India":
        grids = R.india_readings(a)
        grids = {k: grids[k] for k in (readings or grids)}
        sites, power = R.site_table(a, grids)
        own = list(grids).index("regional grid")
    else:                                        # the EPA's regions settle which plants supply a US site
        a = a[a["facility_type"].eq("colocation") & a["wue_source"].ne("operator_disclosed")]
        grids, own = None, 0
        sites, power = R.site_table(a)
    left = R.share_left(sites, power, r, error=error)
    out = {"left": R.average(left, sites["scarce"])}
    if not full:
        return out
    groups = {"country totals": pd.Series("x", index=sites.index), "state totals": sites["state"], "company totals": sites["operator"]}
    out["totals"] = R.totals_only(sites, power, r, groups, default_reading=own)
    out["sites"] = pd.concat({name: R.right_sites(sites, power, r, default_reading=own, grid_settled=settled)
                              for name, settled in (("silent", False), ("settled", True))}, axis=1)
    out["laws"] = R.laws(sites, power, r, left, R.load_laws(), default_reading=own)
    if grids:
        out["states"] = states_by_reading(sites, grids)
    return out


def states_by_reading(sites: pd.DataFrame, grids: dict) -> pd.DataFrame:
    """Each state's share of India's scarce water, and scarce litres-eq per kWh, under each grid reading."""
    mwh = sites.groupby("state")["mwh"].sum()
    by_state = {k: (sites["onsite_s"] + g["s"] + g["s_h"]).groupby(sites["state"]).sum() for k, g in grids.items()}
    share = {k: v / v.sum() for k, v in by_state.items()}
    return pd.DataFrame(share | {f"{k}, L-eq per kWh": v / mwh for k, v in by_state.items()})


# =========================================================================== 4 decisions (modules of the earlier phase)
def shift_load(a: pd.DataFrame, use: float) -> dict:
    """Move 30 % of the load between India's sites to where carbon and scarce water are lowest (routing/, its simple
    greedy rule): what happens to both if sites run at `use`?"""
    from dcfootprint.routing import lyapunov
    from dcfootprint.uncertainty.routing_mc import scale_account
    scaled = scale_account(a, {"util_colocation": use / default(_USE)})
    t = lyapunov.compare(scaled, seeds=5, legal=False).set_index("policy").loc["greedy"]
    return {"use level": use, "carbon change %": -float(t["carbon_saving_pct_vs_static"]),
            "scarce water change %": -float(t["scarcity_saving_pct_vs_static"])}


def where_to_build(a: pd.DataFrame, credit: float) -> dict:
    """Rank places for a new 150 MW site (decisions/siting.py). Gujarat makes approved projects of that size use 51 %
    renewable power; `credit` = how much of it counts as the site's own: the 'which plants supply it' question."""
    from dcfootprint.decisions.siting import rank_sites
    with_settings({"grid.re_supply_carbon_credit": credit, "siting.new_facility_mw": 150})
    top = rank_sites(a)["headline"].head(10)["state"].value_counts()
    return {"share of the state's renewables credited to the site": credit, "ten best places": ", ".join(f"{k} {v}" for k, v in top.items())}


def cooling_or_power(a: pd.DataFrame, tower_share: float) -> dict:
    """Does a site's scarce water come from its cooling or from its power, if it uses this share of the tower curve?"""
    s = a.groupby("facility_id")[["water_scarcity_onsite_l_eq", "water_scarcity_grid_l_eq"]].sum()
    cooling, power = s.iloc[:, 0] * tower_share / default(_TOWER), s.iloc[:, 1]
    return {"tower share": tower_share, "cooling's share, all sites": cooling.sum() / (cooling.sum() + power.sum()),
            "sites where cooling is more than half": int((cooling > power).sum())}


# =========================================================================== 6 robustness
def headlines(a: pd.DataFrame) -> dict:
    """The statements the paper makes about where the burden sits."""
    s = a.groupby("facility_id").agg(state=("state", "first"), mw=("capacity_mw", "first"), carbon=("carbon_tco2", "sum"),
                                     cooling=("water_scarcity_onsite_l_eq", "sum"), power=("water_scarcity_grid_l_eq", "sum"))
    scarce, big = s["cooling"] + s["power"], s["mw"] >= 5
    return {"power plants' share of scarce water": s["power"].sum() / scarce.sum(),
            "four states' share": scarce[s["state"].isin(FOUR_STATES)].sum() / scarce.sum(),
            "sites of 5 MW or more: scarce water": scarce[big].sum() / scarce.sum(),
            "sites of 5 MW or more: carbon": s["carbon"][big].sum() / s["carbon"].sum()}


def headline_variants(a: pd.DataFrame, grids: dict) -> pd.DataFrame:
    """The same statements under other assumptions and other site lists (India; exact rescaling of the account)."""
    from dcfootprint.uncertainty.routing_mc import scale_account
    rows = {"the account": headlines(a),
            "no site uses water for cooling": headlines(scale_account(a, {"wue": 0.0})),
            "towers at every site": headlines(scale_account(a, {"wue": 1 / default(_TOWER)})),
            "plants use 35% more water": headlines(scale_account(a, {"ewif": 1.35})),
            "no reservoir evaporation counted": headlines(scale_account(a, {"hydro": 0.0}))}
    own = grids["regional grid"]
    for name in ("own state", "national grid"):
        g, b = grids[name], a.copy()
        b["water_scarcity_grid_l_eq"] *= b["facility_id"].map((g["s"] + g["s_h"]) / (own["s"] + own["s_h"])).to_numpy()
        b["carbon_tco2"] *= b["facility_id"].map(g["c"] / own["c"]).to_numpy()
        rows[f"power from the {name}"] = headlines(b)
    capped = a.copy()
    capped.loc[capped["cf"] >= 100, "water_scarcity_onsite_l_eq"] = 0.0
    rows["on-site months at the scarcity cap left out"] = headlines(capped)

    first = a.drop_duplicates("facility_id").set_index("facility_id")[["state", "operator", "capacity_mw"]]
    year = a.groupby("facility_id")[["carbon_tco2", "water_scarcity_onsite_l_eq", "water_scarcity_grid_l_eq"]].sum().join(first)
    of = lambda ids: headlines(year.loc[ids].reset_index(drop=True).rename_axis("facility_id").reset_index())
    ids, rng = a["facility_id"].unique(), np.random.default_rng(3)
    redrawn = pd.DataFrame([of(rng.choice(ids, len(ids))) for _ in range(1000)])
    rows["1,000 redrawn site lists, 5th percentile"] = redrawn.quantile(0.05).to_dict()
    rows["1,000 redrawn site lists, 95th percentile"] = redrawn.quantile(0.95).to_dict()
    without = pd.DataFrame([of(first.index[first["operator"] != o]) for o in first["operator"].unique()])
    rows["one operator left out, lowest"], rows["one operator left out, highest"] = without.min().to_dict(), without.max().to_dict()
    return pd.DataFrame(rows).T


# =========================================================================== 7 tables
def burden(a: pd.DataFrame, by) -> pd.DataFrame:
    """Yearly electricity, carbon and water by state or by site."""
    total = lambda col, unit: (col, lambda s: s.sum() / unit)
    t = a.groupby(by).agg(sites=("facility_id", "nunique"), GWh=total("e_grid_mwh", 1e3), carbon_kt=total("carbon_tco2", 1e3),
                          onsite_ML=total("water_onsite_l", 1e6), offsite_ML=total("water_grid_l", 1e6),
                          scarce_million_m3eq=total("water_scarcity_l_eq", 1e9), scarce_offsite=total("water_scarcity_grid_l_eq", 1e9))
    mw = a.drop_duplicates("facility_id").groupby(by)["capacity_mw"].sum().rename("it_mw")
    t = t.join(mw).sort_values("scarce_million_m3eq", ascending=False)
    return t.assign(share_of_scarce=t["scarce_million_m3eq"] / t["scarce_million_m3eq"].sum()).reset_index()


def three_regions(accounts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for region, a in accounts.items():
        kwh = float(a["e_grid_mwh"].sum()) * 1000
        carbon, onsite, offsite, scarce, power = (float(a[c].sum()) for c in (
            "carbon_tco2", "water_onsite_l", "water_grid_l", "water_scarcity_l_eq", "water_scarcity_grid_l_eq"))
        rows.append({"region": region, "sites": a["facility_id"].nunique(),
                     "it_mw": a.drop_duplicates("facility_id")["capacity_mw"].sum(), "TWh": kwh / 1e9, "carbon_Mt": carbon / 1e6,
                     "g_per_kWh": carbon * 1e6 / kwh, "onsite_L_per_kWh": onsite / kwh, "offsite_L_per_kWh": offsite / kwh,
                     "scarce_Leq_per_kWh": scarce / kwh, "scarce_million_m3eq": scarce / 1e9, "power_plants_share_of_scarce": power / scarce,
                     "onsite_litres_in_capped_months": a.loc[a["cf"] >= 100, "water_onsite_l"].sum() / onsite})
    return pd.DataFrame(rows)


def reveals(result: dict) -> pd.DataFrame:
    """The central table: share of the range left, by outcome and report, as the grid side settles step by step."""
    order = pd.MultiIndex.from_product([R.OUTCOMES, R.REPORTS], names=["outcome", "report"])
    t = result["left"].rename("left").reset_index().pivot(index=["outcome", "report"], columns="grid side", values="left")
    return t.reindex(index=order, columns=R.GRID_SIDE).rename_axis(columns=None).reset_index()


def sizes(accounts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    one = lambda k: R.size_limits(R.site_table(accounts[k])[0]).set_index("limit_mw").add_prefix(f"{k} ")
    return one("India").join(one("US")).reset_index()


def eu_size_check() -> pd.DataFrame:
    """The EU's own reports as an outside check: how much of the reported power sits in sites of 2 MW or more."""
    known, big = sum(n for *_, n in EU_CLASSES), sum(n for *_, n in EU_CLASSES[3:])
    least, most = (sum(c[i] * c[2] for c in EU_CLASSES[:3]) for i in (1, 0))
    return pd.DataFrame([{"limit_mw": 2, "sites": big, "share_of_sites": big / known, "power_at_least": 1 - least / EU_MW, "power_at_most": 1 - most / EU_MW}])


def report_variants(results: list[dict]) -> pd.DataFrame:
    want = {"ratios, carbon": ("carbon", "silent", "ratios"), "ratios, scarce water": ("scarce water", "silent", "ratios"),
            "electricity, scarce water": ("scarce water", "silent", "electricity"),
            "both totals, scarce water": ("scarce water", "silent", "both totals"),
            "both totals and supplying plants": ("scarce water", "supplying plants", "both totals"),
            "both totals and grid settled": ("scarce water", "reservoir rule", "both totals")}
    return pd.DataFrame([{"changed": name} | {k: float(x["left"][v]) for k, v in want.items()} for name, x in zip(VARIANTS, results)])


def as_markdown(t: pd.DataFrame) -> str:
    def cell(v) -> str:
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else f"{v:,.0f}" if abs(v) >= 100 else f"{v:.3g}"
        return str(v)
    lines = [list(map(str, t.columns)), ["---"] * t.shape[1], *(list(map(cell, r)) for r in t.itertuples(index=False))]
    return "\n".join("| " + " | ".join(x) + " |" for x in lines)


def write(tables: dict[str, pd.DataFrame], accounts: dict[str, pd.DataFrame]) -> None:
    md = ["# The paper's results tables\n", "Written by `dcfootprint/experiments/paper_tables.py`. Shares are fractions of 1.\n"]
    for name, t in tables.items():
        t.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g", lineterminator="\n")
        if name != "01b_burden_by_site":
            md += [f"\n## {name}\n", as_markdown(t)]
    (OUT / "RESULTS.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    for region, a in accounts.items():
        a.to_parquet(OUT / f"account_{region.lower()}.parquet")


def _run(job: tuple):
    """One job in a worker process: (function name, arguments...)."""
    name, *args = job
    return globals()[name](*args)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    settings.write_run_manifest(OUT, {"entry_point": "experiments/paper_tables.py"})
    with ProcessPoolExecutor(max_workers=3) as pool:
        accounts = dict(zip(REGIONS, pool.map(account, REGIONS)))
    india = accounts["India"]
    jobs = {"tests": [("reporting", "India", india), ("reporting", "US", accounts["US"])],
            "shift": [("shift_load", india, u) for u in USE_LEVELS],
            "build": [("where_to_build", india, c) for c in RENEWABLE_CREDITS],
            "cooling": [("cooling_or_power", india, t) for t in TOWER_SHARES],
            "headlines": [("headline_variants", india, R.india_readings(india))],
            "variants": [("reporting", "India", india, *v, False) for v in VARIANTS.values()]}
    with ProcessPoolExecutor(max_workers=6) as pool:
        flat = iter(pool.map(_run, [j for group in jobs.values() for j in group]))
        done = {name: [next(flat) for _ in group] for name, group in jobs.items()}
    in_, us = done["tests"]

    right = in_["sites"].copy()
    right.columns = [f"{what}, grid {side}" for side, what in right.columns]
    tables = {
        "01_burden_by_state": burden(india, "state"),
        "01b_burden_by_site": burden(india, ["facility_id", "operator", "city", "state"]),
        "02_our_estimates_against_reports": check(india),
        "03_three_regions": three_regions(accounts),
        "04_what_each_number_reveals_india": reveals(in_),
        "04b_what_each_number_reveals_us": reveals(us),
        "05_size_limits": sizes(accounts),
        "05b_eu_size_check": eu_size_check(),
        "06_site_company_state_country": pd.DataFrame({"India": in_["totals"], "US": us["totals"]}).rename_axis("published").reset_index(),
        "07_states_by_grid_reading": in_["states"].sort_values("regional grid", ascending=False).reset_index(),
        "08_right_sites_first": right.rename_axis("report").reset_index(),
        "08b_shift_load": pd.DataFrame(done["shift"]),
        "08c_where_to_build": pd.DataFrame(done["build"]),
        "08d_cooling_or_power": pd.DataFrame(done["cooling"]),
        "09_laws_india": in_["laws"],
        "09b_laws_us": us["laws"],
        "10_robustness_headlines": done["headlines"][0].rename_axis("changed").reset_index(),
        "10b_robustness_reports": report_variants(done["variants"]),
    }
    write(tables, accounts)
    print(f"wrote {len(tables)} tables to {OUT}")


if __name__ == "__main__":
    main()
