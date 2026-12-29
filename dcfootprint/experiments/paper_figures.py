"""The charts and maps of the paper. Everything they show comes from the result tables in results/paper/ (paper_tables.py) and
from the input data. Matplotlib draws the charts with Seaborn, Cartopy the maps with GeoPandas. Every figure is saved as a PDF for
the paper and as a PNG to look at, and the values that it shows stand in a CSV file with the same name.

One look for all: as wide as the text (390 pt), every panel a closed box, the boxes of a figure equal in size and in line, the key
inside a box, Arial of 7 pt or more, and three colours with one meaning each: teal = scarce water, red = carbon, sand = electricity.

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
from cartopy.feature import ShapelyFeature
from cartopy.mpl.path import shapely_to_path
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "paper"
OUT = RESULTS / "figures"
NATURAL_EARTH = ROOT.parent / "data" / "natural_earth"

WIDTH = 390.0                                                          # the text width of the paper, in points
WATER, CARBON, POWER, INK = "#2a9d8f", "#c8323c", "#e9c46a", "#1a1a1a"
WATER_LIGHT, CARBON_LIGHT, GREY, GREY_LIGHT = "#a5d6cf", "#efb6b9", "#8a8a8a", "#cfcfcf"
TEALS = LinearSegmentedColormap.from_list("teals", [(0, "#f7fbfa"), (0.33, "#d3ece8"), (0.55, "#9fd3cb"), (0.76, "#3aa396"), (1, "#0f4f48")])
LOOK = {"font.family": "Arial", "font.size": 8, "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 3.5,
        "axes.labelsize": 8, "axes.labelpad": 2.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8, "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.major.pad": 2, "ytick.major.pad": 2, "legend.fontsize": 7.5,
        "legend.frameon": True, "legend.framealpha": 0.92, "legend.edgecolor": "#cccccc", "legend.borderpad": 0.35, "legend.handlelength": 1.0, "legend.handleheight": 0.8,
        "legend.handletextpad": 0.4, "legend.columnspacing": 0.9, "legend.labelspacing": 0.3, "legend.borderaxespad": 0.35, "patch.linewidth": 0.6,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": INK, "mathtext.default": "regular", "pdf.fonttype": 42}
SIGNED = FuncFormatter(lambda x, _: "0" if abs(x) < 1e-9 else f"{x:+g}".replace("-", "\u2212"))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / f"{name}.csv")


def page(height: float):
    """A figure as wide as the text, and a function that puts a box on it. All measures in points from the upper left corner."""
    fig = plt.figure(figsize=(WIDTH / 72.27, height / 72.27))
    box = lambda left, top, wide, high, **more: fig.add_axes((left / WIDTH, 1 - (top + high) / height, wide / WIDTH, high / height), **more)
    return fig, box


def save(fig, name: str, values: pd.DataFrame) -> None:
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", dpi=600)
    fig.savefig(OUT / f"{name}.png", dpi=300)
    values.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    plt.close(fig)


# =========================================================================== the maps
SCARCITY = [0, 1, 5, 20, 60, 100]                                      # classes of the average scarcity factor; 1 = the world's average
SCARCITY_NAMES = ["up to 1", "1 to 5", "5 to 20", "20 to 60", "over 60"]
DRY = ["#f6efdf", "#ecd9ad", "#dcb06a", "#b9743c", "#7d3f22"]           # from moist to dry, and the same in pale
PALE = ["#faf6ec", "#f5ead1", "#edd5ab", "#e0bc9c", "#c79c86"]
LAND, SEA, LAKE, RIVER, SITE = "#e4e4e1", "#dfe9ef", "#c5dbe6", "#93bdd3", "#12495a"
ROUNDING = 0.17                                                        # degrees; how much the steps of the outlines are rounded off
JOIN_KM = 75                                                           # sites closer than this share a circle
# projection, and window in degrees (what is read) and in metres of the projection (what is shown)
VIEW = {"India": (ccrs.AlbersEqualArea(79, 20, standard_parallels=(12, 28)), (66, 92, 6, 35), (-1180e3, 1120e3, -1360e3, 1370e3)),
        "US": (ccrs.AlbersEqualArea(-96, 37.5, standard_parallels=(29.5, 45.5)), (-131, -61, 22, 52), (-2990e3, 2520e3, -1420e3, 1560e3))}
HALO = [pe.withStroke(linewidth=1.7, foreground="white")]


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
    x0, x1, y0, y1 = window[0] - 8, window[1] + 8, window[2] - 5, window[3] + 5
    frame = shapely.box(x0, y0, x1, y1)
    line = gpd.read_file(NATURAL_EARTH / "ne_10m_coastline.shp").clip(frame)
    parts = list(shapely.ops.polygonize(shapely.unary_union([*line.geometry.explode(index_parts=False), frame.exterior])))
    b = basins().cx[x0:x1, y0:y1]
    tree, held = shapely.STRtree(parts), np.zeros(len(parts))
    for point, area in zip(b.geometry.representative_point(), b.geometry.area):
        held[tree.query(point, predicate="within")] += area
    return shapely.unary_union([p for p, h in zip(parts, held) if h > 0.35 * p.area])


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


def outlines(name: str, region: str, rank: int) -> gpd.GeoSeries:
    """Rivers or lakes of Natural Earth inside a window, the larger ones only."""
    x0, x1, y0, y1 = VIEW[region][1]
    g = gpd.read_file(NATURAL_EARTH / f"{name}.shp").cx[x0:x1, y0:y1]
    return g.geometry[g["scalerank"] <= rank]


@functools.lru_cache
def classes(region: str) -> tuple:
    """The class of scarcity on a fine grid of degrees (5 = no basin of the account), with its left and upper edge and its step. AWARE's
    cells are half a degree wide and end short of the shore in places: empty cells take the nearest basin, and the steps of the outlines
    are rounded off by less than a cell. Every site must keep the class of its basin."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    step = 0.05
    x0, x1, y0, y1 = VIEW[region][1]
    x0, x1, y0, y1 = x0 - 8, x1 + 8, y0 - 5, y1 + 5
    b = basins().cx[x0:x1, y0:y1]
    kind = np.where(b["basin_id"].isin(basins_in_use(region)), np.digitize(b["factor"], SCARCITY[1:-1], right=True), 5)
    x, y = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y1 - step / 2, y0, -step))
    cell, basin = shapely.STRtree(b.geometry.to_numpy()).query(shapely.points(x.ravel(), y.ravel()), predicate="within")
    k = np.full(x.size, -1)
    k[cell] = kind[basin]
    k = k.reshape(x.shape)
    k = k[tuple(distance_transform_edt(k < 0, return_distances=False, return_indices=True))]
    k = np.argmax([gaussian_filter((k == i).astype(float), ROUNDING / step) for i in range(6)], axis=0)
    s = sites(region)
    shown = k[((y1 - s["latitude"]) / step).astype(int), ((s["longitude"] - x0) / step).astype(int)]
    wrong = s[shown != np.digitize(s["factor"], SCARCITY[1:-1], right=True)]
    if len(wrong):
        print(f"{region}: {len(wrong)} sites ({wrong['mw'].sum():.0f} MW) stand within a few km of an outline and show the colour of the next basin: {sorted(set(wrong['city']))}")
    return k, x0, y1, step


