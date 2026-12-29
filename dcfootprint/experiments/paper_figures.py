"""The charts and maps of the paper. Everything they show comes from the result tables in results/paper/ (paper_tables.py) and
from the input data. Matplotlib draws, Seaborn adds the statistical charts, GeoPandas and Cartopy make the maps. Every figure is
saved as a PDF for the paper and as a PNG to look at, and the values that it shows stand in a CSV file with the same name.

One look for all: 390 pt wide like the text, Arial of 7 pt or more, blue = scarce water, orange = carbon, grey = everything else.

Usage, in dcfootprint/: PYTHONPATH=src python experiments/paper_figures.py [names of figures; all if none is given]
"""
from __future__ import annotations

import functools
import sys
from pathlib import Path

import cartopy.crs as ccrs
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shapely
import shapely.ops
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "paper"
OUT = RESULTS / "figures"

WIDTH = 390 / 72.27                                                    # the text width of the paper, in inches
WATER, CARBON, INK, SOFT = "#2370cd", "#e8651f", "#1a1a1a", "#5f5f5f"
WATER_LIGHT, CARBON_LIGHT, GREY, LAND = "#a9cdf5", "#f9c6a6", "#b4b4b0", "#ececea"
LOOK = {"font.family": "Arial", "font.size": 8, "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "text.color": INK,
        "axes.labelcolor": INK, "axes.edgecolor": "#9a9a96", "xtick.color": SOFT, "ytick.color": SOFT, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
        "axes.spines.right": False, "legend.frameon": False, "mathtext.default": "regular", "pdf.fonttype": 42, "figure.dpi": 100}
SIGNED = FuncFormatter(lambda x, _: "0" if abs(x) < 1e-9 else f"{x:+g}".replace("-", "\u2212"))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / f"{name}.csv")


def save(fig, name: str, values: pd.DataFrame) -> None:
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", dpi=600)                              # the dpi count for the clouds of points only
    fig.savefig(OUT / f"{name}.png", dpi=300)
    values.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    plt.close(fig)


# =========================================================================== the maps
SCARCITY = [0, 1, 5, 20, 60, 100]                                      # classes of the average scarcity factor; 1 = the world's average
SCARCITY_NAMES = ["up to 1", "1 to 5", "5 to 20", "20 to 60", "over 60"]
BLUES = ["#e6f0fb", "#bcd7f5", "#7fb0e8", "#2f74c0", "#143c74"]
GREYS = ["#f7f7f5", "#ebebe8", "#dadad6", "#c4c4bf", "#a3a39d"]
CIRCLE, MORE = "#f5ac0f", "#b3262e"
JOIN_KM = 75                                                           # sites closer than this share a circle
# projection, window in degrees (what is read) and in metres of the projection (what is shown), degrees named on the frame
VIEW = {"India": (ccrs.AlbersEqualArea(79, 20, standard_parallels=(12, 28)), (66, 92, 6, 35), (-1160e3, 1160e3, -1370e3, 1430e3), [70, 75, 80, 85], [10, 15, 20, 25, 30]),
        "US": (ccrs.AlbersEqualArea(-96, 37.5, standard_parallels=(29.5, 45.5)), (-131, -61, 22, 52), (-3150e3, 2830e3, -1450e3, 1640e3), [-120, -110, -100, -90, -80, -70], [25, 30, 35, 40, 45])}


@functools.lru_cache
def basins() -> gpd.GeoDataFrame:
    """AWARE's river basins with the average of their twelve monthly factors, none above the cap."""
    from dcfootprint.geo.join import _CF_MONTHS, load_aware_basins
    from dcfootprint.settings import params
    b = load_aware_basins()
    b["factor"] = b[_CF_MONTHS].clip(upper=float(params()["scarcity"]["cap"])).mean(axis=1)
    return b[["basin_id", "factor", "geometry"]].dropna(subset=["factor"])


@functools.lru_cache
def sites(region: str) -> pd.DataFrame:
    """The sites of an account with their place, size and the factor of their basin."""
    import contextlib
    import io
    from dcfootprint.io import facilities, us_facilities
    with contextlib.redirect_stdout(io.StringIO()):
        f = (facilities if region == "India" else us_facilities).build()
    a = pd.read_parquet(RESULTS / f"account_{region.lower()}.parquet")
    y = a.groupby("facility_id").agg(state=("state", "first"), city=("city", "first"), mw=("capacity_mw", "first"), basin_id=("basin_id", "first"))
    y = y.join(f.drop_duplicates("facility_id").set_index("facility_id")[["latitude", "longitude"]]).reset_index()
    return y.merge(basins()[["basin_id", "factor"]], on="basin_id", how="left", validate="many_to_one")


