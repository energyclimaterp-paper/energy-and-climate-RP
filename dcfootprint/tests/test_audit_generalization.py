"""Audit of the round-7 implementation: every rule that was specific to one facility list, one operator
list or one dataset is now a config value or a general mechanism, the defaults reproduce round 7, and
ranks do not depend on the platform. Tests that need raw data skip without it."""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
CGWB = ROOT / "data" / "cgwb"
R7_INDIA = ROOT / "dcfootprint" / "tests" / "fixtures" / "run_2026_11" / "india" / "account_india.parquet"
ROUTING_DATA = [ROOT / "data" / "ember" / "india_monthly_full_release_long_format.csv",
                ROOT / "data" / "aware" / "AWARE20_Intermediate_Variables.xlsx"]


def _cfg() -> dict:
    from dcfootprint.settings import params
    return copy.deepcopy(params())


# ------------------------------------------------------------------ configuration
def test_default_config_validates():
    from dcfootprint.settings import Parameters
    Parameters.model_validate(_cfg())


@pytest.mark.parametrize("path,value", [
    (("water_grid", "hydro_multiplier"), 5.0),                                  # outside its band
    (("water_grid", "ewif_band"), [1.1, 1.3]),                                  # does not bracket 1
    (("grid", "re_supply_carbon_credit"), 1.5),
    (("siting", "decision_rule"), "maximin"),
    (("scorecard", "verdict_pctile_bins"), [75, 50]),
    (("levers", "coastal_seawater_siting", "method"), "by_name"),
    (("levers", "mandatory_disclosure", "baseline_measured_share"), 1.0),
    (("levers", "efficiency_standard", "dry_cooling_pue_penalty"), -0.1),
    (("uncertainty", "routing_structural_bands"), {"flexibility": [0.1, 0.5]}),
    (("uncertainty", "routing_structural_bands"), {"flexible_share": [0.1, 1.5]}),
    (("energy", "facility_type", "default_type"), "mystery"),
    (("equity", "location_method"), "coordinates"),
])
def test_config_rejects_invalid_values(path, value):
    from dcfootprint.settings import Parameters
    p = _cfg()
    d = p
    for k in path[:-1]:
        d = d.setdefault(k, {})
    d[path[-1]] = value
    with pytest.raises(ValueError):
        Parameters.model_validate(p)


def test_ewif_coefficients_apply_region_overrides_and_the_hydro_multiplier():
    from dcfootprint.settings import ewif_coefficients
    p = _cfg()
    base = {k: float(v) for k, v in p["water_grid"]["ewif_coeff_L_per_MWh"].items()}
    assert ewif_coefficients("India", p) == {**base, **{k: float(v) for k, v in p["region_config"]["India"].pop("ewif_coeff_L_per_MWh").items()}}
    assert ewif_coefficients("India", p) == base
    fuel = next(k for k in base if k != "Hydro")
    p["region_config"].setdefault("US", {})["ewif_coeff_L_per_MWh"] = {fuel: 999.0}
    p["water_grid"]["hydro_multiplier"] = 0.5
    us = ewif_coefficients("US", p)
    assert us[fuel] == 999.0 and us["Hydro"] == pytest.approx(base["Hydro"] * 0.5)
    assert ewif_coefficients("India", p)[fuel] == base[fuel]                     # an override is per region
    p["region_config"]["US"]["ewif_coeff_L_per_MWh"] = {"Fusion": 1.0}
    with pytest.raises(ValueError):
        ewif_coefficients("US", p)


def test_hydro_band_is_drawn_relative_to_the_point_estimate(monkeypatch):
    from dcfootprint.uncertainty import monte_carlo as mc
    p = _cfg()
    lo, hi = p["water_grid"]["hydro_multiplier_band"]
    assert mc._bands()["hydro"] == pytest.approx((lo, hi))                      # point 1.0: the band as written
    p["water_grid"]["hydro_multiplier"] = 0.5
    monkeypatch.setattr(mc, "_cfg_params", lambda: p)
    assert mc._bands()["hydro"] == pytest.approx((lo / 0.5, hi / 0.5))