@functools.lru_cache
def relief() -> np.ndarray:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(NATURAL_EARTH / "SR_LR.tif"))


def land(region: str, inches: float, colours: list[str], dpi: int = 300) -> np.ndarray:
    """The land in the colours of its classes, shaded by the terrain (Natural Earth's shaded relief, where 206 is flat ground)."""
    from scipy.ndimage import map_coordinates
    view, _, (x0, x1, y0, y1) = VIEW[region]
    nx = int(inches * dpi)
    x, y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y1, y0, int(nx * (y1 - y0) / (x1 - x0))))
    at = ccrs.PlateCarree().transform_points(view, x, y)
    lon, lat = at[..., 0], at[..., 1]
    k, left, top, step = classes(region)
    paint = np.array([to_rgb(c) for c in (*colours, LAND)])[k[((top - lat) / step).astype(int), ((lon - left) / step).astype(int)]]
    r = relief()
    size = 360 / r.shape[1]
    light = map_coordinates(r.astype(np.float32), [(90 - lat) / size - 0.5, (lon + 180) / size - 0.5], order=1)[..., None] / 206
    paint = paint * np.clip(light, 0, 1)
    return np.clip(paint + (1 - paint) * np.clip((light - 1) / 0.24, 0, 1) * 0.55, 0, 1)


