"""Cross fixed-origin forecast timing with PR #4's utilization and flexibility assumptions."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from routing_ci_timing import FORECASTS, RESULTS, WORKBOOK, india_benchmark, zone_month

from dcfootprint.routing import lyapunov
from dcfootprint.settings import config_path, params
from dcfootprint.uncertainty.routing_mc import scale_account


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    a = RESULTS / "india" / "account_india.parquet"
    original = pd.read_parquet(a)
    zones = zone_month(original)
    c = params()
    u0 = c["energy"]["utilisation"]["by_facility_type"]["colocation"]["default"]
    f0 = c["routing"]["flexible_share"]
    settings = [(u, f) for u in (u0, .21) for f in (f0, .10)]
    models = {m: FORECASTS / m / "carbon.csv" for m in ("seasonal_naive", "sarima_dcf")}
    files = [a, WORKBOOK, config_path(), *models.values(), Path(__file__), Path(lyapunov.__file__),
             Path(__file__).with_name("routing_ci_timing.py")]
    checks = {p: sha(p) for p in files}
    records = []
    for u, f in settings:
        account = scale_account(original, {f"util_{t}": u / u0 for t in ("colocation", "hyperscale")})
        for model, file in models.items():
            for transfer in (False, True):
                prices = india_benchmark(file, zones, transfer)
                run = account.merge(prices[["zone_id", "month", "ci_hat"]], on=["zone_id", "month"],
                                    how="left", validate="many_to_one")
                assert len(prices) == 108 and np.isfinite(run["ci_hat"]).all()
                p = lyapunov.prepare(run, legal=True, overrides={"flexible_share": f})
                for seed in range(10):
                    for policy in ("static", "greedy", "lyapunov"):
                        scores = lyapunov.simulate(p, policy, seed=seed)
                        del scores["_qpeak_by_basin"]
                        assert all(np.isfinite(value) for key, value in scores.items() if key != "policy")
                        records.append(dict(utilization=u, flexible_share=f, model=model,
                                            timing="target_month_transfer" if transfer else "direct",
                                            seed=seed, **scores))
    assert checks == {p: sha(p) for p in files}
    r = pd.DataFrame(records)
    keys = ["utilization", "flexible_share", "seed"]
    base = r[r.policy == "static"]
    metrics = ["carbon_tco2", "scarcity_m3eq", "peak_basin_queue_m3", "unserved_mwh"]
    assert (base.groupby(keys)[metrics].nunique() == 1).all().all()
    baselines = base.drop_duplicates(keys)[keys + metrics].rename(columns={m: m + "_static" for m in metrics})
    r = r.merge(baselines, on=keys, how="left", validate="many_to_one")
    for metric in metrics[:3]:
        r[metric + "_change_pct"] = 100 * (r[metric] / r[metric + "_static"] - 1)
    r["carbon_decrease"] = r["carbon_tco2_change_pct"] < 0
    r["water_decrease"] = r["scarcity_m3eq_change_pct"] < 0
    keys = ["utilization", "flexible_share", "model", "timing", "policy"]
    s = r.groupby(keys, as_index=False).agg(
        carbon_change_pct=("carbon_tco2_change_pct", "mean"),
        water_change_pct=("scarcity_m3eq_change_pct", "mean"),
        carbon_decrease_seeds=("carbon_decrease", "sum"),
        water_decrease_seeds=("water_decrease", "sum"),
        max_unserved_mwh=("unserved_mwh", "max"),
        mean_peak_basin_queue_m3=("peak_basin_queue_m3", "mean"))
    args.out.mkdir(parents=True, exist_ok=False)
    r.to_csv(args.out / "by_seed.csv", index=False)
    s.to_csv(args.out / "summary.csv", index=False)
    (args.out / "manifest.json").write_text(json.dumps({
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "input_and_code_sha256": {str(p.relative_to(RESULTS.parents[2])): v for p, v in checks.items()},
        "seeds": list(range(10)), "legal": True,
        "scope": "frozen Round 7 India account, retrospective; not point-in-time",
    }, indent=2) + "\n")
    print(s[s.policy == "lyapunov"].round(4).to_string(index=False))

if __name__ == "__main__":
    main()