def test_dataset_registry_lists_every_configured_input():
    # config/datasets.yaml documents every input; it must not drift from the paths the code is configured with
    import yaml
    reg = yaml.safe_load((ROOT / "dcfootprint" / "config" / "datasets.yaml").read_text(encoding="utf-8"))
    entries = [e for group in reg.values() for e in group.values()]
    listed = {e["path"] for e in entries}

    def paths(d):
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, str) and (k == "path" or k.endswith("_path")):
                    yield v
                else:
                    yield from paths(v)
        elif isinstance(d, list):
            for v in d:
                yield from paths(v)
    assert not set(paths(_cfg())) - listed, sorted(set(paths(_cfg())) - listed)
    src = ROOT / "dcfootprint" / "src" / "dcfootprint"
    assert not [e["used_by"] for e in entries
                if not ((src / e["used_by"]).exists() or (ROOT / "dcfootprint" / e["used_by"]).exists())]
    assert {e["role"] for e in entries} <= {"core", "scenario", "validation", "cross_check", "context", "optional"}


def test_run_manifest_fingerprints_raw_data_but_never_the_key(tmp_path):
    from dcfootprint.settings import data_fingerprints
    (tmp_path / "data" / "ember").mkdir(parents=True)
    (tmp_path / "data" / "ember" / "x.csv").write_bytes(b"a,b\n1,2\n")
    (tmp_path / "data" / "electricitymaps.key").write_bytes(b"secret")
    fp = data_fingerprints(tmp_path)
    assert list(fp) == ["data/ember/x.csv"] and fp["data/ember/x.csv"]["bytes"] == 8
    assert len(fp["data/ember/x.csv"]["sha256"]) == 64


# ------------------------------------------------------------------ facility type (no operator list in code)
def test_facility_type_comes_from_the_config_registry():
    from dcfootprint.account.energy import infer_facility_type
    p = _cfg()
    assert infer_facility_type("Microsoft India", params=p) == "hyperscale"
    assert infer_facility_type("CtrlS", params=p) == "colocation"
    assert infer_facility_type("CtrlS", capacity_mw=200.0, params=p) == "colocation"      # no size rule by default
    p["energy"]["facility_type"]["hyperscale_min_mw"] = 100
    assert infer_facility_type("CtrlS", capacity_mw=200.0, params=p) == "hyperscale"
    assert infer_facility_type("CtrlS", capacity_mw=np.nan, params=p) == "colocation"
    p["energy"]["facility_type"]["hyperscale_operators"].append("ctrls")
    assert infer_facility_type("CtrlS", params=p) == "hyperscale"
    assert infer_facility_type("Unlisted Co", params=p, default="unknown") == "unknown"


def test_us_unspecified_capacity_basis_is_a_stated_choice():
    from dcfootprint.io import us_facilities
    try:
        it, fac = us_facilities.build("it"), us_facilities.build("facility")
    except FileNotFoundError:
        pytest.skip("Compute Atlas not on disk")
    assert it.attrs["meta"]["unspecified_as"] == "it" and fac.attrs["meta"]["unspecified_as"] == "facility"
    u = (it["capacity_basis"] == "unspecified").to_numpy()
    assert u.any()
    assert (fac.loc[u, "capacity_mw"].to_numpy() < it.loc[u, "capacity_mw"].to_numpy()).all()   # / PUE
    assert np.allclose(fac.loc[~u, "capacity_mw"], it.loc[~u, "capacity_mw"])
    assert us_facilities.build().attrs["meta"]["unspecified_as"] == "it"                         # config default
    with pytest.raises(ValueError):
        us_facilities.build("total")