@functools.lru_cache
def plants(region: str) -> pd.DataFrame:
    """The power plants that use up water and stand on the grids that supply the sites, with their basin."""
    from dcfootprint.geo.generation_basins import plant_basins
    from dcfootprint.settings import ewif_coefficients, params
    if region == "India":
        from dcfootprint.io.electricitymaps import STATE_TO_EM
        from dcfootprint.io.gem import region_plants
        p = region_plants("India")
        litres = p["type"].map(params()["grid"]["gem_type_to_fuel"]).map(ewif_coefficients("India")).fillna(0) * p["fresh"]
        grid = p["state"].fillna(p["gadm_state"]).map(STATE_TO_EM)
        p = p[(litres > 0) & grid.isin(sites("India")["state"].map(STATE_TO_EM).unique())]
    else:
        from dcfootprint.io.us_grid import plant_month
        p = plant_month(int(params()["region_config"]["US"]["account_year"]))
        supplying = pd.read_parquet(RESULTS / "account_us.parquet", columns=["zone_id"])["zone_id"].unique()
        p = p[p["subregion"].isin(supplying) & (p["water_l"] + p["water_hydro_l"] > 0) & p["latitude"].notna()]
    return plant_basins(p.drop_duplicates("plant_id"), basins(), shore=True)


def basins_in_use(region: str) -> set:
    """The basins in which the account counts water: those of the sites and those of the power plants that supply them."""
    return set(plants(region)["basin_id"].astype(int)) | set(sites(region)["basin_id"].astype(int))


def shore(window: tuple) -> shapely.Geometry:
    """The land inside a window: the coastline closes it into areas, and those that hold river basins are land."""
    from dcfootprint.settings import params
    x0, x1, y0, y1 = window[0] - 8, window[1] + 8, window[2] - 5, window[3] + 5
    frame = shapely.box(x0, y0, x1, y1)
    line = gpd.read_file(ROOT.parent / params()["grid"].get("coastline_path", "data/natural_earth/ne_10m_coastline.shp")).clip(frame)
    parts = list(shapely.ops.polygonize(shapely.unary_union([*line.geometry.explode(index_parts=False), frame.exterior])))
    b = basins().cx[x0:x1, y0:y1]
    tree, held = shapely.STRtree(parts), np.zeros(len(parts))
    for point, area in zip(b.geometry.representative_point(), b.geometry.area):
        held[tree.query(point, predicate="within")] += area
    return shapely.unary_union([p for p, h in zip(parts, held) if h > 0.35 * p.area])


@functools.lru_cache
def layers(region: str) -> tuple[gpd.GeoSeries, list[gpd.GeoDataFrame]]:
    """Land and river basins on the map's projection. AWARE's half-degree cells end short of the shore in places: the same basins, a
    little wider, fill that strip from below."""
    view, window = VIEW[region][:2]
    land = shore(window)
    b = basins().cx[window[0] - 8:window[1] + 8, window[2] - 5:window[3] + 5]
    b = b.assign(kind=np.where(b["basin_id"].isin(basins_in_use(region)), np.digitize(b["factor"], SCARCITY[1:-1], right=True), -1))
    drawn = []
    for layer in (b.assign(geometry=b.geometry.buffer(0.35, cap_style="square", join_style="mitre")), b):
        layer = layer.clip(land)
        drawn.append(layer[layer.geom_type.isin(["Polygon", "MultiPolygon"])].dissolve("kind").reset_index().to_crs(view.proj4_init))
    return gpd.GeoSeries([land], crs=4326).to_crs(view.proj4_init), drawn


def base_map(fig, region: str, at: tuple, title: str, colours: list[str], other: str = LAND, km: int = 500, degrees_on: str = "left bottom"):
    """River basins in classes of their average scarcity factor. Land outside the basins of the account stays grey, and no borders are
    drawn. `at`: left, top and width in inches; the height follows from the window."""
    view, _, (x0, x1, y0, y1), lon, lat = VIEW[region]
    w, h = fig.get_size_inches()
    left, top, width = at
    height = width * (y1 - y0) / (x1 - x0)
    ax = fig.add_axes((left / w, 1 - (top + height) / h, width / w, height / h), projection=view)
    ax.set_extent((x0, x1, y0, y1), view)
    land, drawn = layers(region)
    land.plot(ax=ax, color=other, zorder=1)
    for d in drawn:
        c = np.array([*colours, other])[d["kind"]]
        d.plot(ax=ax, color=c, edgecolor=c, linewidth=0.15, zorder=2)
    land.boundary.plot(ax=ax, color="#7d8790", linewidth=0.35, zorder=3)
    ax.spines["geo"].set(linewidth=0.5, edgecolor="#9a9a96", zorder=20)
    g = ax.gridlines(draw_labels={s: ("x" if s in ("bottom", "top") else "y") for s in degrees_on.split()}, xlocs=lon, ylocs=lat, linewidth=0.3, color="white", alpha=0.55, zorder=2.5)
    g.xlabel_style = g.ylabel_style = {"size": 7, "color": SOFT}
    g.rotate_labels, g.xpadding, g.ypadding = False, 3, 3
    a, b = x0 + 0.045 * (x1 - x0), y0 + 0.035 * (y1 - y0)
    ax.plot([a, a + km * 1000], [b, b], color=INK, linewidth=1.2, solid_capstyle="butt", zorder=8)
    ax.text(a + km * 500, b + 0.012 * (y1 - y0), f"{km:,} km", ha="center", va="bottom", fontsize=7, zorder=8)
    ax.set_title(title, pad=4)
    ax.set_extent((x0, x1, y0, y1), view)
    return ax, view


