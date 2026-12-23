"""Validated configuration: config/parameters.yaml checked by pydantic before any module uses it.

`params()` parses the YAML, validates it against the models below (types, ranges, every
default inside its band, paths that must exist, cross-references between sections) and
returns the ORIGINAL dict, so call sites keep their dict access. A bad config fails loudly
at load time instead of producing numbers. Documentation-only sections (scarcity, outputs,
regions) and free-text keys (source, note, ...) are allowed through unvalidated.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from dcfootprint.io.facilities import _repo_root

EMBER_FUELS = {"Coal", "Gas", "Nuclear", "Bioenergy", "Hydro", "Solar", "Wind", "Other Fossil", "Other Renewables"}


class _M(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Band(_M):
    default: float
    band: tuple[float, float]

    @model_validator(mode="after")
    def _inside(self):
        lo, hi = self.band
        if not (lo <= self.default <= hi and lo < hi):
            raise ValueError(f"default {self.default} not inside band {self.band}")
        return self


class ByType(_M):
    by_facility_type: dict[str, Band]
    by_operator: dict[str, float] = {}

    @field_validator("by_facility_type")
    @classmethod
    def _has_unknown(cls, v):
        if "unknown" not in v:
            raise ValueError("by_facility_type needs an 'unknown' fallback")
        return v


class FacilityType(_M):
    """How a facility's type (hyperscale / colocation / ...) is inferred. The operator registry and
    the fallback live here, not in code, so the rule is the same for any inventory."""
    hyperscale_operators: list[str] = ["microsoft", "google", "aws", "amazon", "meta", "facebook", "oracle"]
    hyperscale_min_mw: float | None = Field(default=None, gt=0)
    ai_campus_operators: list[str] = []            # AI-training campuses: neither colocation nor cloud regions
    default_type: str = "colocation"


class Energy(_M):
    utilisation: ByType
    pue: ByType
    facility_type: FacilityType = FacilityType()
    count_from_operational_date: bool = False     # account = the fleet at the inventory snapshot (false)

    @model_validator(mode="after")
    def _ranges(self):
        for t, b in self.utilisation.by_facility_type.items():
            if not (0 < b.band[0] and b.band[1] <= 1):
                raise ValueError(f"utilisation band for {t} must be within (0, 1]")
        for t, b in self.pue.by_facility_type.items():
            if b.band[0] < 1:
                raise ValueError(f"PUE band for {t} must be >= 1")
        if any(v < 1 for v in self.pue.by_operator.values()):
            raise ValueError("operator PUE must be >= 1")
        if self.facility_type.default_type not in self.utilisation.by_facility_type:
            raise ValueError("energy.facility_type.default_type must be an energy facility type")
        return self


class WaterOnsite(_M):
    wue_default: Band
    wue_model: Literal["constant", "climate"] = "constant"
    tower_share: Band | None = None           # share of the cooling-tower curve used on average (climate model)
    wue_by_operator: dict[str, float] = {}

    @model_validator(mode="after")
    def _nonneg(self):
        if self.wue_default.band[0] < 0 or any(v < 0 for v in self.wue_by_operator.values()):
            raise ValueError("WUE must be >= 0")
        return self


class WaterGrid(_M):
    ewif_coeff_L_per_MWh: dict[str, float]
    hydro_multiplier_band: tuple[float, float]
    hydro_multiplier: float = 1.0             # point estimate of the share of reservoir evaporation charged to power
    ewif_band: tuple[float, float] = (0.8, 1.2)  # Monte-Carlo multiplier on the non-hydro coefficients
    sea_cooled_within_km: float | None = Field(default=None, gt=0)   # thermal plants this near the coast use sea water
    coastline_path: str = "data/natural_earth/ne_10m_coastline.shp"
    reported_max_l_per_mwh: float | None = Field(default=None, gt=0)  # US: a reported intensity above this is not cooling

    @field_validator("ewif_coeff_L_per_MWh")
    @classmethod
    def _all_fuels(cls, v):
        missing = EMBER_FUELS - set(v)
        if missing or any(c < 0 for c in v.values()):
            raise ValueError(f"EWIF needs every Ember fuel, >= 0 (missing {sorted(missing)})")
        return v

    @model_validator(mode="after")
    def _bands(self):
        lo, hi = self.hydro_multiplier_band
        if not (0 <= lo <= self.hydro_multiplier <= hi):
            raise ValueError(f"hydro_multiplier {self.hydro_multiplier} must lie in hydro_multiplier_band {self.hydro_multiplier_band}")
        lo, hi = self.ewif_band
        if not (0 < lo <= 1 <= hi):
            raise ValueError(f"ewif_band {self.ewif_band} must bracket 1 and be > 0")
        return self


class Override(_M):
    state: str
    note: str = ""


class Grid(_M):
    zone: Literal["state", "national"]
    water_zone: Literal["zone", "region"] = "zone"   # India's power-plant water: own state's plants, or the regional grid
    carbon_basis: Literal["generation", "consumption", "measured"] = "generation"
    gem_in_account_year: bool = False                # plants that ran in the account year, not at the file's release
    account_year: int = Field(ge=2019, le=2025)
    gem_path: str
    gadm_path: str
    gem_type_to_fuel: dict[str, str]
    gem_state_overrides: dict[str, Override] = {}
    gem_state_ambiguous: dict[str, str] = {}
    # consumption basis requested but the Electricity Maps data cannot be reached: True = fall back to
    # generation CI with the basis recorded in the label; False = fail (a headline must not change basis silently)
    allow_generation_fallback: bool = True
    # share of a state's renewable-SUPPLY mandate credited against the CHARGED carbon intensity of a facility
    # (siting and routing both apply it): 1.0 = full credit (round 7); 0.0 = no credit
    re_supply_carbon_credit: float = Field(default=1.0, ge=0, le=1)
    # range of the share of a site's electricity bought as renewable power by contract (reporting.if_contracts_count)
    contract_share_band: tuple[float, float] = (0.0, 0.6)

    @model_validator(mode="after")
    def _contracts(self):
        lo, hi = self.contract_share_band
        if not 0 <= lo < hi <= 1:
            raise ValueError(f"contract_share_band {self.contract_share_band} must lie within [0, 1]")
        return self


class Inference(_M):
    sectoral_share: Band


class Levers(_M):
    coastal_seawater_siting: dict
    zero_liquid_discharge: dict
    efficiency_standard: dict
    mandatory_disclosure: dict = {}

    @model_validator(mode="after")
    def _vals(self):
        z = self.zero_liquid_discharge
        if "recycle_fraction" in z:
            raise ValueError("ZLD recycle_fraction is retired: ZLD recovers blowdown only; set "
                             "cycles_of_concentration and blowdown_recovery (parameters.yaml levers)")
        n, rec = float(z["cycles_of_concentration"]), float(z["blowdown_recovery"])
        if n <= 1 or not 0 <= rec <= 1 or z.get("applies_to") != "scope1":
            raise ValueError("ZLD: cycles_of_concentration > 1, blowdown_recovery in [0,1], applies_to: scope1")
        e = self.efficiency_standard
        if float(e["pue_cap"]) < 1 or float(e["wue_cap"]) < 0 or float(e.get("dry_cooling_pue_penalty", 0.0)) < 0:
            raise ValueError("efficiency standard: pue_cap >= 1, wue_cap >= 0, dry_cooling_pue_penalty >= 0")
        c = self.coastal_seawater_siting
        if float(c["new_wue"]) < 0:
            raise ValueError("coastal new_wue >= 0")
        method = c.get("method", "place_list")
        if method not in ("place_list", "coastline_distance"):
            raise ValueError("coastal_seawater_siting.method: place_list | coastline_distance")
        if method == "coastline_distance" and not float(c.get("max_coast_km", 0)) > 0:
            raise ValueError("coastline_distance needs max_coast_km > 0")
        share = float(self.mandatory_disclosure.get("baseline_measured_share", 0.30))
        if not 0 < share < 1:
            raise ValueError("mandatory_disclosure.baseline_measured_share must be in (0, 1)")
        return self


class Routing(_M):
    solver: Literal["price_decomposition", "central_lp"]
    flexible_share: float = Field(gt=0, le=1)
    max_util: float = Field(gt=0, le=1)
    V: float = Field(gt=0)
    v_sweep: list[float]
    lambda_: float = Field(alias="lambda", ge=0)
    demand_noise: float = Field(ge=0)
    seeds: int = Field(ge=1)
    budget_alpha: float = Field(gt=0)
    budget_sweep_alpha: list[float]
    aware_intermediate_path: str


class Siting(_M):
    new_facility_mw: float = Field(gt=0)
    new_facility_type: str
    weight_samples: int = Field(ge=10)
    small_grid_twh: float = Field(ge=0)
    aqueduct_gdb_path: str = "data/aqueduct/Aq40_Y2023D07M05.gdb"
    decision_rule: Literal["minimax_regret", "expected_value"] = "minimax_regret"


class Scorecard(_M):
    """Q2 harm gate: a facility is flagged when its scarcity-weighted water is at or above this quantile of
    its region AND its basin factor is at or above that quantile. Relative (within-region) thresholds."""
    harm_scarcity_quantile: float = Field(default=0.75, gt=0, lt=1)
    harm_cf_quantile: float = Field(default=0.60, gt=0, lt=1)
    verdict_pctile_bins: tuple[float, float] = (50.0, 75.0)

    @model_validator(mode="after")
    def _bins(self):
        lo, hi = self.verdict_pctile_bins
        if not 0 < lo < hi < 100:
            raise ValueError("verdict_pctile_bins must satisfy 0 < lo < hi < 100")
        return self


class Equity(_M):
    """Groundwater overlay: how a facility is placed in a CGWB assessment unit (decisions/equity.py).
    district_polygon = a facility whose geocode_method is in point_geocodes (a researched site) is placed by
    its point in a GADM district; any other facility (a city-centroid geocode) by its city's district(s).
    name = every facility by its city. District names reach CGWB through the place-name crosswalk
    (config/place_name_crosswalk.csv) and, failing an exact match, a fuzzy match at fuzzy_min_ratio."""
    location_method: Literal["district_polygon", "name"] = "district_polygon"
    point_geocodes: list[str] = ["site_address", "site_campus", "site_locality"]
    fuzzy_min_ratio: float = Field(default=0.85, gt=0, le=1)


class Uncertainty(_M):
    distribution: Literal["triangular", "uniform"]
    n_samples: int = Field(ge=100)
    sobol_n_samples: int = Field(default=32768, ge=1000)
    routing_n_samples: int = Field(default=1000, ge=10)
    ci_zone_band: tuple[float, float] = (1.0, 1.0)
    # structural routing parameters drawn in the routing Monte Carlo, as ABSOLUTE bands; empty = held fixed
    routing_structural_bands: dict[str, tuple[float, float]] = {}

    @model_validator(mode="after")
    def _ci_band(self):
        lo, hi = self.ci_zone_band
        if not (0 < lo <= 1 <= hi):
            raise ValueError(f"ci_zone_band {self.ci_zone_band} must bracket 1 and be > 0")
        bad = set(self.routing_structural_bands) - {"flexible_share", "max_util", "lambda"}
        if bad:
            raise ValueError(f"routing_structural_bands: unknown keys {sorted(bad)}")
        for k, (lo, hi) in self.routing_structural_bands.items():
            if not 0 <= lo <= hi or (k in ("flexible_share", "max_util") and not 0 < lo <= hi <= 1):
                raise ValueError(f"routing_structural_bands.{k} {(lo, hi)} invalid")
        return self


class Parameters(_M):
    energy: Energy
    water_onsite: WaterOnsite
    water_grid: WaterGrid
    grid: Grid
    inference: Inference
    levers: Levers
    routing: Routing
    siting: Siting
    uncertainty: Uncertainty
    scorecard: Scorecard = Scorecard()
    equity: Equity = Equity()

    @model_validator(mode="after")
    def _cross(self):
        # Raw-data paths are checked where they are read (data_path), not here: a stage that does
        # not use GEM (e.g. routing on a frozen account, or the US on EIA plant data) must not
        # need the GEM workbook on disk.
        if self.siting.new_facility_type not in self.energy.utilisation.by_facility_type:
            raise ValueError("siting.new_facility_type must be an energy facility type")
        bad = set(self.grid.gem_type_to_fuel.values()) - set(self.water_grid.ewif_coeff_L_per_MWh)
        if bad:
            raise ValueError(f"gem_type_to_fuel maps to fuels without EWIF: {sorted(bad)}")
        if self.inference.sectoral_share.band[1] > 1:
            raise ValueError("inference share band must be within [0, 1]")
        return self


def config_path() -> Path:
    return _repo_root() / "dcfootprint" / "config" / "parameters.yaml"


@lru_cache(maxsize=1)
def _load(path: str, mtime: float) -> dict:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    Parameters.model_validate(raw)
    return raw


def params() -> dict:
    """The validated parameters.yaml as a dict (re-read and re-validated if the file changes)."""
    p = config_path()
    return _load(str(p), p.stat().st_mtime)


def data_path(rel: str) -> Path:
    """Repo-relative raw-data path, checked at the point of use: a missing file fails the stage
    that needs it with a pointer to data/README.md."""
    path = _repo_root() / rel
    if not path.exists():
        raise FileNotFoundError(f"raw input not on disk: {rel} (download as in data/README.md)")
    return path


def ewif_coefficients(region: str | None = None, params_: dict | None = None) -> dict[str, float]:
    """Scope-2 water coefficients (L per MWh generated) for a region: the global water_grid table, with
    any region_config.<region>.ewif_coeff_L_per_MWh entries overriding it fuel by fuel, and the hydro
    coefficient scaled by water_grid.hydro_multiplier (the share of reservoir evaporation charged to
    power). One function, so the account, siting and the US plant build read the same table."""
    p = params() if params_ is None else params_
    wg = p["water_grid"]
    table = {k: float(v) for k, v in wg["ewif_coeff_L_per_MWh"].items()}
    if region is not None:
        over = (p.get("region_config", {}).get(region) or {}).get("ewif_coeff_L_per_MWh") or {}
        unknown = set(over) - set(table)
        if unknown:
            raise ValueError(f"region_config.{region}.ewif_coeff_L_per_MWh: unknown fuels {sorted(unknown)}")
        table.update({k: float(v) for k, v in over.items()})
    table["Hydro"] = table["Hydro"] * float(wg.get("hydro_multiplier", 1.0))
    return table


SECRET_FILES = frozenset({"electricitymaps.key"})       # never read into a manifest


def data_fingerprints(root: Path | str | None = None) -> dict:
    """{path: {bytes, sha256}} for every file under data/ (the raw inputs and their caches, which git
    does not track), secrets excluded. Ember, GEM, Compute Atlas and the other sources are revised in
    place; with this in the manifest a rerun on a different download shows up instead of passing silently."""
    import hashlib
    import os
    root = _repo_root() if root is None else Path(root)
    base, out = root / "data", {}
    if not base.exists():
        return out
    for dirpath, _, files in os.walk(base, followlinks=True):          # data/<source> may be links
        for name in files:
            if name in SECRET_FILES:
                continue
            p = Path(dirpath) / name
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            out[p.relative_to(root).as_posix()] = {"bytes": p.stat().st_size, "sha256": h.hexdigest()}
    return dict(sorted(out.items()))


def write_run_manifest(outdir: Path | str, extra: dict | None = None) -> Path:
    """Write run_manifest.json into a results folder: the exact parameters.yaml used (verbatim text
    and its SHA-256), the git commit and whether the tree was dirty, package versions, and the size and
    SHA-256 of every raw input under data/ (data_fingerprints). Without it a results folder cannot be
    tied to the configuration and the data that produced it."""
    import hashlib
    import json
    import platform
    import subprocess
    from importlib import metadata

    root = _repo_root()

    def git(*args: str) -> str:
        try:
            return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return ""

    cfg = config_path().read_text(encoding="utf-8")
    versions = {}
    for pkg in ("pandas", "numpy", "scipy", "statsmodels", "geopandas", "pandera", "pydantic"):
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = None
    manifest = {"git_commit": git("rev-parse", "HEAD"), "git_dirty": bool(git("status", "--porcelain")),
                "python": platform.python_version(), "packages": versions,
                "parameters_sha256": hashlib.sha256(cfg.encode("utf-8")).hexdigest(),
                "parameters_yaml": cfg, "data_files": data_fingerprints(root), **(extra or {})}
    out = Path(outdir) / "run_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out
