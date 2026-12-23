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
INDIA = ("ember/india_monthly_full_release_long_format.csv", "aware/AWARE20_Native_CFs_geospatial.gpkg", "atlas/datacenters.parquet", "em/ci_IN-SO_2024.parquet",
         "climate/nasa_power_t2mwet_2024.parquet", "gadm/gadm41_IND.gpkg")


def india(monkeypatch, tmp_path, p=None, own_locations=True):
    """The India account under settings `p`, without touching outputs/."""
    from dcfootprint.account import build
    from dcfootprint.geo.join import assign_zone_and_basin
    from dcfootprint.io import facilities
    if p is not None:
        f = tmp_path / "parameters.yaml"
        f.write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True), encoding="utf-8")
        monkeypatch.setattr(settings, "config_path", lambda: f)
    if not own_locations:
        monkeypatch.setattr(facilities, "load_site_geocodes", lambda path=None: pd.DataFrame(columns=["facility_name"]))
    fac, real = assign_zone_and_basin(facilities.build()), pd.read_parquet
    monkeypatch.setattr(build.pd, "read_parquet", lambda q, *a, **k: fac.copy() if str(q).endswith("facilities_geocoded.parquet") else real(q, *a, **k))
    build.grid_tables.cache_clear()
    try:
        return build.facility_month_account(region="India")
    finally:
        build.grid_tables.cache_clear()


@needs(*INDIA)
def test_every_indian_site_with_a_size_is_in_the_account_for_twelve_months(monkeypatch, tmp_path):
    a = india(monkeypatch, tmp_path)
    assert a["facility_id"].nunique() == 89 and (a.groupby("facility_id")["month"].nunique() == 12).all()
    assert np.isclose(a["water_scarcity_l_eq"].sum(), (a["water_scarcity_onsite_l_eq"] + a["water_scarcity_grid_l_eq"]).sum())
    assert set(a["ci_source"]) == {"em_consumption"}


@needs(*INDIA)
def test_round_7_settings_still_give_round_7(monkeypatch, tmp_path):
    p = copy.deepcopy(settings.params())
    p["energy"]["utilisation"]["by_facility_type"]["colocation"] = {"default": 0.45, "band": [0.30, 0.65]}
    p["water_onsite"]["tower_share"] = {"default": 1.0, "band": [0.0, 1.05]}
    p["grid"]["water_zone"] = "zone"
    a = india(monkeypatch, tmp_path, p, own_locations=False)
    r7 = pd.read_parquet(_repo_root() / "dcfootprint" / "results" / "round7_fixes" / "india" / "account_india.parquet")
    for c in ("carbon_tco2", "water_onsite_l", "water_grid_l", "water_scarcity_l_eq"):
        assert np.isclose(a[c].sum(), r7[c].sum(), rtol=1e-12), c


@needs("ember/europe_monthly_full_release_long_format.csv")
def test_european_fuels_add_up_to_the_files_own_total():
    from dcfootprint.io import ember
    raw = ember.load_raw("EU")
    g = raw[(raw["Unit"] == "GWh") & (raw["date"].dt.year == 2023) & ~raw["State"].str.endswith("Total")]
    parts = g[g["Variable"].isin(ember._FUELS)].groupby("State")["Value"].sum()
    whole = g[g["Variable"].eq("Total Generation")].groupby("State")["Value"].sum()
    assert np.allclose(parts / whole.reindex(parts.index), 1.0, atol=0.01)