# ------------------------------------------------------------------ what the account year means
def test_first_operational_month_from_compute_atlas_history():
    from dcfootprint.io.us_facilities import first_operational
    h = [{"status": "proposed", "date": "2024-04-25"}, {"status": "operational", "date": "2025-10"},
         {"status": "operational", "date": "2025-06-15"}]
    assert first_operational(h) == pd.Timestamp("2025-06-01")                       # the earliest operational entry
    assert first_operational([{"status": "under_construction", "date": "2023"},
                              {"status": "operational", "date": "2024"}]) == pd.Timestamp("2024-07-01")   # mid-year
    # operational entries alone (an expansion, an acquisition, a listing date) are not a start
    assert pd.isna(first_operational([{"status": "operational", "date": "2025-06"}]))
    assert pd.isna(first_operational([{"status": "under_construction", "date": "2024-06"}]))
    assert pd.isna(first_operational(None)) and pd.isna(first_operational(
        [{"status": "proposed", "date": "2024-01"}, {"status": "operational", "date": "soon"}]))


def test_count_from_operational_date_is_off_by_default_and_exact_when_on():
    from dcfootprint.account.energy import energy_account
    p = {"energy": {"utilisation": {"by_facility_type": {"colocation": {"default": 0.5}, "unknown": {"default": 0.5}}},
                    "pue": {"by_facility_type": {"colocation": {"default": 1.5}, "unknown": {"default": 1.5}},
                            "by_operator": {}}}}
    fac = pd.DataFrame({"facility_id": ["always", "sep", "later"], "operator": ["A", "B", "C"],
                        "capacity_mw": [10.0, 10.0, 10.0],
                        "operational_from": pd.to_datetime([pd.NaT, "2024-09-01", "2025-10-01"])})
    off = energy_account(fac, p, 2024)
    assert off.groupby("facility_id").size().to_dict() == {"always": 12, "later": 12, "sep": 12}
    p["energy"]["count_from_operational_date"] = True
    on = energy_account(fac, p, 2024)
    assert set(on["facility_id"]) == {"always", "sep"}                              # "later" did not operate in 2024
    sep = on[on["facility_id"] == "sep"].set_index("month")
    assert (sep.loc[1:8, "e_it_mwh"] == 0).all() and (sep.loc[9:12, "e_it_mwh"] > 0).all()
    assert np.allclose(sep["e_grid_mwh"], sep["e_it_mwh"] * 1.5)
    assert on.loc[on["facility_id"] == "always", "e_it_mwh"].sum() == off.loc[off["facility_id"] == "always", "e_it_mwh"].sum()


def test_us_spine_carries_first_operational_months():
    from dcfootprint.io import us_facilities
    try:
        f = us_facilities.build()
    except FileNotFoundError:
        pytest.skip("Compute Atlas not on disk")
    assert f["operational_from"].notna().any()
    colossus = f[f["facility_id"].str.contains("colossus", case=False)]
    if len(colossus):
        assert colossus["operational_from"].iloc[0] == pd.Timestamp("2024-09-01")


# ------------------------------------------------------------------ carbon basis fallback
def test_only_data_access_errors_switch_the_carbon_basis(monkeypatch):
    from dcfootprint.account import build
    from dcfootprint.io import electricitymaps as em
    p = _cfg()
    p["grid"]["carbon_basis"] = "consumption"
    ci = pd.DataFrame({"zone_id": ["Karnataka"], "month": [1], "ci_gco2_per_kwh": [700.0], "ci_source": ["ember"]})

    def no_key(*_):
        raise OSError("HTTP 401")
    monkeypatch.setattr(em, "apply_consumption_ci", no_key)
    assert p["grid"]["allow_generation_fallback"] is False                      # the paper's run must stop instead
    p["grid"]["allow_generation_fallback"] = True
    out, basis = build.charged_ci(ci, "India", 2024, p)
    assert basis.startswith("generation (consumption unavailable") and out.equals(ci)
    p["grid"]["allow_generation_fallback"] = False
    with pytest.raises(RuntimeError):
        build.charged_ci(ci, "India", 2024, p)

    def parse_error(*_):
        raise ValueError("malformed response")
    monkeypatch.setattr(em, "apply_consumption_ci", parse_error)
    p["grid"]["allow_generation_fallback"] = True
    with pytest.raises(ValueError):                                              # a code error never switches basis
        build.charged_ci(ci, "India", 2024, p)