def base_map(ax, region: str, inches: float, title: str, colours: list[str] = DRY, km: int = 500) -> None:
    """A map with terrain, rivers, lakes and a soft shore. No borders are drawn."""
    view, window, (x0, x1, y0, y1) = VIEW[region]
    ax.set_extent((x0, x1, y0, y1), view)
    frame = shapely.box(x0 - 3e5, y0 - 3e5, x1 + 3e5, y1 + 3e5)
    ground = view.project_geometry(shore(window), ccrs.PlateCarree()).buffer(0).intersection(frame)
    ax.set_facecolor(SEA)
    for width, alpha in ((6, 0.10), (4, 0.12), (2, 0.16)):              # the sea grows lighter away from the shore
        ax.add_feature(ShapelyFeature([ground.boundary], view, facecolor="none", edgecolor="#8fb4c8", linewidth=width, alpha=alpha), zorder=1)
    picture = ax.imshow(land(region, inches, colours), extent=(x0, x1, y0, y1), transform=view, origin="upper", zorder=2, interpolation="none")
    cut = PathPatch(shapely_to_path(ground), transform=ax.transData, facecolor="none", edgecolor="none")
    ax.add_patch(cut)
    picture.set_clip_path(cut)
    ax.add_geometries(outlines("ne_50m_rivers_lake_centerlines", region, 6 if region == "India" else 5), ccrs.PlateCarree(), facecolor="none", edgecolor=RIVER, linewidth=0.4, zorder=3)
    ax.add_geometries(outlines("ne_50m_lakes", region, 3), ccrs.PlateCarree(), facecolor=LAKE, edgecolor="#7ba3b8", linewidth=0.25, zorder=3)
    ax.add_feature(ShapelyFeature([ground.boundary], view, facecolor="none", edgecolor="#5d6f7a", linewidth=0.35), zorder=3)
    a, b = x1 - 0.045 * (y1 - y0) - km * 1000, y0 + 0.045 * (y1 - y0)
    ax.plot([a, a + km * 1000], [b, b], color=INK, linewidth=1.2, solid_capstyle="butt", transform=view, zorder=8)
    ax.text(a + km * 500, b + 0.015 * (y1 - y0), f"{km:,} km", ha="center", va="bottom", fontsize=7, transform=view, zorder=8)
    ax.spines["geo"].set(linewidth=0.8, edgecolor=INK, zorder=20)
    ax.set_title(title)
    ax.set_extent((x0, x1, y0, y1), view)


def two_maps(below: float, colours: list[str] = DRY) -> tuple:
    """India and the US side by side in boxes of the same height, over the full width, with room for more `below`."""
    gap = 6
    shape = {r: (VIEW[r][2][1] - VIEW[r][2][0]) / (VIEW[r][2][3] - VIEW[r][2][2]) for r in VIEW}
    high = (WIDTH - 1.6 - gap) / sum(shape.values())
    fig, box = page(12 + high + 1 + below)
    axes, left = {}, 0.8
    for region, title in (("India", "(a) India"), ("US", "(b) United States")):
        axes[region] = box(left, 12, shape[region] * high, high, projection=VIEW[region][0])
        base_map(axes[region], region, shape[region] * high / 72.27, title, colours)
        left += shape[region] * high + gap
    return fig, box, axes, 12 + high


