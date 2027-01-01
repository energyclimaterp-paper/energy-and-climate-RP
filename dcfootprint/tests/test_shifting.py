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
    draw = lambda lo, hi: rng.uniform(lo, hi, (n, 12))
    return {"sites": np.array([f"s{i}" for i in range(n)]), "operator": np.array(["a", "a", "a", "b", "b", "c"][:n]), "state": np.array(["x"] * n),
            "city": np.array(["y"] * n), "mw": np.ones(n), "computing": computing, "limit": computing * 2.5, "carbon": draw(0.2, 1.0),
            "scarce_on": draw(0, 5), "scarce_grid": draw(1, 50), "scarce_dams": draw(0, 9), "litres_on": draw(0, 2), "litres_grid": draw(1, 4),
            "litres_dams": draw(0, 1), "own scarcity": np.repeat(rng.uniform(0, 90, (n, 1)), 12, axis=1), "pue": np.repeat(rng.uniform(1.2, 1.9, (n, 1)), 12, axis=1)}


def test_by_hand():
    """Two sites of 100 MWh: half may move, the cheap one has room for 30 more."""
    x = M.fill(np.array([[2.0], [1.0]]), np.array([[100.0], [100.0]]), np.array([[200.0], [130.0]]), 0.5, np.zeros(2))
    assert np.allclose(x, [[70.0], [130.0]])


def test_equal_sites_keep_their_computing():
    """No reason to move means no move: only what finds no room at an equal site goes elsewhere, and what comes from a worse site is spread."""
    e = np.array([[100.0], [50.0], [80.0]])
    assert np.allclose(M.fill(np.ones((3, 1)), e, 3 * e, 0.4, np.zeros(3)), e)
    x = M.fill(np.array([[1.0], [1.0], [2.0]]), e, np.array([[130.0], [140.0], [100.0]]), 0.5, np.zeros(3))      # 40 MWh leave the third site
    assert np.allclose(x, [[110.0], [80.0], [40.0]])                                     # 30 and 90 MWh of room take 10 and 30 of them


def test_nothing_is_lost_and_no_site_overflows():
    f = made_up()
    for group in (M.own_sites(f), M.one_pool(f)):
        x = M.fill(M.cost(f), f["computing"], f["limit"], 0.4, group)
        assert (x <= f["limit"] + 1e-9).all() and (x >= 0.6 * f["computing"] - 1e-9).all()
        for g in np.unique(group):                                     # each group keeps its own computing, every month
            assert np.allclose(x[group == g].sum(axis=0), f["computing"][group == g].sum(axis=0))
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


PARTS = ("carbon", "scarce_on", "scarce_grid", "scarce_dams", "litres_on", "litres_grid", "litres_dams")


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
    f |= {k: np.ones_like(f[k]) for k in PARTS}
    assert all(abs(v) < 1e-9 for v in M.move(f, 0.3, M.one_pool(f)).values())


def test_a_rule_sees_only_what_it_looks_at():
    """Changing what a rule doesn't look at must not change where it sends the computing."""
    f, other = made_up(seed=6), made_up(seed=7)
    looks_at = {"carbon": ["carbon"], "cooling water in litres (WUE)": ["litres_on"], "litres": ["litres_on", "litres_grid", "litres_dams"],
                "scarce water": ["scarce_on", "scarce_grid", "scarce_dams"], "without the cooling water": ["scarce_grid", "scarce_dams", "carbon"],
                "without the power plants' water": ["scarce_on", "carbon"], "without reservoir evaporation": ["scarce_on", "scarce_grid", "carbon"],
                "litres by the site's own yearly scarcity, and carbon": ["litres_on", "litres_grid", "litres_dams", "own scarcity", "carbon"],
                "the power plants' scarce water and carbon, 29 to 71": ["scarce_grid", "scarce_dams", "carbon"]}
    for name, parts in looks_at.items():
        assert np.allclose(M.cost(f, **M.RULES[name]), M.cost(other | {k: f[k] for k in parts}, **M.RULES[name])), name
        for k in parts:
            assert not np.allclose(M.cost(f, **M.RULES[name]), M.cost(f | {k: other[k]}, **M.RULES[name])), (name, k)
    assert M.RULES[M.OURS] == {} and np.allclose(M.cost(f), M.scarce(f) / M.scarce(f).mean() + f["carbon"] / f["carbon"].mean())
    assert np.allclose(np.ptp(M.cost(f, yearly=True), axis=1), 0)


