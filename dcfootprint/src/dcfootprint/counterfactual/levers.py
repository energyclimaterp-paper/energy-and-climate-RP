"""L7 levers — counterfactual policy levers (architecture v2 L7 "ranked levers").

(Named "counterfactual" in the package; it is NOT architecture L4, which is spatial
coupling — see geo/incidence.py.)

Each lever is a *parameter transform* on the present account; we recompute the affected
carbon/water and report the delta vs baseline. Deterministic scenario arithmetic — NOT
workload routing. "Which lever pays" is ranked by the primary metric: scarcity-weighted
water saved per year. Scope matters: a scope-1 saving is weighted by the facility-basin
CF, a scope-2 saving by the generation-basin CF (cf_grid_eff).

Levers (parameters from config/parameters.yaml):
  coastal_seawater_siting : WUE -> ~0.1 for coastal facilities (scope-1 only); "coastal" by
                            levers.coastal_seawater_siting.method (coastal_mask)
  zero_liquid_discharge   : W_onsite -> W_onsite*(1 - f_zld), f_zld = blowdown_recovery / cycles
                            (zld_saving_fraction; ~18%). ZLD reuses blowdown, never evaporation,
                            and cannot touch power-plant water (scope-1 only)
  efficiency_standard     : PUE<=1.3 (carbon + scope-2 water down) & WUE<=0.7 (scope-1 down); a facility
                            moved to the WUE cap (dry/air cooling) pays dry_cooling_pue_penalty on PUE
  mandatory_disclosure    : transparency lever — reveals the currently-unreported footprint
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params as _cfg_params


def coastal_mask(a: pd.DataFrame, cfg: dict) -> np.ndarray:
    """Rows whose facility can use seawater cooling, by cfg['method']:
      coastline_distance  the facility's coordinates lie within cfg['max_coast_km'] of the coastline in
                          cfg['coastline_path'] (any facility list, any region)
      place_list          its city is in cfg['places'] (the round-7 rule; specific to one list)"""
    method = cfg.get("method", "place_list")
    if method == "coastline_distance":
        from dcfootprint.geo.locate import attach_coordinates, coast_distance_km
        fac = attach_coordinates(a[["facility_id"] + [c for c in ("region", "latitude", "longitude") if c in a.columns]]
                                 .drop_duplicates("facility_id"))
        if not {"latitude", "longitude"} <= set(fac.columns):
            raise ValueError("coastal_seawater_siting.method = coastline_distance needs facility coordinates "
                             "(a region with a facility spine, or latitude/longitude columns)")
        km = coast_distance_km(fac["latitude"], fac["longitude"], cfg["coastline_path"])
        near = dict(zip(fac["facility_id"], np.nan_to_num(km, nan=np.inf) <= float(cfg["max_coast_km"])))
        return a["facility_id"].map(near).fillna(False).to_numpy(bool)
    from dcfootprint.geo.locate import norm_name
    places = set(norm_name(pd.Series([str(p) for p in cfg.get("places", [])])))
    return norm_name(a["city"]).isin(places).to_numpy()


def zld_saving_fraction(params: dict | None = None, cycles: float | None = None,
                        recovery: float | None = None) -> float:
    """Share of on-site make-up water that zero liquid discharge saves.

    Cooling-tower mass balance (drift neglected): make-up M = E + B, blowdown B = E / (N - 1) at N
    cycles of concentration, so B / M = 1 / N. ZLD reuses a fraction `recovery` of the blowdown and
    leaves evaporation E untouched: saving = recovery / N. Shared by the lever and by the legal ZLD
    mandates (policy/gap.region_effects), so the two cannot disagree."""
    z = {} if cycles is not None and recovery is not None else (params or _cfg_params())["levers"]["zero_liquid_discharge"]
    n = float(z["cycles_of_concentration"] if cycles is None else cycles)
    r = float(z["blowdown_recovery"] if recovery is None else recovery)
    if n <= 1:
        raise ValueError("cycles of concentration must exceed 1")
    return r / n


def _load_account() -> pd.DataFrame:
    p = _repo_root() / "dcfootprint" / "outputs" / "account_facility_month.parquet"
    if p.exists():
        return pd.read_parquet(p)
    from dcfootprint.account import build
    return build.facility_month_account()


def _backout(acct: pd.DataFrame) -> pd.DataFrame:
    """Recover per-row PUE, WUE, EWIF, CI from the account so levers need no re-load."""
    df = acct.copy()
    df["pue"] = df["e_grid_mwh"] / df["e_it_mwh"]
    df["wue_l_per_kwh"] = df["water_onsite_l"] / (df["e_it_mwh"] * 1000.0)
    df["ewif_l_per_mwh"] = np.where(df["e_grid_mwh"] > 0, df["water_grid_l"] / df["e_grid_mwh"], 0.0)
    df["ef_tco2_per_mwh"] = np.where(df["e_grid_mwh"] > 0, df["carbon_tco2"] / df["e_grid_mwh"], 0.0)
    return df


def lever_deltas(a: pd.DataFrame, lv: dict) -> dict[str, pd.DataFrame]:
    """Per facility-month savings for each reduction lever:
    {lever: DataFrame[d_onsite_l, d_grid_l, d_carbon_t]} (same index as `a`). Savings are >= 0, except
    the efficiency standard with a dry-cooling PUE penalty, whose grid energy (and so carbon and
    power-plant water) can rise: a negative entry is a cost."""
    zero = np.zeros(len(a))
    out = {}

    cs = lv["coastal_seawater_siting"]
    new_wue = float(cs["new_wue"])
    coastal = coastal_mask(a, cs)
    d = np.where(coastal & (a["wue_l_per_kwh"] > new_wue), (a["wue_l_per_kwh"] - new_wue) * a["e_it_mwh"] * 1000.0, 0.0)
    out["coastal_seawater_siting"] = pd.DataFrame({"d_onsite_l": d, "d_grid_l": zero, "d_carbon_t": zero}, index=a.index)

    z = lv["zero_liquid_discharge"]
    rec = zld_saving_fraction(cycles=z["cycles_of_concentration"], recovery=z["blowdown_recovery"])
    out["zero_liquid_discharge"] = pd.DataFrame(
        {"d_onsite_l": a["water_onsite_l"].values * rec, "d_grid_l": zero, "d_carbon_t": zero}, index=a.index)

    es = lv["efficiency_standard"]
    pue_cap, wue_cap = float(es["pue_cap"]), float(es["wue_cap"])
    penalty = float(es.get("dry_cooling_pue_penalty", 0.0))
    pue, wue, e_it = a["pue"].to_numpy(float), a["wue_l_per_kwh"].to_numpy(float), a["e_it_mwh"].to_numpy(float)
    to_dry = wue > wue_cap                                     # reaching the WUE cap = dry/air cooling
    new_pue = np.minimum(pue, pue_cap) + np.where(to_dry, penalty, 0.0)
    d_egrid = e_it * (pue - new_pue)                           # MWh grid avoided (< 0 = added by dry cooling)
    d_on = np.where(to_dry, (wue - wue_cap) * e_it * 1000.0, 0.0)
    out["efficiency_standard"] = pd.DataFrame(
        {"d_onsite_l": d_on, "d_grid_l": d_egrid * a["ewif_l_per_mwh"].to_numpy(float),
         "d_carbon_t": d_egrid * a["ef_tco2_per_mwh"].to_numpy(float)}, index=a.index)
    return out


def _scarcity(d: pd.DataFrame, a: pd.DataFrame) -> pd.Series:
    """Scarcity-weighted litres-eq saved: scope-1 at the facility basin, scope-2 at the generation basins."""
    return d["d_onsite_l"] * a["cf"] + d["d_grid_l"] * a["cf_grid_eff"]


def rank_lever_savings(account: pd.DataFrame | None = None) -> pd.DataFrame:
    params = _cfg_params()
    lv = params["levers"]
    a = _backout(_load_account() if account is None else account)
    cs = lv["coastal_seawater_siting"]
    n_coastal = int(a.loc[coastal_mask(a, cs), "facility_id"].nunique())
    es = lv["efficiency_standard"]
    share_measured = float(lv.get("mandatory_disclosure", {}).get("baseline_measured_share", 0.30))
    notes = {
        "coastal_seawater_siting": f"WUE->{cs['new_wue']} for coastal facilities (scope-1; coastal by "
                                   f"{cs.get('method', 'place_list')}); {n_coastal} facilities eligible",
        "zero_liquid_discharge": (f"reuse {float(lv['zero_liquid_discharge']['blowdown_recovery']):.0%} of cooling-tower "
                                  f"blowdown at {lv['zero_liquid_discharge']['cycles_of_concentration']} cycles = "
                                  f"{zld_saving_fraction(params):.1%} of ON-SITE (scope-1) make-up water, all facilities; "
                                  "upper bound (blowdown is returned water under a consumptive reading)"),
        "efficiency_standard": f"PUE<={es['pue_cap']}, WUE<={es['wue_cap']} (water+carbon); dry-cooling PUE "
                               f"penalty {float(es.get('dry_cooling_pue_penalty', 0.0)):g} on facilities moved to the WUE cap",
    }
    rows = []
    for name, d in lever_deltas(a, lv).items():
        rows.append({"lever": name, "type": "reduction",
                     "water_phys_saved_m3_yr": float((d["d_onsite_l"] + d["d_grid_l"]).sum() / 1000.0),
                     "water_onsite_saved_m3_yr": float(d["d_onsite_l"].sum() / 1000.0),
                     "water_scarcity_saved_m3eq_yr": float(_scarcity(d, a).sum() / 1000.0),
                     "carbon_saved_tco2_yr": float(d["d_carbon_t"].sum()),
                     "note": notes[name]})

    revealed = float((a["water_phys_l"].sum() / 1000.0) * (1 - share_measured))
    rows.append({"lever": "mandatory_disclosure", "type": "transparency",
                 "water_phys_saved_m3_yr": 0.0, "water_onsite_saved_m3_yr": 0.0,
                 "water_scarcity_saved_m3eq_yr": 0.0, "carbon_saved_tco2_yr": 0.0,
                 "note": f"reveals ~{revealed:,.0f} m3/yr currently unreported (baseline disclosure ~{share_measured:.0%})"})

    out = pd.DataFrame(rows)
    base_scarcity = float(a["water_scarcity_l_eq"].sum() / 1000.0)
    base_carbon = float(a["carbon_tco2"].sum())
    out["pct_of_scarcity_baseline"] = (out["water_scarcity_saved_m3eq_yr"] / base_scarcity * 100).round(1)
    out["pct_of_carbon_baseline"] = (out["carbon_saved_tco2_yr"] / base_carbon * 100).round(1)
    return out.sort_values("water_scarcity_saved_m3eq_yr", ascending=False).reset_index(drop=True)


def facility_lever_savings(account: pd.DataFrame | None = None) -> pd.DataFrame:
    """[facility_id, lever, scarcity_saved_m3eq_yr, carbon_saved_tco2_yr] — per-facility
    savings, used by the Q2 scorecard to recommend the lever that pays most for that facility."""
    params = _cfg_params()
    a = _backout(_load_account() if account is None else account)
    rows = []
    for name, d in lever_deltas(a, params["levers"]).items():
        s = pd.DataFrame({"facility_id": a["facility_id"], "sc": _scarcity(d, a) / 1000.0, "c": d["d_carbon_t"]})
        g = s.groupby("facility_id", as_index=False).agg(scarcity_saved_m3eq_yr=("sc", "sum"), carbon_saved_tco2_yr=("c", "sum"))
        rows.append(g.assign(lever=name))
    return pd.concat(rows, ignore_index=True)


if __name__ == "__main__":
    res = rank_lever_savings()
    resdir = _repo_root() / "dcfootprint" / "results"
    resdir.mkdir(parents=True, exist_ok=True)
    res.to_csv(resdir / "lever_savings.csv", index=False)
    show = res[["lever", "type", "water_scarcity_saved_m3eq_yr", "water_phys_saved_m3_yr",
                "carbon_saved_tco2_yr", "pct_of_scarcity_baseline", "pct_of_carbon_baseline"]]
    print("WHICH LEVER PAYS (ranked by scarcity-weighted water saved):\n")
    print(show.to_string(index=False))
    print("\nnotes:")
    for _, r in res.iterrows():
        print(f"  - {r['lever']}: {r['note']}")
    print(f"\nwrote {resdir/'lever_savings.csv'}")
