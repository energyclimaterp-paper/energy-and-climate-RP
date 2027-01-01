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
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "paper"
OUT = RESULTS / "figures"
NATURAL_EARTH = ROOT.parent / "data" / "natural_earth"

WIDTH = 390.0                                                          # the text width of the paper, in points
WATER, CARBON, POWER, INK = "#2a9d8f", "#c8323c", "#e9c46a", "#1a1a1a"
WATER_LIGHT, CARBON_LIGHT, POWER_LIGHT, GREY, GREY_LIGHT = "#a5d6cf", "#efb6b9", "#f6e6bf", "#8a8a8a", "#cfcfcf"
TEALS = LinearSegmentedColormap.from_list("teals", [(0, "#f7fbfa"), (0.33, "#d3ece8"), (0.55, "#9fd3cb"), (0.76, "#3aa396"), (1, "#0f4f48")])
LOOK = {"font.family": "Arial", "font.size": 8, "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 3.5,
        "axes.labelsize": 8, "axes.labelpad": 2.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8, "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.major.pad": 2, "ytick.major.pad": 2, "legend.fontsize": 7.5,
        "legend.frameon": True, "legend.framealpha": 0.92, "hatch.linewidth": 0.6, "legend.edgecolor": "#cccccc", "legend.borderpad": 0.35, "legend.handlelength": 1.0, "legend.handleheight": 0.8,
        "legend.handletextpad": 0.4, "legend.columnspacing": 0.9, "legend.labelspacing": 0.3, "legend.borderaxespad": 0.35, "patch.linewidth": 0.6,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": INK, "mathtext.default": "regular", "pdf.fonttype": 42}
SIGNED = FuncFormatter(lambda x, _: "0" if abs(x) < 1e-9 else f"{x:+g}".replace("-", "\u2212"))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def number(x: float, digits: int = 0) -> str:
    """Rounded as in the text of the paper, halves away from zero."""
    from decimal import ROUND_HALF_UP, Decimal
    return f"{Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP):f}"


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
def key_below(fig, handles: list, labels: list[str]) -> None:
    """One key for all boxes of a figure, in a row below them. A pair of handles stands for both colours."""
    fig.legend(handles, labels, handler_map={tuple: HandlerTuple(ndivide=None, pad=0)}, loc="lower center", ncols=len(handles), frameon=False, borderpad=0, borderaxespad=0.1, columnspacing=1.6)


def on_bars(ax, y: float = 1.0, digits: int = 0, **more) -> None:
    """The value of each bar above it."""
    for bar in ax.patches:
        if bar.get_height() > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + y, number(bar.get_height(), digits), ha="center", va="bottom", **({"fontsize": 7, "path_effects": HALO, "zorder": 5} | more))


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
    for i, (what, _, usual, ours) in enumerate(rows):
        dark, pale = (POWER, POWER_LIGHT) if what == "electricity" else (WATER, WATER_LIGHT)
        c.bar([i - 0.2, i + 0.2], [usual, ours], width=0.4, color=[dark, pale], edgecolor="white", linewidth=0.6)
    on_bars(c, 0.06, 1, fontsize=6.5)
    c.axhline(1, color=INK, linewidth=0.8, linestyle=(0, (4, 2)))
    c.set(xlim=(-0.5, 3.5), ylim=(0, 4.6), yticks=range(5), xticks=range(4), xticklabels=[n for _, n, *_ in rows], xlabel="", ylabel="estimate / report", title="(c) Two operators")
    for x, what in ((0.5, "electricity"), (2.5, "on-site water")):
        c.text(x, -0.115, what, transform=c.get_xaxis_transform(), ha="center", va="top", fontsize=7.5)
    c.legend(handles=[(Patch(color=POWER), Patch(color=WATER)), (Patch(color=POWER_LIGHT), Patch(color=WATER_LIGHT))], labels=["earlier studies", "this study"], loc="upper left",
             handler_map={tuple: HandlerTuple(ndivide=None, pad=0.0)}, handlelength=1.6)
    long = lambda d, panel: d.stack().rename("value").reset_index().set_axis(["row", "column", "value"], axis=1).assign(panel=panel)
    save(fig, "burden", pd.concat([long(r[["scarce_Leq_per_kWh", "plants"]], "a"), long(g, "b"),
                                   pd.DataFrame([(f"{n.replace('STT', 'STT GDC')}, {w}", k, v) for w, n, u, m in rows for k, v in (("earlier studies", u), ("this study", m))], columns=["row", "column", "value"]).assign(panel="c")]))


REPORTS = {"nothing": "no\nreport", "ratios": "PUE and\nWUE", "on-site water": "on-site\nwater", "electricity": "electricity", "both totals": "both\ntotals"}


