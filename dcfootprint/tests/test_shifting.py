"""Load shifting (shifting.py), on made-up sites; the checks on the real accounts skip without the data."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import linprog

from dcfootprint import shifting as M
from dcfootprint.account.build import _only
from dcfootprint.io.facilities import _repo_root
from dcfootprint.reporting import _draw, ranges


def made_up(n=6, seed=0) -> dict:
    rng = np.random.default_rng(seed)
    computing = rng.uniform(50, 150, (n, 12))
    return {"sites": np.array([f"s{i}" for i in range(n)]), "operator": np.array(["a", "a", "a", "b", "b", "c"][:n]), "state": np.array(["x"] * n),
            "city": np.array(["y"] * n), "mw": np.ones(n), "computing": computing, "limit": computing * 2.5, "carbon": rng.uniform(0.2, 1.0, (n, 12)),
            "scarce_on": rng.uniform(0, 5, (n, 12)), "scarce_grid": rng.uniform(1, 50, (n, 12)), "scarce_dams": rng.uniform(0, 9, (n, 12)), "litres": rng.uniform(1, 4, (n, 12))}


def test_by_hand():
    """Two sites of 100 MWh: half may move, the cheap one has room for 30 more."""
    x = M.fill(np.array([[2.0], [1.0]]), np.array([[100.0], [100.0]]), np.array([[200.0], [130.0]]), 0.5, [np.arange(2)])
    assert np.allclose(x, [[70.0], [130.0]])


def test_nothing_is_lost_and_no_site_overflows():
    f = made_up()
    for groups in (M.own_sites(f), M.one_pool(f)):
        x = M.fill(M.cost(f), f["computing"], f["limit"], 0.4, groups)
        assert (x <= f["limit"] + 1e-9).all() and (x >= 0.6 * f["computing"] - 1e-9).all()
        for g in groups:                                              # each group keeps its own computing, every month
            assert np.allclose(x[g].sum(axis=0), f["computing"][g].sum(axis=0))
    assert np.allclose(M.fill(M.cost(f), f["computing"], f["limit"], 0.4, M.own_sites(f))[5], f["computing"][5])      # operator c has one site


def test_the_rule_is_the_best_plan():
    """The rule against a linear programme that knows nothing of it."""
    f = made_up(seed=3)
    c, share = M.cost(f), 0.3
    x = M.fill(c, f["computing"], f["limit"], share, M.one_pool(f))
    for m in range(12):
        fixed = (1 - share) * f["computing"][:, m]
        best = linprog(c[:, m], A_eq=np.ones((1, 6)), b_eq=[share * f["computing"][:, m].sum()], bounds=list(zip(np.zeros(6), f["limit"][:, m] - fixed)))
        assert np.isclose((c[:, m] * x[:, m]).sum(), best.fun + (c[:, m] * fixed).sum())


def test_too_little_room_raises():
    f = made_up()
    with pytest.raises(ValueError, match="room"):
        M.fill(M.cost(f), f["computing"], f["computing"] * 0.9, 0.3, M.one_pool(f))


def test_savings_add_up_and_follow_the_weights():
    f = made_up(seed=5)
    water, carbon = M.move(f, 0.3, M.one_pool(f), carbon=0.0), M.move(f, 0.3, M.one_pool(f), water=0.0)
    both = M.move(f, 0.3, M.one_pool(f))
    assert water["scarce water saved %"] >= both["scarce water saved %"] and carbon["carbon saved %"] >= both["carbon saved %"]
    assert M.move(f, 0.3, M.one_pool(f), carbon=0.0, yearly=True)["scarce water saved %"] < water["scarce water saved %"]
    assert np.isclose(both["scarce water saved, million m3-eq"] * 1e6, both["scarce water saved %"] / 100 * (f["computing"] * M.scarce(f)).sum())


def test_same_sites_save_nothing():
    f = made_up()
    for k in ("carbon", "scarce_on", "scarce_grid", "scarce_dams", "litres"):
        f[k] = np.ones_like(f[k])
    assert all(abs(v) < 1e-9 for v in M.move(f, 0.3, M.one_pool(f)).values())


def test_what_both_totals_say_about_the_use_level():
    """The formula against brute force: draw many sites and keep those that agree with the totals."""
    r, rng = ranges(region="India"), np.random.default_rng(1)
    u, p, w = (_draw(rng, r[k], 4_000_000) for k in ("use", "pue", "water"))
    q0, w0 = 0.9, 0.8
    fits = (abs(u * p / q0 - 1) < 0.02) & (abs(u * w / w0 - 1) < 0.02)
    assert fits.sum() > 500
    assert M.mean_inverse_use(np.array([q0]), np.array([w0]), r)[0] == pytest.approx((1 / u[fits]).mean(), rel=0.02)


def test_knowing_more_never_hurts_on_average():
    t = M.must_know([made_up(seed=1), made_up(seed=2)], 0.2, draws=200)
    for who in ("own sites", "one pool"):
        s = t.loc[who, "scarce water saved %"]
        assert s["ratios and grid side"] == s.max() and t.loc[(who, "ratios and grid side"), "share of the best plan"] == 1.0
        assert s["ratios"] >= s["nothing"] and s["both totals"] >= s["nothing"] - 0.05
        assert t.loc[(who, "ratios and grid side"), "draws in which it backfires"] == 0.0


def test_fuel_shares_add_up_again():
    s = pd.DataFrame({"zone_id": ["a"] * 3 + ["b"], "month": [1] * 4, "fuel": ["Coal", "Gas", "Wind", "Wind"], "share": [0.3, 0.1, 0.6, 1.0]})
    t = _only(s, M.THERMAL)
    assert list(t["zone_id"]) == ["a", "a"] and np.allclose(t["share"], [0.75, 0.25])
    assert _only(s, None) is s


HAVE = all((_repo_root() / "data" / d).exists() for d in ("cea", "ember", "gem", "aware", "eia", "egrid"))


@pytest.mark.skipif(not HAVE, reason="raw data not on this machine")
@pytest.mark.parametrize("region", ["India", "US"])
def test_on_the_real_accounts(region):
    from dcfootprint.account.build import facility_month_account
    a = facility_month_account(region=region)
    f = M.fleet(a, M.views(a, region)["the account"])                      # views() itself checks the first view against the account
    assert np.isclose((f["computing"] * M.scarce(f)).sum() * 1000, a["water_scarcity_l_eq"].sum())
    ours, theirs = M.move(f, 0.1, M.one_pool(f)), M.controller(a, 0.1).loc["greedy"]      # the older module's own simple rule
    assert ours["scarce water saved %"] == pytest.approx(theirs["scarce water saved %"], abs=0.006)
    assert ours["carbon saved %"] == pytest.approx(theirs["carbon saved %"], abs=0.006)


@pytest.mark.skipif(not HAVE, reason="raw data not on this machine")
def test_the_extra_power_against_the_official_operating_margin():
    """CEA's operating margin (its average over the stations that follow demand) is 0.964-0.965 t per MWh for 2023-24 and 2024-25."""
    from dcfootprint.account.build import grid_tables
    ci = grid_tables("national", 2024, "India", "zone", M.THERMAL)["ci"]["ci_gco2_per_kwh"].mean()
    assert ci == pytest.approx(965, rel=0.02)
