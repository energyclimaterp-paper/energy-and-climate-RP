"""Every results table of the paper, from one command:

    PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tables.py

Stages: 1 accounts (India, US, EU) -> 2 check against operators' reports -> 3 what a report reveals
-> 4 decisions that need the missing numbers, load shifting among them -> 5 laws -> 6 robustness -> 7 tables.

Writes dcfootprint/results/paper/: one CSV per table, RESULTS.md, the three accounts and run_manifest.json.
Any failure stops the run, and nothing is read from an earlier run. Every job runs in a process of its own, so a job
that changes a setting can't pass it on to the next one.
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
from dcfootprint import shifting as M
from dcfootprint.io.facilities import _repo_root

OUT = _repo_root() / "dcfootprint" / "results" / "paper"
REGIONS = ("India", "US", "EU")
FOUR_STATES = ["Tamil Nadu", "Karnataka", "Maharashtra", "Uttar Pradesh"]

# What an outsider assumes without any report: 45 % use, between the 40 % that TERI and Grundfos (2026, p. 8) take for India
# and the 50 % of the US national report (Shehabi et al. 2024, p. 7; Guidi et al. 2024 take 75 %), and cooling towers at every
# site: about 1.5 L per IT kWh, the low end of what the same Indian paper gives (1.5 to 2.5, p. 20; Siddik et al. 2021: 1.8).
ASSUMED = {"use": 0.45, "tower_share": 1.0}

# EU first technical report (2025), Table 15: sites per size class as (MW from, MW to, sites).
EU_CLASSES = [(0.1, 0.5, 101), (0.5, 1, 140), (1, 2, 185), (2, 10, 217), (10, np.inf, 55)]

# Power lost between the power plants and the users, India 2023-24, all lines together (Energy Statistics India 2025; the
# high-voltage lines alone lose about 3.5 %). The account counts power at the site's meter, as scope 2 does.
WIRE_LOSS = 0.17

# The reporting tests start from a world without reports, so in them no company has figures of its own.
NO_REPORTS = {"water_onsite.wue_by_operator": {}, "energy.pue.by_operator": {}}

# Awkward ranges for the central test: how strongly busy sites are also more efficient (correlation of use and PUE; it is
# known to be negative, -0.8 is extreme), and how much of the difference between sites is the company's.
LINK, ALIKE = -0.8, 0.5

# How well would outsiders have to know how hard a site runs before the ratios are enough? The range around 33 %, narrowed step by step.
USE_KNOWN = {"15 to 55 % (the paper's range)": [0.15, 0.55], "24 to 44 %": [0.24, 0.44], "28 to 38 %": [0.28, 0.38], "31 to 35 %": [0.31, 0.35],
             "32 to 34 %": [0.32, 0.34]}

# Power running in India's seven largest markets in the first half of 2026, by a market survey (Cushman & Wakefield), MW. Our list has 1,264.
MARKET_MW = 1789
OTHER_YEARS = (2022, 2023)

# Do the findings hold? (table 10g) The shares that ratios and both totals leave, and the other grids and years. India's three readings
# of the grid are inside the reporting test already, so there "own" only changes how the sites are weighted.
LEFT = {f"{rep}, {o}": (o, "silent", rep) for o in ("carbon", "scarce water") for rep in ("ratios", "both totals")}
OTHER_GRIDS = {"India": [{"own": "own state"}, {"own": "national grid"}, *({"year": y} for y in OTHER_YEARS)], "US": [{"year": 2023}]}

# Load shifting: the share of the computing that can move. Nobody reports it; published figures run from 7.5 % of all work (Meta's
# offline data processing) to 40 % of all jobs (Google's jobs that may take a day), both in Acun et al. 2023 (ASPLOS). 1 = everything,
# as most studies of load shifting assume.
MOVABLE = (0.1, 0.2, 0.4, 1.0)

# How full a site may get when work comes in from elsewhere. The setting is 90 % of its IT power; Zheng, Chien and Suh (2020, Joule) let
# servers fill up to between 65 and 90 %. MORE is a tighter limit, on top of what a site runs itself: its contracts for power, cooling and
# network would set it, and we found no figure for it, so three stand side by side.
FULL = (0.65, 0.8, 1.0)
MORE = (0.5, 0.25, 0.1)

# Sites above stressed groundwater take none: India's guidelines allow existing industries no increase of groundwater use where it is
# over-used (S.O. 3289(E) of 24 Sept 2020, 4.1). Classes of the Central Ground Water Board.
SHUT = {"over-used groundwater": ("over-exploited",), "groundwater that is 70% used or more": ("over-exploited", "critical", "semi-critical")}

# What moving itself costs: moving data was up to 12.7 % of a job's carbon in Attenni et al. (2025, table 7), so 15 % on top.
EXTRA = {"moving costs 15% more computing": 0.15, "every job that moves is computed twice": 1.0}

# The usual measures, at the values of real rules: PUE of existing sites from July 2027 and July 2030 (Germany, EnEfG 2023, section
# 11); litres of cooling water per kWh that earn Karnataka's incentive (Data Centre Policy 2026-31, 6.1.14).
PUE_LIMITS, WUE_LIMIT = (1.5, 1.3), 1.3

# The central test again under other choices: name -> (changed settings, reporting error, grid readings, awkward ranges).
_USE = "energy.utilisation.by_facility_type.colocation"
_PUE = "energy.pue.by_facility_type.colocation"
_TOWER = "water_onsite.tower_share"
_PLANTS = "water_grid.ewif_band"
_INDIA = "region_config.India."
VARIANTS = {
    "as in the paper": ({}, 0.05, None, None),
    "perfect reports": ({}, 0.0, None, None),
    "reports off by 10%": ({}, 0.10, None, None),
    "only two grid readings": ({}, 0.05, ("own state", "regional grid"), None),
    "round 7's assumed ranges": ({_USE: {"default": 0.33, "band": [0.22, 0.477]},            # 0.30-0.65 around 0.45, rescaled
                                  _PUE: {"default": 1.6, "band": [1.4, 1.9]},
                                  _TOWER: {"default": 0.61, "band": [0.225, 0.803]},          # 0.7-2.5 around 1.9, rescaled
                                  _PLANTS: [0.8, 1.2]}, 0.05, None, None),
    "wider use level (10-70%)": ({_USE: {"default": 0.33, "band": [0.10, 0.70]}}, 0.05, None, None),
    "every value in the ranges equally likely": ({}, 0.05, None, "flat"),
    "busy sites much more efficient": ({}, 0.05, None, "link"),
    "sizes as uncertain as in our first list": ({}, 0.05, None, "size"),
    "three things against us at once: use level 24-44%, busy sites much more efficient, reports off by 10%":
        ({_USE: {"default": 0.33, "band": [0.24, 0.44]}}, 0.10, None, "link"),
}

# India's account again under other data choices: name -> changed settings. Each run builds the account from the raw files.
_NO_OWN = {"water_onsite.wue_by_operator": {}}
CAP = "highest scarcity factor 10 instead of 100"                    # AWARE's authors considered 10 (Boulay et al. 2018)
DATA_CHOICES = {
    "the account": {},
    "no site uses water for cooling": {_INDIA + "tower_share": 0.0, **_NO_OWN},
    "cooling towers at every site": {_INDIA + "tower_share": 1.0, **_NO_OWN},
    "every company at the average water use": _NO_OWN,
    "no reservoir evaporation counted": {"water_grid.hydro_multiplier": 0.0},
    "coal plants at the US water use": {_INDIA + "ewif_coeff_L_per_MWh": {}},
    "coastal plants counted as fresh-water users": {"water_grid.sea_cooled_within_km": None},
    "plants of today instead of 2024": {"grid.gem_in_account_year": False},
    "electricity generated instead of sent out": {_INDIA + "net_per_gross": None},
    "carbon from Electricity Maps": {"grid.carbon_basis": "consumption"},
    CAP: {"scarcity.cap": 10},
}
US_CHOICES = {
    "the account": {},
    "sizes of unclear kind read as total power": {"region_config.US.unspecified_capacity_basis": "facility"},
    "the list as published, without our corrections": {"region_config.US.site_checks_path": None},
    "salt water and impossible reports counted": {"water_grid.sea_cooled_within_km": None, "water_grid.reported_max_l_per_mwh": None},
    "no reservoir evaporation counted": {"water_grid.hydro_multiplier": 0.0},
    CAP: {"scarcity.cap": 10},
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
    a = facility_month_account(region=region)
    months = a.groupby("facility_id")["month"].nunique()
    if len(a) == 0 or not (months == 12).all():
        raise ValueError(f"{region}: every site needs 12 months; got {months.value_counts().to_dict()}")
    return a


# =========================================================================== 2 check
def operator_figures() -> pd.DataFrame:
    """What India's operators publish for one year, on one footing: capacity in service (IT MW), hours, energy, water."""
    from dcfootprint.validation.reported import load_reported
    r = load_reported()
    rows = []
    for op, g in r[r["region"].eq("India")].groupby("operator_match", sort=False):
        v = dict(zip(g["metric"], g["value"].astype(float)))
        hours = (pd.Timestamp(g["period_end"].iloc[0]) - pd.Timestamp(g["period_start"].iloc[0])).days * 24 + 24
        water = v.get("water_consumption_m3", v.get("water_withdrawal_m3"))
        rows.append({"operator": op, "period": g["period"].iloc[0], "it_mw": v.get("it_capacity_mw", v["capacity_mw"] / default(_PUE) if "capacity_mw" in v else np.nan),
                     "hours": hours, "GWh": v["electricity_mwh"] / 1000, "it_GWh": v.get("it_energy_mwh", np.nan) / 1000, "water_ML": water / 1000})
    return pd.DataFrame(rows).set_index("operator")