def power_by_scarcity(region: str) -> np.ndarray:
    """Share of the IT power that stands in basins of each class of scarcity, in %."""
    s = sites(region)
    return 100 * np.bincount(np.digitize(s["factor"], SCARCITY[1:-1], right=True), s["mw"], minlength=5) / s["mw"].sum()


# where a name stands beside its circle: (name, points to the right, points upwards, side of the text that touches)
NAMES = {"India": {"Navi Mumbai": ("Mumbai", -7, -13, "center"), "Chennai": ("Chennai", 7, 0, "left"), "Noida": ("Delhi, Noida", 7, 0, "left"), "Pune": ("Pune", 6, 0, "left"),
                   "Bengaluru": ("Bengaluru", -5, 0, "right"), "Hyderabad": ("Hyderabad", 5, 0, "left"), "Kolkata": ("Kolkata", -4, 3, "right")},
         "US": {"Aurora": ("Chicago", 0, 12, "center"), "Santa Clara": ("Santa\nClara", -8, 0, "right"), "Sterling": ("Ashburn", 8, -4, "left"), "Hillsboro": ("Hillsboro", -8, 0, "right"),
                "Plano": ("Dallas", 7, 0, "left"), "Mesa": ("Phoenix", 7, 0, "left"), "East Windsor": ("New\nJersey", 7, -2, "left"), "West Jordan": ("Salt Lake City", 7, 0, "left"),
                "Quincy": ("Quincy", 6, 1, "left"), "Atlanta": ("Atlanta", 5, 0, "left"), "Vernon": ("Los\nAngeles", -5, -4, "right")}}


def name_places(ax, names: list) -> None:
    for text, longitude, latitude, dx, dy, side in names:
        ax.annotate(text, ax.projection.transform_point(longitude, latitude, ccrs.PlateCarree()), (dx, dy), textcoords="offset points", ha=side, va="center", fontsize=7, linespacing=0.95, path_effects=HALO, zorder=9)


def circles(ax, places: pd.DataFrame, area, colour: str, marker: str = "o") -> None:
    ax.scatter(places["longitude"], places["latitude"], s=area, facecolor=colour, edgecolor="white", linewidth=0.6, marker=marker, transform=ccrs.PlateCarree(), zorder=6)


def circle(size: float, colour: str, label: str, marker: str = "o") -> Line2D:
    return Line2D([], [], ls="", marker=marker, markersize=size ** 0.5, markerfacecolor=colour, markeredgecolor="white", markeredgewidth=0.6, label=label)


def sites_map() -> None:
    """Where the sites stand, how scarce water is there, and how much of the IT power stands in each class of scarcity."""
    fig, box, axes, end = two_maps(63)
    area = lambda mw: np.maximum(0.33 * np.asarray(mw, dtype=float), 4)            # square points
    values = []
    for region, ax in axes.items():
        p = places(region)
        circles(ax, p, area(p["mw"]), SITE)
        name_places(ax, [(NAMES[region][r.city][0], r.longitude, r.latitude, *NAMES[region][r.city][1:]) for r in p.itertuples() if r.city in NAMES[region]])
        values.append(p.assign(region=region))
    axes["US"].legend(handles=[circle(area(mw), SITE, f"{mw} MW") for mw in (400, 100, 10)], loc="lower left", fontsize=7, labelspacing=0.45, handletextpad=0.5, borderpad=0.4).set_zorder(12)
    ax = box(24, end + 16, WIDTH - 24.8, 32)                            # the key of the colours, as two bars that show where the IT power stands
    for y, region in enumerate(("India", "US")):
        x = 0.0
        for share, c, dark in zip(power_by_scarcity(region), DRY, (0, 0, 0, 1, 1)):
            ax.barh(y, share, left=x, height=0.74, color=c, edgecolor="white", linewidth=0.8)
            if share > 0:
                ax.text(x + share / 2, y + 0.02, f"{share:.0f}", ha="center", va="center", fontsize=7.5, color="white" if dark else INK)
            x += share
    ax.set(xlim=(0, 100), ylim=(1.55, -0.55), xticks=[], yticks=[0, 1], yticklabels=["India", "US"], title="(c) IT power by the water scarcity of the river basin (%)")
    ax.tick_params(axis="y", length=0, pad=3)
    fig.legend(handles=[Patch(facecolor=c, edgecolor=INK, linewidth=0.4, label=n) for c, n in zip(DRY, SCARCITY_NAMES)], loc="lower right", bbox_to_anchor=(1.0, 0.0), ncols=5, frameon=False,
               borderpad=0, borderaxespad=0.1, title=None, columnspacing=1.6, handlelength=1.5)
    fig.text(24 / WIDTH, 4.6 / (end + 1 + 63), "average scarcity factor:", fontsize=7.5, va="center")
    save(fig, "sites", pd.concat(values))