def places(region: str) -> pd.DataFrame:
    """Sites that stand less than JOIN_KM apart, joined: middle by size, IT power, number of sites and the city with the most IT power."""
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import pdist
    def km(a, b):
        (y1, x1), (y2, x2) = np.radians(a), np.radians(b)
        return 12742 * np.arcsin(np.sqrt(np.sin((y2 - y1) / 2) ** 2 + np.cos(y1) * np.cos(y2) * np.sin((x2 - x1) / 2) ** 2))
    s = sites(region)
    s = s.assign(place=fcluster(linkage(pdist(s[["latitude", "longitude"]].to_numpy(), km), "complete"), JOIN_KM, "distance"))
    middle = lambda c: (s[c] * s["mw"]).groupby(s["place"]).sum() / s.groupby("place")["mw"].sum()
    largest = s.groupby(["place", "city"])["mw"].sum().sort_values().reset_index().drop_duplicates("place", keep="last").set_index("place")["city"]
    out = pd.DataFrame({"city": largest, "sites": s.groupby("place").size(), "mw": s.groupby("place")["mw"].sum(), "latitude": middle("latitude"), "longitude": middle("longitude")})
    return out.sort_values("mw", ascending=False).reset_index(drop=True)


def power_by_scarcity(region: str) -> np.ndarray:
    """Share of the IT power that stands in basins of each class of scarcity, in %."""
    s = sites(region)
    return 100 * np.bincount(np.digitize(s["factor"], SCARCITY[1:-1], right=True), s["mw"], minlength=5) / s["mw"].sum()


HALO = [pe.withStroke(linewidth=1.4, foreground="white")]
# where a name stands beside its circle: (name, points to the right, points upwards, side of the text that touches)
NAMES = {"India": {"Navi Mumbai": ("Mumbai", -9, 0, "right"), "Chennai": ("Chennai", 8, 0, "left"), "Noida": ("Delhi and Noida", 8, 0, "left"),
                   "Pune": ("Pune", 7, -1, "left"), "Bengaluru": ("Bengaluru", 0, -9, "center"), "Hyderabad": ("Hyderabad", 5, 0, "left"),
                   "Kolkata": ("Kolkata", -5, 3, "right"), "Patna": ("Patna", 4, 3, "left"), "Panchkula": ("Chandigarh", 4, 0, "left"),
                   "Gandhinagar": ("Gandhinagar", 3, 0, "left"), "Lucknow": ("Lucknow", 3, 1, "left"), "Bhubaneswar": ("Bhubaneswar", 5, -8, "center")},
         "US": {"Aurora": ("Chicago", 8, 4, "left"), "Santa Clara": ("Santa\nClara", -8, 0, "right"), "Sterling": ("Ashburn", 8, -5, "left"),
                "Hillsboro": ("Hillsboro", 8, -4, "left"), "Plano": ("Dallas", 7, -1, "left"), "Mesa": ("Phoenix", 7, -3, "left"),
                "East Windsor": ("New\nJersey", 10, 0, "left"), "West Jordan": ("Salt Lake City", 7, 1, "left"), "Quincy": ("Quincy", 6, 4, "left"),
                "Atlanta": ("Atlanta", 5, -2, "left"), "Englewood": ("Denver", 5, 0, "left"), "North Las Vegas": ("Las Vegas", 5, 1, "left"),
                "Minneapolis": ("Minneapolis", 5, 2, "left"), "Vernon": ("Los\nAngeles", -5, -6, "right"), "Boston": ("Boston", 3, 6, "left"),
                "Katy": ("Houston", 4, -3, "left")}}


def name_places(ax, view, p: pd.DataFrame, names: dict) -> None:
    for r in p.itertuples():
        if r.city in names:
            label, dx, dy, side = names[r.city]
            ax.annotate(label, view.transform_point(r.longitude, r.latitude, ccrs.PlateCarree()), (dx, dy), textcoords="offset points", ha=side, va="center",
                        fontsize=7, linespacing=0.9, path_effects=HALO, zorder=9)


def circle_key(ax, sizes: list, area, unit: str, x: float, y: list, **look) -> None:
    """Circles with their size, one below the other. x and y in parts of the frame."""
    for s, up in zip(sizes, y):
        ax.scatter(x, up, s=area(s), transform=ax.transAxes, linewidth=0.45, zorder=9, **look)
        ax.text(x + 0.06, up, f"{s:g} {unit}", transform=ax.transAxes, fontsize=7, va="center", path_effects=HALO, zorder=9)


def scarcity_key(k, colours: list[str], y: float) -> None:
    for x, c, n in zip((0, 19, 36.5, 56, 78.5), colours, SCARCITY_NAMES):
        k.add_patch(plt.Rectangle((x, y - 0.6), 4, 1.25, facecolor=c, edgecolor="#9a9a96", linewidth=0.3))
        k.text(x + 5, y, n, fontsize=7.5, va="center")


