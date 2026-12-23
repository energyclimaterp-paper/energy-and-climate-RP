"""L1 — locating facilities for location-dependent rules (coordinates first, names as a fallback).

Every rule that depends on where a facility is (its river basin, its groundwater assessment unit, whether
it can use seawater cooling) takes the facility's coordinates and a polygon or line layer, never its city
string. The facility-month account carries facility_id but not coordinates, so this module supplies them
from the facility spine, places a point in a GADM district, and measures distance to a coastline.

Where only names exist (a frame without coordinates, or matching one source's district names to
another's), names pass through the place-name crosswalk (`config/place_name_crosswalk.csv`): official
renames and spelling variants, i.e. a gazetteer of Indian place names, not a list of this study's
facilities, so it applies unchanged to any facility list.

A point is only as informative as its geocode. A city-centroid geocode (geocode_method
atlas_city_centroid) says which city a facility is in, not where in the city it is, so a rule finer than
the city (a district) must not read it as a position: such a facility is placed by its city's district(s)
(city_districts), and only a researched site geocode (site_*) by its point (decisions/equity.py).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from dcfootprint.io.facilities import _repo_root

PLACE_CROSSWALK = Path("dcfootprint") / "config" / "place_name_crosswalk.csv"
EARTH_RADIUS_KM = 6371.0088


def norm_name(s: pd.Series) -> pd.Series:
    """Lowercase, turn parentheses and punctuation into spaces, drop the word 'district', collapse
    whitespace. 'Bengaluru (Urban)' -> 'bengaluru urban', 'Chennai District' -> 'chennai',
    'Navi-Mumbai' -> 'navi mumbai'. 'urban' and 'rural' are KEPT: Bengaluru Urban and Bengaluru Rural
    are different districts."""
    return (s.fillna("").astype(str).str.lower()
            .str.replace(r"[^a-z0-9\s]", " ", regex=True)
            .str.replace(r"\bdistrict\b", " ", regex=True)
            .str.replace(r"\s+", " ", regex=True).str.strip())


KINDS = ("official_rename", "spelling_variant", "boundary_vintage", "city_to_district")
NAME_KINDS = ("official_rename", "spelling_variant", "boundary_vintage")    # one name -> one name
# city_to_district rows say which district(s) a city lies in; a city spanning several districts has one row
# per district (city_districts), so they are not a renaming and canonical_names does not apply them


@lru_cache(maxsize=1)
def _crosswalk_table() -> tuple[tuple[str, str, str, str], ...]:
    """((state_norm, name_norm, canonical_norm, kind), ...) from the crosswalk CSV; state '' = any state."""
    p = _repo_root() / PLACE_CROSSWALK
    if not p.exists():
        return ()
    x = pd.read_csv(p, dtype=str).fillna("")
    need = {"state", "name", "canonical", "kind", "source"}
    if need - set(x.columns):
        raise ValueError(f"{PLACE_CROSSWALK}: needs columns {sorted(need)}")
    if not x["kind"].isin(KINDS).all():
        raise ValueError(f"{PLACE_CROSSWALK}: unknown kind {sorted(set(x['kind']) - set(KINDS))}")
    if x["source"].str.strip().eq("").any():
        raise ValueError(f"{PLACE_CROSSWALK}: every row needs a source")
    st, nm, ca = norm_name(x["state"]), norm_name(x["name"]), norm_name(x["canonical"])
    return tuple(zip(st, nm, ca, x["kind"]))


def canonical_names(names: pd.Series, states: pd.Series | None = None, kinds: tuple[str, ...] = NAME_KINDS) -> pd.Series:
    """Normalised names mapped through the crosswalk's renames and spelling variants (a state-specific entry
    wins over an any-state one). `kinds` restricts which crosswalk kinds apply."""
    rows = [r for r in _crosswalk_table() if r[3] in kinds]
    specific = {(s, n): c for s, n, c, _ in rows if s}
    anywhere = {n: c for s, n, c, _ in rows if not s}
    nn = norm_name(names)
    ss = norm_name(states) if states is not None else pd.Series([""] * len(names), index=names.index)
    return pd.Series([specific.get((s, n), anywhere.get(n, n)) for s, n in zip(ss, nn)], index=names.index)


def city_districts(cities: pd.Series, states: pd.Series | None = None) -> pd.Series:
    """The district(s) each city lies in, as a tuple of canonical names: the crosswalk's city_to_district
    rows (one per district, so a city spanning several districts gets all of them), else the city's own
    name through canonical_names (many Indian cities share their district's name)."""
    specific, anywhere = {}, {}
    for s, n, c, k in _crosswalk_table():
        if k == "city_to_district":
            (specific.setdefault((s, n), []) if s else anywhere.setdefault(n, [])).append(c)
    nn = norm_name(cities)
    ss = norm_name(states) if states is not None else pd.Series([""] * len(cities), index=cities.index)
    own = canonical_names(cities, states)
    return pd.Series([tuple(specific.get((s, n)) or anywhere.get(n) or (o,)) for s, n, o in zip(ss, nn, own)],
                     index=cities.index, dtype=object)


# --------------------------------------------------------------------------- coordinates
@lru_cache(maxsize=4)
def _spine(region: str) -> pd.DataFrame:
    if region == "India":
        p = _repo_root() / "dcfootprint" / "outputs" / "interim" / "facilities_geocoded.parquet"
        if p.exists():
            fac = pd.read_parquet(p)
        else:
            from dcfootprint.io import facilities
            fac = facilities.build()
    elif region == "US":
        from dcfootprint.io import us_facilities
        fac = us_facilities.build()
    else:
        raise ValueError(f"no facility-level coordinates for region {region!r} (country tier)")
    cols = ["facility_id", "latitude", "longitude"] + [c for c in ("geocode_method",) if c in fac.columns]
    return fac[cols].drop_duplicates("facility_id").reset_index(drop=True)


def facility_coordinates(region: str) -> pd.DataFrame:
    """[facility_id, latitude, longitude(, geocode_method)] of a facility-tier region's spine."""
    return _spine(region).copy()


def attach_coordinates(frame: pd.DataFrame, region: str | None = None) -> pd.DataFrame:
    """`frame` with latitude/longitude (and the spine's geocode_method, i.e. how precise the point is),
    taken from the facility spine by facility_id when the frame has no coordinates of its own (the account
    carries facility_id only). Facilities the spine cannot place stay NaN. A frame's own coordinates are
    kept as they are."""
    if {"latitude", "longitude"} <= set(frame.columns) and frame["latitude"].notna().any():
        return frame
    if "facility_id" not in frame.columns:
        return frame
    region = region or (str(frame["region"].iloc[0]) if "region" in frame.columns and len(frame) else None)
    if region not in ("India", "US"):
        return frame
    co = facility_coordinates(region)
    take = ["facility_id", "latitude", "longitude"] + [c for c in ("geocode_method",) if c in co.columns]
    out = frame.drop(columns=[c for c in take[1:] if c in frame.columns])
    return out.merge(co[take], on="facility_id", how="left")


# --------------------------------------------------------------------------- districts
@lru_cache(maxsize=1)
def _gadm_districts():
    import geopandas as gpd
    from dcfootprint.settings import params
    path = _repo_root() / params()["grid"]["gadm_path"]
    return gpd.read_file(path, layer="ADM_ADM_2", columns=["NAME_1", "NAME_2"])


def gadm_district(frame: pd.DataFrame) -> pd.DataFrame:
    """[gadm_state, gadm_district] for each row with coordinates (point in the GADM India ADM_2
    polygon; a point on a shared edge takes the polygon whose centroid is nearest, so the result
    does not depend on row order). Rows without coordinates or outside every polygon get NaN."""
    import geopandas as gpd
    out = pd.DataFrame({"gadm_state": pd.Series(np.nan, index=frame.index, dtype=object),
                        "gadm_district": pd.Series(np.nan, index=frame.index, dtype=object)})
    ok = frame["latitude"].notna() & frame["longitude"].notna()
    if not ok.any():
        return out
    pts = gpd.GeoDataFrame({"row": frame.index[ok]}, crs="EPSG:4326",
                           geometry=gpd.points_from_xy(frame.loc[ok, "longitude"], frame.loc[ok, "latitude"]))
    d = _gadm_districts()
    j = gpd.sjoin(pts, d, how="left", predicate="within")
    if j["row"].duplicated().any():                       # on a shared edge: nearest polygon centroid
        cen = d.geometry.representative_point()
        j["_dist"] = [p.distance(cen.loc[i]) if pd.notna(i) else np.inf
                      for p, i in zip(j.geometry, j["index_right"])]
        j = j.sort_values(["row", "_dist"]).drop_duplicates("row")
    j = j.set_index("row")
    out.loc[j.index, "gadm_state"] = j["NAME_1"].values
    out.loc[j.index, "gadm_district"] = j["NAME_2"].values
    return out


# --------------------------------------------------------------------------- coastline
def _on_sphere(lat, lon) -> np.ndarray:
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.column_stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])


@lru_cache(maxsize=2)
def _coastline(path: str):
    """Search tree of coastline points, one at least every 0.01 degrees (about 1 km)."""
    import geopandas as gpd
    import shapely
    from scipy.spatial import cKDTree
    from dcfootprint.settings import data_path
    lines = shapely.segmentize(shapely.get_parts(gpd.read_file(data_path(path)).geometry.to_numpy()), 0.01)
    xy = shapely.get_coordinates(lines)
    return cKDTree(_on_sphere(xy[:, 1], xy[:, 0]))


def coast_distance_km(lat: pd.Series, lon: pd.Series, coastline_path: str) -> np.ndarray:
    """Great-circle distance (km) from each point to the coastline, right to about half a kilometre."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    out, ok = np.full(len(lat), np.nan), np.isfinite(lat) & np.isfinite(lon)
    if ok.any():
        chord = _coastline(coastline_path).query(_on_sphere(lat[ok], lon[ok]))[0]
        out[ok] = 2 * EARTH_RADIUS_KM * np.arcsin(np.clip(chord / 2, 0, 1))
    return out


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = p2 - p1, np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return float(2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a)))
