"""L0/L1 — US facility spine from Compute Atlas (pinned release v1.34.0, CC BY 4.0).

Kept: facilityType = data_center, status = operational, a cited capacityMw.operational
(235 of 747 operational datacenters in v1.34.0; "capacity is omitted when it cannot be
sourced" — absent means unpublished, not zero, and is counted, never imputed).

Capacity basis (Compute Atlas' schema does not say IT vs facility power). Decided from the
records' own notes (evidence, 2026-09-27):
  * of 28 records whose notes state an explicit IT MW figure, 26 record exactly that figure
    (and in 9 records quoting both, the smaller IT figure was chosen over utility power);
  * records quoting only a utility/total/facility figure record that figure (18 exact).
So each record is classified:
  it            recorded value equals a stated IT figure                    -> IT MW as is
  facility      recorded value equals a stated utility/total/facility figure -> / PUE(type)
  unspecified   neither stated                                               -> treated as IT
                (the dataset's demonstrated preference; the facility reading is the sensitivity)
Two rules of region_config.US on top (23 Dec 2026):
  facility_types    only these types are kept. India's list holds colocation companies only, so the comparison does
                    too; the sizes of the largest cloud and AI campuses are also off by up to four times against
                    Epoch AI's current power.
  site_checks_path  corrections, one row per site, each with its source: drop (no source for the size, a double entry,
                    not running, or a company's own data centre), set (size and basis) or match (the size is right,
                    basis = the kind of power the source names). A building counts once a source says it runs.
State = Compute Atlas' 2-letter state mapped to the Ember name; GADM USA disagreements are
reported (not overridden), as for India's workbook states.
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd

from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params as _cfg_params

_NUM = r"(\d+(?:\.\d+)?)\s*(?:mw|megawatts?)"
_IT = re.compile(_NUM + r"\s*(?:of\s+)?(?:total\s+)?(?:critical\s+)?it\b|(?:critical\s+)?it\s+(?:load|capacity|power)\s+(?:of\s+)?"
                 + _NUM, re.IGNORECASE)
_UTIL = re.compile(_NUM + r"\s*(?:of\s+)?(?:total\s+)?(?:(?:utility|grid|total)\s*(?:power|capacity|feed|service)?|facility\s+(?:power|load|capacity))"
                   r"|(?:utility|total|facility)\s+(?:power|capacity)\s+(?:of\s+)?" + _NUM, re.IGNORECASE)


def _figures(pattern, text: str) -> list[float]:
    return [float(a or b) for a, b in pattern.findall(text or "")]


def classify_basis(recorded: float, notes: str) -> str:
    close = lambda xs: any(np.isclose(recorded, x, rtol=1e-6) for x in xs)
    if close(_figures(_IT, notes)):
        return "it"
    if close(_figures(_UTIL, notes)):
        return "facility"
    return "unspecified"


def load_records() -> pd.DataFrame:
    rc = _cfg_params()["region_config"]["US"]
    recs = json.loads((_repo_root() / rc["compute_atlas_path"]).read_text(encoding="utf-8"))
    return pd.json_normalize(recs)


BUILD_STAGES = frozenset({"proposed", "permitted", "under_construction"})


def _month(date) -> pd.Timestamp:
    """'YYYY-MM[-DD]' -> the first of that month; a bare year -> 1 July (mid-year); else NaT."""
    s = str(date or "").strip()
    try:
        return pd.Timestamp(year=int(s[:4]), month=7, day=1) if len(s) == 4 else pd.Timestamp(s[:7] + "-01")
    except (ValueError, TypeError):
        return pd.NaT


def first_operational(history) -> pd.Timestamp:
    """First month a facility was operational, from a Compute Atlas statusHistory, known only when the history
    records the facility being built: the earliest dated 'operational' entry, provided a proposed / permitted /
    under-construction entry is dated before it. A history of operational entries alone records an expansion,
    an acquisition or the date a listing was seen, not a start, so it gives NaT, as does no history; a facility
    with NaT counts in every month."""
    hs = [h for h in history if isinstance(h, dict)] if isinstance(history, list) else []
    op = [t for h in hs if h.get("status") == "operational" and pd.notna(t := _month(h.get("date")))]
    built = [t for h in hs if h.get("status") in BUILD_STAGES and pd.notna(t := _month(h.get("date")))]
    if not op or not built or min(built) > min(op):
        return pd.NaT
    return min(op)


def load_checks(path: str) -> pd.DataFrame:
    """config/us_site_checks.csv: [id, action (drop | set | match), mw, basis (it | facility | unspecified), note, source_url]."""
    c = pd.read_csv(_repo_root() / path)
    if not c["action"].isin(["drop", "set", "match"]).all() or c["id"].duplicated().any():
        raise ValueError(f"{path}: action must be drop, set or match, one row per site")
    if c["source_url"].fillna("").str.strip().eq("").any() or not c.loc[c["action"].ne("drop"), "basis"].isin(["it", "facility", "unspecified"]).all():
        raise ValueError(f"{path}: every row needs a source_url, and every kept site a basis (it | facility | unspecified)")
    return c


def apply_checks(op: pd.DataFrame, checks: pd.DataFrame) -> pd.DataFrame:
    """Drop and correct sites by id; an id that is not in the list fails loudly."""
    c = checks.set_index("id")
    if missing := sorted(set(c.index) - set(op["id"])):
        raise ValueError(f"us_site_checks.csv: ids not among the running sites with a size: {missing}")
    op = op[~op["id"].isin(c.index[c["action"].eq("drop")])].copy()
    s = c[c["action"].ne("drop")]
    hit = op["id"].isin(s.index)
    same = op.loc[hit].set_index("id")["capacity_recorded_mw"].astype(float)
    if wrong := [i for i in s.index[s["action"].eq("match")] if not np.isclose(same[i], s.at[i, "mw"])]:
        raise ValueError(f"us_site_checks.csv: marked as a match but the list has another size: {wrong}")
    op.loc[hit, "capacity_recorded_mw"] = op.loc[hit, "id"].map(s["mw"]).astype(float)
    op.loc[hit, "capacity_basis"] = op.loc[hit, "id"].map(s["basis"])
    return op


def build(unspecified_as: str | None = None) -> pd.DataFrame:
    """Facilities-contract frame for the US (+ capacity basis columns).
    unspecified_as = 'it' | 'facility'; None = region_config.US.unspecified_capacity_basis (default 'it')."""
    from dcfootprint.account.energy import infer_facility_type, region_default_type
    from dcfootprint.io import ember
    P = _cfg_params()
    if unspecified_as is None:
        unspecified_as = P["region_config"]["US"].get("unspecified_capacity_basis", "it")
    if unspecified_as not in ("it", "facility"):
        raise ValueError(f"unspecified capacity basis must be 'it' or 'facility', not {unspecified_as!r}")
    df = load_records()
    op = df[(df["facilityType"] == "data_center") & (df["status"] == "operational")].copy()
    n_operational = len(op)
    op = op[op["capacityMw.operational"].notna()].copy()
    op["capacity_recorded_mw"] = op["capacityMw.operational"].astype(float)
    op["capacity_basis"] = [classify_basis(r, n if isinstance(n, str) else "")
                            for r, n in zip(op["capacity_recorded_mw"], op["notes"])]
    rc, n_sized = P["region_config"]["US"], len(op)
    if rc.get("site_checks_path"):
        op = apply_checks(op, load_checks(rc["site_checks_path"]))
    dflt = region_default_type(P, "US")
    op["facility_type"] = [infer_facility_type(o or "", "", c, P, dflt)
                           for o, c in zip(op["operator"].fillna(""), op["capacity_recorded_mw"])]
    if rc.get("facility_types"):
        op = op[op["facility_type"].isin(rc["facility_types"])].copy()
    pue_cfg = P["energy"]["pue"]["by_facility_type"]
    pue = op["facility_type"].map(lambda t: pue_cfg.get(t, pue_cfg["unknown"])["default"])
    to_facility = (op["capacity_basis"] == "facility") | ((op["capacity_basis"] == "unspecified") & (unspecified_as == "facility"))
    op["capacity_mw"] = np.where(to_facility, op["capacity_recorded_mw"] / pue, op["capacity_recorded_mw"])

    raw = ember.load_raw("US")
    code2name = (raw.dropna(subset=["State code"]).drop_duplicates("State code")
                 .set_index("State code")["State"].to_dict())
    out = pd.DataFrame({
        "facility_id": "us-" + op["id"].astype(str),
        "operator": op["operator"], "operator_family": op["operator"],
        "region": "US", "state": op["location.state"].map(code2name),
        "latitude": op["location.lat"].astype(float), "longitude": op["location.lon"].astype(float),
        "capacity_mw": op["capacity_mw"].astype(float), "zone_id": op["location.state"].map(code2name),
        "basin_id": pd.array([pd.NA] * len(op), dtype="Int64"),
        "city": op["location.city"], "status": "Operational",
        "capacity_recorded_mw": op["capacity_recorded_mw"], "capacity_basis": op["capacity_basis"],
        "facility_type_hint": op["facility_type"], "location_precision": op["location.precision"],
        "source_url": op["sources"].map(lambda s: s[0]["url"] if s else None),
        "geocode_method": "compute_atlas",
        # first operational month (statusHistory); used only with energy.count_from_operational_date
        "operational_from": (op["statusHistory"].map(first_operational) if "statusHistory" in op.columns
                             else pd.Series(pd.NaT, index=op.index)).astype("datetime64[ns]"),
    }).reset_index(drop=True)
    mw = out.groupby("capacity_basis")["capacity_recorded_mw"].sum()
    out.attrs["meta"] = {"n_operational_datacenters": int(n_operational), "n_sized": n_sized, "n_with_capacity": len(out),
                         "basis_counts": out["capacity_basis"].value_counts().to_dict(),
                         # the share of recorded MW behind each basis: what the unspecified reading moves
                         "basis_capacity_share": {k: round(float(v / mw.sum()), 3) for k, v in mw.items()},
                         "unspecified_as": unspecified_as}
    from dcfootprint.validation import schemas
    return schemas.Facilities.validate(out)


def gadm_state_check(fac: pd.DataFrame) -> pd.DataFrame:
    """Report-only: Compute Atlas state vs GADM USA state from coordinates."""
    import geopandas as gpd

    from dcfootprint.io.gem import _TO_EMBER
    rc = _cfg_params()["region_config"]["US"]
    adm1 = gpd.read_file(_repo_root() / rc["gadm_path"], layer="ADM_ADM_1")[["NAME_1", "geometry"]]
    pts = gpd.GeoDataFrame(fac[["facility_id", "state"]], crs="EPSG:4326",
                           geometry=gpd.points_from_xy(fac["longitude"], fac["latitude"]))
    j = gpd.sjoin(pts, adm1, how="left", predicate="within").drop_duplicates("facility_id")
    j["gadm_state"] = j["NAME_1"].map(lambda s: _TO_EMBER.get(s, s) if isinstance(s, str) else s)
    j["match"] = j["gadm_state"] == j["state"]
    return pd.DataFrame(j[["facility_id", "state", "gadm_state", "match"]])


if __name__ == "__main__":
    f = build()
    print(f.attrs["meta"])
    print(f"IT MW total {f.capacity_mw.sum():,.0f} (recorded {f.capacity_recorded_mw.sum():,.0f}); states {f.state.nunique()}")
    chk = gadm_state_check(f)
    print("GADM state mismatches:", int((~chk["match"]).sum()), "of", len(chk))
    print(chk[~chk["match"]].head(10).to_string(index=False))
