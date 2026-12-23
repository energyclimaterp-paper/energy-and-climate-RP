"""One Indian site worked out by hand from the raw files, and all of India against the account.

    python dcfootprint/experiments/spotcheck_trace.py "NTT Bengaluru 4" --month 4

Shows every step for the site and month (electricity, carbon, on-site and power-plant water, scarcity), then the site's
year, and last the totals of all Indian sites next to results/paper/account_india.parquet. It uses none of the project's
functions: every file is opened and every sum done here. Only the assumptions in parameters.yaml are shared.
"""
from __future__ import annotations

import argparse
import calendar
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely
import yaml
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
DATA, LIST = ROOT / "data", ROOT / "datasets" / "india_dc_facilities"
P = yaml.safe_load((ROOT / "dcfootprint" / "config" / "parameters.yaml").read_text(encoding="utf-8"))
INDIA = P["region_config"]["India"]
YEAR = int(INDIA["account_year"])
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
FUELS = ["Coal", "Gas", "Nuclear", "Bioenergy", "Hydro", "Solar", "Wind", "Other Fossil", "Other Renewables"]
GRIDS = {"North": "Delhi, Haryana, Punjab, Rajasthan, Uttar Pradesh, Uttarakhand, Himachal Pradesh, Jammu and Kashmir, Ladakh, Chandigarh",
         "West": "Maharashtra, Gujarat, Madhya Pradesh, Chhattisgarh, Goa, Dadra and Nagar Haveli and Daman and Diu, Dadra and Nagar Haveli, Daman and Diu",
         "South": "Tamil Nadu, Karnataka, Kerala, Andhra Pradesh, Telangana, Puducherry",
         "East": "West Bengal, Bihar, Jharkhand, Odisha, Sikkim",
         "North-East": "Assam, Meghalaya, Tripura, Manipur, Mizoram, Nagaland, Arunachal Pradesh"}
GRID_OF = {state: grid for grid, states in GRIDS.items() for state in states.split(", ")}
SPELLING = {"Orissa": "Odisha", "National Capital Territory of Delhi": "Delhi", "NCT of Delhi": "Delhi", "Uttaranchal": "Uttarakhand",
            "Pondicherry": "Puducherry", "Chattisgarh": "Chhattisgarh"}


def workbook(job: tuple) -> pd.DataFrame:
    path, options = job
    t = pd.read_excel(path, **options)
    t.columns = [" ".join(str(c).split()) for c in t.columns]
    return t