STATES = {"India": {"Uttar Pradesh": (9, 0, "left"), "Tamil Nadu": (7, 0, "left"), "Karnataka": (-6, 0, "right"), "Maharashtra": (6, 1, "left"), "Telangana": (6, 0, "left")},
          "US": {"California": (-7.5, 0, "right"), "Colorado": (8, 0, "left"), "Arizona": (8, 0, "left"), "Nevada": (0, -13, "center"), "Oregon": (-7, 0, "right"),
                 "Nebraska": (5, 0, "left"), "Virginia": (5, -3, "left")}}


def state_lines(region: str) -> shapely.Geometry:
    """The lines between the states of a country, without its outer border."""
    from dcfootprint.settings import params
    g = gpd.read_file(ROOT.parent / params()["grid"]["gadm_path"].replace("IND", {"India": "IND", "US": "USA"}[region]), layer="ADM_ADM_1")
    states = shapely.coverage_simplify(g.geometry.to_numpy(), 0.04)
    return shapely.unary_union([s.boundary for s in states]).difference(shapely.union_all(shapely.buffer(states, 0.005)).buffer(-0.005).boundary.buffer(0.05))


def states_map() -> None:
    """In which states scarce water falls or rises when a tenth of the computing moves by the combined rule."""
    column = "moved by scarce water and carbon (the paper's rule): change"
    area = lambda x: 8.0 * np.abs(np.asarray(x, dtype=float))           # square points per million m3-eq; a diamond gets the area of its circle
    fig, box, axes, end = two_maps(0, PALE)
    values = []
    for region, ax in axes.items():
        ax.add_geometries([state_lines(region)], ccrs.PlateCarree(), facecolor="none", edgecolor="white", linewidth=0.5, zorder=3.2)
        s = sites(region)
        middle = lambda c: (s[c] * s["mw"]).groupby(s["state"]).sum() / s.groupby("state")["mw"].sum()
        d = table("08m_which_states_carry_more")
        d = d[d["region"] == region].set_index("state").assign(latitude=middle("latitude"), longitude=middle("longitude"))
        d["change"] = d[column]
        falls, rises = d[d["change"] <= -0.1], d[d["change"] >= 0.1]
        circles(ax, d[d["change"].abs() < 0.1], 5, GREY)
        circles(ax, falls, area(falls["change"]) + 3, WATER)
        circles(ax, rises, area(rises["change"]) * np.pi / 4 + 5, CARBON, "D")
        name_places(ax, [(f"{n}\n{d.loc[n, 'change']:+.1f}".replace("-", "\u2212"), d.loc[n, "longitude"], d.loc[n, "latitude"], *w) for n, w in STATES[region].items()])
        values.append(d.reset_index()[["region", "state", "sites", "change", "latitude", "longitude"]])
    axes["US"].legend(handles=[circle(area(10) + 3, WATER, "falls by 10"), circle(area(1) + 3, WATER, "falls by 1"), circle(area(1) * np.pi / 4 + 5, CARBON, "rises by 1", "D"), circle(5, GREY, "below 0.1")],
                      loc="lower left", fontsize=7, labelspacing=0.4, handletextpad=0.4, borderpad=0.4).set_zorder(12)
    save(fig, "states", pd.concat(values))