def remaining() -> None:
    """What each report leaves of the uncertainty, and what would still be left with power plant data."""
    high, wide = 140, 176
    fig, box = page(12 + high + 21 + 14)
    values = []
    for n, (region, file) in enumerate((("India", "04_what_each_number_reveals_india"), ("United States", "04b_what_each_number_reveals_us"))):
        ax = box(28 + n * (wide + 8), 12, wide, high)
        d = table(file).set_index(["outcome", "report"])[["silent", "reservoir rule"]].set_axis(["left", "left with power plant data"], axis=1) * 100
        d = d.loc[["carbon", "scarce water"]].loc[(slice(None), list(REPORTS)), :].reset_index()
        for column, colours in (("left", [CARBON_LIGHT, WATER_LIGHT]), ("left with power plant data", [CARBON, WATER])):
            sns.barplot(d, x="report", y=column, hue="outcome", order=list(REPORTS), ax=ax, palette=colours, saturation=1, width=0.8, edgecolor="white", linewidth=0.6, legend=False)
            if column == "left":
                on_bars(ax, 1.2, fontsize=7.5)
        ax.set(ylim=(0, 114), yticks=range(0, 101, 25), xlabel="", ylabel="uncertainty left (%)" if n == 0 else "", title=f"({'ab'[n]}) {region}")
        ax.set_xticks(range(5), REPORTS.values())
        if n:
            ax.set_yticklabels([])
        values.append(d.assign(region=region))
    key_below(fig, [Patch(color=CARBON), Patch(color=WATER), (Patch(color=CARBON), Patch(color=WATER)), (Patch(color=CARBON_LIGHT), Patch(color=WATER_LIGHT))],
              ["carbon emissions", "scarce water", "left with power plant data", "resolved by them"])
    save(fig, "remaining", pd.concat(values)[["report", "left", "left with power plant data", "region", "outcome"]])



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
        ax.legend(handles=[circle(38, CARBON, "carbon alone"), circle(38, WATER, "combined method"), Line2D([], [], ls="", marker="s", ms=5, mfc=POWER, mec=INK, mew=0.6, label="five other methods")], loc="upper right", handletextpad=0.2)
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
    fig.legend(handles=[Line2D([], [], ls="", marker="o", ms=5.5, mfc=POWER, mec="white", mew=0.8, label="receives most of the computing that moves in this month")], loc="lower center", bbox_to_anchor=((left + wide / 2) / WIDTH, 0.0), frameon=False, borderpad=0)
    save(fig, "months", v.reset_index().melt("city", var_name="month", value_name="L-eq per kWh").assign(goes=lambda d: d["city"].replace("Delhi", "Noida") == d["month"].map(most)))


STEPS = ["Chennai", "Mumbai", "Noida"]                                 # three of the nine cities of STT GDC, the example of the paper's text
HATCH = {"color": "white", "edgecolor": "#b8902f", "hatch": "//////", "linewidth": 0.7}


