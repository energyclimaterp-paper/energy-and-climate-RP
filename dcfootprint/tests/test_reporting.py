"""The reporting test on made-up sites (nothing here depends on the study's data)."""
import numpy as np
import pandas as pd
import pytest

from dcfootprint import reporting as R


def made_up(n: int = 12, seed: int = 0):
    rng = np.random.default_rng(seed)
    mw = rng.uniform(0.4, 60, n)
    s = pd.DataFrame({"state": rng.choice(["A", "B", "C"], n), "city": "x", "operator": rng.choice(["p", "q"], n), "type": "colocation", "mw": mw,
                      "mwh": mw * 4000, "carbon": mw * 2400, "onsite": mw * 1500, "onsite_s": mw * rng.uniform(5e3, 1.5e5, n)}, index=[f"s{i}" for i in range(n)])
    k = lambda lo, hi: mw[:, None] * rng.uniform(lo, hi, (n, 3))
    power = {"c": k(1500, 3000), "l": k(5e3, 1.2e4), "l_h": k(1e3, 8e3), "s": k(5e4, 6e5), "s_h": k(1e4, 3e5)}
    s["total_mw"] = s["mw"] * 1.6
    s["scarce"] = s["onsite_s"] + power["s"][:, 1] + power["s_h"][:, 1]
    s["water"] = s["onsite"] + power["l"][:, 1] + power["l_h"][:, 1]
    return s, power


@pytest.fixture(scope="module")
def left():
    s, power = made_up()
    return s, power, R.share_left(s, power, R.ranges(), error=0.0, truths=120, samples=500)


def test_reporting_everything_leaves_nothing(left):
    _, _, t = left
    assert np.allclose(t[("scarce water", "reservoir rule", "both totals")], 0, atol=1e-9)
    assert np.allclose(t[("carbon", "supplying plants", "electricity")], 0, atol=1e-9)
    assert np.allclose(t[("on-site water", "silent", "on-site water")], 0, atol=1e-9)
    assert np.allclose(t[("scarce water", "silent", "nothing")], 1)


def test_the_first_step_alone_gives_the_same_shares(left):
    s, power, t = left
    one = R.share_left(s, power, R.ranges(), error=0.0, truths=120, samples=500, steps=1)
    assert set(one.columns.get_level_values("grid side")) == {"silent"} and one.equals(t[one.columns])


def test_a_reporting_error_keeps_some_of_the_range():
    s, power = made_up(3)
    t = R.share_left(s, power, R.ranges(), error=0.10, truths=60, samples=400)
    assert (t[("scarce water", "reservoir rule", "both totals")] > 0.02).all()


def test_more_information_never_leaves_more(left):
    s, _, t = left
    m = R.average(t, s)
    for o in R.OUTCOMES:
        for rep in R.REPORTS:
            v = [m[(o, side, rep)] for side in R.GRID_SIDE]
            assert all(b <= a + 0.03 for a, b in zip(v, v[1:])), (o, rep, v)
        for side in R.GRID_SIDE:
            assert m[(o, side, "both totals")] <= min(m[(o, side, "electricity")], m[(o, side, "on-site water")]) + 0.03


def test_the_right_sites_are_found_once_everything_is_known():
    s, power = made_up(30)
    for outcome in ("scarce water", "carbon"):
        t = R.right_sites(s, power, R.ranges(), top=5, draws=300, default_reading=1, grid_settled=True, outcome=outcome)
        assert (t.loc["both totals"] == 1.0).all()
        assert t.loc["nothing", "right_sites"] < t.loc["nothing", "reached"] < 1.0           # a wrong pick is still a large site


def test_wrong_sizes_hurt_only_while_nobody_reports_a_total():
    s, power = made_up(30)
    know, list_ = (R.right_sites(s, power, R.ranges(), top=5, draws=600, default_reading=1, grid_settled=True, listed=x) for x in (None, np.array([0.3, 1.0, 1.0, 1.6])))
    assert (list_.loc[["nothing", "ratios"], "reached"] < know.loc[["nothing", "ratios"], "reached"] - 0.02).all()
    assert list_.loc["both totals", "reached"] == 1.0


def test_ratios_tell_what_to_fix_as_well_as_totals():
    s, power = made_up(30)
    t = R.what_to_fix(s, power, R.ranges(), draws=600, default_reading=1)
    assert t.loc["ratios"].equals(t.loc["both totals"]) and t.loc["ratios", "grid settled"] == 1.0
    assert t.loc["nothing", "grid settled"] < 1.0


