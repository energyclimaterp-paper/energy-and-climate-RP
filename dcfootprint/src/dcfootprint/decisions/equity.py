"""L7 / Q2 extension — C7 groundwater-equity overlay (distributional diagnostic).

Overlays each India facility's on-site scarcity-weighted water on the CGWB groundwater stage of
extraction of the assessment unit it sits in, to show how much of the burden lands on already
over-exploited aquifers. Diagnostic, never prescriptive. Standalone from the committed account.

Placing a facility (equity.location_method, geo/locate.py). The placement is never finer than the geocode:
  district            a facility with a SITE geocode (geocode_method in equity.point_geocodes, i.e. researched
                      coordinates) is placed by its point: the GADM district it falls in
  district_name       a facility known only to its city (a city-centroid geocode, or no coordinates) is
                      placed by its city: the district(s) the city lies in (locate.city_districts). A city
                      spanning several districts (Mumbai: Mumbai City + Mumbai Suburb, as CGWB assesses it)
                      takes CGWB's own aggregate over them, total extraction / extractable resource
  state               otherwise (no district table for the state, or a district that does not match), the
                      state's stage. Delhi is assessed as a whole (CGWB's Delhi figure is the NCT's).
District names pass through the place-name crosswalk (renames, spelling variants) and match a CGWB
district of the facility's state exactly, or by a fuzzy match at equity.fuzzy_min_ratio or above (gw_match
records which). Every CGWB district table on disk is used (data/cgwb/<State>_Groundwater_Availability_
Utiliz*.csv); the national table gives the state stages. Nothing here is specific to this study's facilities.

CGWB "Stage of GW extraction (%)": >100 = over-exploited (drawing beyond recharge),
90-100 critical, 70-90 semi-critical, <70 safe (CGWB/CGWA categories).

Caveats (state them with the result): the stage is ANNUAL (no dry-season figure); a district is a coarse
unit; and the overlay places a facility OVER a stressed aquifer — it does not show that the facility
DRAWS from it (many datacenters use municipal or tanker water).
"""
from __future__ import annotations

import difflib
import glob
import os

import numpy as np
import pandas as pd

from dcfootprint.geo.locate import canonical_names, city_districts, norm_name
from dcfootprint.io.facilities import _repo_root

_norm = norm_name        # kept for callers that import the old name


def categorise(stage: float) -> str:
    if pd.isna(stage):
        return "unknown"
    if stage > 100:
        return "over-exploited"
    if stage >= 90:
        return "critical"
    if stage >= 70:
        return "semi-critical"
    return "safe"


def _column(t: pd.DataFrame, key: str):
    """The numeric column of `t` whose name contains `key` (case-insensitive), else NaN."""
    col = next((c for c in t.columns if key in c.lower()), None)
    return pd.to_numeric(t[col], errors="coerce") if col else np.nan


def load_cgwb_stage() -> tuple[pd.DataFrame, dict]:
    """(units, state_map). units = [state_norm, district_norm, district, stage_pct, extraction, resource],
    one row per CGWB district from every district table on disk (extraction = total annual extraction,
    resource = annual extractable resource, both ham: what CGWB aggregates a stage from); state_map =
    {state_norm: stage %} from the national table. A missing national table raises FileNotFoundError
    (the caller degrades)."""
    root = _repo_root() / "data" / "cgwb"
    state = pd.read_csv(root / "India_Groundwater_Availability_Utilization_and_E.csv")
    ss = next(c for c in state.columns if "Stage of GW" in c)
    sn = next(c for c in state.columns if "State" in c)
    state_map = {k: v for k, v in zip(norm_name(state[sn]), pd.to_numeric(state[ss], errors="coerce")) if k}
    frames = []
    for f in sorted(glob.glob(str(root / "*_Groundwater_Availability_Utiliz*.csv"))):
        b = os.path.basename(f)
        if b.startswith(("India_", "Major_Cities_")):
            continue
        st = b.split("_Groundwater")[0].replace("_", " ")
        t = pd.read_csv(f)
        sc = next(c for c in t.columns if "Stage of GW" in c)
        dn = next(c for c in t.columns if "District" in c)
        frames.append(pd.DataFrame({"state_norm": norm_name(pd.Series([st])).iloc[0],
                                    "district": t[dn].astype(str),
                                    "stage_pct": pd.to_numeric(t[sc], errors="coerce"),
                                    "extraction": _column(t, "total annual extraction"),
                                    "resource": _column(t, "annual extractable")}))
    cols = ["state_norm", "district_norm", "district", "stage_pct", "extraction", "resource"]
    if not frames:
        return pd.DataFrame(columns=cols), state_map
    units = pd.concat(frames, ignore_index=True)
    units["district_norm"] = norm_name(units["district"])
    units = units[units["district_norm"].ne("") & ~units["district_norm"].str.startswith("total")]
    return units[cols].reset_index(drop=True), state_map


