"""L0 — CEA CO2 Baseline Database (V22): what India's own power stations emit.

Two products:
  fuel_factors    t CO2 per MWh sent out, by fuel, regional grid and month, from every station's yearly emissions
                  and net generation (sheet Data). They replace the world-average 820 g/kWh that Ember and
                  Electricity Maps use for coal: India's coal stations emit about 980 g per kWh sent out.
  india_grid_ef   the official national average incl. renewables and captive plants (sheet Results), the check:
                  the account's national average has to come out near it.
CEA's years are fiscal (April to March): January to March of a calendar year belong to the year before.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from dcfootprint.io.facilities import _repo_root

_EF_SUBSTR = "Grid Emission Rate (Incl"   # Weighted Average Grid Emission Rate (Incl. RES,Captive)
_HDR_SUBSTR = "Emission Factors (tCO2/MWh)"


def _row_containing(r: pd.DataFrame, substr: str) -> int:
    hits = r.index[r.apply(lambda row: row.astype(str).str.contains(substr, regex=False).any(), axis=1)]
    if len(hits) == 0:
        raise ValueError(f"CEA Results: no row contains {substr!r}")
    return int(hits[0])


_FUEL = {"COAL": "Coal", "LIGN": "Coal", "GAS": "Gas"}
_STATE = {"CHATTISGARH": "Chhattisgarh", "HIMACHAL": "Himachal Pradesh", "ORISSA": "Odisha", "ARUNACHAL": "Arunachal Pradesh",
          "JAMMU & KASHMIR": "Jammu and Kashmir", "ANDAMAN & NICOBAR": "Andaman and Nicobar"}


def fiscal_year(year: int, month: int) -> str:
    y = year if month >= 4 else year - 1
    return f"{y}-{(y + 1) % 100:02d}"


@lru_cache(maxsize=2)
def _stations() -> pd.DataFrame:
    """One row per station (not per unit): fuel, regional grid, and per fiscal year net MWh and t CO2."""
    from dcfootprint.io.electricitymaps import STATE_TO_EM
    d = pd.read_excel(_repo_root() / "data" / "cea" / "CEA_Database_V22.xlsx", sheet_name="Data")
    d.columns = [" ".join(str(c).split()) for c in d.columns]
    d = d[pd.to_numeric(d["UNIT_NO"], errors="coerce").eq(0)]
    kind = d["TYPE"].astype(str).str.strip().str.upper()
    name = d["STATE"].astype(str).str.strip().str.upper()
    out = pd.DataFrame({"fuel": np.where(kind.eq("THERMAL"), d["FUEL 1"].map(_FUEL).fillna("Other Fossil"), kind.str.title()),
                        "grid": name.map(lambda s: _STATE.get(s, s.title().replace(" And ", " and "))).map(STATE_TO_EM)})
    for c in d.columns:
        if "Net Generation" in c:
            out[f"mwh {c[:7]}"] = pd.to_numeric(d[c], errors="coerce").fillna(0.0).to_numpy() * 1000.0
        elif "Absolute" in c:
            out[f"t {c[:7]}"] = pd.to_numeric(d[c], errors="coerce").fillna(0.0).to_numpy()
    return out


def fuel_factors(year: int) -> pd.DataFrame:
    """[grid, month, fuel, t_per_mwh] for coal (with lignite) and gas, in each regional grid and for 'India'.
    A grid without stations of a fuel takes the national value. Every other fuel burns no fossil carbon: 0."""
    s, rows = _stations(), []
    for month in range(1, 13):
        mwh, tons = f"mwh {fiscal_year(year, month)}", f"t {fiscal_year(year, month)}"
        for fuel in ("Coal", "Gas"):
            g = s[s["fuel"].eq(fuel)]
            by = g.groupby("grid")[[mwh, tons]].sum()
            nation = g[tons].sum() / g[mwh].sum()
            for grid in [*sorted(set(s["grid"].dropna())), "India"]:
                ok = grid in by.index and by.loc[grid, mwh] > 0
                rows.append((grid, month, fuel, by.loc[grid, tons] / by.loc[grid, mwh] if ok else nation))
    return pd.DataFrame(rows, columns=["grid", "month", "fuel", "t_per_mwh"])


def official_average(year: int) -> float:
    """The official national average for a calendar year (t per MWh incl. renewables), months weighted equally."""
    every = india_grid_ef()["all_years"]
    return float(np.mean([every[fiscal_year(year, m)] for m in range(1, 13)]))


def india_grid_ef(path: str | Path | None = None) -> dict:
    """{'ef_tco2_per_mwh', 'fy', 'all_years'} — national grid EF (incl. RES), latest FY.
    Label-anchored parse (not row-hardcoded), so it survives sheet edits."""
    path = Path(path) if path else _repo_root() / "data" / "cea" / "CEA_Database_V22.xlsx"
    r = pd.read_excel(path, sheet_name="Results", header=None)
    hdr_row, ef_row = _row_containing(r, _HDR_SUBSTR), _row_containing(r, _EF_SUBSTR)
    years, vals = r.loc[hdr_row], r.loc[ef_row]
    year_cols = [c for c in r.columns
                 if isinstance(years[c], str) and "-" in years[c] and years[c][:4].isdigit()]
    series = {years[c]: float(vals[c]) for c in year_cols if pd.notna(vals[c])}
    latest_fy = max(series)
    return {"ef_tco2_per_mwh": series[latest_fy], "fy": latest_fy, "all_years": series}


if __name__ == "__main__":
    ef = india_grid_ef()
    print(f"India grid EF (CEA V22, incl. RES): {ef['ef_tco2_per_mwh']:.4f} tCO2/MWh  (FY {ef['fy']})")
    print("all years:", {k: round(v, 3) for k, v in ef["all_years"].items()})