def check() -> pd.DataFrame:
    """Two estimates of each operator's year from its capacity alone, over what it reports: the usual assumptions (45 %
    use, cooling towers everywhere) and the measured averages this study uses. No operator's own ratio goes in."""
    from dcfootprint.account.wue import facility_month_wue
    from dcfootprint.geo.join import build
    p = copy.deepcopy(settings.params())
    year = int(p["region_config"]["India"]["account_year"])
    share = p["region_config"]["India"]["tower_share"]
    p["region_config"]["India"]["tower_share"], p["water_onsite"]["wue_by_operator"] = 1.0, {}
    f = build()
    f = f[f["status"].eq("Operational") & f["capacity_mw"].notna()]
    curve = facility_month_wue(f, p, year).groupby("facility_id")["wue_l_per_kwh"].mean()       # litres per IT kWh with towers
    o, rows = operator_figures(), []
    for op, x in o.iterrows():
        own = f[f["operator"].str.lower().str.contains(op, regex=False)]
        litres = np.average(own["facility_id"].map(curve), weights=own["capacity_mw"])
        row = {"operator": op, "period": x["period"], "it_mw": x["it_mw"], "reported_GWh": x["GWh"], "reported_water_ML": x["water_ML"]}
        for who, use, tower in (("assumed", ASSUMED["use"], ASSUMED["tower_share"]), ("averages", default(_USE), share)):
            it = x["it_mw"] * x["hours"] * use / 1000                                             # GWh of IT energy
            row |= {f"electricity, {who} / reported": it * default(_PUE) / x["GWh"], f"on-site water, {who} / reported": it * litres * tower / x["water_ML"]}
        rows.append(row)
    return pd.DataFrame(rows)