def sites_map() -> None:
    """Where the sites stand and how scarce water is there."""
    area = lambda mw: 0.42 * np.asarray(mw, dtype=float)                # square points per MW
    fig = plt.figure(figsize=(WIDTH, 2.98))
    values = []
    for region, title, at, more in (("India", "(a) India", (0.30, 0.22, 2.13), {}),
                                    ("US", "(b) United States", (2.56, 0.22, 2.55), {"km": 1000, "degrees_on": "right bottom"})):
        ax, view = base_map(fig, region, at, title, BLUES, **more)
        p = places(region)
        ax.scatter(p["longitude"], p["latitude"], s=area(p["mw"]), facecolor=CIRCLE, edgecolor=INK, linewidth=0.45, transform=ccrs.PlateCarree(), zorder=6)
        name_places(ax, view, p, NAMES[region])
        values.append(p.assign(region=region))
        if region == "India":
            circle_key(ax, [400, 100, 10], area, "MW", 0.075, [0.27, 0.20, 0.145], facecolor=CIRCLE, edgecolor=INK)
    k = fig.add_axes((2.56 / WIDTH, 0.0, 2.80 / WIDTH, 0.335))           # the key: the classes, and how much of the IT power stands in each
    k.set(xlim=(0, 100), ylim=(0, 10)); k.axis("off")
    k.text(0, 9.2, "Average scarcity factor of the river basin (world = 1)", fontsize=7.5, va="center")
    scarcity_key(k, BLUES, 7.5)
    k.text(0, 5.2, "Share of the IT power in each class, %", fontsize=7.5, va="center")
    for y, region in ((2.75, "India"), (0.9, "US")):
        k.text(0, y + 0.72, region, fontsize=7.5, va="center")
        x = 11.0
        for share, c, dark in zip(power_by_scarcity(region), BLUES, (0, 0, 0, 1, 1)):
            w = share * 0.89
            if share > 0:
                k.add_patch(plt.Rectangle((x, y), w, 1.45, facecolor=c, edgecolor="white", linewidth=0.8))
                k.text(x + w / 2, y + 0.68, f"{share:.0f}", fontsize=7.5, ha="center", va="center", color="white" if dark else INK)
            x += w
    save(fig, "sites", pd.concat(values))


STATES = {"India": {"Uttar Pradesh": (10, 1, "left"), "Tamil Nadu": (8, 0, "left"), "Karnataka": (-6, 0, "right"), "Maharashtra": (6, 0, "left"), "Haryana": (-5, 3, "right"),
                    "Delhi": (-8, -9, "right"), "West Bengal": (-4, 4, "right"), "Bihar": (0, 8, "center"), "Punjab": (4, 2, "left"), "Gujarat": (4, 1, "left"),
                    "Odisha": (2, -8, "center"), "Telangana": (6, 1, "left")},
          "US": {"California": (-10, -18, "center"), "Colorado": (8, 0.5, "left"), "Arizona": (8, -1, "left"), "Nevada": (3, 10, "right"), "Oregon": (8, -4, "left"),
                 "Nebraska": (5, 10, "center"), "Utah": (0, 9, "center"), "Virginia": (4, -6, "left"), "Washington": (4, 4, "left"), "New York": (3, 5, "center")}}

TWO_LINES = ("California", "Virginia")


def states_map() -> None:
    """In which states scarce water falls or rises when a tenth of the computing moves by the combined rule."""
    column = "moved by scarce water and carbon (the paper's rule): change"
    area = lambda x: 11.0 * np.abs(np.asarray(x, dtype=float))          # square points per million m3-eq
    fig = plt.figure(figsize=(WIDTH, 2.98))
    values = []
    for region, title, at, more in (("India", "(a) India", (0.30, 0.22, 2.13), {}),
                                    ("US", "(b) United States", (2.56, 0.22, 2.55), {"km": 1000, "degrees_on": "right bottom"})):
        ax, view = base_map(fig, region, at, title, GREYS, other="#ffffff", **more)
        s = sites(region)
        middle = lambda c: (s[c] * s["mw"]).groupby(s["state"]).sum() / s.groupby("state")["mw"].sum()
        t = table("08m_which_states_carry_more")
        t = t[t["region"] == region].set_index("state").assign(latitude=middle("latitude"), longitude=middle("longitude"))
        t["change"] = t[column]
        for part, look in ((t[t["change"].abs() < 0.1], {"s": 4, "facecolor": "white", "edgecolor": INK, "linewidth": 0.5}),
                           (t[t["change"] <= -0.1], {"facecolor": WATER, "edgecolor": "white", "linewidth": 0.5}),
                           (t[t["change"] >= 0.1], {"facecolor": MORE, "edgecolor": "white", "linewidth": 0.5, "marker": "D"})):
            size = area(part["change"]) * (np.pi / 4 if look.get("marker") == "D" else 1)          # a diamond as large as the circle
            ax.scatter(part["longitude"], part["latitude"], transform=ccrs.PlateCarree(), zorder=6, **({"s": size} | look))
        for state, (dx, dy, side) in STATES[region].items():
            r = t.loc[state]
            ax.annotate(f"{state}{chr(10) if state in TWO_LINES else ' '}{r['change']:+.1f}".replace("-", "\u2212"), view.transform_point(r["longitude"], r["latitude"], ccrs.PlateCarree()), (dx, dy),
                        textcoords="offset points", ha=side, va="center", fontsize=7, linespacing=0.9, path_effects=HALO, zorder=9)
        values.append(t.reset_index()[["region", "state", "sites", "change", "latitude", "longitude"]])
    k = fig.add_axes((2.56 / WIDTH, 0.0, 2.80 / WIDTH, 0.335))
    k.set(xlim=(0, 100), ylim=(0, 10)); k.axis("off")
    k.text(0, 9.2, "Change in scarce water, million m³-eq a year", fontsize=7.5, va="center")
    k.scatter([5, 14.5, 21.5], [6.7] * 3, s=area([15, 5, 1]), color=WATER); k.text(24.5, 6.65, "falls (15, 5, 1)", fontsize=7.5, va="center")
    k.scatter([51, 57], [6.7] * 2, s=area([5, 1]) * np.pi / 4, color=MORE, marker="D"); k.text(60, 6.65, "rises (5, 1)", fontsize=7.5, va="center")
    k.scatter(82, 6.7, s=4, facecolor="white", edgecolor=INK, linewidth=0.5); k.text(84, 6.65, "below 0.1", fontsize=7.5, va="center")
    k.text(0, 3.9, "Average scarcity factor of the river basin (world = 1)", fontsize=7.5, va="center")
    scarcity_key(k, GREYS, 2.2)
    save(fig, "states", pd.concat(values))


