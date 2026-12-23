"""L1 — scope-2 scarcity at the GENERATION basins (fix for red-team R3).

Scope-2 water is evaporated at power plants, not at the datacenter, so it must be
scarcity-weighted at the basins where the zone's electricity is generated:

    CF_gen(z, fuel, m) = capacity-weighted mean of fresh x AWARE CF(m) over the GEM plants of
                         `fuel` in zone z   (fallback: the same over the whole country)
    fresh              = 0 for plants that cool with sea water (io/gem.sea_cooled), else 1; its own mean
                         scales the litres, so sea water is counted neither as litres nor as scarce litres
    S_grid(f, m)       = E_grid(f, m) * sum_fuel share(z, fuel, m) * macknick[fuel] * CF_gen(z, fuel, m)

Capacity weighting is a proxy for generation weighting within a fuel (no plant-level
generation data). zone = state (grid.zone: state) or all of India (grid.zone: national).
"""
from __future__ import annotations

import geopandas as gpd
import pandas as pd


def plant_basins(plants: pd.DataFrame, basins: gpd.GeoDataFrame, shore: bool = False) -> pd.DataFrame:
    """Point-in-polygon: each GEM plant -> AWARE basin_id. Plants in no basin are dropped; with `shore`, those just
    off the coast take the nearest basin (within 0.2 degrees), so that coastal plants keep their weight."""
    pts = gpd.GeoDataFrame(plants.copy(), crs="EPSG:4326",
                           geometry=gpd.points_from_xy(plants["longitude"], plants["latitude"]))
    b = basins[["basin_id", "geometry"]]
    j = gpd.sjoin(pts, b, how="inner", predicate="within")
    if shore and len(j) < len(pts):
        import warnings
        with warnings.catch_warnings():                      # degrees are fine for "the nearest shore"
            warnings.simplefilter("ignore", UserWarning)
            j = pd.concat([j, gpd.sjoin_nearest(pts[~pts.index.isin(j.index)], b, how="inner", max_distance=0.2)]).sort_index()
    j = j[~j.index.duplicated(keep="first")]
    return pd.DataFrame(j.drop(columns=["geometry", "index_right"]))


def fuel_basin_cf(plants_b: pd.DataFrame, cf: pd.DataFrame, type_to_fuel: dict,
                  zone: str = "state") -> pd.DataFrame:
    """[zone_id, fuel, month, cf_gen, fresh, cf_gen_source] capacity-weighted generation-basin CF."""
    p = plants_b.copy()
    if "fresh" not in p:
        p["fresh"] = 1.0
    p["fuel"] = p["type"].map(type_to_fuel)
    p = p.dropna(subset=["fuel"])
    p = p.merge(cf, on="basin_id", how="inner")                 # plant x month
    p["f"] = p["capacity_mw"] * p["fresh"]
    p["w"] = p["f"] * p["cf"]

    def _wmean(df, keys):
        g = df.groupby(keys, as_index=False).agg(w=("w", "sum"), f=("f", "sum"), cap=("capacity_mw", "sum"))
        g["cf_gen"], g["fresh"] = g["w"] / g["cap"], g["f"] / g["cap"]
        return g.drop(columns=["w", "f", "cap"])

    nat = _wmean(p, ["fuel", "month"]).rename(columns={"cf_gen": "cf_nat", "fresh": "fresh_nat"})
    if zone == "national":
        nat["cf_gen_source"] = "gem_national"
        return nat.rename(columns={"cf_nat": "cf_gen", "fresh_nat": "fresh"})
    st = _wmean(p, ["state", "fuel", "month"]).rename(columns={"state": "zone_id"})
    zones = sorted(p["state"].dropna().unique())
    full = (pd.MultiIndex.from_product([zones, nat["fuel"].unique(), range(1, 13)],
                                       names=["zone_id", "fuel", "month"]).to_frame(index=False)
            .merge(st, on=["zone_id", "fuel", "month"], how="left")
            .merge(nat, on=["fuel", "month"], how="left"))
    full["cf_gen_source"] = full["cf_gen"].notna().map({True: "gem_state", False: "gem_national_fill"})
    full["cf_gen"], full["fresh"] = full["cf_gen"].fillna(full["cf_nat"]), full["fresh"].fillna(full["fresh_nat"])
    return full.drop(columns=["cf_nat", "fresh_nat"])


def zone_month_grid_water(shares: pd.DataFrame, fuel_cf: pd.DataFrame, ewif_coeff: dict,
                          zone: str = "state") -> pd.DataFrame:
    """[zone_id, month, ewif_l_per_mwh, ewif_hydro_l_per_mwh, sewif_l_eq_per_mwh,
    sewif_hydro_l_eq_per_mwh] — physical and scarcity-weighted scope-2 intensity, with the
    hydro part split out for the hydro-coefficient sensitivity."""
    s = shares.copy()
    s["coeff"] = s["fuel"].map(ewif_coeff)
    if s["coeff"].isna().any():
        raise KeyError(f"Fuels with no EWIF coefficient: {sorted(s.loc[s['coeff'].isna(), 'fuel'].unique())}")
    if zone == "national":
        s = s.merge(fuel_cf[["fuel", "month", "cf_gen", "fresh"]], on=["fuel", "month"], how="left")
    else:
        s = s.merge(fuel_cf[["zone_id", "fuel", "month", "cf_gen", "fresh"]], on=["zone_id", "fuel", "month"], how="left")
        # a zone with no GEM plants at all (not in fuel_cf) -> national fuel CF
        nat = (fuel_cf.groupby(["fuel", "month"], as_index=False)[["cf_gen", "fresh"]].mean()
               .rename(columns={"cf_gen": "cf_n", "fresh": "fresh_n"}))
        s = s.merge(nat, on=["fuel", "month"], how="left")
        s["cf_gen"], s["fresh"] = s["cf_gen"].fillna(s["cf_n"]), s["fresh"].fillna(s["fresh_n"])
    s["cf_gen"], s["fresh"] = s["cf_gen"].fillna(0.0), s["fresh"].fillna(1.0)     # a fuel with no plant anywhere
    s["w"] = s["share"] * s["coeff"] * s["fresh"]
    s["sw"] = s["share"] * s["coeff"] * s["cf_gen"]                               # cf_gen already leaves sea water out
    hyd = s["fuel"] == "Hydro"
    out = s.groupby(["zone_id", "month"], as_index=False).agg(ewif_l_per_mwh=("w", "sum"), sewif_l_eq_per_mwh=("sw", "sum"))
    h = (s[hyd].groupby(["zone_id", "month"], as_index=False)
         .agg(ewif_hydro_l_per_mwh=("w", "sum"), sewif_hydro_l_eq_per_mwh=("sw", "sum")))
    out = out.merge(h, on=["zone_id", "month"], how="left").fillna(
        {"ewif_hydro_l_per_mwh": 0.0, "sewif_hydro_l_eq_per_mwh": 0.0})
    return out