def shifting() -> None:
    """The three steps of load shifting at the sites of STT GDC in May: what may move, what one kWh costs, and what each city has then."""
    from dcfootprint import shifting as M
    share, may = 0.1, 4
    a = pd.read_parquet(RESULTS / "account_india.parquet")
    f, one = M.fleet(a), a.drop_duplicates("facility_id").set_index("facility_id")
    after = M.fill(M.cost(f), f["computing"], f["limit"], share, M.own_sites(f))
    own = one.loc[f["sites"], "operator"].eq("STT GDC India").to_numpy()
    part = {"scarce water": M.scarce(f), "carbon emissions": f["carbon"]}
    d = pd.DataFrame({"city": one.loc[f["sites"], "city"].to_numpy(), "GWh": f["computing"][:, may], "GWh after the move": after[:, may], "GWh at 90% of the IT power": f["limit"][:, may],
                      **{k: v[:, may] / v.mean() * f["computing"][:, may] for k, v in part.items()}})[own].groupby("city").sum()
    d[list(part)] = d[list(part)].div(d["GWh"], axis=0)                  # the two parts of the burden, averaged over the computing of a city
    d.iloc[:, :3] /= 1000
    d["burden"] = d[list(part)].sum(axis=1)
    d = d.sort_values("burden")
    x, stays = d.loc[STEPS], (1 - share) * d.loc[STEPS, "GWh"]
    if d.index[0] != STEPS[0] or not np.allclose(x["GWh after the move"].iloc[1:], stays.iloc[1:]):
        raise ValueError("the example of the text doesn't hold any more: Chennai lowest, the others left with nine tenths")

    high, wide = 112, 98
    fig, box = page(12 + high + 16)
    a, b, c = (box(left, 12, wide, high) for left in (30, 30 + wide + 32, WIDTH - wide - 1))
    for ax in (a, c):
        sns.barplot(x=STEPS, y=stays, ax=ax, color=POWER, saturation=1, width=0.6, linewidth=0)
        ax.set(ylim=(0, 19.5), yticks=range(0, 16, 5), xlabel="", ylabel="computing (GWh)")
    label = lambda ax, y, values, digits=1: [ax.text(i, h, number(v, digits), ha="center", va="bottom", fontsize=7) for i, (h, v) in enumerate(zip(y, values))]
    a.bar(range(3), share * x["GWh"], bottom=stays, width=0.6, **HATCH)
    label(a, x["GWh"] + 0.35, x["GWh"])
    a.plot([0.32, 0.45], [x["GWh"].iloc[0] - 0.63] * 2, color=INK, linewidth=0.6)
    a.text(0.49, x["GWh"].iloc[0] - 0.63, "10% can move", va="center", fontsize=7)
    a.set_title("(a) Before shifting")

    sns.barplot(x=STEPS, y=x["burden"], ax=b, color=WATER, saturation=1, width=0.6, linewidth=0)
    sns.barplot(x=STEPS, y=x["carbon emissions"], ax=b, color=CARBON, saturation=1, width=0.6, linewidth=0)
    label(b, x["burden"] + 0.1, x["burden"])
    b.set(ylim=(0, 7.4), yticks=range(0, 7, 2), xlabel="", ylabel="burden score", title="(b) Score per kWh")
    b.legend(handles=[Patch(color=WATER, label="scarce water"), Patch(color=CARBON, label="carbon")], loc="upper left")

    then = x["GWh after the move"]
    c.bar([0], [then.iloc[0] - stays.iloc[0]], bottom=[stays.iloc[0]], width=0.6, **HATCH)
    c.bar([1, 2], share * x["GWh"].iloc[1:], bottom=stays.iloc[1:], width=0.6, color="none", edgecolor=HATCH["edgecolor"], linewidth=0.7, linestyle=(0, (2.5, 1.5)))
    label(c, np.maximum(then, x["GWh"]) + 0.35, then)
    for i, start in ((1, 5.4), (2, 11.6)):
        c.annotate("", (0.33, 13.4), (i, start), arrowprops={"arrowstyle": "-|>", "mutation_scale": 6, "color": INK, "linewidth": 0.8, "shrinkA": 0, "shrinkB": 0, "connectionstyle": "angle,angleA=90,angleB=0,rad=0"})
    c.annotate("", (0.33, 15.4), (2.42, 15.4), arrowprops={"arrowstyle": "-|>", "mutation_scale": 6, "color": INK, "linewidth": 0.8, "linestyle": (0, (3, 1.5)), "shrinkA": 0, "shrinkB": 0})
    c.text(1.42, 16.0, "six other cities", ha="center", va="bottom", fontsize=7)
    c.set_title("(c) After shifting")
    for ax in (a, b, c):
        ax.set_xlim(-0.5, 2.5)
    save(fig, "shifting", d.reset_index())


# =========================================================================== the charts of the appendix
DASH = {"color": INK, "linewidth": 0.8, "linestyle": (0, (4, 2)), "zorder": 1}
US_TONE = "#8fb0b9"                                                    # beside SITE for India


def states_and_months() -> None:
    """Which state of India comes first in each case of supply, and how the scarce water of a year is spread over its months."""
    high, wide = 118, 164
    fig, box = page(12 + high + 13)
    a, b = box(30, 12, wide, high), box(WIDTH - wide - 1, 12, wide, high)
    g = table("07_states_by_grid_reading").set_index("state")[["own state", "regional grid", "national grid"]] * 100
    g = g.loc[["Uttar Pradesh", "Maharashtra", "Tamil Nadu", "Karnataka"]].set_axis(["own state", "region", "country"], axis=1)
    sns.barplot(g.rename_axis("state").reset_index().melt("state"), x="variable", y="value", hue="state", ax=a, palette=[SITE, WATER, WATER_LIGHT, GREY_LIGHT], saturation=1, width=0.84, edgecolor="white", linewidth=0.6)
    for bar in a.patches:
        if bar.get_height() in g.max().to_numpy():
            a.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8, f"{bar.get_height():.0f}", ha="center", va="bottom", fontsize=7.5)
    a.set(ylim=(0, 66), yticks=range(0, 61, 20), xlabel="", ylabel="share of the scarce water (%)", title="(a) States, by supplying plants")
    a.legend(loc="upper left", title=None, ncols=2)
    m = {r: pd.read_parquet(RESULTS / f"account_{r.lower()}.parquet").groupby("month")[["water_scarcity_l_eq", "e_grid_mwh"]].sum() for r in ("India", "US", "EU")}
    m = pd.DataFrame({r: 100 * d["water_scarcity_l_eq"] / d["water_scarcity_l_eq"].sum() for r, d in m.items()} | {"electricity, India": 100 * m["India"]["e_grid_mwh"] / m["India"]["e_grid_mwh"].sum()})
    for r, colour, marker in (("India", SITE, "o"), ("US", WATER, "s"), ("EU", "#8ccbc1", "^")):
        b.plot(m.index, m[r], color=colour, marker=marker, markersize=3.6, linewidth=1.3, label=r)
    b.plot(m.index, m["electricity, India"], label="electricity, India", **DASH)
    b.set(xlim=(0.6, 12.4), ylim=(0, 23), xticks=range(1, 13), xticklabels=[x[0] for x in MONTHS], ylabel="share of the year (%)", title="(b) Scarce water by month")
    b.legend(loc="upper left", ncols=2)
    save(fig, "states_and_months", pd.concat([g.reset_index().melt("state", var_name="column").assign(panel="a").rename(columns={"state": "row"}), m.reset_index().melt("month", var_name="column").assign(panel="b").rename(columns={"month": "row"})]))