# =========================================================================== the charts
def on_bars(ax, y: float = 1.0, digits: int = 0, **more) -> None:
    """The value of each bar above it."""
    for bar in ax.patches:
        if bar.get_height() > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + y, f"{bar.get_height():.{digits}f}", ha="center", va="bottom", **({"fontsize": 7, "path_effects": HALO, "zorder": 5} | more))


def burden() -> None:
    """Scarce water per kWh in three regions, the four Indian grids, and estimates for two operators against their reports."""
    from dcfootprint.io.electricitymaps import STATE_TO_EM
    high, wide = 112, 98
    fig, box = page(12 + high + 25)
    a, b, c = (box(x, 12, wide, high) for x in (30, 30 + wide + 32, WIDTH - wide - 1))

    r = table("03_three_regions").set_index("region")
    r["plants"] = r["scarce_Leq_per_kWh"] * r["power_plants_share_of_scarce"]
    sns.barplot(x=r.index, y=r["scarce_Leq_per_kWh"], ax=a, color=WATER_LIGHT, saturation=1, width=0.6, edgecolor="white")
    on_bars(a, 2)
    sns.barplot(x=r.index, y=r["plants"], ax=a, color=WATER, saturation=1, width=0.6, edgecolor="white")
    a.set(ylim=(0, 150), yticks=range(0, 151, 50), xlabel="", ylabel="L-eq per kWh", title="(a) Scarce water")
    a.legend(handles=[Patch(color=WATER_LIGHT, label="on site"), Patch(color=WATER, label="power plants")], loc="upper right")

    g = pd.read_parquet(RESULTS / "account_india.parquet")
    g = g.groupby(g["state"].map(STATE_TO_EM))[["e_grid_mwh", "water_scarcity_l_eq"]].sum()
    g = (100 * g / g.sum()).loc[["IN-NO", "IN-WE", "IN-SO", "IN-EA"]].set_axis(["north", "west", "south", "east"])
    g.columns = ["electricity", "scarce water"]
    sns.barplot(g.rename_axis("grid").reset_index().melt("grid"), x="grid", y="value", hue="variable", ax=b, palette=[POWER, WATER], saturation=1, width=0.8, edgecolor="white", linewidth=0.6)
    on_bars(b, 1)
    b.set(ylim=(0, 75), yticks=range(0, 61, 20), xlabel="", ylabel="share (%)", title="(b) India\u2019s grids")
    b.legend(loc="upper right", title=None)

    o = table("02_our_estimates_against_reports").set_index("operator").loc[["ctrls", "stt gdc"]]
    rows = [(what, name, o.loc[k, f"{what}, assumed / reported"], o.loc[k, f"{what}, averages / reported"])
            for what in ("electricity", "on-site water") for k, name in (("ctrls", "CtrlS"), ("stt gdc", "STT"))]
    d = pd.DataFrame([(i, k, v) for i, (_, _, usual, ours) in enumerate(rows) for k, v in (("usual values", usual), ("our values", ours))], columns=["x", "kind", "value"])
    sns.barplot(d, x="x", y="value", hue="kind", ax=c, palette=[GREY, GREY_LIGHT], saturation=1, width=0.8, edgecolor="white", linewidth=0.6)
    on_bars(c, 0.06, 1, fontsize=6.5)
    c.axhline(1, color=INK, linewidth=0.8, linestyle=(0, (4, 2)))
    c.set(ylim=(0, 4.6), yticks=range(5), xticks=range(4), xticklabels=[n for _, n, *_ in rows], xlabel="", ylabel="estimate / report", title="(c) Two operators")
    for x, what in ((0.5, "electricity"), (2.5, "on-site water")):
        c.text(x, -0.115, what, transform=c.get_xaxis_transform(), ha="center", va="top", fontsize=7.5)
    c.legend(loc="upper left", title=None)
    long = lambda d, panel: d.stack().rename("value").reset_index().set_axis(["row", "column", "value"], axis=1).assign(panel=panel)
    save(fig, "burden", pd.concat([long(r[["scarce_Leq_per_kWh", "plants"]], "a"), long(g, "b"),
                                   pd.DataFrame([(f"{n.replace('STT', 'STT GDC')}, {w}", k, v) for w, n, u, m in rows for k, v in (("usual values", u), ("our values", m))], columns=["row", "column", "value"]).assign(panel="c")]))


