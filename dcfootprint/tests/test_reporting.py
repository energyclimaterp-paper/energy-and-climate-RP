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
    t = R.right_sites(s, power, R.ranges(), top=5, draws=300, default_reading=1, grid_settled=True)
    assert t.loc["both totals", "right_sites"] == 1.0 and t.loc["both totals", "right_state_first"] == 1.0
    assert t.loc["nothing", "right_sites"] < 1.0


def test_totals_shared_out_beat_nothing_only_with_detail():
    s, power = made_up(30)
    t = R.totals_only(s, power, R.ranges(), {"country": pd.Series("x", index=s.index), "company": s["operator"]}, draws=300)
    assert t["each site"] == 0 and t["company"] <= t["nothing"] + 0.02


def test_size_limits_fall_as_the_limit_rises():
    s, _ = made_up(30)
    t = R.size_limits(s)
    assert (t[["share_of_sites", "power", "carbon", "scarce"]].diff().dropna() <= 1e-12).all().all()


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
    for column, wrong in (("reports", "everything"), ("asks_contract_share", "perhaps")):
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


def test_the_central_table_and_the_laws_weight_the_sites_alike(left):
    """A law under which every site reports both totals removes exactly what the central table says both totals remove."""
    s, power, t = left
    law = pd.DataFrame([{"rule": "all", "limit_mw": 0, "reports": "both totals", "below_limit": "nothing", "public_sees": "nothing"}])
    row, m = R.laws(s, power, R.ranges(), t, law).iloc[0], R.average(t, s)
    for col, outcome in (("carbon", "carbon"), ("onsite", "on-site water"), ("scarce", "scarce water")):
        assert row[col] == pytest.approx(1 - m[(outcome, "silent", "both totals")])