def how_it_works() -> None:
    """All versions of one site that agree with a report (the draws behind table 04c): which reports narrow them, and by how much."""
    import paper_tables as P
    from dcfootprint import reporting as R
    a = P.account_under(P.NO_REPORTS, "India")
    grids = R.india_readings(a)
    s, power = R.site_table(a, grids)
    e = table("04c_one_site_as_an_example")
    k, own, r = s.index.get_loc(e["site"].iloc[0]), list(grids).index("regional grid"), R.ranges(region="India")
    site, (c, sc, sh) = s.iloc[k], (power[x][k] for x in ("c", "s", "s_h"))
    rng, shape = np.random.default_rng(1), (1, 400_000)                 # as in reporting.one_site
    U, Q, L, E = (R._draw(rng, r[x], shape) for x in ("use", "pue", "water", "plants"))
    H, g, known = rng.random(shape), rng.integers(0, power["c"].shape[1], shape), np.full(shape, own)
    err = 1.0 + rng.normal(0.0, 0.05 / 1.96, (2, *shape))
    rows = [("no report", "nothing", False), ("PUE and WUE", "ratios", False), ("both totals", "both totals", False), ("both totals, power plant data", "both totals", True)]
    tall = 30
    fig, box = page(12 + 4 * tall + 25)
    values = []
    for n, (outcome, colour, pale, unit, lim, col) in enumerate((("(a) Carbon emissions", CARBON, CARBON_LIGHT, "kt a year", (18, 68), "carbon, kt"),
                                                                ("(b) Scarce water", WATER, WATER_LIGHT, "million m³-eq a year", (1, 6.7), "scarce water, million m3-eq"))):
        edges = np.linspace(*lim, 201)
        for i, (name, rep, settled) in enumerate(rows):
            u, q, w, weight = R._known(rep, U, Q, L, 1.0, 1.0, 1.0, r, err)
            x, h, z = (np.ones(shape), np.ones(shape), known) if settled else (E, H, g)
            v = (u * q * c[z] / 1e3 if n == 0 else (u * w * site["onsite_s"] + u * q * (sc[z] * x + sh[z] * h)) / 1e6)[0]
            count, _ = np.histogram(v, edges, weights=None if weight is None else weight[0])
            count = count / count.max()
            line = e.set_index("it reports").loc[rep + (", and the whole grid side" if settled else "")]
            lo, hi, left = line[f"{col}, from"], line[f"{col}, to"], line[f"{col}, range left"]
            ax = box(2 + n * 197, 12 + i * tall, 190, tall)
            mid = (edges[1:] + edges[:-1]) / 2
            ax.fill_between(mid, count, step="mid", color=pale, linewidth=0)
            inside = (mid >= lo) & (mid <= hi)
            ax.fill_between(mid, count, where=inside, step="mid", color=colour, linewidth=0)
            ax.set(xlim=lim, ylim=(0, 1.55), yticks=[])
            ax.text(0.985, 0.88, f"{name}: {100 * left:.0f}%", transform=ax.transAxes, ha="right", va="top", fontsize=7.5)
            if i == 0:
                ax.set_title(outcome)
            if i < 3:
                ax.tick_params(labelbottom=False, length=0)
            else:
                ax.set_xlabel(unit)
            values.append(pd.DataFrame({"outcome": col, "report": name, "from": edges[:-1], "to": edges[1:], "relative frequency": count, "middle 90% from": lo, "middle 90% to": hi, "range left": left}))
    save(fig, "how_it_works", pd.concat(values))