def _match_row(state_norm: str, name: str, by_state: dict, min_ratio: float) -> tuple[pd.Series | None, str]:
    """(CGWB unit row, how) for `name` among the CGWB districts of the state: exact, else the best fuzzy
    match at min_ratio or above. how = 'exact' | 'fuzzy:<ratio>'; (None, '') when nothing matches."""
    u = by_state.get(state_norm)
    if u is None or not name:
        return None, ""
    hit = u[u["district_norm"] == name]
    if len(hit):
        return hit.iloc[0], "exact"
    best = difflib.get_close_matches(name, u["district_norm"].tolist(), n=1, cutoff=min_ratio)
    if best:
        return (u[u["district_norm"] == best[0]].iloc[0],
                f"fuzzy:{difflib.SequenceMatcher(None, name, best[0]).ratio():.2f}")
    return None, ""


def _place(state_norm: str, names: tuple[str, ...], by_state: dict, min_ratio: float) -> tuple[float, str, str]:
    """(stage %, unit, how) of a facility in the CGWB district(s) `names`. One district: its stage. Several
    (a city spanning districts): CGWB's aggregate, total extraction / extractable resource over them. Every
    district must match (and carry volumes, for an aggregate); otherwise (NaN, '', '') and the caller falls
    back to the state."""
    hits = [_match_row(state_norm, n, by_state, min_ratio) for n in names]
    if not hits or any(r is None for r, _ in hits):
        return np.nan, "", ""
    rows = pd.DataFrame([r for r, _ in hits]).drop_duplicates("district")
    how = "+".join(h for _, h in hits)
    if len(rows) == 1:
        return float(rows["stage_pct"].iloc[0]), str(rows["district"].iloc[0]), how
    vol = rows.reindex(columns=["extraction", "resource"]).astype(float)
    if vol.isna().any().any() or vol["resource"].sum() <= 0:
        return np.nan, "", ""
    return float(vol["extraction"].sum() / vol["resource"].sum() * 100), " + ".join(rows["district"]), how


def _point_districts(frame: pd.DataFrame, point_geocodes: set[str]) -> pd.Series:
    """The GADM district each row's facility sits in, for rows whose point is a site geocode
    (geocode_method in `point_geocodes`; a frame's own coordinates without a geocode_method count as one);
    NaN for every other row. Coordinates come from the frame, else from the India facility spine."""
    from dcfootprint.geo import locate
    from dcfootprint.settings import params
    none = pd.Series(np.nan, index=frame.index, dtype=object)
    if not (_repo_root() / params()["grid"]["gadm_path"]).exists():
        print("[equity] GADM districts not on disk; placing facilities by name")
        return none
    located = locate.attach_coordinates(frame, region="India")
    if not {"latitude", "longitude"} <= set(located.columns):
        return none
    located = located.set_axis(frame.index)                 # a left merge on a unique key keeps row order
    if "geocode_method" in located.columns:
        gm = located["geocode_method"]
        site = gm.isna() | gm.astype(str).isin(point_geocodes)
        located = located.assign(latitude=located["latitude"].where(site),
                                 longitude=located["longitude"].where(site))
    return locate.gadm_district(located)["gadm_district"]


def attach_gw_stage(df: pd.DataFrame) -> pd.DataFrame:
    """Add gw_stage_pct / gw_stage_source / gw_unit / gw_match / gw_category to each row (India only),
    placing it as described in the module docstring. Shared with the Q2 scorecard. Without the CGWB files
    (data/cgwb/ is not in git) the columns are added empty (category "unknown") and a message is printed,
    so Q2 still runs."""
    try:
        units, state_map = load_cgwb_stage()
    except FileNotFoundError as exc:
        print(f"[equity] CGWB files not found ({exc.filename}); groundwater columns left empty")
        return df.assign(gw_stage_pct=np.nan, gw_stage_source="", gw_unit="", gw_match="", gw_category="unknown")
    from dcfootprint.settings import params
    cfg = params().get("equity", {})
    min_ratio = float(cfg.get("fuzzy_min_ratio", 0.85))
    point_geocodes = set(cfg.get("point_geocodes", ["site_address", "site_campus", "site_locality"]))
    out = df.copy()
    state = out["state"] if "state" in out.columns else pd.Series("", index=out.index)
    city = out["city"] if "city" in out.columns else pd.Series("", index=out.index)
    snorm = norm_name(state)
    gadm = (_point_districts(out, point_geocodes) if cfg.get("location_method", "district_polygon") == "district_polygon"
            else pd.Series(np.nan, index=out.index, dtype=object))
    by_point = gadm.notna()
    point_names = canonical_names(gadm.astype("string").fillna(""), state)
    city_names = city_districts(city.astype("string").fillna(""), state)
    by_state = {s: g for s, g in units.groupby("state_norm")}

    rows = []
    for i in out.index:
        names = (point_names[i],) if by_point[i] else city_names[i]
        stage, unit, how = _place(snorm[i], names, by_state, min_ratio)
        if pd.notna(stage):
            rows.append((stage, "district" if by_point[i] else "district_name", unit, how))
            continue
        sv = state_map.get(snorm[i], np.nan)
        rows.append((sv, "state", str(state[i]), "state") if pd.notna(sv) else (np.nan, "", "", ""))
    out["gw_stage_pct"] = [r[0] for r in rows]
    out["gw_stage_source"] = [r[1] for r in rows]
    out["gw_unit"] = [r[2] for r in rows]
    out["gw_match"] = [r[3] for r in rows]
    out["gw_category"] = out["gw_stage_pct"].map(categorise)
    return out


