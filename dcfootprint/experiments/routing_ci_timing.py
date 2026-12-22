"""Test carbon-price timing on frozen Round 7 accounts without modifying their artifacts."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from dcfootprint.io.facilities import _repo_root
from dcfootprint.routing import lyapunov
from dcfootprint.settings import config_path, params

ROOT = _repo_root()
RESULTS = ROOT / "dcfootprint" / "results" / "round7_fixes"
FORECASTS = ROOT / "runs" / "forecast_benchmark_2026-09-28" / "forecasts"
WORKBOOK = ROOT / params()["routing"]["aware_intermediate_path"]
ACTUAL = "ci_gco2_per_kwh"
# Neutral warm start: no cross-grid carbon preference until the source month is eligible.
WARM_START = 500.0


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def zone_month(account):
    return account[["zone_id", "month", ACTUAL]].drop_duplicates().sort_values(["zone_id", "month"])


def india_benchmark(path, zones, transfer=False):
    """Fixed 2023-12 origin. For the direct proxy, do not use the archived target values."""
    columns = ["region", "window", "origin", "timestamp", "zone_id", "mean"]
    if transfer:
        columns.append("actual")
    f = pd.read_csv(path, usecols=columns)
    f = f.loc[(f["region"] == "India") & (f["window"] == "rolling")
              & (f["origin"] == "2023-12-01")].copy()
    dates = pd.to_datetime(f["timestamp"])
    f = f.loc[dates.dt.year == 2024].copy()
    f["month"] = dates.loc[f.index].dt.month
    key = zones.drop(columns=ACTUAL) if not transfer else zones.copy()
    key["key"] = key["zone_id"].str.casefold()
    f["key"] = f["zone_id"].str.split("|").str[-1].str.casefold()
    f = f.drop(columns="zone_id")
    m = key.merge(f, on=["key", "month"], how="left",
                  validate="one_to_one")
    available = np.isfinite(m["mean"]) & (m["mean"] >= 0)
    if transfer:
        available &= np.isfinite(m["actual"]) & (m["actual"] > 0)
        m["ci_hat"] = (m[ACTUAL] * m["mean"] / m["actual"].where(available)).where(available)
    else:
        m["ci_hat"] = m["mean"].where(available)
    m["source"] = ("archived_generation_error_transfer" if transfer else "archived_generation_forecast")
    m.loc[~available, "source"] = "missing"
    return m[["zone_id", "month", "ci_hat", "source", "origin"]]


def lagged(zones, lag):
    """Use a strictly earlier month from the accounting dataset. Vintage is not known."""
    assert lag >= 1
    old = zones.rename(columns={"month": "source_month", ACTUAL: "ci_hat"})
    old = old.assign(month=old["source_month"] + lag)
    m = zones[["zone_id", "month"]].merge(old, on=["zone_id", "month"], how="left", validate="one_to_one")
    m["source"] = np.where(m["ci_hat"].notna(), "earlier_month_final_vintage", "uniform_warm_start")
    m["ci_hat"] = m["ci_hat"].fillna(WARM_START)
    assert (m["source_month"].dropna() < m.loc[m["source_month"].notna(), "month"]).all()
    return m


def variants(region, zones):
    lag3 = lagged(zones, 3)
    yield "lag3_charged", lag3
    yield "lag6_charged", lagged(zones, 6)
    yield "uniform_ci", zones[["zone_id", "month"]].assign(ci_hat=WARM_START, source="uniform")
    yield "perfect_ci", zones.rename(columns={ACTUAL: "ci_hat"}).assign(source="realized_charged_ci")
    if region == "india":
        for model in ("seasonal_naive", "sarima_dcf"):
            path = FORECASTS / model / "carbon.csv"
            for transfer in (False, True):
                pred = india_benchmark(path, zones, transfer=transfer)
                # Use the same fallback on both sides of the comparison.
                missing = pred["ci_hat"].isna()
                fallback = lag3.set_index(["zone_id", "month"])
                lookup = pd.MultiIndex.from_frame(pred.loc[missing, ["zone_id", "month"]])
                pred.loc[missing, "ci_hat"] = fallback.reindex(lookup)["ci_hat"].to_numpy()
                pred.loc[missing, "source"] = fallback.reindex(lookup)["source"].to_numpy()
                pred.loc[missing, "source_month"] = fallback.reindex(lookup)["source_month"].to_numpy()
                yield f"{model}_{'transfer' if transfer else 'direct'}", pred


def rows_for_region(region, seeds):
    account = pd.read_parquet(RESULTS / region / f"account_{region}.parquet")
    zones = zone_month(account)
    assert not zones.duplicated(["zone_id", "month"]).any()
    # A change to target-month actuals must not change the direct generation forecasts.
    if region == "india":
        for model in ("seasonal_naive", "sarima_dcf"):
            path = FORECASTS / model / "carbon.csv"
            pd.testing.assert_frame_equal(india_benchmark(path, zones),
                                          india_benchmark(path, zones.assign(**{ACTUAL: zones[ACTUAL] * 2})))
    output, signal = [], []
    for scenario, price in variants(region, zones):
        signal.append(price.assign(region=region, scenario=scenario))
        a = account.merge(price[["zone_id", "month", "ci_hat"]], on=["zone_id", "month"],
                          how="left", validate="many_to_one")
        assert a["ci_hat"].notna().all()
        for legal in (True, False):
            p = lyapunov.prepare(a, legal=legal)
            for seed in range(seeds):
                for policy in (("static", "status_quo", "greedy", "lyapunov") if scenario == "perfect_ci"
                               else ("greedy", "lyapunov")):
                    r = lyapunov.simulate(p, policy, seed=seed)
                    del r["_qpeak_by_basin"]
                    if not all(np.isfinite(v) for k, v in r.items() if k != "policy"):
                        raise ValueError(f"nonfinite result: {region}, {scenario}, {policy}")
                    output.append(dict(region=region, scenario=scenario, legal=legal, seed=seed, **r))
    return output, signal


def summarize(rows):
    keys = ["region", "legal", "seed"]
    for baseline in ("static", "status_quo"):
        ref = rows.loc[rows["policy"] == baseline].set_index(keys)
        for col in ("carbon_tco2", "scarcity_m3eq"):
            base = ref[col].reindex(pd.MultiIndex.from_frame(rows[keys])).to_numpy()
            rows[f"{col}_change_pct_vs_{baseline}"] = 100.0 * (rows[col] / base - 1)
    return rows.groupby(["region", "scenario", "legal", "policy"], as_index=False).mean(numeric_only=True).drop(columns="seed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seeds", type=int, default=params()["routing"]["seeds"])
    args = parser.parse_args()
    out = args.out.resolve()
    if out == RESULTS or RESULTS in out.parents or out.exists():
        parser.error("--out must be a new directory outside the Round 7 snapshot")
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    inputs = [WORKBOOK, config_path(), *[RESULTS / r / f"account_{r}.parquet" for r in ("india", "us")],
              *[FORECASTS / m / "carbon.csv" for m in ("seasonal_naive", "sarima_dcf")]]
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in inputs}
    raw_rows, signals = [], []
    for region in ("india", "us"):
        r, s = rows_for_region(region, args.seeds)
        raw_rows.extend(r)
        signals.extend(s)
    rows = pd.DataFrame(raw_rows)
    summary = summarize(rows)
    assert all(hashes[str(p.relative_to(ROOT))] == digest(p) for p in inputs)
    out.mkdir(parents=True)
    rows.to_csv(out / "routing_by_seed.csv", index=False)
    summary.to_csv(out / "summary.csv", index=False)
    pd.concat(signals, ignore_index=True).to_csv(out / "carbon_signals.csv", index=False)
    (out / "manifest.json").write_text(json.dumps({
        "inputs_sha256": hashes, "script_sha256": digest(Path(__file__)),
        "routing_code_sha256": digest(Path(lyapunov.__file__)),
        "python": platform.python_version(),
        "packages": {p: version(p) for p in ("pandas", "numpy", "scipy", "pandera", "pyarrow")},
        "seeds": list(range(args.seeds)), "warm_start_g_per_kwh": WARM_START,
        "water_budget": "AWARE 2.0 v1.0.0, DOI 10.5281/zenodo.15133241",
        "scope": "retrospective carbon-signal timing sensitivity; not point-in-time data or a live scheduler",
    }, indent=2) + "\n")
    print(summary.query("legal and policy == 'lyapunov'").to_string(index=False))


if __name__ == "__main__":
    main()