# ------------------------------------------------------------------ levers
def _lever_frame() -> pd.DataFrame:
    return pd.DataFrame({"facility_id": ["a", "b"], "city": ["Mumbai", "Pune"],
                         "pue": [1.6, 1.25], "wue_l_per_kwh": [1.8, 0.5], "e_it_mwh": [100.0, 100.0],
                         "ewif_l_per_mwh": [2000.0, 2000.0], "ef_tco2_per_mwh": [0.7, 0.7],
                         "water_onsite_l": [180000.0, 50000.0]})


def test_efficiency_standard_penalty_zero_is_round7_and_a_penalty_costs_grid_energy():
    from dcfootprint.counterfactual.levers import lever_deltas
    a, lv = _lever_frame(), _cfg()["levers"]
    cap = float(lv["efficiency_standard"]["pue_cap"])
    d0 = lever_deltas(a, lv)["efficiency_standard"]
    assert d0["d_carbon_t"].tolist() == pytest.approx([100 * (1.6 - cap) * 0.7, 0.0])
    lv["efficiency_standard"]["dry_cooling_pue_penalty"] = 0.2
    d1 = lever_deltas(a, lv)["efficiency_standard"]
    # a is moved to the WUE cap (dry cooling) and pays 0.2 on PUE; b (already under the WUE cap) does not
    assert d1["d_carbon_t"].tolist() == pytest.approx([100 * (1.6 - cap - 0.2) * 0.7, 0.0])
    assert d1["d_onsite_l"].tolist() == d0["d_onsite_l"].tolist()


def test_coastal_mask_by_place_list_and_by_coastline_distance(tmp_path):
    import geopandas as gpd
    from shapely.geometry import LineString

    from dcfootprint.counterfactual.levers import coastal_mask
    a = pd.DataFrame({"facility_id": ["m", "n", "p"], "city": ["Mumbai", "Navi-Mumbai", "Pune"],
                      "latitude": [19.07, 19.03, 18.52], "longitude": [72.88, 73.03, 73.86]})
    assert coastal_mask(a, {"method": "place_list", "places": ["mumbai", "navi mumbai"]}).tolist() == [True, True, False]
    coast = tmp_path / "coast.shp"                    # a synthetic north-south coastline at 72.80 E
    gpd.GeoDataFrame(geometry=[LineString([(72.80, 18.0), (72.80, 20.0)])], crs="EPSG:4326").to_file(coast)
    cfg = {"method": "coastline_distance", "coastline_path": str(coast), "max_coast_km": 30}
    assert coastal_mask(a, cfg).tolist() == [True, True, False]                 # ~8, ~24 and ~111 km


# ------------------------------------------------------------------ ranks: the same on every platform
def test_ties_are_snapped_and_ranked_together():
    from dcfootprint.decisions.ranking import average_ranks, pct_rank, snap_ties
    x = np.array([3.0, 1.0, 1.0 + 1e-15, 2.0, np.nan])
    s = snap_ties(x)
    assert s[1] == s[2] and s[0] == 3.0 and s[3] == 2.0 and np.isnan(s[4])
    p = pct_rank(pd.Series(x))
    assert p[1] == p[2] and np.isnan(p[4])
    assert snap_ties(np.array([1.0, 1.0 + 1e-6])).tolist() == [1.0, 1.0 + 1e-6]   # real differences survive
    r = average_ranks(np.array([[0.2, 0.5], [0.2 + 1e-16, 0.5], [0.1, 0.9]]))
    assert (r[0] == r[1]).all() and r[2, 0] == 1 and r[2, 1] == 3