def _category_shares(ann: pd.DataFrame, col: str, prefix: str) -> dict:
    tot = ann[col].sum()
    by_cat = ann.groupby("gw_category")[col].sum()
    oe, cr = by_cat.get("over-exploited", 0), by_cat.get("critical", 0)
    pct = lambda v: round(100 * v / tot, 1) if tot else 0
    return {f"pct_{prefix}_over_exploited": pct(oe),
            f"pct_{prefix}_critical_or_worse": pct(oe + cr),
            f"pct_{prefix}_semicritical_or_worse": pct(sum(by_cat.get(c, 0) for c in ("over-exploited", "critical", "semi-critical"))),
            f"{prefix}_by_category_m3eq_yr": {k: round(float(v), 0) for k, v in by_cat.sort_values(ascending=False).items()}}


def equity_overlay(account: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Facility burden x local groundwater stage.

    The aquifer claim uses ON-SITE (scope-1) scarcity-weighted water only: that is the only water a
    facility draws locally. Power-plant (scope-2) water is drawn in the generation basins, so counting
    it against the facility's own aquifer (the round-5 headline, 63% over-exploited) mixes places;
    the total-burden shares are kept as `pct_burden_*` for comparison."""
    agg = {"scarcity_m3eq_yr": ("water_scarcity_l_eq", lambda s: s.sum() / 1000.0)}
    has_onsite = "water_scarcity_onsite_l_eq" in account.columns
    if has_onsite:
        agg["scarcity_onsite_m3eq_yr"] = ("water_scarcity_onsite_l_eq", lambda s: s.sum() / 1000.0)
    keys = [k for k in ("facility_id", "operator", "city", "state") if k in account.columns]
    ann = account.groupby(keys, as_index=False).agg(**agg)
    ann = attach_gw_stage(ann)

    summary = {"total_scarcity_m3eq_yr": round(float(ann["scarcity_m3eq_yr"].sum()), 0),
               "coverage": ann["gw_stage_source"].value_counts().to_dict()}
    if has_onsite:
        summary["total_scarcity_onsite_m3eq_yr"] = round(float(ann["scarcity_onsite_m3eq_yr"].sum()), 0)
        summary |= _category_shares(ann, "scarcity_onsite_m3eq_yr", "onsite")
    s = _category_shares(ann, "scarcity_m3eq_yr", "burden")
    summary |= {k: v for k, v in s.items() if k.startswith("pct_")}
    summary["scarcity_by_category_m3eq_yr"] = s["burden_by_category_m3eq_yr"]
    return ann.sort_values("scarcity_m3eq_yr", ascending=False).reset_index(drop=True), summary


if __name__ == "__main__":
    root = _repo_root()
    acct = None
    for p in [root / "dcfootprint" / "results" / "round5_final" / "outputs" / "account_facility_month.parquet",
              root / "dcfootprint" / "outputs" / "account_facility_month.parquet"]:
        if p.exists():
            acct = pd.read_parquet(p); break
    df, s = equity_overlay(acct)
    out = root / "dcfootprint" / "results" / "q2_equity_groundwater.csv"
    df.to_csv(out, index=False)
    print("GROUNDWATER-EQUITY OVERLAY (C7):")
    for k, v in s.items():
        print(f"  {k}: {v}")
    print("\ntop 10 facilities by burden x local groundwater stress:")
    print(df.head(10)[["operator", "city", "state", "scarcity_m3eq_yr", "gw_stage_pct", "gw_stage_source",
                       "gw_unit", "gw_match", "gw_category"]].to_string(index=False))
    print(f"\nwrote {out}")
