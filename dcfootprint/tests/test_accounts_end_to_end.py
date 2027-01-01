"""Builds real accounts. Skipped where the raw data are not on disk."""
import copy

import numpy as np
import pandas as pd
import pytest
import yaml

from dcfootprint import settings
from dcfootprint.io.facilities import _repo_root

DATA = _repo_root() / "data"
needs = lambda *p: pytest.mark.skipif(not all((DATA / x).exists() for x in p), reason="raw data not on disk")
INDIA = ("ember/india_monthly_full_release_long_format.csv", "aware/AWARE20_Native_CFs_geospatial.gpkg", "climate/nasa_power_t2mwet_2024.parquet",
         "gadm/gadm41_IND.gpkg", "gem/Global-Integrated-Power-September-2026-V2.xlsx", "cea/CEA_Database_V22.xlsx", "natural_earth/ne_10m_coastline.shp")
ROUND_7 = (*INDIA[:4], "gem/Global-Integrated-Power-March-2026-II.xlsx", "atlas/datacenters.parquet", "em/ci_IN-SO_2024.parquet")


def india(monkeypatch, tmp_path, p=None):
    """The India account under settings `p`."""
    from dcfootprint.account import build
    if p is not None:
        f = tmp_path / "parameters.yaml"
        f.write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True), encoding="utf-8")
        monkeypatch.setattr(settings, "config_path", lambda: f)
    build.grid_tables.cache_clear()
    try:
        return build.facility_month_account(region="India")
    finally:
        build.grid_tables.cache_clear()


@needs(*INDIA)
def test_every_running_indian_site_is_in_the_account_for_twelve_months(monkeypatch, tmp_path):
    a = india(monkeypatch, tmp_path)
    v = pd.read_csv(_repo_root() / settings.params()["region_config"]["India"]["facility_list"])
    n = int((v["status"].eq("Operational") & v["capacity_mw"].notna()).sum())
    assert a["facility_id"].nunique() == n and (a.groupby("facility_id")["month"].nunique() == 12).all()
    assert np.isclose(a["water_scarcity_l_eq"].sum(), (a["water_scarcity_onsite_l_eq"] + a["water_scarcity_grid_l_eq"]).sum())
    assert set(a["ci_source"]) == {"ember_mix_cea_measured"}


@needs(*INDIA)
def test_our_indian_grid_average_agrees_with_the_official_one():
    from dcfootprint.account.build import grid_tables
    from dcfootprint.io import cea
    ours = grid_tables("national", 2024, "India", "zone")["ci"].drop_duplicates("month")["ci_gco2_per_kwh"].mean()
    assert abs(ours / (cea.official_average(2024) * 1000) - 1) < 0.02


@needs(*INDIA)
def test_the_accounts_carbon_gives_what_the_operators_publish(monkeypatch, tmp_path):
    """For each operator's own electricity, and with its own rule for renewable contracts (zero carbon)."""
    import sys
    sys.path.insert(0, str(_repo_root() / "dcfootprint" / "experiments"))
    import paper_tables as T
    t = T.carbon_check(india(monkeypatch, tmp_path))
    assert len(t) >= 3 and t["contracts at zero / published"].between(0.9, 1.1).all()


@needs(*ROUND_7)
def test_round_7_settings_still_give_round_7(monkeypatch, tmp_path):
    p = copy.deepcopy(settings.params())
    p["energy"]["utilisation"]["by_facility_type"]["colocation"] = {"default": 0.45, "band": [0.30, 0.65]}
    p["energy"]["pue"]["by_operator"] = {}
    p["water_onsite"] |= {"tower_share": {"default": 1.0, "band": [0.0, 1.05]}, "wue_by_operator": {}}
    p["water_grid"] |= {"sea_cooled_within_km": None, "ewif_coeff_L_per_MWh": {"Coal": 2600, "Gas": 750, "Nuclear": 2540, "Bioenergy": 2600, "Hydro": 17000,
                                                                                 "Solar": 100, "Wind": 0, "Other Fossil": 1800, "Other Renewables": 500}}
    p["grid"] |= {"water_zone": "zone", "carbon_basis": "consumption", "gem_in_account_year": False, "gem_path": "data/gem/Global-Integrated-Power-March-2026-II.xlsx"}
    p["region_config"]["India"] |= {"facility_list": "datasets/india_dc_facilities/India_DC_Facilities_v0.xlsx", "atlas_city_points": True, "tower_share": None,
                                     "net_per_gross": None, "ewif_coeff_L_per_MWh": None}
    a = india(monkeypatch, tmp_path, p)
    r7 = pd.read_parquet(_repo_root() / "dcfootprint" / "tests" / "fixtures" / "run_2026_11" / "india" / "account_india.parquet")
    for c in ("carbon_tco2", "water_onsite_l", "water_grid_l", "water_scarcity_l_eq"):
        assert np.isclose(a[c].sum(), r7[c].sum(), rtol=1e-12), c


@needs("ember/release_generation_monthly_lower.csv")
def test_european_fuels_add_up_to_the_files_own_total():
    from dcfootprint.io import ember
    raw = ember.load_raw("EU")
    g = raw[(raw["Unit"] == "GWh") & (raw["date"].dt.year == 2023) & ~raw["State"].str.endswith("Total")]
    parts = g[g["Variable"].isin(ember._FUELS)].groupby("State")["Value"].sum()
    whole = g[g["Variable"].eq("Total Generation")].groupby("State")["Value"].sum()
    assert np.allclose(parts / whole.reindex(parts.index), 1.0, atol=0.01)