def test_totals_shared_out_beat_nothing_only_with_detail():
    s, power = made_up(30)
    t = R.totals_only(s, power, R.ranges(), {"country": pd.Series("x", index=s.index), "company": s["operator"]}, draws=300)
    assert t["each site"] == 0 and t["company"] <= t["nothing"] + 0.02


def test_a_site_that_says_where_it_is_can_be_judged_exactly():
    s, _ = made_up(30)
    t = R.without_place(s, {"country": pd.Series("x", index=s.index), "state": s["state"], "itself": pd.Series(s.index, index=s.index)})
    assert np.allclose(t.loc["itself"], 0, atol=1e-12) and (t.loc["country", "scarce water"] > t.loc["state", "scarce water"] * 0.9) and t.loc["country", "scarce water"] > 0.05


def test_size_limits_fall_as_the_limit_rises():
    s, _ = made_up(30)
    t = R.size_limits(s)
    assert (t[["share_of_sites", "power", "carbon", "scarce"]].diff().dropna() <= 1e-12).all().all()


def test_a_second_method_gives_the_same_shares():
    """The central calculation another way: a large pool of possible sites, each weighted by how well it fits the report."""
    s, power = made_up(2)
    r, rng, sd, n = R.ranges(), np.random.default_rng(4), 0.05 / 1.96, 40_000
    ours = R.share_left(s, power, r, truths=1000, samples=600)
    U, P, W, E = (rng.triangular(*r[k], n) for k in ("use", "pue", "water", "plants"))
    H, g = rng.random(n), rng.integers(0, 3, n)

    def spread(v, w=None):
        w = np.ones(len(v)) if w is None else w
        o = np.argsort(v)
        c = np.cumsum(w[o]) / w.sum()
        return v[o][np.searchsorted(c, 0.95)] - v[o][np.searchsorted(c, 0.05)]
    for i in range(2):
        carbon, scarce = U * P * power["c"][i][g], U * W * s["onsite_s"].iloc[i] + U * P * (power["s"][i][g] * E + power["s_h"][i][g] * H)
        whole = spread(carbon), spread(scarce)
        left = {(o, rep): [] for o in ("carbon", "scarce water") for rep in ("ratios", "electricity", "both totals")}
        for j in range(500):
            e1, e2 = 1 + rng.normal(0, sd, 2)
            off = lambda v, e: np.exp(-0.5 * ((v / (v[j] * e) - 1) / sd) ** 2)
            fits = {"ratios": off(P, e1) * off(W, e2), "electricity": off(U * P, e1), "both totals": off(U * P, e1) * off(U * W, e2)}
            for rep, w in fits.items():
                k = w > 1e-4
                left[("carbon", rep)].append(spread(carbon[k], w[k]) / whole[0])
                left[("scarce water", rep)].append(spread(scarce[k], w[k]) / whole[1])
        for (o, rep), v in left.items():
            assert np.mean(v) == pytest.approx(ours[(o, "silent", rep)].iloc[i], abs=0.04), (i, o, rep)


@pytest.mark.parametrize("awkward", [{"link": -0.8}, {"size": np.array([0.3, 1.0, 1.0, 1.6])}, "flat"])
def test_totals_beat_ratios_under_awkward_ranges(awkward):
    s, power = made_up(4)
    r = R.ranges()
    r = {k: (lo, None, hi) for k, (lo, _, hi) in r.items()} if awkward == "flat" else r | awkward
    m = R.average(R.share_left(s, power, r, truths=120, samples=500), s)
    for o in ("carbon", "scarce water"):
        assert m[(o, "silent", "nothing")] == pytest.approx(1.0) and m[(o, "silent", "ratios")] > m[(o, "silent", "both totals")] + 0.1


def test_the_triangle_and_its_inverse_agree():
    u = np.linspace(0.001, 0.999, 50)
    for r in R.ranges().values():
        assert np.allclose(R._cdf(R._ppf(u, r), r), u)


def test_company_totals_tell_all_when_a_companys_sites_are_the_same():
    s, power = made_up(30)
    groups = {"country": pd.Series("x", index=s.index), "company": s["operator"]}
    same, half, none = (R.totals_only(s, power, R.ranges(), groups, draws=300, alike=d)["company"] for d in (1.0, 0.5, 0.0))
    assert same == pytest.approx(0, abs=1e-9) and same < half < none


def test_contracts_matter_when_they_count_and_nobody_reports_them():
    none = R.if_contracts_count(R.ranges(), (0.0, 1e-9), error=0.0, truths=100, samples=400)
    assert np.allclose(none.sub(none["contracts left out"], axis=0), 0, atol=1e-6)
    t = R.if_contracts_count(R.ranges(), (0.0, 0.6), error=0.0, truths=200, samples=600)
    assert np.allclose(t.loc["both totals", ["contracts left out", "contracts count, share reported"]], 0, atol=1e-9)
    assert t.loc["both totals", "contracts count, share not reported"] > 0.4
    assert np.allclose(t.loc["nothing", ["contracts left out", "contracts count, share not reported"]], 1)