REPORTS = {"nothing": "no\nreport", "ratios": "PUE and\nWUE", "on-site water": "on-site\nwater", "electricity": "electricity", "both totals": "both\ntotals"}


def remaining() -> None:
    """What each report leaves of the uncertainty, and what would still be left if the grid side were known."""
    high, wide = 150, 176
    fig, box = page(12 + high + 21)
    values = []
    for n, (region, file) in enumerate((("India", "04_what_each_number_reveals_india"), ("United States", "04b_what_each_number_reveals_us"))):
        ax = box(28 + n * (wide + 8), 12, wide, high)
        d = table(file).set_index(["outcome", "report"])[["silent", "reservoir rule"]].set_axis(["left", "left, grid side known"], axis=1) * 100
        d = d.loc[["carbon", "scarce water"]].loc[(slice(None), list(REPORTS)), :].reset_index()
        for column, colours in (("left", [CARBON_LIGHT, WATER_LIGHT]), ("left, grid side known", [CARBON, WATER])):
            sns.barplot(d, x="report", y=column, hue="outcome", order=list(REPORTS), ax=ax, palette=colours, saturation=1, width=0.8, edgecolor="white", linewidth=0.6, legend=False)
            if column == "left":
                on_bars(ax, 1.2, fontsize=7.5)
        ax.set(ylim=(0, 128), yticks=range(0, 101, 25), xlabel="", ylabel="uncertainty left (%)" if n == 0 else "", title=f"({'ab'[n]}) {region}")
        ax.set_xticks(range(5), REPORTS.values())
        if n:
            ax.set_yticklabels([])
            ax.legend(handles=[Patch(color=GREY, label="left if the grid side is known"), Patch(color=GREY_LIGHT, label="settled by it")], loc="upper right", ncols=2)
        else:
            ax.legend(handles=[Patch(color=CARBON, label="carbon emissions"), Patch(color=WATER, label="scarce water")], loc="upper right", ncols=2)
        values.append(d.assign(region=region))
    save(fig, "remaining", pd.concat(values)[["report", "left", "left, grid side known", "region", "outcome"]])



# the seven rules of Table 6
WAYS = ["carbon", "litres and carbon", "cooling water in litres (WUE)", "litres", "litres by the site's own yearly scarcity, and carbon",
        "the power plants' scarce water and carbon, 29 to 71", "scarce water and carbon (the paper's rule)"]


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
    high, wide = 160, 176
    fig, box = page(12 + high + 23)
    values = []
    for n, (region, title) in enumerate((("India", "(a) India"), ("US", "(b) United States"))):
        ax = box(28 + n * (wide + 8), 12, wide, high)
        d = versions(region)
        d = d[d["rule"].isin(WAYS)]
        q = d.groupby("rule")[["scarce water", "carbon"]]
        m, lo, hi = (x.loc[list(WAYS)] for x in (q.mean(), q.quantile(0.05), q.quantile(0.95)))
        ax.add_patch(plt.Rectangle((-4, -8), 4, 8, color="#f0f0ee", linewidth=0, zorder=0))
        ax.axhline(0, color=INK, linewidth=0.8, linestyle=(0, (4, 2)), zorder=1); ax.axvline(0, color=INK, linewidth=0.8, linestyle=(0, (4, 2)), zorder=1)
        for rule, colour in (("carbon", CARBON), (ours, WATER)):
            sns.scatterplot(d[d["rule"] == rule], x="carbon", y="scarce water", ax=ax, s=7, color=colour, alpha=0.3, linewidth=0, zorder=2, rasterized=True)
            ax.scatter(m.loc[rule, "carbon"], m.loc[rule, "scarce water"], s=38, color=colour, edgecolor="white", linewidth=0.9, zorder=6)
        rest = m.drop(index=["carbon", ours])
        ax.scatter(rest["carbon"], rest["scarce water"], s=26, marker="s", color=POWER, edgecolor=INK, linewidth=0.6, zorder=5)
        ax.text(-3.88, -7.75, "both fall", fontsize=7.5, va="bottom")
        ax.set(xlim=(-4, 1.5), ylim=(-8, 8), xlabel="change in carbon emissions (%)", ylabel="change in scarce water (%)" if n == 0 else "", title=title)
        ax.xaxis.set_major_formatter(SIGNED); ax.yaxis.set_major_formatter(SIGNED)
        if n:
            ax.set_yticklabels([])
        ax.legend(handles=[circle(38, CARBON, "carbon alone"), circle(38, WATER, "combined rule"), Line2D([], [], ls="", marker="s", ms=5, mfc=POWER, mec=INK, mew=0.6, label="five other ways")], loc="upper right", handletextpad=0.2)
        values.append(pd.concat([m.add_suffix(", mean"), lo.add_suffix(", 5%"), hi.add_suffix(", 95%")], axis=1).reset_index().assign(region=region))
    save(fig, "tradeoff", pd.concat(values))