def use_known() -> None:
    """How much ratios and totals leave when the utilisation is known better and better."""
    d = table("10f_how_well_must_the_use_level_be_known")
    d["known"] = d["use level known to lie at"].str.replace(" to ", "\u2013").str.extract(r"^(\S+)")[0]
    wide_open = table("10h_all_tests").query("test == 'utilisation 10 to 70%'").set_index(["region", "measure"])["value"] / 100
    first = pd.DataFrame([{"region": r, "known": "10\u201370"} | {f"{a}, {o}": wide_open[r, f"{a} leave, {o}, %"] for a in ("ratios", "both totals") for o in ("carbon", "scarce water")} for r in ("India", "US")])
    d = pd.concat([first, d.drop(columns="use level known to lie at")])
    high, wide = 118, 176
    fig, box = page(12 + high + 23 + 14)
    for n, (outcome, title, colour) in enumerate((("carbon", "(a) Carbon emissions", CARBON), ("scarce water", "(b) Scarce water", WATER))):
        ax = box(28 + n * (wide + 8), 12, wide, high)
        for region, line, face in (("India", "-", None), ("US", (0, (3, 1.6)), "white")):
            for what, c in (("ratios", GREY), ("both totals", colour)):
                x = d[d["region"] == region]
                ax.plot(x["known"], 100 * x[f"{what}, {outcome}"], color=c, linestyle=line, linewidth=1.3, marker="o", markersize=4, markerfacecolor=face or c, markeredgecolor=c)
        ax.set(xlim=(-0.4, 5.4), ylim=(0, 106), yticks=range(0, 101, 25), xlabel="utilisation known to lie at (%)", ylabel="uncertainty left (%)" if n == 0 else "", title=title)
        if n:
            ax.set_yticklabels([])
    line = lambda c, **more: Line2D([], [], color=c, linewidth=1.8, **more)
    key_below(fig, [line(GREY), (line(CARBON), line(WATER)), Line2D([], [], color=INK, marker="o", markersize=4, linewidth=1.3), Line2D([], [], color=INK, linestyle=(0, (3, 1.6)), marker="o", markersize=4, markerfacecolor="white", linewidth=1.3)],
              ["PUE and WUE", "both totals", "India", "US"])
    save(fig, "use_known", d)


def sites_found() -> None:
    """How many of the ten Indian sites with the most scarce water an official finds, and how much of that water their choice carries."""
    d = table("08_right_sites_first").query("region == 'India' and burden == 'scarce water' and sizes == 'known'").set_index("report").loc[["nothing", "ratios", "electricity", "both totals"]]
    high, wide = 108, 164
    fig, box = page(12 + high + 21 + 14)
    names, values = [REPORTS[k] for k in d.index], []
    for n, (column, scale, top, step, label, title) in enumerate((("right_sites", 10, 11.4, 2, "sites found of the ten", "(a) Sites found"), ("reached", 100, 114, 20, "share of their scarce water (%)", "(b) Scarce water covered"))):
        ax = box(30 if n == 0 else WIDTH - wide - 1, 12, wide, high)
        x = pd.concat([pd.DataFrame({"report": names, "value": scale * d[f"{column}, grid {k}"].to_numpy(), "side": s}) for k, s in (("silent", "without power plant data"), ("settled", "with power plant data"))])
        sns.barplot(x, x="report", y="value", hue="side", ax=ax, palette=[WATER_LIGHT, WATER], saturation=1, width=0.8, edgecolor="white", linewidth=0.6)
        on_bars(ax, 0.1 * scale / 10, 1 if n == 0 else 0)
        ax.set(ylim=(0, top), yticks=np.arange(0, scale + 1, step), xlabel="", ylabel=label, title=title)
        ax.get_legend().remove()
        values.append(x.assign(panel="ab"[n]))
    key_below(fig, [Patch(color=WATER_LIGHT), Patch(color=WATER)], ["without power plant data", "with power plant data"])
    save(fig, "sites_found", pd.concat(values))


def size_limits() -> None:
    """How much of the sites and of their burden a rule covers that starts at a certain size."""
    d = table("05_size_limits").set_index("limit_mw")
    high, wide = 118, 176
    fig, box = page(12 + high + 23)
    for n, (region, title) in enumerate((("India", "(a) India"), ("US", "(b) United States"))):
        ax = box(28 + n * (wide + 8), 12, wide, high)
        ax.axvline(5, **DASH)
        for column, colour, marker, label in (("share_of_sites", GREY, "s", "sites"), ("carbon", CARBON, "o", "carbon emissions"), ("scarce", WATER, "^", "scarce water")):
            x = 100 * d[f"{region} {column}"]
            ax.plot(x.index, x, color=colour, marker=marker, markersize=3.8, linewidth=1.3, label=label)
            ax.text(5.35, x[5] + (4 if column == "carbon" else -4 if column == "scarce" else 0), f"{x[5]:.0f}", color=colour if column != "share_of_sites" else INK, fontsize=7.5, va="center", path_effects=HALO, zorder=6)
        ax.set(xscale="log", xlim=(0.26, 135), ylim=(0, 108), yticks=range(0, 101, 25), xlabel="smallest size that has to report (MW)", ylabel="share covered (%)" if n == 0 else "", title=title)
        ax.set_xticks([0.5, 1, 2, 5, 10, 25, 50, 100], ["0.5", "1", "2", "5", "10", "25", "50", "100"]); ax.minorticks_off()
        if n:
            ax.set_yticklabels([])
        else:
            ax.legend(loc="lower left")
    save(fig, "size_limits", d.reset_index())