def carbon_check(a: pd.DataFrame) -> pd.DataFrame:
    """Each operator's own electricity at the account's carbon per kWh, over the carbon it publishes: with its renewable
    contracts left out (the account's rule) and counted as zero carbon (the operators' rule)."""
    from dcfootprint.validation.reported import load_reported
    r, rows = load_reported(), []
    for op, x in r[r["region"].eq("India")].groupby("operator_match", sort=False):
        v = dict(zip(x["metric"], x["value"].astype(float)))
        own = a[a["operator"].str.lower().str.contains(op, regex=False)]
        g = own["carbon_tco2"].sum() / own["e_grid_mwh"].sum()
        share = v.get("renewable_share", 1 - v["grid_electricity_mwh"] / v["electricity_mwh"] if "grid_electricity_mwh" in v else np.nan)
        published, covers = (v["scope2_location_tco2"], "scope 2") if "scope2_location_tco2" in v else (v["scope12_tco2"], "scope 1 and 2")
        rows.append({"operator": op, "period": x["period"].iloc[0], "reported_GWh": v["electricity_mwh"] / 1000, "contracted_renewables": share,
                     "published_carbon_kt": published / 1000, "covers": covers, "account_g_per_kWh": g * 1000,
                     "contracts left out / published": g * v["electricity_mwh"] / published,
                     "contracts at zero / published": g * v["electricity_mwh"] * (1 - share) / published})
    return pd.DataFrame(rows)


def eu_reports() -> pd.DataFrame:
    """The EU's reported totals, one row per country with reporting sites."""
    return pd.read_csv(_repo_root() / settings.params()["region_config"]["EU"]["eu_eed_path"]).dropna(subset=["reported_energy_gwh"])


def measured() -> pd.DataFrame:
    """The ratios behind the averages: how hard sites run, PUE and on-site litres per IT kWh, from published reports."""
    o = operator_figures()
    t = pd.DataFrame({"who": o.index, "period": o["period"], "it_mw": o["it_mw"], "use_level": o["it_GWh"] * 1000 / (o["it_mw"] * o["hours"]),
                      "pue": o["GWh"] / o["it_GWh"], "onsite_L_per_IT_kWh": o["water_ML"] / o["it_GWh"]})
    both = o.dropna(subset=["it_GWh"])
    pooled = {"who": "Indian operators with both energies", "period": "", "it_mw": both["it_mw"].sum(), "use_level": both["it_GWh"].sum() * 1000 / (both["it_mw"] * both["hours"]).sum(),
              "pue": both["GWh"].sum() / both["it_GWh"].sum(), "onsite_L_per_IT_kWh": both["water_ML"].sum() / both["it_GWh"].sum()}
    e, eu_pue = eu_reports(), settings.params()["region_config"]["EU"]["reported_pue"]
    it = e["reported_energy_gwh"].sum() / eu_pue
    eu = {"who": "770 EU data centres", "period": "2023", "it_mw": e["reported_it_mw"].sum(), "use_level": it * 1000 / (e["reported_it_mw"].sum() * 8760), "pue": eu_pue,
          "onsite_L_per_IT_kWh": e["reported_water_input_m3"].sum() / 1000 / it}
    return pd.concat([t, pd.DataFrame([pooled, eu])], ignore_index=True)


# =========================================================================== 3 and 5 the reporting test and the laws
def size_errors() -> np.ndarray:
    """Real over listed IT power, for the sites that our first, unchecked list of India called running with a size."""
    p = settings.params()
    old = pd.read_excel(_repo_root() / "datasets" / "india_dc_facilities" / "India_DC_Facilities_v0.xlsx")
    new = pd.read_csv(_repo_root() / p["region_config"]["India"]["facility_list"])
    t = new.merge(old, on="facility_name", suffixes=("", "_listed"))
    t = t[t["status"].eq("Operational") & t["status_listed"].eq("Operational")].dropna(subset=["capacity_mw", "capacity_mw_listed"])
    it = lambda mw, kind: mw / np.where(kind.isin(p["energy"]["facility_power_capacity_bases"]), default(_PUE), 1.0)
    return (it(t["capacity_mw"], t["capacity_basis"]) / it(t["capacity_mw_listed"], t["capacity_basis_listed"])).to_numpy(float)


def reporting(region: str, a: pd.DataFrame, changes: dict | None = None, error: float = 0.05,
              readings: tuple | None = None, awkward: str | None = None, full: bool = True) -> dict:
    """The central test for one region; with `full`, also the level of detail, the right sites and the laws.
    `a` is the account without any company's own figures (NO_REPORTS)."""
    if changes:
        with_settings(changes)
    r = R.ranges(region=region)
    if awkward == "flat":
        r = {k: (lo, None, hi) for k, (lo, _, hi) in r.items()}
    elif awkward:
        r[awkward] = LINK if awkward == "link" else size_errors()
    if region == "India":
        grids = R.india_readings(a)
        grids = {k: grids[k] for k in (readings or grids)}
        sites, power = R.site_table(a, grids)
        own = list(grids).index("regional grid")
    else:                                        # the EPA's regions settle which plants supply a US site
        own = 0
        sites, power = R.site_table(a)
    left = R.share_left(sites, power, r, error=error)
    out = {"left": R.average(left, sites)}
    if not full:
        return out
    groups = {"country totals": pd.Series("x", index=sites.index), "state totals": sites["state"], "company totals": sites["operator"]}
    out["totals"] = R.totals_only(sites, power, r, groups, default_reading=own)
    out["totals, alike"] = R.totals_only(sites, power, r, groups, default_reading=own, alike=ALIKE)
    cases = {("scarce water", "known"): {}, ("carbon", "known"): {"outcome": "carbon"}}
    if region == "India":
        cases[("scarce water", "as uncertain as in our first list")] = {"listed": size_errors()}
    out["sites"] = pd.concat({case: pd.concat({side: R.right_sites(sites, power, r, default_reading=own, grid_settled=settled, **k)
                                               for side, settled in (("grid silent", False), ("grid settled", True))}, axis=1)
                              for case, k in cases.items()}, names=["burden", "sizes", "report"])
    out["fix"] = R.what_to_fix(sites, power, r, default_reading=own)
    out["example"] = R.one_site(sites, power, r, left, own=own)
    out["laws"] = R.laws(sites, power, r, left, R.load_laws(), default_reading=own)
    return out


