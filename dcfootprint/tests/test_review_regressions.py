"""Small cases for the routing and CLI paths that need no external data."""
import numpy as np
import pandas as pd
import pytest

from dcfootprint import pipeline, regions
from dcfootprint.account.carbon import carbon_account
from dcfootprint.routing import lyapunov
from dcfootprint.settings import params
from dcfootprint.validation.schemas import RoutingComparison


@pytest.fixture
def routing_inputs(monkeypatch):
    from dcfootprint.project import recharge

    p = params()["routing"] | {"demand_noise": 0.0}
    monkeypatch.setattr(lyapunov, "_params", lambda: p)
    budgets = pd.DataFrame({"basin_id": 11, "month": range(1, 13), "budget_l": 10_000.0})
    monkeypatch.setattr(recharge, "basin_budgets", lambda *_: budgets)
    account = pd.DataFrame([
        {"facility_id": name, "zone_id": name, "state": "test", "basin_id": 11,
         "month": month, "date": f"2024-{month:02d}-01", "capacity_mw": 1.0,
         "ci_gco2_per_kwh": ci, "ci_hat": 200.0 if name == "zero" else 350.0, "carbon_tco2": 0.15 * ci,
         "e_grid_mwh": 150.0, "e_it_mwh": 100.0,
         "water_onsite_l": 300.0, "water_scarcity_onsite_l_eq": 350.0,
         "water_scarcity_grid_l_eq": 200.0}
        for name, ci in [("zero", 0.0), ("other", 400.0)]
        for month in range(1, 13)
    ])
    return account, budgets, p


def test_zero_ci_keeps_forecast_price_and_contract_accepts_all_policies(routing_inputs):
    a, _, _ = routing_inputs
    prepared = lyapunov.prepare(a, legal=False)
    assert prepared["a"].query("zone_id == 'zero'")["u_carbon_hat"].tolist() == pytest.approx([0.3] * 12)
    for policy in ["greedy", "lyapunov", "lyapunov_pf"]:
        left = lyapunov.simulate(prepared, policy, solver="central_lp")
        right = lyapunov.simulate(prepared, policy, solver="price_decomposition")
        for key in ["penalty", "scarcity_m3eq", "unserved_mwh"]:
            assert left[key] == pytest.approx(right[key])
    result = RoutingComparison.validate(lyapunov.compare(a, legal=False, seeds=1))
    assert "status_quo" in set(result["policy"])
    bad = result.copy()
    bad.loc[bad["policy"] == "oracle", "penalty"] = bad["penalty"].max() + 1
    from pandera.errors import SchemaError

    with pytest.raises(SchemaError):
        RoutingComparison.validate(bad)


def test_zero_baselines_leave_undefined_percentages_missing(routing_inputs):
    a, _, _ = routing_inputs
    a = a.assign(ci_gco2_per_kwh=0.0, ci_hat=0.0, carbon_tco2=0.0,
                 water_scarcity_onsite_l_eq=0.0, water_scarcity_grid_l_eq=0.0)
    out = RoutingComparison.validate(lyapunov.compare(a, legal=False, seeds=1))
    assert out["carbon_tco2"].eq(0).all()
    assert out["carbon_saving_pct_vs_static"].isna().all()
    assert out["penalty_gap_pct_vs_oracle"].isna().all()


def test_static_without_headroom_reports_unserved_load(routing_inputs):
    a, _, _ = routing_inputs
    prepared = lyapunov.prepare(a.assign(capacity_mw=0.01), legal=False)
    out = lyapunov.simulate(prepared, "static")
    assert out["unserved_mwh"] == pytest.approx(100.0 * len(a) * lyapunov._params()["flexible_share"])
    assert np.isfinite(out["penalty"])


def test_no_negative_synthetic_demand(routing_inputs):
    a, _, p = routing_inputs
    prepared = lyapunov.prepare(a, legal=False)
    assert (lyapunov._pools(prepared, seed=0, noise=10, flex=p["flexible_share"]) >= 0).all()


def test_incomplete_account_fails_before_routing(routing_inputs):
    a, _, _ = routing_inputs
    with pytest.raises(ValueError, match="one row per facility"):
        lyapunov.prepare(a.iloc[:-1], legal=False)


def test_incomplete_budget_fails_before_solver(routing_inputs):
    from dcfootprint.project import recharge

    a, budgets, _ = routing_inputs
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(recharge, "basin_budgets", lambda *_: budgets.iloc[:-1])
        with pytest.raises(ValueError, match="finite AWARE water budget"):
            lyapunov.prepare(a, legal=False)


def test_duplicate_carbon_keys_do_not_multiply_facility_rows():
    energy = pd.DataFrame({"zone_id": ["grid"], "month": [1], "e_grid_mwh": [2.0]})
    ci = pd.DataFrame({"zone_id": ["grid", "grid"], "month": [1, 1],
                       "ci_gco2_per_kwh": [300.0, 301.0], "ci_source": ["ember_state"] * 2})
    with pytest.raises(pd.errors.MergeError):
        carbon_account(energy, ci)


@pytest.mark.parametrize(("status", "code"), [("OK", 0), ("FAIL: missing input", 1)])
def test_india_cli_reports_stage_status(monkeypatch, status, code):
    monkeypatch.setattr(pipeline, "run", lambda: {"status": [("L2", status)]})
    assert pipeline.main() == code


def test_regions_cli_attempts_all_regions_and_reports_failure(monkeypatch):
    visited = []

    def run(region):
        visited.append(region)
        return {"status": [("L2", "FAIL: missing input" if region == "US" else "OK")]}

    monkeypatch.setattr(regions, "run_region", run)
    assert regions.main([]) == 1
    assert visited == ["US", "EU"]
    assert regions.main(["EU"]) == 0
    with pytest.raises(SystemExit) as error:
        regions.main(["IN"])
    assert error.value.code == 2


@pytest.mark.parametrize("region", ["india", "us"])
def test_routing_contract_accepts_round7_archives(region):
    from pathlib import Path

    here = Path(__file__).resolve().parents[1]
    path = here / "tests" / "fixtures" / "run_2026_11" / region / "routing_comparison.csv"
    saved = pd.read_csv(path)
    assert "status_quo" in set(saved["policy"])
    RoutingComparison.validate(saved)