def by_supply() -> None:
    """Change of scarce water in all 600 versions, by the power plants that supply the sites."""
    d = pd.concat([versions(r).assign(country=r) for r in ("India", "US")])
    d = d[d["rule"].isin(["carbon", WAYS[-1]])].replace({"rule": {"carbon": "carbon alone", WAYS[-1]: "combined method"}})
    case = {"own state": "India,\nplants of the state", "the account": "India,\nplants of the region", "national grid": "India,\nplants of the country"}
    d["case"] = np.where(d["country"] == "US", "US", d["grid"].map(case))
    order, high = [*case.values(), "US"], 118
    fig, box = page(3 + high + 22)
    ax = box(30, 3, WIDTH - 31, high)
    ax.axhline(0, **DASH)
    look = {"x": "case", "y": "scarce water", "hue": "rule", "order": order, "hue_order": ["carbon alone", "combined method"], "palette": [CARBON, WATER], "dodge": True, "ax": ax}
    np.random.seed(5)
    sns.stripplot(d, **look, size=2.6, alpha=0.35, jitter=0.17, linewidth=0, rasterized=True, legend=False, zorder=2)
    for i, name in enumerate(order):
        for k, rule in ((-0.2, "carbon alone"), (0.2, "combined method")):
            m = d[(d["case"] == name) & (d["rule"] == rule)]["scarce water"].mean()
            ax.plot([i + k - 0.17, i + k + 0.17], [m, m], color=INK, linewidth=1.3, solid_capstyle="butt", zorder=5)
            ax.text(i + k + 0.185, m, number(abs(m), 1).join(("+" if m > 0 else "\u2212", "")), fontsize=7.5, va="center", path_effects=HALO, zorder=6)
    ax.set(xlim=(-0.5, 3.62), ylim=(-9, 9), yticks=range(-8, 9, 4), xlabel="", ylabel="change in scarce water (%)")
    ax.yaxis.set_major_formatter(SIGNED)
    ax.legend(handles=[circle(20, CARBON, "carbon alone"), circle(20, WATER, "combined method"), Line2D([], [], color=INK, linewidth=1.3, label="average")], loc="lower right", ncols=3, handletextpad=0.3)
    save(fig, "by_supply", d.groupby(["case", "rule"], sort=False)["scarce water"].describe().reset_index())


def planners() -> None:
    """The combined rule beside the Lyapunov controller and a plan with perfect knowledge, all sites of a country as one pool (table 08g)."""
    from dcfootprint.routing import lyapunov
    names = {"status_quo": "no moving", "greedy": "combined method", "lyapunov": "controller", "oracle": "perfect plan"}
    d = []
    for region in ("India", "US"):
        a = pd.read_parquet(RESULTS / f"account_{region.lower()}.parquet")
        c = lyapunov.compare(a.assign(ci_hat=a["ci_gco2_per_kwh"]), seeds=1, legal=False, overrides={"flexible_share": 0.1, "demand_noise": 0.0, "V": 1.0})
        d.append(c[c["policy"].isin(names)].assign(region=region))
    d = pd.concat(d).assign(plan=lambda x: x["policy"].map(names), debt=lambda x: x["peak_basin_queue_m3"] / 1000)
    known = table("08g_moving_load_other_assumptions").set_index(["region", "changed"])
    for region in ("India", "US"):                                      # the same run as in the result table
        for policy, row in (("greedy", "the simple rule"), ("lyapunov", "the Lyapunov controller, V = 1"), ("oracle", "a perfect plan")):
            x, y = d[(d["region"] == region) & (d["policy"] == policy)].iloc[0], known.loc[(region, f"all sites, {row}")]
            if not np.allclose([x["scarcity_saving_pct_vs_status_quo"], x["carbon_saving_pct_vs_status_quo"], x["peak_basin_queue_m3"]], y[["scarce water saved %", "carbon saved %", "highest water debt of a basin, m3"]].astype(float), rtol=1e-5):
                raise ValueError(f"{region}, {policy}: not the values of table 08g")
    colours = {"no moving": GREY_LIGHT, "combined method": WATER, "controller": POWER, "perfect plan": SITE}
    high, wide = 112, 98
    fig, box = page(12 + high + 13)
    for n, (column, top, step, digits, label, title) in enumerate((("scarcity_saving_pct_vs_status_quo", 15.5, 3, 1, "saving (%)", "(a) Scarce water"),
                                                                   ("carbon_saving_pct_vs_status_quo", 3.4, 1, 1, "saving (%)", "(b) Carbon emissions"),
                                                                   ("debt", 510, 100, 0, "thousand m³", "(c) Highest water debt"))):
        ax = box((30, 30 + wide + 32, WIDTH - wide - 1)[n], 12, wide, high)
        plans = list(names.values())[0 if n == 2 else 1:]
        sns.barplot(d[d["plan"].isin(plans)], x="region", y=column, hue="plan", hue_order=plans, ax=ax, palette=[colours[x] for x in plans], saturation=1, width=0.84, edgecolor="white", linewidth=0.6)
        if n < 2:
            on_bars(ax, top / 90, digits, fontsize=6.5)
        else:                                                           # the three plans reach the same value, so it is named once
            for i, r in enumerate(("India", "US")):
                x = d[d["region"] == r].set_index("plan")["debt"]
                if not np.allclose(x[plans[1:]], x[plans[1]]):
                    raise ValueError("the plans differ, so each needs its number")
                for at, v in ((i - 0.315, x[plans[0]]), (i + 0.105, x[plans[1]])):
                    ax.text(at, v + 6, number(v), ha="center", va="bottom", fontsize=6.5)
        ax.set(ylim=(0, top), yticks=np.arange(0, (12.1, 3.1, 401)[n], step), xlabel="", ylabel=label, title=title)
        if n == 0:
            ax.legend(loc="upper left", title=None)
        elif n == 2:
            ax.legend(handles=[Patch(color=GREY_LIGHT, label="no moving")], loc="upper left")
        else:
            ax.get_legend().remove()
    save(fig, "planners", d[["region", "plan", "scarcity_saving_pct_vs_status_quo", "carbon_saving_pct_vs_status_quo", "debt"]])


