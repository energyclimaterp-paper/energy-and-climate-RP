"""The checked inputs: the site lists, the typed coefficients and the rules that decide which water counts."""
import re
import sys

import numpy as np
import pandas as pd
import pytest

from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params

ROOT = _repo_root()
LIST = ROOT / "datasets" / "india_dc_facilities"
needs = lambda *p: pytest.mark.skipif(not all((ROOT / "data" / x).exists() for x in p), reason="raw data not on disk")


@pytest.fixture(scope="module")
def sites():
    v = pd.read_csv(LIST / "india_dc_facilities_v1.csv")
    return v, v[v["status"].eq("Operational") & v["capacity_mw"].notna()]


def test_every_running_site_was_checked_and_has_a_source_and_a_place(sites):
    v, run = sites
    assert v["facility_name"].is_unique and run["check"].isin(["match", "corrected", "new"]).all()
    assert run["check_source_url"].str.startswith("http").all() and run["check_note"].str.len().gt(0).all() and run["checked_on"].notna().all()
    assert run["capacity_basis"].isin(["operational_IT", "operational_total"]).all()
    g = pd.read_csv(LIST / "geocodes.csv")
    assert set(run["facility_name"]) == set(g["facility_name"])


def test_each_operators_sites_add_up_to_what_it_says_it_runs(sites):
    _, run = sites
    for _, t in pd.read_csv(LIST / "operator_totals.csv").iterrows():
        mine = run.loc[run["operator"].eq(t["operator"]), "capacity_mw"].sum() - t["opened_later_mw"]
        assert mine == pytest.approx(t["it_mw"], rel=0.02), t["operator"]


def test_water_coefficients_are_the_papers_medians():
    gallons = {"Coal": 687, "Gas": 205, "Nuclear": 672, "Bioenergy": 553, "Hydro": 4491, "Solar": 1, "Wind": 0, "Other Fossil": 826, "Other Renewables": 15}
    for fuel, litres in params()["water_grid"]["ewif_coeff_L_per_MWh"].items():
        assert litres == pytest.approx(gallons[fuel] * 3.785412, abs=0.6), fuel


@needs("eia/Cooling_Boiler_Generator_Data_Summary_2024.xlsx", "egrid/egrid2023_data_rev2.xlsx", "natural_earth/ne_10m_coastline.shp")
def test_the_coast_rule_agrees_with_what_us_plants_report():
    from dcfootprint.io import gem, us_grid
    c = pd.read_excel(ROOT / "data/eia/Cooling_Boiler_Generator_Data_Summary_2024.xlsx", header=2, usecols=["Plant Code", "Water Type", "Net Generation from Steam Turbines (MWh)"])
    c["gen"] = pd.to_numeric(c["Net Generation from Steam Turbines (MWh)"], errors="coerce").clip(lower=0)
    g = c.dropna(subset=["Water Type"]).groupby(["Plant Code", "Water Type"], as_index=False)["gen"].sum().sort_values("gen").drop_duplicates("Plant Code", keep="last")
    g = g.merge(us_grid.egrid_plants(), left_on="Plant Code", right_on="plant_id")
    salt = g["Water Type"].isin(["Saline", "Brackish"]).to_numpy()
    near = gem.sea_cooled(g["latitude"].notna(), g["latitude"], g["longitude"]) == 1
    assert np.average(salt == near, weights=g["gen"]) > 0.95


@needs("eia/Cooling_Boiler_Generator_Data_Summary_2024.xlsx")
def test_no_us_plant_uses_more_water_than_cooling_can():
    from dcfootprint.io import us_grid
    y = us_grid.cooling_water(2024).groupby("plant_id")[["water_l", "thermal_gen_mwh"]].sum()
    y = y[y["thermal_gen_mwh"] > 1000]
    assert (y["water_l"] / y["thermal_gen_mwh"]).max() <= params()["water_grid"]["reported_max_l_per_mwh"]