def number(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def points(lat, lon) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326")


def inside(p: gpd.GeoDataFrame, areas: gpd.GeoDataFrame, column: str, nearest: float | None = None) -> np.ndarray:
    """The `column` of the area each point falls in; points just outside every area take the nearest one."""
    j = gpd.sjoin(p, areas[[column, "geometry"]], how="left", predicate="within")
    out = j[~j.index.duplicated()][column].copy()
    if nearest and out.isna().any():
        j = gpd.sjoin_nearest(p[out.isna().to_numpy()], areas[[column, "geometry"]], how="left", max_distance=nearest)
        j = j[~j.index.duplicated()]
        out.loc[j.index] = j[column]
    return out.to_numpy()


def km_to_the_sea(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    coast = gpd.read_file(ROOT / P["water_grid"]["coastline_path"]).geometry.to_numpy()
    xy = shapely.get_coordinates(shapely.segmentize(shapely.get_parts(coast), 0.005))
    ball = lambda la, lo: np.column_stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    d = cKDTree(ball(*np.radians(xy[:, ::-1].T))).query(ball(np.radians(lat), np.radians(lon)))[0]
    return 2 * 6371 * np.arcsin(d / 2)


def running_sites(basins: gpd.GeoDataFrame) -> pd.DataFrame:
    """The running sites that publish a size: IT power, PUE, own water figure, regional grid and river basin."""
    own = lambda table, other: [next((v for k, v in table.items() if k in o), other) for o in s["operator"].str.lower()]
    s = pd.read_csv(ROOT / INDIA["facility_list"])
    s = s[s["status"].eq("Operational") & s["capacity_mw"].notna()].reset_index(drop=True)
    s = s.merge(pd.read_csv(LIST / "geocodes.csv")[["facility_name", "latitude", "longitude"]], on="facility_name", validate="1:1")
    s["pue"] = own(P["energy"]["pue"]["by_operator"], P["energy"]["pue"]["by_facility_type"]["colocation"]["default"])
    s["it_mw"] = np.where(s["capacity_basis"].eq("operational_total"), s["capacity_mw"] / s["pue"], s["capacity_mw"])
    s["own_wue"] = own(P["water_onsite"]["wue_by_operator"], np.nan)
    s["grid"] = s["state"].map(GRID_OF)
    s["basin"] = inside(points(s["latitude"], s["longitude"]), basins, "basin")
    return s


def grid_side(gem: pd.DataFrame, cea: pd.DataFrame, basins: gpd.GeoDataFrame, factor: np.ndarray) -> pd.DataFrame:
    """Per regional grid, month and fuel: share of the electricity sent out, g CO2, litres and scarce litres per kWh."""
    # which plants ran that year, on which grid, in which basin, and whether they cool with sea water
    g = gem.rename(columns={"Capacity (MW)": "mw", "Latitude": "lat", "Longitude": "lon"})
    for c in ("mw", "lat", "lon", "Start year", "Retired year"):
        g[c] = number(g[c])
    ran = g["Status"].eq("operating") | (g["Status"].isin(["retired", "mothballed"]) & (g["Retired year"] > YEAR))
    g = g[g["Country/area"].eq("India") & ran & ~(g["Start year"] > YEAR) & (g["mw"] > 0) & g["lat"].notna() & g["lon"].notna()].reset_index(drop=True)
    states = gpd.read_file(ROOT / INDIA["gadm_path"], layer="ADM_ADM_1")
    state = pd.Series(inside(points(g["lat"], g["lon"]), states, "NAME_1"), index=g.index).fillna(g["Subnational unit (state, province)"])
    fixed = g["GEM unit/phase ID"].astype(str).map({k: v["state"] for k, v in P["grid"]["gem_state_overrides"].items()})
    g["grid"] = fixed.fillna(state).replace(SPELLING).map(GRID_OF)
    g["fuel"], g["basin"] = g["Type"].map(P["grid"]["gem_type_to_fuel"]), inside(points(g["lat"], g["lon"]), basins, "basin", nearest=0.2)
    at_sea = g["fuel"].isin(["Coal", "Gas", "Nuclear"]) & (km_to_the_sea(g["lat"].to_numpy(), g["lon"].to_numpy()) <= P["water_grid"]["sea_cooled_within_km"])
    g["fresh"] = np.where(at_sea, 0.0, 1.0)
    g = g.dropna(subset=["grid", "fuel", "basin"])
    g = g[np.isfinite(factor[g["basin"].astype(int), 0])]

    # the fuel mix, from electricity generated to electricity sent out
    e = pd.read_csv(DATA / "ember" / "india_monthly_full_release_long_format.csv", parse_dates=["Date"])
    e = e[e["Date"].dt.year.eq(YEAR) & e["Unit"].eq("GWh") & e["Category"].eq("Electricity generation") & e["Variable"].isin(FUELS)]
    e = e.assign(grid=e["State"].map(GRID_OF), month=e["Date"].dt.month).dropna(subset=["grid"])
    mix = e.groupby(["grid", "month", "Variable"])["Value"].sum().unstack().reindex(columns=FUELS).fillna(0.0)
    mix = mix * pd.Series(INDIA["net_per_gross"]).reindex(FUELS).fillna(1.0)
    mix = mix.div(mix.sum(axis=1), axis=0)

    # what the coal and gas stations emit per kWh sent out (fiscal years start in April)
    c = cea[number(cea["UNIT_NO"]).eq(0) & cea["TYPE"].astype(str).str.strip().eq("THERMAL")]
    c = c.assign(grid=c["STATE"].astype(str).str.strip().str.title().replace(SPELLING).map(GRID_OF), fuel=c["FUEL 1"].map({"COAL": "Coal", "LIGN": "Coal", "GAS": "Gas"}))

    def grams(grid: str, month: int, fuel: str) -> float:
        first = YEAR if month >= 4 else YEAR - 1
        net, co2 = (next(x for x in c.columns if x.startswith(f"{first}-{(first + 1) % 100:02d}") and word in x) for word in ("Net Generation", "Absolute"))
        k = c[c["fuel"].eq(fuel)]
        here = k[k["grid"].eq(grid)]
        here = here if number(here[net]).sum() > 0 else k                      # no station of that fuel: the national value
        return number(here[co2]).sum() / number(here[net]).sum()               # t per GWh = g per kWh

    litres = {**P["water_grid"]["ewif_coeff_L_per_MWh"], **INDIA["ewif_coeff_L_per_MWh"]}
    rows = []
    for (grid, month), share in mix.iterrows():
        for fuel in FUELS:
            k = g[g["fuel"].eq(fuel) & g["grid"].eq(grid)]
            k = k if len(k) else g[g["fuel"].eq(fuel)]                         # no plant of that fuel: the national value
            w = k["mw"] / k["mw"].sum() if len(k) else pd.Series(dtype=float)
            fresh = (w * k["fresh"]).sum() if len(k) else 1.0
            weighted = (w * k["fresh"] * factor[k["basin"].astype(int), month - 1]).sum() if len(k) else 0.0
            burns = {"Coal": "Coal", "Gas": "Gas", "Other Fossil": "Coal"}.get(fuel)
            rows.append({"grid": grid, "month": month, "fuel": fuel, "share": share[fuel], "g": share[fuel] * grams(grid, month, burns) if burns else 0.0,
                         "litres": share[fuel] * litres[fuel] / 1000 * fresh, "scarce": share[fuel] * litres[fuel] / 1000 * weighted})
    return pd.DataFrame(rows)


def main() -> int:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("site", nargs="?", default="NTT Bengaluru 4", help="part of the site's name in the list")
    ask.add_argument("--month", type=int, default=4, choices=range(1, 13))
    a = ask.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    b = pyogrio.read_dataframe(DATA / "aware" / "AWARE20_Native_CFs_geospatial.gpkg", layer="AWARE20_Native_CFs_geospatial").to_crs("EPSG:4326")
    basins, factor = b[["geometry"]].assign(basin=np.arange(len(b))), b[[f"CF_{m}" for m in MONTHS]].to_numpy(float)
    s = running_sites(basins)
    pick = s[s["facility_name"].str.contains(a.site, case=False, regex=False)]
    if len(pick) != 1:
        print(f"{len(pick)} running sites match {a.site!r}: {pick['facility_name'].tolist()}")
        return 2
    with ProcessPoolExecutor(2) as pool:                                       # the two large workbooks
        gem, cea = pool.map(workbook, [(ROOT / P["grid"]["gem_path"], {"sheet_name": "Power facilities"}),
                                       (DATA / "cea" / "CEA_Database_V22.xlsx", {"sheet_name": "Data"})])
    fuels = grid_side(gem, cea, basins, factor)
    side = fuels.groupby(["grid", "month"])[["g", "litres", "scarce"]].sum()

    heat = pd.read_parquet(DATA / "climate" / f"nasa_power_t2mwet_{YEAR}.parquet").set_index(["lat_r", "lon_r", "month"])["tw_c"]
    use, rows = P["energy"]["utilisation"]["by_facility_type"]["colocation"]["default"], []
    for x in s.itertuples():
        for m in range(1, 13):
            hours = 24 * calendar.monthrange(YEAR, m)[1]
            celsius = heat[(round(x.latitude, 2), round(x.longitude, 2), m)]
            f = max(celsius * 1.8 + 32, 0.04982 / (2 * 0.0005112))                                     # the curve stays flat below its lowest point
            wue = x.own_wue if x.own_wue == x.own_wue else INDIA["tower_share"] * (0.0005112 * f ** 2 - 0.04982 * f + 2.387)
            it = x.it_mw * use * hours
            power, grid, here = it * x.pue, side.loc[(x.grid, m)], factor[int(x.basin), m - 1]
            rows.append({"site": x.facility_name, "month": m, "hours": hours, "it_mwh": it, "mwh": power, "carbon_t": power * grid["g"] / 1000,
                         "celsius": celsius, "wue": wue, "onsite_l": it * 1000 * wue, "offsite_l": power * 1000 * grid["litres"], "factor": here,
                         "scarce_onsite": it * 1000 * wue * here, "scarce_offsite": power * 1000 * grid["scarce"]})
    t, x = pd.DataFrame(rows), pick.iloc[0]
    q, grid = t[t["site"].eq(x["facility_name"]) & t["month"].eq(a.month)].iloc[0], side.loc[(x["grid"], a.month)]

    print(f"\n{x['facility_name']} ({x['operator']}, {x['city']}, {x['state']}): {x['it_mw']:.1f} MW of IT power. {MONTHS[a.month - 1]} {YEAR}, {q['hours']:.0f} hours\n")
    line = lambda what, how, result: print(f"  {what:<28}{how:<52}{result:>22}")
    line("computers' electricity", f"{x['it_mw']:.1f} MW x {use:.0%} x {q['hours']:.0f} hours", f"{q['it_mwh']:,.0f} MWh")
    line("total electricity", f"x {x['pue']} (PUE)", f"{q['mwh']:,.0f} MWh")
    line("carbon", f"x {grid['g']:.0f} g per kWh ({x['grid']} grid)", f"{q['carbon_t']:,.0f} t")
    line("on-site water", f"computers' kWh x {q['wue']:.2f} L ({q['celsius']:.1f} C wet-bulb)", f"{q['onsite_l'] / 1e6:,.1f} million L")
    line("power plants' water", f"total kWh x {grid['litres']:.2f} L", f"{q['offsite_l'] / 1e6:,.1f} million L")
    line("scarce water, on site", f"x {q['factor']:.0f} (the site's river basin)", f"{q['scarce_onsite'] / 1e6:,.0f} million L-eq")
    line("scarce water, power plants", f"x {grid['scarce'] / grid['litres']:.0f} on average (their river basins)", f"{q['scarce_offsite'] / 1e6:,.0f} million L-eq")

    print(f"\n  The {x['grid']} grid that month, per kWh:\n  {'':<18}{'share':>8}{'g CO2':>9}{'litres':>9}{'scarce L-eq':>13}")
    k = fuels[fuels["grid"].eq(x["grid"]) & fuels["month"].eq(a.month) & (fuels["share"] > 0.0005)].sort_values("share", ascending=False)
    for y in k.itertuples():
        print(f"  {y.fuel:<18}{y.share:>8.1%}{y.g:>9.0f}{y.litres:>9.2f}{y.scarce:>13.1f}")

    y = t[t["site"].eq(x["facility_name"])].sum(numeric_only=True)
    print(f"\n  The site's year: {y['mwh'] / 1000:,.0f} GWh, {y['carbon_t']:,.0f} t of carbon, {y['onsite_l'] / 1e6:,.0f} + {y['offsite_l'] / 1e6:,.0f} million L,"
          f" {(y['scarce_onsite'] + y['scarce_offsite']) / 1e9:,.1f} million m3-eq of scarce water")

    account = pd.read_parquet(ROOT / "dcfootprint" / "results" / "paper" / "account_india.parquet")
    total, off = t.sum(numeric_only=True), 0
    print(f"\n  All {len(s)} sites, this script against the account:")
    for mine, theirs in {"mwh": "e_grid_mwh", "carbon_t": "carbon_tco2", "onsite_l": "water_onsite_l", "offsite_l": "water_grid_l",
                         "scarce_onsite": "water_scarcity_onsite_l_eq", "scarce_offsite": "water_scarcity_grid_l_eq"}.items():
        ratio = total[mine] / account[theirs].sum()
        off += abs(ratio - 1) > 1e-6
        print(f"  {theirs:<30}{total[mine]:>20,.0f}{account[theirs].sum():>20,.0f}   ratio {ratio:.8f}")
    return int(off > 0)


if __name__ == "__main__":
    raise SystemExit(main())