def measures() -> None:
    """What moving a tenth of the computing saves beside measures at the sites, in the account."""
    d = table("08l_against_the_usual_measures")
    names = {"10% of the computing moves among own sites": "10% of\ncomputing\nmoves", "PUE at most 1.5 at every site": "PUE at\nmost 1.5", "PUE at most 1.3 at every site": "PUE at\nmost 1.3",
             "cooling water at most 1.3 L per kWh at every site": "WUE at\nmost 1.3", "no water for cooling, PUE unchanged": "no\ncooling\nwater"}
    d = d[d["measure"].isin(names)].assign(name=lambda x: x["measure"].map(names))
    high, wide = 122, 176
    fig, box = page(12 + high + 30)
    for n, (column, title) in enumerate((("scarce water saved %", "(a) Scarce water"), ("carbon saved %", "(b) Carbon emissions"))):
        ax = box(28 + n * (wide + 8), 12, wide, high)
        sns.barplot(d, x="name", y=column, hue="region", order=list(names.values()), ax=ax, palette=[SITE, US_TONE], saturation=1, width=0.8, edgecolor="white", linewidth=0.6)
        for bar in ax.patches[:10]:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.35, number(bar.get_height(), 1), ha="center", va="bottom", fontsize=6.5)
        ax.set(ylim=(0, 27), yticks=range(0, 21, 5), xlabel="", ylabel="saving (%)" if n == 0 else "", title=title)
        if n:
            ax.set_yticklabels([])
        ax.legend(loc="upper left", title=None, ncols=2)
    save(fig, "measures", d.drop(columns="name"))


# title, measure in 10h_all_tests.csv, colour, limits, ticks, and the value at which the finding would turn over (if there is one)
FINDINGS = [("(a) Power plants", "power plants, % of scarce water", WATER, (40, 106), (40, 60, 80, 100), 50), ("(b) Sites of at least 5 MW", "sites from 5 MW, % of scarce water", WATER, (40, 106), (40, 60, 80, 100), 50),
            ("(c) Left by both totals", "both totals leave, scarce water, %", WATER, (0, 106), (0, 50, 100), None), ("(d) With power plant data", "grid side leaves, scarce water, %", WATER, (0, 106), (0, 50, 100), None),
            ("(e) Combined, water", "combined rule, change in scarce water, %", WATER, (-6.5, 2), (-6, -4, -2, 0), 0), ("(f) Lead of the totals", None, CARBON, (-10, 106), (0, 50, 100), 0),
            ("(g) Left by both", "both totals and grid side leave, scarce water, %", WATER, (0, 106), (0, 50, 100), None), ("(h) Carbon alone, water", "carbon alone, change in scarce water, %", WATER, (-2, 4.4), (-2, 0, 2, 4), 0),
            ("(i) Combined, carbon", "combined rule, change in carbon emissions, %", CARBON, (-3.5, 6.8), (-3, 0, 3, 6), 0)]