def states_by_reading(a: pd.DataFrame, grids: dict) -> pd.DataFrame:
    """Each state's share of India's scarce water, and scarce litres-eq per kWh, under each grid reading."""
    sites, _ = R.site_table(a, grids)
    mwh = sites.groupby("state")["mwh"].sum()
    by_state = {k: (sites["onsite_s"] + g["s"] + g["s_h"]).groupby(sites["state"]).sum() for k, g in grids.items()}
    share = {k: v / v.sum() for k, v in by_state.items()}
    return pd.DataFrame(share | {f"{k}, L-eq per kWh": v / mwh for k, v in by_state.items()})


# =========================================================================== 4 decisions
def where_to_build(a: pd.DataFrame) -> pd.DataFrame:
    """What a kWh costs at an average site in each state that has data centres, under each reading of the grid. `a` is the
    account without any company's own figures, because a new site has none yet."""
    s, _ = R.site_table(a)
    out, mwh = {}, s.groupby("state")["mwh"].sum()
    for k, g in R.india_readings(a).items():
        out[f"{k}, g CO2 per kWh"] = g["c"].groupby(s["state"]).sum() / mwh * 1000
        out[f"{k}, L-eq per kWh"] = (s["onsite_s"] + g["s"] + g["s_h"]).groupby(s["state"]).sum() / mwh
    return pd.DataFrame(out).sort_values("regional grid, L-eq per kWh").reset_index()


