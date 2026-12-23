"""L2 — carbon = electricity x carbon per kWh of the grid that supplies the site, by month.
India: the regional grid's fuel mix x what India's own stations emit (account/build.measured_ci, io/cea.py).
US: the plants of the eGRID region (io/us_grid.py). EU: Ember's country values (io/ember.py).
Counted at the site's meter, as scope 2 does: power lost in the wires is left out, and so is renewable power bought by
contract (docs/methodology.md, "What the account leaves out").
"""
from __future__ import annotations

import pandas as pd


def carbon_account(energy_df: pd.DataFrame, ci_zone_month: pd.DataFrame) -> pd.DataFrame:
    """Add ci_gco2_per_kwh + carbon_tco2. `energy_df` needs zone_id + month;
    `ci_zone_month` is [zone_id, month, ci_gco2_per_kwh, ci_source] (account/build.grid_tables, io/us_grid.py).
    gCO2/kWh == kgCO2/MWh, so tCO2 = MWh * ci / 1000."""
    df = energy_df.merge(ci_zone_month, on=["zone_id", "month"], how="left", validate="many_to_one")
    if df["ci_gco2_per_kwh"].isna().any():
        bad = sorted(df.loc[df["ci_gco2_per_kwh"].isna(), "zone_id"].astype(str).unique())
        raise KeyError(f"no grid CI for zone(s) {bad}; add an alias or fall back to grid.zone: national")
    df["carbon_tco2"] = df["e_grid_mwh"] * df["ci_gco2_per_kwh"] / 1000.0
    return df