def all_tests() -> None:
    """The nine main findings in every test of Tables D.1 to D.3."""
    d = table("10h_all_tests")
    lead = d[d["measure"].isin(["ratios leave, carbon, %", "both totals leave, carbon, %"])].pivot_table(index=["tests of the", "group", "test", "region"], columns="measure", values="value", dropna=False, observed=True)
    lead = (lead["ratios leave, carbon, %"] - lead["both totals leave, carbon, %"]).dropna().rename("value").reset_index().assign(measure="lead")
    high, wide = 60, 103
    fig, box = page(3 * (12 + high) + 2 * 14 + 12)
    rng, values = np.random.default_rng(5), []
    for n, (title, measure, colour, lim, ticks, turn) in enumerate(FINDINGS):
        ax = box(24 + (n % 3) * (wide + 28), 12 + (n // 3) * (12 + high + 14), wide, high)
        x = lead if measure is None else d[d["measure"] == measure]
        if turn is not None:
            ax.axhline(turn, **DASH)
        for i, region in enumerate(("India", "US")):
            y = x[x["region"] == region]
            tests, main = y[y["test"] != "Main run"]["value"], y[y["test"] == "Main run"]["value"].iloc[0]
            ax.scatter(i + rng.uniform(-0.24, 0.24, len(tests)), tests, s=9, color=GREY, alpha=0.55, linewidth=0, zorder=2)
            ax.plot([i - 0.34, i + 0.34], [main, main], color=colour, linewidth=2.2, solid_capstyle="butt", zorder=4)
        ax.set(xlim=(-0.6, 1.6), ylim=lim, xticks=[0, 1], xticklabels=["India", "US"], yticks=ticks, ylabel="")
        ax.set_title(title, fontsize=8)
        if lim[0] < 0 and lim[1] < 50:
            ax.yaxis.set_major_formatter(SIGNED)
        values.append(x.assign(finding=title))
    save(fig, "all_tests", pd.concat(values)[["finding", "region", "test", "value"]])


def what_matters() -> None:
    """The tests that move three results for India most, as bars from the main run. Of tests of one kind (say on the utilisation) only the strongest."""
    d = table("10h_all_tests").query("region == 'India'")
    kind = lambda s: " ".join(s.split()[:2]) if s.split()[0] in ("empty", "factors", "one", "random", "other", "reports") else s.split()[0] if s.split()[0] in ("utilisation", "grid") else s
    row, label, left_out = 10.5, 142, ("random", "one operator", "other grids", "three changes")
    show = (("(a) Estimated scarce water (million m³-eq)", "scarce water, million m3-eq", WATER, WATER_LIGHT, "{:.0f}"), ("(b) Uncertainty about scarce water that both totals leave (%)", "both totals leave, scarce water, %", WATER, WATER_LIGHT, "{:.0f}"),
            ("(c) Change in carbon emissions by the combined method (%)", "combined rule, change in carbon emissions, %", CARBON, CARBON_LIGHT, "{:+.1f}"))
    fig, box = page(3 * (12 + 6 * row + 14) - 2)
    values = []
    for n, (title, measure, more, less, form) in enumerate(show):
        x = d[d["measure"] == measure]
        main = x[x["test"] == "Main run"]["value"].iloc[0]
        x = x[(x["test"] != "Main run") & ~x["test"].str.startswith(left_out)]
        x = x.assign(change=x["value"] - main, kind=x["test"].map(kind)).sort_values("change", key=np.abs, ascending=False).drop_duplicates("kind").head(6)
        ax = box(label, 12 + n * (12 + 6 * row + 14), WIDTH - label - 1, 6 * row)
        ax.barh(range(6), x["change"], left=main, color=[more if c > 0 else less for c in x["change"]], height=0.66, linewidth=0)
        ax.axvline(main, color=INK, linewidth=0.9)
        lo, hi = min(main, x["value"].min()), max(main, x["value"].max())
        for y, v in enumerate(x["value"]):
            ax.text(v + (0.012 if v > main else -0.012) * (hi - lo), y, "0.0" if n == 2 and v == 0 else form.format(v).replace("-", "\u2212"), ha="left" if v > main else "right", va="center", fontsize=7)
        ax.set(xlim=(lo - 0.12 * (hi - lo), hi + 0.12 * (hi - lo)), ylim=(5.6, -0.6), yticks=range(6), yticklabels=x["test"].str.replace(" of their power", ""), xlabel="")
        ax.set_title(title, x=-label / (WIDTH - label - 1) + 0.004)
        if n == 2:
            ax.xaxis.set_major_formatter(SIGNED)
        ax.tick_params(axis="y", length=0)
        values.append(x.assign(result=title, main=main)[["result", "test", "main", "value"]])
    save(fig, "what_matters", pd.concat(values))


FIGURES = {"sites": sites_map, "burden": burden, "remaining": remaining, "tradeoff": tradeoff, "months": months, "shifting": shifting,
           "states_and_months": states_and_months, "how_it_works": how_it_works, "use_known": use_known, "sites_found": sites_found, "size_limits": size_limits,
           "by_supply": by_supply, "states": states_map, "planners": planners, "measures": measures, "all_tests": all_tests, "what_matters": what_matters}

if __name__ == "__main__":
    plt.rcParams.update(LOOK)
    for name in sys.argv[1:] or FIGURES:
        FIGURES[name]()