# =========================================================================== the charts
def bars(ax, limit: float, step: float, unit: str = "") -> None:
    """The common look of horizontal bars: names on the left, a few light grid lines."""
    ax.set(xlim=(0, limit), xticks=np.arange(0, limit + 1e-9, step), xlabel=unit, ylabel="")
    ax.grid(axis="x", color="#e6e6e3", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    ax.tick_params(axis="y", labelcolor=INK)


def key(ax, handles: list, y: float = 1.0, x: float = 0.0, **more) -> None:
    ax.legend(handles=handles, **({"loc": "lower left", "bbox_to_anchor": (x, y), "ncols": len(handles), "handlelength": 0.9, "handleheight": 0.8, "columnspacing": 0.9,
                                   "handletextpad": 0.35, "borderpad": 0, "borderaxespad": 0} | more))


def burden() -> None:
    """Scarce water per kWh in three regions, the four Indian grids, and estimates for two operators against their reports."""
    from dcfootprint.io.electricitymaps import STATE_TO_EM
    fig = plt.figure(figsize=(WIDTH, 1.95))
    a, b, c = (fig.add_axes((x, 0.2, w, 0.575)) for x, w in ((0.066, 0.235), (0.378, 0.225), (0.722, 0.268)))
    for ax, x, title in ((a, 0.0, "(a) Scarce water per kWh"), (b, 0.318, "(b) India by regional grid"), (c, 0.645, "(c) Estimates against reports")):
        fig.text(x, 0.955, title, fontsize=8.2, fontweight="bold", va="center")

    r = table("03_three_regions").set_index("region")
    r["plants"] = r["scarce_Leq_per_kWh"] * r["power_plants_share_of_scarce"]
    sns.barplot(x=r["scarce_Leq_per_kWh"], y=r.index, ax=a, color=WATER_LIGHT, saturation=1, width=0.5)
    sns.barplot(x=r["plants"], y=r.index, ax=a, color=WATER, saturation=1, width=0.5)
    for y, x in enumerate(r.itertuples()):
        a.text(x.scarce_Leq_per_kWh + 3, y, f"{x.scarce_Leq_per_kWh:.0f}", va="center", fontsize=7.5)
        if x.plants > 25:
            a.text(x.plants / 2, y, f"{x.power_plants_share_of_scarce:.0%}", va="center", ha="center", fontsize=7.5, color="white")
    bars(a, 140, 50, "L-eq")
    key(a, [Patch(color=WATER, label="power plants"), Patch(color=WATER_LIGHT, label="on site")], 1.04, -0.21)

    g = pd.read_parquet(RESULTS / "account_india.parquet")
    g = g.groupby(g["state"].map(STATE_TO_EM))[["e_grid_mwh", "water_scarcity_l_eq"]].sum()
    g = (100 * g / g.sum()).loc[["IN-NO", "IN-WE", "IN-SO", "IN-EA"]].set_axis(["North", "West", "South", "East"])
    g.columns = ["electricity", "scarce water"]
    sns.barplot(g.rename_axis("grid").reset_index().melt("grid"), x="value", y="grid", hue="variable", ax=b, palette=[GREY, WATER], saturation=1, width=0.72, legend=False)
    for y, x in enumerate(g.itertuples(index=False)):
        for k, v in enumerate(x):
            b.text(v + 1.4, y + (k - 0.5) * 0.4, f"{v:.0f}", va="center", fontsize=7)
    bars(b, 56, 20, "share in %")
    key(b, [Patch(color=GREY, label="electricity"), Patch(color=WATER, label="scarce water")], 1.04, -0.24)

    o = table("02_our_estimates_against_reports").set_index("operator").loc[["ctrls", "stt gdc"]]
    rows = [(what, name, o.loc[k, f"{what}, assumed / reported"], o.loc[k, f"{what}, averages / reported"])
            for what in ("electricity", "on-site water") for k, name in (("ctrls", "CtrlS"), ("stt gdc", "STT GDC"))]
    at = [0.0, 0.85, 2.35, 3.2]
    c.axvline(1, color=INK, linewidth=0.9, zorder=1)
    for y, (_, _, usual, ours) in zip(at, rows):
        c.plot([ours, usual], [y, y], color=GREY, linewidth=1.4, zorder=2, solid_capstyle="round")
        c.scatter(usual, y, s=26, color=INK, zorder=3)
        c.scatter(ours, y, s=26, facecolor="white", edgecolor=INK, linewidth=1.0, zorder=3)
        c.text(usual + 0.17, y, f"{usual:.1f}", va="center", fontsize=7.5)
        beside = ours < 1.1                                              # above the point if the label would stand on the line at 1
        c.text(ours - (0.15 if beside else 0), y - (0 if beside else 0.42), f"{ours:.1f}", va="center", ha="right" if beside else "center", fontsize=7, color=SOFT)
    bars(c, 4, 1, "estimate / report")
    c.set(ylim=(3.7, -0.95), yticks=at, yticklabels=[n for _, n, *_ in rows])
    for y, what in ((-0.62, "electricity"), (1.73, "on-site water")):
        c.text(4.0, y, what, fontsize=7.5, color=SOFT, ha="right", va="center")
    key(c, [Line2D([], [], marker="o", ls="", ms=4.6, color=INK, label="usual values"), Line2D([], [], marker="o", ls="", ms=4.6, mfc="white", mec=INK, label="our values")], 1.04, -0.27)
    long = lambda d, panel: d.stack().rename("value").reset_index().set_axis(["row", "column", "value"], axis=1).assign(panel=panel)
    save(fig, "burden", pd.concat([long(r[["scarce_Leq_per_kWh", "plants"]], "a"), long(g, "b"),
                                   pd.DataFrame([(f"{n}, {w}", k, v) for w, n, u, m in rows for k, v in (("usual values", u), ("our values", m))], columns=["row", "column", "value"]).assign(panel="c")]))


REPORTS = {"nothing": "no report", "ratios": "PUE and WUE", "on-site water": "on-site water", "electricity": "electricity", "both totals": "electricity and\non-site water"}


def remaining() -> None:
    """What each report leaves of the uncertainty, and what would still be left if the grid side were known."""
    from matplotlib.legend_handler import HandlerTuple
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 3.3), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.19, right=0.985, top=0.885, bottom=0.135, wspace=0.08, hspace=0.26)
    values, names = [], list(REPORTS.values())
    for row, (region, file) in enumerate((("India", "04_what_each_number_reveals_india"), ("United States", "04b_what_each_number_reveals_us"))):
        d = table(file)
        for ax, outcome, dark, light in zip(axes[row], ("carbon", "scarce water"), (CARBON, WATER), (CARBON_LIGHT, WATER_LIGHT)):
            x = 100 * d[d["outcome"] == outcome].set_index("report").loc[list(REPORTS), ["silent", "reservoir rule"]].set_axis(["left", "left, grid side known"], axis=1)
            sns.barplot(x=x["left"].to_numpy(), y=names, ax=ax, color=light, saturation=1, width=0.6)
            sns.barplot(x=x["left, grid side known"].to_numpy(), y=names, ax=ax, color=dark, saturation=1, width=0.6)
            for y, (total, known) in enumerate(x.to_numpy()):
                ax.text(total + 1.5, y, f"{total:.0f}", va="center", fontsize=8, fontweight="bold" if y in (1, 4) else "normal")
                if total - known > 0.5:
                    ax.text(known - 1.2, y, f"{known:.0f}", va="center", ha="right", fontsize=7.5, color="white")
            bars(ax, 111, 25)
            values.append(x.reset_index().assign(region=region, outcome=outcome))
        for label in axes[row, 0].get_yticklabels():
            label.set_fontweight("bold" if label.get_text() in (REPORTS["ratios"], REPORTS["both totals"]) else "normal")
        fig.text(0.0, axes[row, 0].get_position().y1 + 0.022, f"({'ab'[row]}) {region}", fontsize=8.5, fontweight="bold", va="center")
    for ax, name in zip(axes[0], ("Carbon emissions", "Scarce water")):
        ax.text(0, 1.16, f"{name}, uncertainty left in %", transform=ax.transAxes, fontsize=8, va="center")
    fig.legend(handles=[(Patch(color=CARBON), Patch(color=WATER)), (Patch(color=CARBON_LIGHT), Patch(color=WATER_LIGHT))], labels=["left even if the grid side is known", "would be settled by the grid side"],
               handler_map={tuple: HandlerTuple(ndivide=None, pad=0.15)}, loc="lower center", bbox_to_anchor=(0.585, 0.0), ncols=2, handlelength=2.0, handleheight=0.8, columnspacing=1.8, borderpad=0.1)
    save(fig, "remaining", pd.concat(values))


