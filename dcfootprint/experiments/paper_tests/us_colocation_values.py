"""The US sites with the values that the national report gives for midsize and colocation data centres (Shehabi et al. 2024, Figure 4.5): a PUE of 1.68 and
0.67 L per kWh of IT energy, instead of 1.60 and 0.53 (Section 4.5). Prints both accounts, what the reports leave, and what the combined rule and carbon
alone change on average over the 600 versions of Table 6.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/us_colocation_values.py
About two minutes.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import numpy as np
import paper_tables as P
from dcfootprint import reporting as R
from dcfootprint import shifting as M

# 0.54 = 0.67 L per kWh over the 1.23 that the cooling-tower curve gives on average at the 204 sites (0.43 = 0.53 over 1.23)
COLOCATION = {"energy.pue.by_facility_type.colocation.default": 1.68, "region_config.US.tower_share": 0.54}


def results(changes: dict) -> dict:
    a = P.account_under({**changes, **P.NO_REPORTS}, "US")
    sites, power = R.site_table(a)
    left = R.average(R.share_left(sites, power, R.ranges(region="US")), sites)
    fleet = M.fleet(a)
    own, saved = M.own_sites(fleet), {"combined rule": [], "carbon alone": []}
    for real, _ in M.possible([fleet], "US"):
        for name, weights in (("combined rule", {}), ("carbon alone", {"water": 0.0})):
            saved[name].append(M.saved(real, M.fill(M.cost(real, **weights), real["computing"], fleet["limit"], P.MOVABLE[0], own))[M.SAVED[0]])
    scarce = a["water_scarcity_onsite_l_eq"].sum() + a["water_scarcity_grid_l_eq"].sum()
    return {"electricity, TWh": a["e_grid_mwh"].sum() / 1e6, "carbon emissions, million t": a["carbon_tco2"].sum() / 1e6, "scarce water, million m3-eq": scarce / 1e9,
            "power plants' share of it, %": 100 * a["water_scarcity_grid_l_eq"].sum() / scarce,
            **{f"{o} left after {k}, %": 100 * left[(o, "silent", k)] for o in ("carbon", "scarce water") for k in ("ratios", "both totals")},
            **{f"{k}, change in scarce water, %": -np.mean(v) for k, v in saved.items()}}


if __name__ == "__main__":
    paper, report = results({}), results(COLOCATION)
    for k in paper:
        print(f"{k:45s} {paper[k]:9.2f} {report[k]:9.2f}")