def cooling_or_power(a: pd.DataFrame, grids: dict, towers: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Does the scarce water come from the sites' cooling or from their power? Under each reading of the grid, with and
    without reservoir evaporation, and for other assumptions on cooling (`towers`: accounts under those)."""
    def row(plants, dams, cooling, on, off):
        return {"supplying plants": plants, "reservoirs": dams, "cooling": cooling, "cooling's share, all sites": on.sum() / (on.sum() + off.sum()),
                "sites": len(on), "sites where cooling is more than half": int((on > off).sum())}
    s, _ = R.site_table(a)
    rows = [row(k, dams, "as in the account", s["onsite_s"], g["s"] + x * g["s_h"]) for k, g in grids.items() for dams, x in (("counted", 1), ("not counted", 0))]
    for name, other in towers.items():
        t, _ = R.site_table(other)
        rows.append(row("regional grid", "counted", name, t["onsite_s"], t["scarce"] - t["onsite_s"]))
    return pd.DataFrame(rows)


def groundwater(a: pd.DataFrame, sites: pd.Index) -> pd.Series:
    """The Central Ground Water Board's class of the groundwater under each Indian site (decisions/equity.py). A site without one stops the run."""
    from dcfootprint.decisions.equity import attach_gw_stage
    one = a.drop_duplicates("facility_id")[["facility_id", "operator", "city", "state"]].reset_index(drop=True)
    s = attach_gw_stage(one).set_index("facility_id")["gw_category"].reindex(sites)
    if not s.isin(["safe", "semi-critical", "critical", "over-exploited"]).all():
        raise ValueError("no groundwater class for some sites")
    return s


def monthly_plan(region: str, f: dict, x: np.ndarray) -> pd.DataFrame:
    """What every site takes from others (+) or gives to them (-) in each month of a plan `x`, in MWh of computing."""
    return pd.DataFrame({"region": region, "facility_id": f["sites"], "operator": f["operator"], "place": M.place(f), "state": f["state"],
                         "computing before, MWh a year": f["computing"].sum(axis=1), **{f"month {m + 1}": (x - f["computing"])[:, m] for m in range(12)}})


def moving_load(a: pd.DataFrame, region: str) -> dict[str, pd.DataFrame]:
    """Would it help to move part of the computing every month to the sites with the lowest burden (shifting.py)? The saving per share
    that can move; the burden of a kWh of computing month by month; the saving under other assumptions; other rules on the same sites,
    and whether their results hold; the weights; the usual measures; which states carry more afterwards; and where the computing goes,
    by operator and by site (own sites, 10 %)."""
    views = M.views(a, region)
    f = {k: M.fleet(a, v) for k, v in views.items()}
    base, share = f["the account"], MOVABLE[0]
    own, pool = M.own_sites(base), M.one_pool(base)
    main = pd.DataFrame([{"region": region, "who shares": who, "share that can move": x, **M.move(base, x, g)}
                         for who, g in (("an operator's own sites", own), ("all sites (upper limit)", pool)) for x in MOVABLE])

    s = pd.DataFrame({"state": base["state"], "city": base["city"], "mw": base["mw"]})
    towns = s.groupby(["state", "city"])["mw"].sum().sort_values(ascending=False).reset_index().drop_duplicates("state").head(7)
    rows = []
    for t in towns.itertuples():
        i = np.flatnonzero((s["state"] == t.state) & (s["city"] == t.city))
        e = base["computing"][i]
        per = lambda x: (x[i] * e).sum(axis=0) / e.sum(axis=0)
        rows.append({"region": region, "city": t.city, "state": t.state, **{f"month {m + 1}": v for m, v in enumerate(per(M.scarce(base)))},
                     "year": (M.scarce(base)[i] * e).sum() / e.sum(), "g CO2 per kWh of computing": 1000 * (base["carbon"][i] * e).sum() / e.sum()})

    use = default(_USE)
    fuller = lambda x: base | {"limit": base["limit"] * x / float(settings.params()["routing"]["max_util"])}
    cases = {"as in the table above": M.move(base, share, own)}
    cases |= {f"power really from the {k}": M.move(f[k], share, own, planned_on=base) for k in ("own state", "national grid") if k in f}
    cases |= {"the extra power comes from coal and gas plants alone": M.move(f["coal and gas plants only"], share, own, planned_on=base),
              "planned on last year's grid": M.move(base, share, own, planned_on=f["last year's grid"])}
    cases |= {name: M.move(base, share, own, extra=x) for name, x in EXTRA.items()}
    cases |= {f"every site runs at {u:.0%}": M.move(M.fleet(a, use=u / use), share, own) for u in (0.15, 0.55)}
    cases |= {f"sites may fill up to {x:.0%}": M.move(fuller(x), share, own) for x in FULL}
    cases |= {f"no site takes more than {x:.0%} on top of its own": M.move(M.at_most(base, x), share, own) for x in MORE}
    if region == "India":
        shut = {name: groundwater(a, base["sites"]).isin(classes).to_numpy() for name, classes in SHUT.items()}
        cases |= {f"the {i.sum()} sites above {name} take none": M.move(M.at_most(base, 0, i), share, own) for name, i in shut.items()}
    checks = M.controller(a, share).rename(index=lambda x: f"all sites, {x}")
    other = pd.concat([pd.DataFrame(cases).T, checks]).rename_axis("changed").reset_index()

    ways = {f"{who}, {how}": M.by_rule(base, x, g) for how, x in (("10%", share), ("everything", 1.0)) for who, g in (("own sites", own), ("all sites", pool))}
    rules = pd.concat([x.add_prefix(f"{k}: ") for k, x in ways.items()], axis=1).rename_axis("a rule that looks at").reset_index()
    grids = pd.concat([M.by_rule(v, share, own).stack() for k, v in f.items() if k != "the account"], axis=1)
    hold = pd.DataFrame({"the account": ways["own sites, 10%"].stack(), "other grids and years, lowest": grids.min(axis=1), "other grids and years, highest": grids.max(axis=1)})
    weights = [{"region": region, "weight of scarce water": w, **{f"{who}: {k}": v for who, g in (("own sites", own), ("all sites", pool))
                for k, v in list(M.move(base, share, g, water=w, carbon=1 - w).items())[:2]}} for w in np.linspace(0, 1, 11).round(1)]

    after = {k: M.fill(M.cost(base, **M.RULES[k]), base["computing"], base["limit"], share, own) for k in (M.OURS, "carbon")}
    t = pd.DataFrame({"state": base["state"], "sites": 1, "scarce water before, million m3-eq": (base["computing"] * M.scarce(base)).sum(axis=1) / 1e6,
                      **{f"moved by {k}: change": ((x - base["computing"]) * M.scarce(base)).sum(axis=1) / 1e6 for k, x in after.items()}}).groupby("state").sum()
    states = t.sort_values("scarce water before, million m3-eq", ascending=False).reset_index()
    return {"main": main, "months": pd.DataFrame(rows), "other": other.assign(region=region), "rules": rules.assign(region=region),
            "hold": hold.join(M.other_lists(base, share)), "weights": pd.DataFrame(weights),
            "usual": M.usual(base, share, PUE_LIMITS, WUE_LIMIT).rename_axis("measure").reset_index().assign(region=region), "states": states.assign(region=region),
            "goes": M.who_takes(base, after[M.OURS], own).rename_axis("who").reset_index().assign(region=region), "plan": monthly_plan(region, base, after[M.OURS])}


def between_countries(a: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The EU, as an upper limit: its reports name no sites, so computing moves between whole countries, as if one company ran them all."""
    f, share = M.fleet(a), MOVABLE[0]
    pool = M.one_pool(f)
    x = M.fill(M.cost(f), f["computing"], f["limit"], share, pool)
    rules = pd.concat([M.by_rule(f, s, pool).add_prefix(f"all sites, {how}: ") for how, s in (("10%", share), ("everything", 1.0))], axis=1)
    return {"main": pd.DataFrame([{"region": "EU", "who shares": "all countries (upper limit)", "share that can move": s, **M.move(f, s, pool)} for s in MOVABLE]),
            "rules": rules.rename_axis("a rule that looks at").reset_index().assign(region="EU"),
            "goes": M.who_takes(f, x, pool).assign(who="all countries (upper limit)", region="EU"), "plan": monthly_plan("EU", f, x)}


def what_must_be_known(a: pd.DataFrame, region: str) -> dict[str, pd.DataFrame]:
    """How well a planner can move load with what sites report, and what every rule does for many possible sites. `a` is the
    account without any company's own figures."""
    v = M.views(a, region)
    grids = [M.fleet(a, v[k]) for k in ("the account", "own state", "national grid") if k in v]
    return {"must": M.must_know(grids, MOVABLE[0], region=region).reset_index().assign(region=region), "sites": M.other_sites(grids, MOVABLE[0], region)}


def do_the_rules_hold(moving: dict, must: dict, choices: list[pd.Series]) -> pd.DataFrame:
    """Each rule's saving on the account next to its range over every other case (own sites, 10 % can move)."""
    c = pd.concat(choices, axis=1)
    t = moving["hold"].join(pd.DataFrame({"other data choices, lowest": c.min(axis=1), "other data choices, highest": c.max(axis=1)})).join(must["sites"])
    t = t.rename_axis(["a rule that looks at", "burden"]).reset_index()
    return t[t["burden"].isin(M.SAVED[:2])].assign(burden=lambda x: x["burden"].str.replace(" saved %", "", regex=False))


# =========================================================================== 6 robustness
def headlines(a: pd.DataFrame) -> dict:
    """The statements the paper makes about where the burden sits."""
    s = a.groupby("facility_id").agg(state=("state", "first"), mw=("capacity_mw", "first"), carbon=("carbon_tco2", "sum"),
                                     cooling=("water_scarcity_onsite_l_eq", "sum"), power=("water_scarcity_grid_l_eq", "sum"))
    scarce, big = s["cooling"] + s["power"], s["mw"] >= 5
    return {"carbon (Mt)": s["carbon"].sum() / 1e6, "scarce water (million m3-eq)": scarce.sum() / 1e9,
            "power plants' share of scarce water": s["power"].sum() / scarce.sum(),
            "four states' share": scarce[s["state"].isin(FOUR_STATES)].sum() / scarce.sum(),
            "sites of 5 MW or more: scarce water": scarce[big].sum() / scarce.sum(),
            "sites of 5 MW or more: carbon": s["carbon"][big].sum() / s["carbon"].sum()}


def account_under(changes: dict, region: str = "India") -> pd.DataFrame:
    """An account from the raw files under changed settings."""
    if changes:
        with_settings(changes)
    return account(region)


def data_choice(changes: dict, region: str = "India") -> tuple[dict, pd.Series, np.ndarray]:
    """The headline statements, what every rule of load shifting saves, and the findings, under other data choices."""
    a = account_under(changes, region)
    h, f = headlines(a), M.fleet(a)
    if region == "US":
        h.pop("four states' share")
        h = {"sites": a["facility_id"].nunique(), "IT MW": a.drop_duplicates("facility_id")["capacity_mw"].sum()} | h
    return h, M.by_rule(f, MOVABLE[0], M.own_sites(f)).stack(), quotients(findings(region, a, account_under(NO_REPORTS, region)))


def sites_on(region: str, a: pd.DataFrame, own: str = "regional grid", year: int | None = None) -> tuple[pd.DataFrame, dict]:
    """The sites with their burden on the grid `own`, with another year's grid if asked, and the power side for the reporting test."""
    if region == "India":
        grids = R.india_readings(a, year)
    elif year is None:
        return R.site_table(a)
    else:                                                                # views() holds the year before the account's
        grids = {own: M.views(a, region)["last year's grid"].groupby(level=0).sum()}
    s, power = R.site_table(a, grids)
    g = grids[own]
    return s.assign(carbon=g["c"], scarce=s["onsite_s"] + g["s"] + g["s_h"]), power


def findings(region: str, a: pd.DataFrame, silent: pd.DataFrame, **grid) -> tuple[pd.DataFrame, pd.DataFrame]:
    """What the paper says about the account `a` and, on `silent` (the account without any company's own figures), about reports.
    Two tables with one row per site: a finding is the sum of its column in the first over the sum in the second."""
    s, _ = sites_on(region, a, **grid)
    big = s["mw"] >= 5
    t = {"power plants' share of scarce water": (s["scarce"] - s["onsite_s"], s["scarce"]),
         "sites of 5 MW or more: scarce water": (s["scarce"] * big, s["scarce"]), "sites of 5 MW or more: carbon": (s["carbon"] * big, s["carbon"])}
    if region == "India":
        t["four states' share"] = (s["scarce"] * s["state"].isin(FOUR_STATES), s["scarce"])
    s, power = sites_on(region, silent, **grid)
    with np.errstate(invalid="ignore"):                                  # where no site uses cooling water, its range is zero before and after
        left = R.share_left(s, power, R.ranges(region=region), steps=1)
    t |= {k: (left[v] * s[R.BURDEN[v[0]]], s[R.BURDEN[v[0]]]) for k, v in LEFT.items()}
    return pd.DataFrame({k: x for k, (x, _) in t.items()}), pd.DataFrame({k: x for k, (_, x) in t.items()})


def quotients(t: tuple[pd.DataFrame, pd.DataFrame], which=slice(None)) -> np.ndarray:
    """The findings for some of the sites; a site may come more than once."""
    return t[0].to_numpy()[which].sum(axis=0) / t[1].to_numpy()[which].sum(axis=0)


def do_the_findings_hold(region: str, a: pd.DataFrame, silent: pd.DataFrame) -> pd.DataFrame:
    """Each finding on the account, on other grids and years, for 1,000 redrawn lists of sites and with each operator left out."""
    ids = a["facility_id"].unique()                                      # in the order of table 10, so the redrawn lists are the same
    t = tuple(x.loc[ids] for x in findings(region, a, silent))
    who, rng = a.drop_duplicates("facility_id")["operator"].to_numpy(), np.random.default_rng(3)
    grids = np.array([quotients(findings(region, a, silent, **g)) for g in OTHER_GRIDS[region]])
    redrawn = np.array([quotients(t, rng.choice(len(ids), len(ids))) for _ in range(1000)])
    without = np.array([quotients(t, who != o) for o in pd.unique(who)])
    return pd.DataFrame({"the account": quotients(t), "other grids and years, lowest": grids.min(axis=0), "other grids and years, highest": grids.max(axis=0),
                         "redrawn lists, 5th percentile": np.quantile(redrawn, 0.05, axis=0), "redrawn lists, 95th percentile": np.quantile(redrawn, 0.95, axis=0),
                         "one operator left out, lowest": without.min(axis=0), "one operator left out, highest": without.max(axis=0)},
                        index=t[0].columns.rename("finding"))


def sites_without_a_size(year: pd.DataFrame) -> pd.DataFrame:
    """The running sites that publish no size, as large as it takes to fill the market, each like the average MW of its state
    (of all of India where the list has no other site in that state). Two more rows are counted with a neighbour."""
    v = pd.read_csv(_repo_root() / settings.params()["region_config"]["India"]["facility_list"])
    v = v[v["check"].eq("no size published")].reset_index(drop=True)
    cols = ["carbon_tco2", "water_scarcity_onsite_l_eq", "water_scarcity_grid_l_eq"]
    per_mw = lambda t: t[cols].sum() / t["capacity_mw"].sum()
    by_state = {k: per_mw(t) for k, t in year.groupby("state")}
    size = (MARKET_MW - year["capacity_mw"].sum()) / len(v)
    t = pd.DataFrame([by_state.get(k, per_mw(year)) * size for k in v["state"]], index="no size " + v.index.astype(str))
    return t.assign(state=v["state"].to_numpy(), operator=v["operator"].to_numpy(), capacity_mw=size)


def headline_variants(a: pd.DataFrame, grids: dict) -> pd.DataFrame:
    """The same statements for other site lists and other readings of the grid (India; exact rescaling of the account)."""
    from dcfootprint.uncertainty.routing_mc import scale_account
    rows = {"the account": headlines(a), "plants use 35% more water": headlines(scale_account(a, {"ewif": 1.35}))}
    own = grids["regional grid"]
    others = {f"power from the {name}": grids[name] for name in ("own state", "national grid")}
    others |= {f"the regional grid of {y}": R.india_readings(a, y)["regional grid"] for y in OTHER_YEARS}
    for name, g in others.items():
        b = a.copy()
        b["water_scarcity_grid_l_eq"] *= b["facility_id"].map((g["s"] + g["s_h"]) / (own["s"] + own["s_h"])).to_numpy()
        b["carbon_tco2"] *= b["facility_id"].map(g["c"] / own["c"]).to_numpy()
        rows[name] = headlines(b)
    wires = a.copy()
    wires[["carbon_tco2", "water_scarcity_grid_l_eq"]] /= 1 - WIRE_LOSS
    rows["power lost in the wires counted"] = headlines(wires)
    capped = a.copy()
    capped.loc[capped["cf"] >= 100, "water_scarcity_onsite_l_eq"] = 0.0
    rows["on-site months at the scarcity cap left out"] = headlines(capped)

    first = a.drop_duplicates("facility_id").set_index("facility_id")[["state", "operator", "capacity_mw"]]
    year = a.groupby("facility_id")[["carbon_tco2", "water_scarcity_onsite_l_eq", "water_scarcity_grid_l_eq"]].sum().join(first)
    of = lambda ids: headlines(year.loc[ids].reset_index(drop=True).rename_axis("facility_id").reset_index())
    whole = pd.concat([year, sites_without_a_size(year)])
    rows["with the sites that publish no size, filling the market"] = headlines(whole.rename_axis("facility_id").reset_index())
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


def places(accounts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """How wrong one site's figures are when it reports both totals, but not where it is."""
    out = {}
    for k in ("India", "US"):
        s = R.site_table(accounts[k])[0]
        t = R.without_place(s, {"country": pd.Series("x", index=s.index), "state": s["state"], "town": s["city"]})
        out |= {f"{k}, {c}": t[c] for c in t}
    return pd.DataFrame(out).rename_axis("what is known of its place").reset_index()


def eu_size_check() -> pd.DataFrame:
    """The EU's own reports as an outside check: how much of the reported power sits in sites of 2 MW or more."""
    known, big = sum(n for *_, n in EU_CLASSES), sum(n for *_, n in EU_CLASSES[3:])
    least, most = (sum(c[i] * c[2] for c in EU_CLASSES[:3]) for i in (1, 0))
    mw = eu_reports()["reported_it_mw"].sum()
    return pd.DataFrame([{"limit_mw": 2, "sites": big, "share_of_sites": big / known, "power_at_least": 1 - least / mw, "power_at_most": 1 - most / mw}])


def report_variants(results: list[dict]) -> pd.DataFrame:
    want = {"ratios, carbon": ("carbon", "silent", "ratios"), "both totals, carbon": ("carbon", "silent", "both totals"),
            "ratios, scarce water": ("scarce water", "silent", "ratios"),
            "electricity, scarce water": ("scarce water", "silent", "electricity"),
            "both totals, scarce water": ("scarce water", "silent", "both totals"),
            "both totals and supplying plants": ("scarce water", "supplying plants", "both totals"),
            "both totals and grid settled": ("scarce water", "reservoir rule", "both totals")}
    return pd.DataFrame([{"changed": name} | {k: float(x["left"][v]) for k, v in want.items()} for name, x in zip(VARIANTS, results)])


def use_known(results: list[dict]) -> pd.DataFrame:
    """How much ratios and totals leave when the use level is known better and better (each case against its own start)."""
    keys = [(region, width) for region in ("India", "US") for width in USE_KNOWN]
    return pd.DataFrame([{"region": region, "use level known to lie at": width} | {k: float(x["left"][v]) for k, v in LEFT.items()}
                         for (region, width), x in zip(keys, results)])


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
        if name not in ("01b_burden_by_site", "08o_monthly_plan_by_site"):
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
    with ProcessPoolExecutor(max_workers=5, max_tasks_per_child=1) as pool:
        *first, silent, us_silent = pool.map(_run, [*(("account", r) for r in REGIONS), ("account_under", NO_REPORTS), ("account_under", NO_REPORTS, "US")])
    accounts = dict(zip(REGIONS, first))
    india = accounts["India"]
    grids = R.india_readings(india)
    jobs = {"tests": [("reporting", "India", silent), ("reporting", "US", us_silent)],
            "build": [("where_to_build", silent)],
            "moving": [("moving_load", india, "India"), ("moving_load", accounts["US"], "US")],
            "eu": [("between_countries", accounts["EU"])],
            "must": [("what_must_be_known", silent, "India"), ("what_must_be_known", us_silent, "US")],
            "check": [("check",), ("measured",)],
            "towers": [("account_under", DATA_CHOICES["cooling towers at every site"])],
            "headlines": [("headline_variants", india, grids)],
            "hold": [("do_the_findings_hold", "India", india, silent), ("do_the_findings_hold", "US", accounts["US"], us_silent)],
            "choices": [("data_choice", c) for c in DATA_CHOICES.values()],
            "us_choices": [("data_choice", c, "US") for c in US_CHOICES.values()],
            "variants": [("reporting", "India", silent, *v, False) for v in VARIANTS.values()],
            "use": [("reporting", region, x, {_USE: {"default": 0.33, "band": band}}, 0.05, None, None, False)
                    for region, x in (("India", silent), ("US", us_silent)) for band in USE_KNOWN.values()]}
    with ProcessPoolExecutor(max_workers=6, max_tasks_per_child=1) as pool:
        flat = iter(pool.map(_run, [j for group in jobs.values() for j in group]))
        done = {name: [next(flat) for _ in group] for name, group in jobs.items()}
    in_, us = done["tests"]
    choices, us_choices = (pd.DataFrame([h for h, *_ in done[k]], index=list(names)) for k, names in (("choices", DATA_CHOICES), ("us_choices", US_CHOICES)))
    regions = lambda part, *of: pd.concat([x[part] for k in of or ("moving",) for x in done[k]])
    leading = lambda t, *names: t.set_index([*names]).reset_index()                       # these columns first
    hold = [do_the_rules_hold(m, w, [r for _, r, _ in done[k]]).assign(region=region)
            for region, m, w, k in zip(("India", "US"), done["moving"], done["must"], ("choices", "us_choices"))]
    held = [t.assign(**{f"other data choices, {which}": of([x for *_, x in done[k]], axis=0) for which, of in (("lowest", np.min), ("highest", np.max))}, region=region)
            for region, t, k in zip(("India", "US"), done["hold"], ("choices", "us_choices"))]

    right = pd.concat({"India": in_["sites"], "US": us["sites"]}, names=["region"])
    right.columns = [f"{what}, {side}" for side, what in right.columns]
    tables = {
        "01_burden_by_state": burden(india, "state"),
        "01b_burden_by_site": burden(india, ["facility_id", "operator", "city", "state"]),
        "02_our_estimates_against_reports": done["check"][0],
        "02b_measured_ratios": done["check"][1],
        "02c_carbon_against_reports": carbon_check(india),
        "03_three_regions": three_regions(accounts),
        "04_what_each_number_reveals_india": reveals(in_),
        "04b_what_each_number_reveals_us": reveals(us),
        "04c_one_site_as_an_example": in_["example"],
        "05_size_limits": sizes(accounts),
        "05b_eu_size_check": eu_size_check(),
        "06_site_company_state_country": pd.DataFrame({"India": in_["totals"], "US": us["totals"], "India, a company's sites alike": in_["totals, alike"],
                                                        "US, a company's sites alike": us["totals, alike"]}).rename_axis("published").reset_index(),
        "06b_does_the_place_matter": places(accounts),
        "07_states_by_grid_reading": states_by_reading(india, grids).sort_values("regional grid", ascending=False).reset_index(),
        "08_right_sites_first": right.reset_index(),
        "08b_where_to_build": done["build"][0],
        "08c_cooling_or_power": cooling_or_power(india, grids, {"cooling towers at every site": done["towers"][0]}),
        "08d_what_to_fix_at_a_site": pd.concat({"India": in_["fix"], "US": us["fix"]}, names=["region", "report"]).reset_index(),
        "08e_moving_load": regions("main", "moving", "eu"),
        "08f_moving_load_by_month": regions("months"),
        "08g_moving_load_other_assumptions": leading(regions("other"), "region", "changed"),
        "08h_what_must_be_known_to_move_load": leading(regions("must", "must"), "region", "who shares", "a planner knows"),
        "08i_rules_compared": leading(regions("rules", "moving", "eu"), "region", "a rule that looks at"),
        "08j_do_the_rules_hold": leading(pd.concat(hold), "region", "a rule that looks at", "burden"),
        "08k_weights_of_water_and_carbon": regions("weights"),
        "08l_against_the_usual_measures": leading(regions("usual"), "region", "measure"),
        "08m_which_states_carry_more": leading(regions("states"), "region", "state"),
        "08n_where_the_computing_goes": leading(regions("goes", "moving", "eu"), "region", "who"),
        "08o_monthly_plan_by_site": regions("plan", "moving", "eu"),
        "09_laws_india": in_["laws"],
        "09b_laws_us": us["laws"],
        "10_robustness_headlines": done["headlines"][0].rename_axis("changed").reset_index(),
        "10b_robustness_reports": report_variants(done["variants"]),
        "10f_how_well_must_the_use_level_be_known": use_known(done["use"]),
        "10c_data_choices": choices.rename_axis("changed").reset_index(),
        "10d_data_choices_us": us_choices.rename_axis("changed").reset_index(),
        "10g_do_the_findings_hold": leading(pd.concat(held).reset_index(), "region", "finding"),
        "10e_if_contracts_count": R.if_contracts_count(R.ranges(region="India"), settings.params()["grid"]["contract_share_band"]).reset_index(),
    }
    write(tables, accounts)
    print(f"wrote {len(tables)} tables to {OUT}")


if __name__ == "__main__":
    main()