WAYS = {"carbon": "carbon alone", "litres and carbon": "litres and carbon", "cooling water in litres (WUE)": "WUE of the sites", "litres": "litres",
        "litres by the site's own yearly scarcity, and carbon": "litres by yearly scarcity, and carbon", "the power plants' scarce water and carbon, 29 to 71": "scarce water of power plants, and carbon",
        "scarce water and carbon (the paper's rule)": "combined rule"}


def versions(region: str) -> pd.DataFrame:
    """Change of scarce water and of carbon in each of the 600 possible versions of a country's sites (those of Table 6), for every rule.
    The first call runs them and keeps them beside the figures (about a minute)."""
    file = OUT / f"versions_{region.lower()}.csv"
    if not file.exists():
        import paper_tables as P
        from dcfootprint import shifting as M
        a = P.account_under(P.NO_REPORTS, region)
        views = M.views(a, region)
        names = [k for k in ("the account", "own state", "national grid") if k in views]
        fleets = [M.fleet(a, views[k]) for k in names]
        own, rows = M.own_sites(fleets[0]), []
        for n, (real, d) in enumerate(M.possible(fleets, region)):
            grid = next(k for k, f in zip(names, fleets) if np.allclose(real["carbon"] / d["pue"], f["carbon"]))
            rows += [(n, grid, rule, -s[M.SAVED[0]], -s[M.SAVED[1]]) for rule, s in M.by_rule(real, P.MOVABLE[0], own).iterrows()]
        OUT.mkdir(exist_ok=True)
        d = pd.DataFrame(rows, columns=["version", "grid", "rule", "scarce water", "carbon"])
        d[d["rule"].isin(WAYS)].to_csv(file, index=False, float_format="%.6g")
    return pd.read_csv(file)