def test_each_goal_is_best_at_its_own_and_the_weights_trade_one_for_the_other():
    f = made_up(seed=8)
    t = M.by_rule(f, 0.3, M.own_sites(f))
    assert np.allclose(t.loc[["scarce water", "carbon", "litres"]].to_numpy().diagonal(), t.max())
    curve = [M.move(f, 0.3, M.own_sites(f), water=w, carbon=1 - w) for w in np.linspace(0, 1, 11)]
    assert (np.diff([c["scarce water saved %"] for c in curve]) > -1e-9).all() and (np.diff([c["carbon saved %"] for c in curve]) < 1e-9).all()


def test_twice_the_same_sites_save_the_same_share():
    f = made_up()
    twice = M.pick(f, np.repeat(np.arange(6), 2))
    for name in (M.OURS, "carbon", "litres and carbon"):
        assert np.allclose(M.by_rule(f, 0.2, M.own_sites(f)).loc[name], M.by_rule(twice, 0.2, M.own_sites(twice)).loc[name])


def test_a_limit_on_what_a_site_may_take():
    """The tighter the limit, the less is saved; with none allowed nothing moves; a closed site never runs more than it did."""
    f = made_up(seed=12)
    pool, last = M.one_pool(f), np.inf
    for extra in (9.0, 0.5, 0.1, 0.0):
        g = M.at_most(f, extra)
        x = M.fill(M.cost(g, carbon=0.0), g["computing"], g["limit"], 0.3, pool)
        assert (x <= np.minimum(f["limit"], (1 + extra) * f["computing"]) + 1e-9).all()
        now = M.move(g, 0.3, pool, carbon=0.0)["scarce water saved %"]
        assert now <= last + 1e-9
        last = now
    assert last == pytest.approx(0) and np.allclose(M.move(M.at_most(f, 9.0), 0.3, pool)["carbon saved %"], M.move(f, 0.3, pool)["carbon saved %"])
    shut = np.array([True, False, False, False, True, False])
    x = M.fill(M.cost(f), f["computing"], M.at_most(f, 0, shut)["limit"], 0.3, pool)
    assert (x[shut] <= f["computing"][shut] + 1e-9).all() and (x[~shut] > f["computing"][~shut] + 1).any()


def test_who_takes_the_computing():
    """Operator a has one site in p and two in q, b has one site: in January q takes the 30 MWh that leave p, in February p takes 10 from q."""
    f = made_up(4) | {"operator": np.array(["a", "a", "a", "b"]), "city": np.array(["p", "q", "q", "p"]), "computing": np.full((4, 12), 100.0)}
    x = f["computing"].copy()
    x[:, 0], x[:, 1] = [70, 120, 110, 100], [110, 60, 130, 100]
    x[:, 2] = [100, 90, 110, 100]                                        # from one site in q to the other: nothing changes place
    t = M.who_takes(f, x, M.own_sites(f))
    assert list(t.index) == ["a"] and t.loc["a", ["month 1", "month 2", "month 3"]].tolist() == ["q 100%", "p 100%", ""]
    assert t.loc["a", "changes place, % of its computing"] == pytest.approx(100 * (30 + 10) / 3600)


def test_the_name_of_a_place():
    f = {"city": np.array(["Franklin", "Franklin", "Austin", None], object), "state": np.array(["Tennessee", "Wisconsin", "Texas", "France"], object)}
    assert M.place(f).tolist() == ["Franklin, Tennessee", "Franklin, Wisconsin", "Austin", "France"]
    assert M.place(f | {"city": np.array([None] * 4, object)}).tolist() == f["state"].tolist()


def test_moving_can_cost_more_than_it_saves():
    f = made_up()
    saved = [M.move(f, 0.3, M.one_pool(f), extra=x)["scarce water saved %"] for x in (0, 0.15, 50)]
    assert saved[0] > saved[1] > 0 > saved[2]