def test_siting_order_does_not_depend_on_input_row_order():
    from dcfootprint.decisions.siting import CRITERIA, _minimax
    rng = np.random.default_rng(1)
    cells = pd.DataFrame(rng.random((12, len(CRITERIA))), columns=CRITERIA)
    cells.loc[5, CRITERIA] = cells.loc[2, CRITERIA].to_numpy()                   # identical criteria: a true tie
    cells = cells.assign(state="S", basin_id=np.arange(12) * 10, excluded=False)
    a = _minimax(cells, 200, 0).reset_index(drop=True)
    b = _minimax(cells.sample(frac=1, random_state=3), 200, 0).reset_index(drop=True)
    pd.testing.assert_frame_equal(a[["basin_id", "max_regret", "mean_rank"]], b[["basin_id", "max_regret", "mean_rank"]])
    t = a.set_index("basin_id")
    assert t.loc[20, "mean_rank"] == t.loc[50, "mean_rank"] and t.loc[20, "max_regret"] == t.loc[50, "max_regret"]
    assert list(a["basin_id"]).index(20) < list(a["basin_id"]).index(50)         # tie broken by basin, stably


def test_siting_new_facility_takes_the_accounts_wue_model(monkeypatch):
    # the new facility's on-site water follows the account's WUE model: the climate WUE at the cell's wet-bulb,
    # read at the mean location of the cell's plants; with the constant model, the default
    from dcfootprint.account import wue
    from dcfootprint.decisions.siting import cell_wue
    cells = pd.DataFrame({"state": ["A", "B"], "basin_id": [1, 2]})
    plants = pd.DataFrame({"state": ["A", "A", "B"], "basin_id": [1, 1, 2],
                           "latitude": [10.0, 12.0, 30.0], "longitude": [70.0, 72.0, 80.0]})
    tw = pd.DataFrame([{"lat_r": la, "lon_r": lo, "month": m, "tw_c": t}
                       for la, lo, t in ((11.0, 71.0, 25.0), (30.0, 80.0, 5.0)) for m in range(1, 13)])
    monkeypatch.setattr(wue, "wet_bulb_monthly", lambda pts, year: tw)
    p = _cfg()
    p["water_onsite"]["wue_model"] = "climate"
    w = cell_wue(cells, plants, p, 2024).groupby("state")["wue_l_per_kwh"].first()
    share = p["water_onsite"]["tower_share"]["default"]
    assert w["A"] == pytest.approx(share * float(wue.gupta_cold_water_wue([25.0])[0]))     # warm: on the curve
    assert w["B"] == pytest.approx(share * float(wue.gupta_cold_water_wue([5.0])[0]))      # cold: the clamped minimum
    p["water_onsite"]["wue_model"] = "constant"
    assert (cell_wue(cells, plants, p, 2024)["wue_l_per_kwh"] == float(p["water_onsite"]["wue_default"]["default"])).all()


def test_decision_rules_order_by_their_criterion():
    from dcfootprint.decisions.siting import CRITERIA, _minimax
    rng = np.random.default_rng(2)
    cells = pd.DataFrame(rng.random((15, len(CRITERIA))), columns=CRITERIA).assign(
        state="S", basin_id=np.arange(15), excluded=False)
    assert _minimax(cells, 300, 0)["max_regret"].is_monotonic_increasing
    assert _minimax(cells, 300, 0, rule="expected_value")["mean_score"].is_monotonic_increasing


# ------------------------------------------------------------------ groundwater placement (G2)
def test_crosswalk_rows_are_sourced_single_step_and_unambiguous():
    from dcfootprint.geo import locate
    x = pd.read_csv(ROOT / locate.PLACE_CROSSWALK, dtype=str).fillna("")
    assert x["kind"].isin(locate.KINDS).all() and x["source"].str.strip().ne("").all()
    k = pd.DataFrame({"s": locate.norm_name(x["state"]), "n": locate.norm_name(x["name"]),
                      "c": locate.norm_name(x["canonical"]), "kind": x["kind"]})
    ren = k[k["kind"].isin(locate.NAME_KINDS)]
    assert not ren.duplicated(["s", "n"]).any()                                  # one name -> one name
    assert not set(zip(ren["s"], ren["c"])) & set(zip(ren["s"], ren["n"]))       # no chains of renames
    assert not k.duplicated(["s", "n", "c"]).any()