def tradeoff() -> None:
    """Scarce water against carbon for the seven ways to steer computing, with the spread over the 600 versions."""
    ours = "scarce water and carbon (the paper's rule)"
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.95), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.925, bottom=0.28, wspace=0.06)
    values = []
    for ax, region, title in zip(axes, ("India", "US"), ("(a) India", "(b) United States")):
        d = versions(region)
        d = d[d["rule"].isin(WAYS)]
        q = d.groupby("rule")[["scarce water", "carbon"]]
        m, lo, hi = q.mean().loc[list(WAYS)], q.quantile(0.05).loc[list(WAYS)], q.quantile(0.95).loc[list(WAYS)]
        ax.add_patch(plt.Rectangle((-4, -8), 4, 8, color="#edf3f0", linewidth=0, zorder=0))
        ax.axhline(0, color="#8f8f8b", linewidth=0.7, zorder=1); ax.axvline(0, color="#8f8f8b", linewidth=0.7, zorder=1)
        ax.text(-3.88, -7.7, "both fall", fontsize=7.5, color="#4f6b5f", va="bottom")
        for rule, colour in (("carbon", CARBON), (ours, WATER)):
            sns.scatterplot(d[d["rule"] == rule], x="carbon", y="scarce water", ax=ax, s=5, color=colour, alpha=0.22, linewidth=0, zorder=2, rasterized=True)
        for n, rule in enumerate(WAYS):
            main = {"carbon": CARBON, ours: WATER}.get(rule)
            x, y = m.loc[rule, "carbon"], m.loc[rule, "scarce water"]
            ax.errorbar(x, y, xerr=[[x - lo.loc[rule, "carbon"]], [hi.loc[rule, "carbon"] - x]], yerr=[[y - lo.loc[rule, "scarce water"]], [hi.loc[rule, "scarce water"] - y]],
                        fmt="none", ecolor=main or "#a3a39f", elinewidth=1.3 if main else 0.7, zorder=5 if main else 3)
            ax.scatter(x, y, s=46 if main else 62, color=main or "#7c7c78", edgecolor="white", linewidth=0.8, zorder=7 if main else 6)
            if not main:
                ax.text(x, y - 0.04, str(n), fontsize=7, color="white", ha="center", va="center", zorder=8, fontweight="bold")
        for name, x, y in (("carbon alone", -3.55, 6.4), ("combined rule", -3.33, -4.3)) if region == "India" else (("carbon alone", -1.75, 3.9), ("combined rule", -2.18, -6.4)):
            ax.text(x, y, name, fontsize=8, fontweight="bold", va="center", path_effects=HALO, zorder=9)
        if region == "India":                                           # the versions differ most by the power plants that supply the sites
            for name, x, y in (("region", -1.42, 5.6), ("own state", -3.58, 3.75), ("country", -0.52, -2.35), ("region", -0.42, -4.8), ("own state", -0.62, -6.3)):
                ax.text(x, y, name, fontsize=7, color=SOFT, style="italic", va="center", path_effects=HALO, zorder=8)
        values.append(pd.concat([m.add_suffix(", mean"), lo.add_suffix(", 5%"), hi.add_suffix(", 95%")], axis=1).reset_index().assign(region=region))
        ax.set(xlim=(-4, 1.5), ylim=(-8, 8), xlabel="Change in carbon emissions, %", ylabel="Change in scarce water, %")
        ax.set_title(title, pad=4)
        ax.xaxis.set_major_formatter(SIGNED); ax.yaxis.set_major_formatter(SIGNED)
    k = fig.add_axes((0.085, 0.0, 0.905, 0.13)); k.set(xlim=(0, 100), ylim=(0.8, 3)); k.axis("off")
    k.text(0, 2.5, "Other ways to steer:", fontsize=7.5, va="center")
    for n, (x, y) in enumerate(((21.5, 2.5), (47, 2.5), (73, 2.5), (0.9, 1.45), (47, 1.45)), start=1):
        k.scatter(x + 0.4, y, s=50, color="#7c7c78"); k.text(x + 0.4, y - 0.04, str(n), fontsize=6.8, color="white", ha="center", va="center", fontweight="bold")
        k.text(x + 2.6, y, list(WAYS.values())[n], fontsize=7.5, va="center")
    save(fig, "tradeoff", pd.concat(values))