def test_every_law_has_a_source_and_a_known_report(tmp_path):
    t = R.load_laws()
    assert t["source_url"].str.len().gt(0).all() and t["rule"].is_unique
    for column, wrong in (("reports", "everything"), ("asks_contract_share", "perhaps"), ("limit_basis", "feet")):
        bad = t.copy()
        bad.loc[0, column] = wrong
        bad.to_csv(tmp_path / "laws.csv", index=False)
        with pytest.raises(ValueError):
            R.load_laws(tmp_path / "laws.csv")


def test_a_lower_limit_never_reveals_less(left):
    s, power, t = left
    rules = pd.DataFrame({"rule": ["low", "high"], "limit_mw": [1, 25], "reports": "both totals", "below_limit": "nothing", "public_sees": "nothing"})
    out = R.laws(s, power, R.ranges(), t, rules, default_reading=1).set_index("rule")
    assert (out.loc["low", ["carbon", "onsite", "scarce", "scarce_grid_settled"]] >= out.loc["high", ["carbon", "onsite", "scarce", "scarce_grid_settled"]]).all()


def test_a_limit_on_the_whole_buildings_power_catches_smaller_sites(left):
    s, power, t = left
    rules = pd.DataFrame({"rule": ["IT", "total"], "limit_mw": 20, "limit_basis": ["IT", "total"], "reports": "both totals", "below_limit": "nothing", "public_sees": "nothing"})
    n = R.laws(s, power, R.ranges(), t, rules, default_reading=1).set_index("rule")["sites"]
    assert n["IT"] == (s["mw"] >= 20).sum() and n["total"] == (s["mw"] >= 12.5).sum() > n["IT"]


def test_the_pue_adds_little_once_the_electricity_is_known(left):
    s, _, t = left
    m = R.average(t, s)
    assert 0 < m[("on-site water", "silent", "electricity")] - m[("on-site water", "silent", "electricity and PUE")] < 0.05
    assert m[("carbon", "silent", "electricity and PUE")] == pytest.approx(m[("carbon", "silent", "electricity")], abs=0.02)


def test_two_returns_side_by_side(left):
    """What two offices hold together is never less than what either holds, and a site below the limit still counts with its water."""
    s, power, t = left
    mine = R.load_laws().set_index("rule").loc[["India's electricity statistics (Central Electricity Authority, Format 21)", "India's environmental statement (Environment Rules 1986, Form V)",
                                                "India, both returns side by side"]].reset_index().assign(limit_mw=[20, 0, 20])
    out = R.laws(s, power, R.ranges(), t, mine, default_reading=1)[["carbon", "onsite", "scarce"]]
    assert (out.iloc[2] >= out.iloc[:2].max() - 0.01).all() and 0 < (s["total_mw"] >= 20).sum() < len(s)


def test_the_central_table_and_the_laws_weight_the_sites_alike(left):
    """A law under which every site reports both totals removes exactly what the central table says both totals remove."""
    s, power, t = left
    law = pd.DataFrame([{"rule": "all", "limit_mw": 0, "reports": "both totals", "below_limit": "nothing", "public_sees": "nothing"}])
    row, m = R.laws(s, power, R.ranges(), t, law).iloc[0], R.average(t, s)
    for col, outcome in (("carbon", "carbon"), ("onsite", "on-site water"), ("scarce", "scarce water")):
        assert row[col] == pytest.approx(1 - m[(outcome, "silent", "both totals")])


def test_the_example_site(left):
    """The worked example: its range shrinks as in the test, and perfect reports with the grid side settled leave nothing."""
    s, power, t = left
    e = R.one_site(s, power, R.ranges(), t, min_mw=0.0, error=0.0, samples=60_000).set_index("it reports")
    share = e.filter(like="range left")
    assert (share.loc["nothing"] == 1.0).all() and share.loc["both totals, and the whole grid side"].max() < 1e-6
    assert (share.loc["both totals"] <= share.loc["ratios"] + 0.02).all() and share.loc["electricity and PUE", "carbon, kt, range left"] <= 1.0
    one = t.loc[e["site"].iloc[0]]
    assert abs(share.loc["ratios", "carbon, kt, range left"] - one[("carbon", "silent", "ratios")]) < 0.12       # one true site, not the mean of many