def test_other_lists_and_other_sites():
    f, r = made_up(seed=9), ranges(region="India")
    t = M.other_lists(f, 0.2, draws=40).xs("scarce water saved %", level=1).loc["scarce water"]
    assert 0 <= t["redrawn lists, 5th percentile"] <= t["redrawn lists, 95th percentile"] and t["redrawn lists in which it rises"] == 0
    assert t["one operator left out, lowest"] <= t["one operator left out, highest"]
    fleets = list(M.possible([f, made_up(seed=10)], "India", draws=50))
    use = np.array([d["use"] for _, d in fleets])
    assert len(fleets) == 50 and r["use"][0] <= use.min() and use.max() <= r["use"][2]
    real, d = fleets[0]
    assert np.allclose(real["computing"], f["computing"] * d["use"]) and np.allclose(real["scarce_on"], f["scarce_on"] * d["water"])
    s = M.other_sites([f], 0.2, "India", draws=50).xs("scarce water saved %", level=1)["possible sites for which it rises"]
    assert s["scarce water"] == 0 and s["carbon"] > 0


def test_the_usual_measures():
    f = made_up(seed=11)
    t, on, off = M.usual(f, 0.2, (1.5, 1.3), 0.5), *((f["computing"] * x).sum() for x in (f["scarce_on"], f["scarce_grid"] + f["scarce_dams"]))
    moved, same, *_, dry, gone = t.index
    assert np.isclose(t.loc[moved, "scarce water saved %"], t.loc[same, "scarce water saved %"])
    assert np.isclose(t.loc[dry, "scarce water saved %"], 100 * on / (on + off)) and np.isclose(t.loc[dry, "carbon saved %"], 0)
    assert np.isclose(t.loc[gone, "scarce water saved %"], 0) and t.loc[gone, "carbon saved %"] < 0
    one = M.usual(f | {"pue": np.full_like(f["pue"], 1.6)}, 0.2, (1.5, 1.3), 0.5)
    assert np.isclose(one.loc["PUE at most 1.5 at every site", "carbon saved %"], 100 * 0.1 / 1.6)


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


def test_the_highest_scarcity_factor(monkeypatch):
    from dcfootprint.geo import join
    months = {c: [0.5, 100.0] for c in join._CF_MONTHS}
    basins = pd.DataFrame({"basin_id": [1, 2], "geometry": None, **months})
    assert join.basin_monthly_cf(basins)["cf"].max() == 100
    monkeypatch.setattr(join, "_cfg_params", lambda: {"scarcity": {"cap": 10}})
    assert set(join.basin_monthly_cf(basins)["cf"]) == {0.5, 10.0}


HAVE = all((_repo_root() / "data" / d).exists() for d in ("cea", "ember", "gem", "aware", "eia", "egrid"))


@pytest.mark.skipif(not HAVE, reason="raw data not on this machine")
@pytest.mark.parametrize("region", ["India", "US"])
def test_on_the_real_accounts(region):
    from dcfootprint.account.build import facility_month_account
    a = facility_month_account(region=region)
    v = M.views(a, region)["the account"]                                  # worked out again from the grid; the account's own columns must agree
    assert np.allclose(M.own_view(a), v.reindex(M.own_view(a).index)[M.own_view(a).columns], rtol=1e-9)
    f = M.fleet(a)
    assert np.isclose((f["computing"] * M.scarce(f)).sum() * 1000, a["water_scarcity_l_eq"].sum())
    assert np.isclose((f["computing"] * M.litres(f)).sum() * 1000, a["water_phys_l"].sum())
    ours, theirs = M.move(f, 0.1, M.one_pool(f)), M.controller(a, 0.1, (1.0,)).loc["the simple rule"]      # the older module's
    assert ours["scarce water saved %"] == pytest.approx(theirs["scarce water saved %"], abs=0.006)
    assert ours["carbon saved %"] == pytest.approx(theirs["carbon saved %"], abs=0.006)


@pytest.mark.skipif(not HAVE, reason="raw data not on this machine")
def test_the_extra_power_against_the_official_operating_margin():
    """CEA's operating margin (its average over the stations that follow demand) is 0.964-0.965 t per MWh for 2023-24 and 2024-25."""
    from dcfootprint.account.build import grid_tables
    ci = grid_tables("national", 2024, "India", "zone", M.THERMAL)["ci"]["ci_gco2_per_kwh"].mean()
    assert ci == pytest.approx(965, rel=0.02)