@pytest.mark.skipif(not CGWB.exists(), reason="CGWB files not on disk (data/cgwb/)")
def test_crosswalk_targets_are_cgwb_districts():
    from dcfootprint.decisions.equity import load_cgwb_stage
    from dcfootprint.geo import locate
    units, _ = load_cgwb_stage()
    have, states = set(zip(units["state_norm"], units["district_norm"])), set(units["state_norm"])
    missing = [(s, n, c) for s, n, c, _ in locate._crosswalk_table() if s in states and (s, c) not in have]
    assert not missing, missing


@pytest.mark.skipif(not (CGWB.exists() and (ROOT / "data" / "gadm").exists()), reason="needs data/cgwb and data/gadm")
def test_every_gadm_district_of_a_cgwb_state_reaches_its_cgwb_unit():
    # the point path must place ANY site in a state with a CGWB district table, not only this study's cities
    from dcfootprint.decisions.equity import _match_row, load_cgwb_stage
    from dcfootprint.geo import locate
    units, _ = load_cgwb_stage()
    by = {s: g for s, g in units.groupby("state_norm")}
    d = locate._gadm_districts()
    st = locate.norm_name(d["NAME_1"]).replace({"nct of delhi": "delhi"})       # GADM's name for Delhi
    d, st = d[st.isin(by)], st[st.isin(by)]
    canon = locate.canonical_names(d["NAME_2"], st)
    unmatched = [(s, n) for s, n, c in zip(st, d["NAME_2"], canon) if _match_row(s, c, by, 0.85)[1] != "exact"]
    assert len(d) > 100 and not unmatched, unmatched