@needs("compute_atlas/facilities_v1.34.0.json", "ember/release_us_subnational_generation_monthly.csv")
def test_the_us_list_is_colocation_only_and_every_correction_is_applied():
    from dcfootprint.io import us_facilities
    f = us_facilities.build().set_index("facility_id")
    c = us_facilities.load_checks(params()["region_config"]["US"]["site_checks_path"])
    assert set(f["facility_type_hint"]) == {"colocation"}
    assert not set("us-" + c.loc[c["action"].eq("drop"), "id"]) & set(f.index)
    s = c[c["action"].ne("drop")].set_index("id")
    assert np.allclose(f.loc["us-" + s.index, "capacity_recorded_mw"], s["mw"])


def test_the_sites_without_a_size_fill_the_market():
    sys.path.insert(0, str(ROOT / "dcfootprint" / "experiments"))
    import paper_tables as T
    listed = pd.DataFrame({"state": ["Maharashtra", "Karnataka"], "operator": "x", "capacity_mw": [800.0, 400.0], "carbon_tco2": [8.0, 2.0],
                           "water_scarcity_onsite_l_eq": [1.0, 4.0], "water_scarcity_grid_l_eq": [5.0, 5.0]})
    t = T.sites_without_a_size(listed)
    assert listed["capacity_mw"].sum() + t["capacity_mw"].sum() == pytest.approx(T.MARKET_MW)
    here = t[t["state"].eq("Karnataka")]
    assert len(here) and np.allclose(here["carbon_tco2"] / here["capacity_mw"], 2.0 / 400)


def test_a_jobs_settings_do_not_reach_the_next_job():
    from concurrent.futures import ProcessPoolExecutor
    sys.path.insert(0, str(ROOT / "dcfootprint" / "experiments"))
    import paper_tables as T
    name = "energy.utilisation.by_facility_type.colocation"
    with ProcessPoolExecutor(max_workers=1, max_tasks_per_child=1) as pool:
        _, after = pool.map(T._run, [("with_settings", {name: {"default": 0.5, "band": [0.4, 0.6]}}), ("default", name)])
    assert after == T.default(name) != 0.5


def test_every_setting_name_is_known_to_the_code():
    """A misspelt setting would be ignored in silence, so every name in parameters.yaml has to appear in the code."""
    code = "\n".join(f.read_text(encoding="utf-8") for d in ("src", "experiments") for f in (ROOT / "dcfootprint" / d).rglob("*.py"))
    words = set(re.findall(r"\w+", code))
    notes = {"scarcity", "outputs", "regions"}                                   # sections that only describe
    describes = {"macknick_source", "cycles_band", "blowdown_recovery_band", "tradeoff", "after_last", "enterprise"}
    free = {"by_operator", "wue_by_operator", "gem_state_overrides", "gem_state_ambiguous", "gem_type_to_fuel", "points"}

    def unknown(d, path=()):
        for k, v in d.items():
            if not set(re.findall(r"\w+", str(k))) <= words | describes:
                yield ".".join([*path, str(k)])
            if isinstance(v, dict) and k not in free:
                yield from unknown(v, (*path, str(k)))
    assert not list(unknown({k: v for k, v in params().items() if k not in notes}))


@needs("climate/nasa_power_t2mwet_2024.parquet", "aware/AWARE20_Native_CFs_geospatial.gpkg", "gem/Global-Integrated-Power-September-2026-V2.xlsx")
def test_a_new_site_cools_like_the_regions_own_sites():
    """The siting code and the account have to use the same share of the cooling-tower curve."""
    from dcfootprint.account import wue
    from dcfootprint.decisions import siting
    from dcfootprint.uncertainty import monte_carlo as mc
    p = params()
    plants = pd.DataFrame({"state": ["Karnataka"], "basin_id": [1], "latitude": [12.97], "longitude": [77.59]})
    f = pd.DataFrame({"facility_id": ["x"], "operator": [""], "region": ["India"], "latitude": [12.97], "longitude": [77.59]})
    a = siting.cell_wue(plants[["state", "basin_id"]], plants, p, 2024, "India")["wue_l_per_kwh"]
    assert np.allclose(a, wue.facility_month_wue(f, p, 2024)["wue_l_per_kwh"])
    top = p["water_onsite"]["tower_share"]["band"][1]
    assert mc._bands("India")["wue"][1] == pytest.approx(top / p["region_config"]["India"]["tower_share"])