CITIES = {"North": ["Noida"], "West": ["Gandhinagar", "Mumbai", "Pune"], "South": ["Hyderabad", "Bengaluru", "Chennai"], "East": ["Kolkata"]}
STEPS, STEP_NAMES = [0, 10, 30, 100, 300, 1000], ["up to 10", "10 to 30", "30 to 100", "100 to 300", "over 300"]


def months() -> None:
    """Scarce water behind one kWh of computing at the sites of STT GDC, by city and month, and where the computing would go."""
    a = pd.read_parquet(RESULTS / "account_india.parquet")
    a = a[a["operator"] == "STT GDC India"].groupby(["city", "month"])[["water_scarcity_l_eq", "e_it_mwh"]].sum()
    v = (a["water_scarcity_l_eq"] / a["e_it_mwh"] / 1000).unstack()
    if not np.allclose(v.loc["Noida"], v.loc["Delhi"]):                  # one basin and one grid: the same row
        raise ValueError("Noida and Delhi differ, so they need a row each")
    goes = table("08n_where_the_computing_goes").set_index("who").loc["STT GDC India"]
    most = {m: goes[f"month {m}"].split(",")[0].rsplit(" ", 1)[0].replace("Delhi", "Noida") for m in range(1, 13)}
    tall = 178
    fig = plt.figure(figsize=(WIDTH, tall / 72.27))
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0)); ax.set(xlim=(0, 390), ylim=(0, tall)); ax.axis("off")         # one unit = one point
    left, wide, high, y, colours, shade = 85, 25.3, 15.5, tall - 14, ListedColormap(BLUES), BoundaryNorm(STEPS, 5)
    pill = lambda x, y: ax.add_patch(FancyBboxPatch((x + 4.4, y + 2.6), wide - 8.8, high - 5.2, boxstyle="round,pad=0,rounding_size=5", facecolor=CIRCLE, edgecolor="none"))
    for m, name in enumerate(MONTHS):
        ax.text(left + (m + 0.5) * wide, tall - 7, name, ha="center", va="center", fontsize=8)
    for grid, cities in CITIES.items():
        ax.text(0, y - high * len(cities) / 2, grid, va="center", fontsize=8, color=SOFT)
        for city in cities:
            y -= high
            ax.text(left - 5, y + high / 2, {"Noida": "Noida, Delhi"}.get(city, city), ha="right", va="center", fontsize=8)
            for m in range(1, 13):
                x, value, here = left + (m - 1) * wide, v.loc[city, m], most[m] == city
                ax.add_patch(plt.Rectangle((x, y), wide, high, facecolor=colours(shade(value)), edgecolor="white", linewidth=1.0))
                if here:
                    pill(x, y)
                ax.text(x + wide / 2, y + high / 2 - 0.4, f"{value:.0f}", ha="center", va="center", fontsize=7.5, fontweight="bold" if here else "normal", color=INK if here or value <= 100 else "white")
        y -= 3.5
    ax.text(0, 18.5, "Scarce water, L-eq per kWh of computing", fontsize=7.5, va="center")
    for x, c, n in zip((160, 202, 246, 292, 343), BLUES, STEP_NAMES):
        ax.add_patch(plt.Rectangle((x, 15), 8, 7, facecolor=c, edgecolor="#9a9a96", linewidth=0.3)); ax.text(x + 10.5, 18.3, n, fontsize=7.5, va="center")
    pill(-4.4, -2.0); ax.text(20, 5.6, "takes most of the computing that moves in this month (combined rule)", fontsize=7.5, va="center")
    save(fig, "months", v.reset_index().melt("city", var_name="month", value_name="L-eq per kWh").assign(goes=lambda d: d["city"].replace("Delhi", "Noida") == d["month"].map(most)))


FIGURES = {"sites": sites_map, "burden": burden, "remaining": remaining, "tradeoff": tradeoff, "months": months, "states": states_map}

if __name__ == "__main__":
    plt.rcParams.update(LOOK)
    for name in sys.argv[1:] or FIGURES:
        FIGURES[name]()