def _stub_cgwb(monkeypatch, tmp_path, spine, district_of):
    """CGWB units for Mumbai's districts + Thane, the India spine, and GADM placement, all synthetic."""
    from dcfootprint.decisions import equity
    from dcfootprint.geo import locate
    from dcfootprint.settings import params
    units = pd.DataFrame({"state_norm": ["maharashtra"] * 3, "district_norm": ["mumbai", "mumbai sub", "thane"],
                          "district": ["Mumbai", "Mumbai Sub", "Thane"], "stage_pct": [46.0, 27.5, 80.0],
                          "extraction": [680.0, 1870.0, 800.0], "resource": [1478.0, 6796.0, 1000.0]})
    monkeypatch.setattr(equity, "load_cgwb_stage", lambda: (units, {"maharashtra": 53.0}))
    gadm = tmp_path / params()["grid"]["gadm_path"]                              # "GADM on disk"
    gadm.parent.mkdir(parents=True, exist_ok=True)
    gadm.touch()
    monkeypatch.setattr(equity, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(locate, "facility_coordinates", lambda region: spine)
    monkeypatch.setattr(locate, "gadm_district", lambda f: pd.DataFrame(
        {"gadm_state": "Maharashtra", "gadm_district": [district_of if pd.notna(v) else np.nan for v in f["latitude"]]},
        index=f.index))


def test_groundwater_placement_is_never_finer_than_the_geocode(monkeypatch, tmp_path):
    # a city-centroid geocode is placed by its city (Mumbai: CGWB's aggregate of its two districts, total
    # extraction / extractable resource), a researched site geocode by its point
    from dcfootprint.decisions import equity
    spine = pd.DataFrame({"facility_id": ["c", "s"], "latitude": [19.07, 19.20], "longitude": [72.88, 72.97],
                          "geocode_method": ["atlas_city_centroid", "site_address"]})
    _stub_cgwb(monkeypatch, tmp_path, spine, "Thane")
    out = equity.attach_gw_stage(pd.DataFrame({"facility_id": ["c", "s"], "city": ["Mumbai", "Mumbai"],
                                               "state": ["Maharashtra", "Maharashtra"]})).set_index("facility_id")
    assert out.loc["c", "gw_stage_source"] == "district_name" and out.loc["c", "gw_unit"] == "Mumbai + Mumbai Sub"
    assert out.loc["c", "gw_stage_pct"] == pytest.approx((680 + 1870) / (1478 + 6796) * 100)
    assert out.loc["c", "gw_category"] == "safe"
    assert out.loc["s", "gw_stage_source"] == "district" and out.loc["s", "gw_unit"] == "Thane"
    assert out.loc["s", "gw_category"] == "semi-critical"


def test_a_city_with_an_unmatched_district_falls_back_to_the_state(monkeypatch, tmp_path):
    from dcfootprint.decisions import equity
    spine = pd.DataFrame({"facility_id": ["x"], "latitude": [19.1], "longitude": [73.0],
                          "geocode_method": ["atlas_city_centroid"]})
    _stub_cgwb(monkeypatch, tmp_path, spine, "Thane")
    out = equity.attach_gw_stage(pd.DataFrame({"facility_id": ["x"], "city": ["Navi Mumbai"], "state": ["Maharashtra"]}))
    assert out["gw_stage_source"].iloc[0] == "state" and out["gw_stage_pct"].iloc[0] == 53.0


# ------------------------------------------------------------------ diagnostics
def test_cap_diagnostics_count_the_capped_share():
    from dcfootprint.validation.diagnostics import scarcity_cap_diagnostics
    a = pd.DataFrame({"facility_id": ["a", "a", "b", "b"], "cf": [100.0, 40.0, 100.0, 100.0],
                      "water_scarcity_onsite_l_eq": [10.0, 30.0, 20.0, 40.0],
                      "water_scarcity_grid_l_eq": [5.0, 5.0, 5.0, 5.0]})
    d = scarcity_cap_diagnostics(a, cap=100)
    assert d["facility_months_at_cap"] == 3 and d["facilities_with_a_capped_month"] == 2
    assert d["share_onsite_scarcity_at_cap"] == round(70 / 100, 3)
    assert d["share_total_scarcity_from_capped_onsite"] == round(70 / 120, 3)


# ------------------------------------------------------------------ routing: structural parameters
@pytest.mark.skipif(not R7_INDIA.exists(), reason="round-7 India account not on disk")
def test_routing_mc_draws_structural_parameters_only_when_configured(monkeypatch):
    from dcfootprint.uncertainty import routing_mc
    acct = pd.read_parquet(R7_INDIA)
    assert not any(k.startswith(routing_mc.STRUCTURAL) for k in routing_mc._ranges(acct))   # default: fixed
    p = _cfg()
    p["uncertainty"]["routing_structural_bands"] = {"flexible_share": [0.1, 0.5], "lambda": [0.0, 2.0]}
    monkeypatch.setattr(routing_mc, "_cfg_params", lambda: p)
    r = routing_mc._ranges(acct)
    assert tuple(r["rs_flexible_share"]) == (0.1, 0.5) and tuple(r["rs_lambda"]) == (0.0, 2.0)
    m = routing_mc._modes(r)
    assert m["rs_flexible_share"] == float(p["routing"]["flexible_share"]) and m["wue"] == 1.0


@pytest.mark.skipif(not (R7_INDIA.exists() and all(p.exists() for p in ROUTING_DATA)),
                    reason="needs the round-7 account, Ember India and the AWARE intermediate variables")
def test_routing_overrides_travel_with_the_problem_only():
    from dcfootprint.routing import lyapunov
    acct = pd.read_parquet(R7_INDIA)
    base = lyapunov._params()["flexible_share"]
    P = lyapunov.prepare(acct, legal=False, overrides={"flexible_share": 0.1})
    assert P["rp_overrides"] == {"flexible_share": 0.1} and lyapunov._rp(P)["flexible_share"] == 0.1
    assert lyapunov._params()["flexible_share"] == base                          # the config is untouched
    P0 = lyapunov.prepare(acct, legal=False)

    def moved(P):
        return abs(lyapunov.simulate(P, "greedy", seed=0)["scarcity_m3eq"]
                   - lyapunov.simulate(P, "static", seed=0)["scarcity_m3eq"])
    assert moved(P) < moved(P0)                                                  # less flexible load, less moved
