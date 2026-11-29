"""Validation — diagnostics reported with an account (they describe it; they do not correct it).

scarcity_cap_diagnostics
    AWARE 2.0 caps its characterisation factor at 100: the maximum scarcity, also used for basins whose
    demand exceeds availability, where the factor is undefined. The account multiplies the capped value
    as given (methodology eq. 6). This reports how much of the scarcity-weighted water rests on capped
    basin-months, so a reader knows how far a headline depends on the cap:
      scope 1  exact, from the account's own facility-basin factor (column `cf`)
      scope 2  the zone-month generation-basin intensity is recomputed with capped basin-months removed,
               through the same functions that built the account (geo/generation_basins.py); the share
               of scope-2 scarcity-weighted water that disappears is the capped share. Needs the grid
               tables of an Ember/GEM region (India, EU); the US scope-2 path (io/us_grid.py) is not
               covered here.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from dcfootprint.settings import params as _cfg_params


def _cap(cap: float | None) -> float:
    return float(_cfg_params().get("scarcity", {}).get("cap", 100)) if cap is None else float(cap)


def scope2_sewif_without_cap(grid: dict, region: str, cap: float | None = None) -> pd.DataFrame:
    """[zone_id, month, sewif_l_eq_per_mwh, sewif_nocap_l_eq_per_mwh]: the scope-2 scarcity intensity as
    the account computes it, and the same with every capped basin-month's factor set to zero."""
    from dcfootprint.geo import generation_basins as gb
    from dcfootprint.settings import ewif_coefficients
    P = _cfg_params()
    cap = _cap(cap)
    zone, t2f = P["grid"]["zone"], P["grid"]["gem_type_to_fuel"]
    ewif = ewif_coefficients(region, P)
    cf = grid["basin_cf"]
    cf0 = cf.assign(cf=np.where(cf["cf"] >= cap, 0.0, cf["cf"]))
    full = gb.zone_month_grid_water(grid["shares"], gb.fuel_basin_cf(grid["plants"], cf, t2f, zone), ewif, zone)
    nocap = gb.zone_month_grid_water(grid["shares"], gb.fuel_basin_cf(grid["plants"], cf0, t2f, zone), ewif, zone)
    return (full[["zone_id", "month", "sewif_l_eq_per_mwh"]]
            .merge(nocap[["zone_id", "month", "sewif_l_eq_per_mwh"]].rename(
                columns={"sewif_l_eq_per_mwh": "sewif_nocap_l_eq_per_mwh"}), on=["zone_id", "month"]))


def scarcity_cap_diagnostics(account: pd.DataFrame, cap: float | None = None, grid: dict | None = None) -> dict:
    """How much of the account's scarcity-weighted water rests on AWARE-capped basin-months.
    `grid` = account/build.grid_tables(...) for the account's region to add the scope-2 share."""
    cap = _cap(cap)
    at = (account["cf"] >= cap).to_numpy()
    s1 = account["water_scarcity_onsite_l_eq"].to_numpy(float)
    s2 = account["water_scarcity_grid_l_eq"].to_numpy(float)
    tot = s1.sum() + s2.sum()
    out = {"cap": cap,
           "facility_months": int(len(account)),
           "facility_months_at_cap": int(at.sum()),
           "share_facility_months_at_cap": round(float(at.mean()), 3) if len(account) else 0.0,
           "facilities_with_a_capped_month": int(account.loc[at, "facility_id"].nunique()),
           "share_onsite_scarcity_at_cap": round(float(s1[at].sum() / s1.sum()), 3) if s1.sum() else 0.0,
           "share_total_scarcity_from_capped_onsite": round(float(s1[at].sum() / tot), 3) if tot else 0.0}
    if grid is not None:
        region = str(account["region"].iloc[0])
        sw = scope2_sewif_without_cap(grid, region, cap)
        m = account[["zone_id", "month", "e_grid_mwh"]].astype({"zone_id": str}).merge(
            sw.astype({"zone_id": str}), on=["zone_id", "month"], how="left")
        full = float((m["e_grid_mwh"] * m["sewif_l_eq_per_mwh"]).sum())
        capped = full - float((m["e_grid_mwh"] * m["sewif_nocap_l_eq_per_mwh"]).sum())
        out["share_grid_scarcity_from_capped_generation_basins"] = round(capped / full, 3) if full else 0.0
        out["share_total_scarcity_resting_on_the_cap"] = (
            round(float((s1[at].sum() + capped * s2.sum() / full) / tot), 3) if (tot and full) else 0.0)
    return out