CITIES = ["Noida", "Gandhinagar", "Mumbai", "Pune", "Hyderabad", "Bengaluru", "Chennai", "Kolkata"]


def months() -> None:
    """Scarce water behind one kWh of computing at the sites of STT GDC, by city and month, and where the computing would go."""
    a = pd.read_parquet(RESULTS / "account_india.parquet")
    a = a[a["operator"] == "STT GDC India"].groupby(["city", "month"])[["water_scarcity_l_eq", "e_it_mwh"]].sum()
    v = (a["water_scarcity_l_eq"] / a["e_it_mwh"] / 1000).unstack()
    if not np.allclose(v.loc["Noida"], v.loc["Delhi"]):                  # one basin and one grid: the same row
        raise ValueError("Noida and Delhi differ, so they need a row each")
    goes = table("08n_where_the_computing_goes").set_index("who").loc["STT GDC India"]
    most = {m: goes[f"month {m}"].split(",")[0].rsplit(" ", 1)[0].replace("Delhi", "Noida") for m in range(1, 13)}
    row = 14.5
    fig, box = page(5 + 8 * row + 24)
    left, wide = 54, 286
    ax, bar = box(left, 5, wide, 8 * row), box(left + wide + 7, 5, 9, 8 * row)
    sns.heatmap(v.loc[CITIES], ax=ax, cmap=TEALS, norm=LogNorm(1, 1000), cbar_ax=bar, linewidths=0.7, linecolor="white", xticklabels=MONTHS, yticklabels=["Noida, Delhi", *CITIES[1:]])
    ax.scatter([m - 0.5 for m in most], [CITIES.index(c) + 0.5 for c in most.values()], s=30, facecolor=POWER, edgecolor="white", linewidth=0.8, zorder=5, clip_on=False)
    for x in (ax, bar):
        for side in x.spines.values():
            side.set(visible=True, linewidth=0.8, edgecolor=INK)
    ax.set(xlabel="", ylabel="")
    ax.tick_params(length=0); ax.tick_params(axis="y", rotation=0)
    bar.set_ylabel("L-eq per kWh of computing"); bar.minorticks_off(); bar.set_yticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    fig.legend(handles=[Line2D([], [], ls="", marker="o", ms=5.5, mfc=POWER, mec="white", mew=0.8, label="takes most of the computing that moves in this month")], loc="lower center", bbox_to_anchor=((left + wide / 2) / WIDTH, 0.0), frameon=False, borderpad=0)
    save(fig, "months", v.reset_index().melt("city", var_name="month", value_name="L-eq per kWh").assign(goes=lambda d: d["city"].replace("Delhi", "Noida") == d["month"].map(most)))


FIGURES = {"sites": sites_map, "burden": burden, "remaining": remaining, "tradeoff": tradeoff, "months": months, "states": states_map}

if __name__ == "__main__":
    plt.rcParams.update(LOOK)
    for name in sys.argv[1:] or FIGURES:
        FIGURES[name]()
