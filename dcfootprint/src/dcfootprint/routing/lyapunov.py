"""L6 / Q3 — Lyapunov drift-plus-penalty load allocation (a controller, NOT RL).

Each month we place the shiftable fraction of compute across existing facilities to
minimise carbon + scarcity-weighted water, while a per-basin water queue
    D_b(t+1) = ( D_b(t) + W_b(t) - R_hat_b(t) )^+
keeps any basin from being drawn beyond its budget. W_b = A_basin^T (x * u_onsite) is the
EXACT basin load through the incidence matrix (geo/incidence.py, architecture L4 core);
queues track scope-1 water only, since scope-2 is drawn at power-plant basins.
R_hat_b = alpha * max(AWARE AMD, 0) * area: water left after human use and environmental
flows (project/recharge.basin_budgets), decoupled from datacenter use.

Policies
  status_quo   no movement: each facility serves its own share of the pool (the do-nothing baseline)
  static       proportional to headroom (the floor)
  greedy       per-month LP on forecast costs, no queue memory
  lyapunov     greedy + queue price D_b/R_bar_b on scope-1 water (drift-plus-penalty)
  lyapunov_pf  lyapunov with perfect foresight of carbon intensity (value of the forecast)
  oracle       OFFLINE full-horizon LP with perfect foresight of CI, demand and recharge,
               constrained to per-basin queue peaks no worse than lyapunov's -> the best
               achievable penalty at the same water-sustainability level (a lower bound;
               there are no integer decisions, so the LP optimum is the MILP optimum)
Controllers see the one-step CI forecast from project/hierarchy.py (method chosen on
2022-2023 backtests); realised footprints use the true CI.

Legal hard limits (policy/gap.region_effects) apply when legal=True: ZLD mandates cut
scope-1 water, renewable-share mandates cut carbon, bans stop added load.

This is a STYLISED environment (synthetic seasonal demand, an assumed flexible share,
budgets from AWARE AMD); results are conditional on R_hat (v2 L6).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog

from dcfootprint.account.energy import month_hours
from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params as _cfg_params


def _params() -> dict:
    return _cfg_params()["routing"]


EMBER_CI_SOURCES = ("ember_state", "ember_national_fill", "ember_national")


def _ci_forecast(account: pd.DataFrame) -> np.ndarray:
    """One-step CI forecast per row, on the SAME basis as the realised CI the account charges.

    This reproduces the archived experiment, not a causal forecast backtest.
    The forecast comes from the L3 pre-registered method (project/hierarchy.py: chosen on
    2022-2023 one-step backtests over the datacenter states; cached), which forecasts Ember
    state GENERATION intensity. Where the account charges another basis (India consumption CI
    from Electricity Maps, ci_source 'em_consumption'), handing the controller the generation
    forecast makes it plan on a different signal from the one it is scored on (e.g. Karnataka
    ~400 g/kWh generation vs 543 consumption in 2024). There the forecast's RELATIVE error is
    carried onto the charged basis:
        ci_hat = ci_charged * ci_hat_generation / ci_generation_realised
    This uses current-month realized CI on both bases. It is a retrospective error-transfer
    scenario, not information a scheduler could have before that month.
    US eGRID subregions (ci_source 'egrid_eia', io/us_grid.py) have no Ember series: their
    forecast is the same subregion-month CI one year earlier (seasonal naive on that basis).
    Zones no forecast covers fall back to the charged CI (perfect foresight).
    """
    from dcfootprint.io import ember
    from dcfootprint.project.hierarchy import chosen_onestep_ci
    if "ci_hat" in account.columns:                        # supplied by the caller (e.g. forecast_value)
        return account["ci_hat"].to_numpy(float)
    P = _cfg_params()
    region = str(account["region"].iloc[0])
    year = int(P["region_config"][region]["account_year"])
    if (account["ci_source"].astype(str) == "egrid_eia").all():
        from dcfootprint.io import us_grid
        sn = us_grid.seasonal_naive_ci(year)
        hat = account[["zone_id", "month"]].reset_index(drop=True).merge(sn, on=["zone_id", "month"], how="left")["ci_hat"]
        return hat.fillna(account["ci_gco2_per_kwh"].reset_index(drop=True)).to_numpy(float)
    zone = P["grid"]["zone"]
    zones = tuple(sorted(account["zone_id"].astype(str).unique()))
    ci, _, _ = chosen_onestep_ci(zones, year, zone, region)
    keys = account[["zone_id", "month"]].reset_index(drop=True)
    charged = account["ci_gco2_per_kwh"].to_numpy(float)
    hat = keys.merge(ci[["zone_id", "month", "ci_hat"]], on=["zone_id", "month"], how="left")["ci_hat"].to_numpy(float)
    other_basis = ~account["ci_source"].astype(str).isin(EMBER_CI_SOURCES).to_numpy()
    if other_basis.any():
        gen = ember.zone_month_ci(ember.load_raw(region), year, zone)
        gen_true = keys.merge(gen[["zone_id", "month", "ci_gco2_per_kwh"]], on=["zone_id", "month"],
                              how="left")["ci_gco2_per_kwh"].to_numpy(float)
        ok = other_basis & np.isfinite(hat) & np.isfinite(gen_true) & (gen_true > 0)
        hat = np.where(ok, charged * hat / np.where(gen_true > 0, gen_true, 1.0), np.where(other_basis, np.nan, hat))
    return np.where(np.isfinite(hat), hat, charged)


def prepare(account: pd.DataFrame, legal: bool = True, budget_alpha: float | None = None,
            A_basin: pd.DataFrame | None = None, overrides: dict | None = None) -> dict:
    """Facility x month arrays (facilities sorted by id) + incidence + budgets. `A_basin` is the
    L4 facility x basin incidence from the pipeline (built here from the account if omitted).
    `overrides` replaces routing.* parameters for this problem only (e.g. {"flexible_share": 0.2}); they
    travel with the problem as P["rp_overrides"], and every routine reads config + those overrides (_rp)."""
    from dcfootprint.geo.incidence import build_incidence
    from dcfootprint.policy.gap import region_effects
    from dcfootprint.project.recharge import basin_budgets
    rp = {**_params(), **(overrides or {})}
    re_credit = float(_cfg_params()["grid"].get("re_supply_carbon_credit", 1.0))
    a = account.sort_values(["facility_id", "month"]).reset_index(drop=True).copy()
    if a.empty:
        raise ValueError("routing needs at least one facility")
    expected = set(range(1, 13))
    if (a.duplicated(["facility_id", "month"]).any()
            or not a.groupby("facility_id")["month"].agg(set).map(lambda m: m == expected).all()):
        raise ValueError("routing needs exactly one row per facility for each of months 1-12")
    location = a[["zone_id", "basin_id"]]
    if (location.isna().any().any()
            or (a.groupby("facility_id")[list(location)].nunique() != 1).any().any()):
        raise ValueError("routing requires a fixed grid zone and basin for each facility")
    a["ci_hat"] = _ci_forecast(a)
    if (not np.isfinite(a[["ci_gco2_per_kwh", "ci_hat", "e_it_mwh"]].to_numpy(float)).all()
            or (a[["ci_gco2_per_kwh", "ci_hat"]] < 0).any().any() or (a["e_it_mwh"] <= 0).any()):
        raise ValueError("routing requires finite nonnegative CI and finite positive IT energy")
    if (a.groupby(["zone_id", "month"])[["ci_gco2_per_kwh", "ci_hat"]].nunique() > 1).any().any():
        raise ValueError("routing requires one realized and one forecast CI per grid zone and month")
    a["u_carbon"] = a["carbon_tco2"] / a["e_it_mwh"]                        # tCO2 / MWh-IT
    realized = a["ci_gco2_per_kwh"].to_numpy(float)
    # Preserve the existing coefficient for positive-CI rows. A zero-carbon month
    # still has a nonzero grid-MWh/IT-MWh conversion for pricing its forecast.
    a["k_carbon"] = np.divide(
        a["u_carbon"].to_numpy(float), realized,
        out=(a["e_grid_mwh"] / a["e_it_mwh"] / 1000).to_numpy(float, copy=True),
        where=realized > 0,
    )
    a["u_carbon_hat"] = a["k_carbon"] * a["ci_hat"]
    a["u_onsite"] = a["water_onsite_l"] / a["e_it_mwh"]                     # L / MWh-IT (scope-1)
    a["u_s1"] = a["water_scarcity_onsite_l_eq"] / a["e_it_mwh"]
    a["u_s2"] = a["water_scarcity_grid_l_eq"] / a["e_it_mwh"]
    a["banned"] = False
    if legal:
        for st in a["state"].dropna().unique():
            eff = region_effects(st)
            m = a["state"] == st
            if "zld_mandate" in eff:
                a.loc[m, ["u_onsite", "u_s1"]] *= (1 - eff["zld_mandate"])
            if "re_share_min" in eff:                    # credited share: grid.re_supply_carbon_credit
                a.loc[m, ["u_carbon", "u_carbon_hat", "k_carbon"]] *= (1 - eff["re_share_min"] * re_credit)
            if "ban_new_above_mw" in eff:
                a.loc[m & (a["capacity_mw"] >= eff["ban_new_above_mw"]), "banned"] = True
    a["u_scarcity"] = a["u_s1"] + a["u_s2"]
    hrs = month_hours(int(pd.to_datetime(a["date"]).dt.year.mode()[0])).set_index("month")["hours"]
    a["max_e_it"] = a["capacity_mw"] * float(rp["max_util"]) * a["month"].map(hrs)

    fac = a.drop_duplicates("facility_id")[["facility_id", "basin_id", "state"]].assign(zone_id=lambda d: d["state"])
    if A_basin is None:
        _, A_basin = build_incidence(fac)
    A_basin = A_basin.reindex(sorted(fac["facility_id"])).fillna(0)
    A_basin = A_basin.loc[:, A_basin.sum(axis=0) > 0]                  # basins that hold an account facility
    if not (A_basin.isin([0, 1]).all().all() and (A_basin.sum(axis=1) == 1).all()):
        raise ValueError("every facility must sit in exactly one basin")
    F, B = A_basin.shape

    def mat(col):                                   # F x 12
        return a.pivot(index="facility_id", columns="month", values=col).reindex(A_basin.index).values

    arr = {c: mat(c) for c in ["e_it_mwh", "max_e_it", "u_carbon", "u_carbon_hat", "u_onsite", "u_scarcity",
                               "k_carbon"]}
    zones = sorted(a["zone_id"].unique())
    zci = lambda col: (a.groupby(["zone_id", "month"])[col].first().unstack().reindex(zones).values)
    ci_true, ci_hat = zci("ci_gco2_per_kwh"), zci("ci_hat")                 # zone x 12
    zone_idx = a.groupby("facility_id")["zone_id"].first().reindex(A_basin.index).map(zones.index).values
    arr["banned"] = a.groupby("facility_id")["banned"].first().reindex(A_basin.index).values
    # If a realized footprint is identically zero, use a neutral positive scale.
    c_mean = arr["u_carbon"].mean() or 1.0
    s_mean = arr["u_scarcity"].mean() or 1.0
    w_mean = max(arr["u_onsite"].mean(), 1e-12)
    lam = float(rp["lambda"])
    arr["cost_true"] = arr["u_carbon"] / c_mean + lam * arr["u_scarcity"] / s_mean
    arr["cost_hat"] = arr["u_carbon_hat"] / c_mean + lam * arr["u_scarcity"] / s_mean
    arr["w_norm"] = arr["u_onsite"] / w_mean

    alpha = float(rp["budget_alpha"]) if budget_alpha is None else budget_alpha
    bud = basin_budgets(A_basin.columns, alpha)
    R = bud.pivot(index="basin_id", columns="month", values="budget_l").reindex(A_basin.columns).values   # B x 12
    if R.shape != (B, 12) or not np.isfinite(R).all():
        raise ValueError("routing needs a finite AWARE water budget for every occupied basin and month")
    fixed_w = A_basin.values.T @ ((1 - float(rp["flexible_share"])) * arr["e_it_mwh"] * arr["u_onsite"])
    # queue price scale = the basin's mean monthly DC scope-1 draw: a backlog of one month of the
    # basin's own datacenter use costs ~1 (same order as the normalised carbon+scarcity cost).
    # This scales the CONTROLLER only; the budget R itself stays independent of DC use.
    w_bar = A_basin.values.T @ (arr["e_it_mwh"] * arr["u_onsite"])
    R_bar = np.maximum(w_bar.mean(axis=1), 1e-9)
    Dfix, fixed_peak = np.zeros(B), np.zeros(B)                        # overdraft no router can remove
    for t in range(12):
        Dfix = np.maximum(Dfix + fixed_w[:, t] - R[:, t], 0.0)
        fixed_peak = np.maximum(fixed_peak, Dfix)
    return {"a": a, "A": A_basin, "arr": arr, "R": R, "R_bar": R_bar, "F": F, "B": B,
            "zones": zones, "zone_idx": zone_idx, "ci_true": ci_true, "ci_hat": ci_hat,
            "norms": (c_mean, s_mean, w_mean), "rp_overrides": dict(overrides or {}),
            "fixed_only_peak_queue_m3": float(fixed_peak.max() / 1000.0),
            "budgets": bud, "fixed_w": fixed_w, "alpha": alpha,
            "n_unstabilisable": int((fixed_w.sum(axis=1) > R.sum(axis=1)).sum()),
            "overdraft_basin_months": int((R <= 0).sum())}


def _rp(P: dict) -> dict:
    """The routing parameters of problem P: config routing.* with P's overrides on top."""
    return {**_params(), **P.get("rp_overrides", {})}


def _lp_month(cost, head, pool):
    pool_eff = min(pool, head.sum())
    if pool_eff <= 0:
        return np.zeros_like(head)
    res = linprog(c=cost, A_eq=np.ones((1, len(cost))), b_eq=[pool_eff],
                  bounds=list(zip(np.zeros_like(head), head)), method="highs")
    return res.x if res.success else pool_eff * head / head.sum()


def _pools(P: dict, seed: int, noise: float, flex: float) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return flex * P["arr"]["e_it_mwh"].sum(axis=0) * np.maximum(1 + noise * rng.standard_normal(12), 0)


def _agents(P: dict, perfect_foresight: bool):
    from dcfootprint.routing.agents import BasinAgent, FacilityAgent, GridAgent
    arr, A = P["arr"], P["A"]
    grids = [GridAgent(z, (P["ci_true"] if perfect_foresight else P["ci_hat"])[i]) for i, z in enumerate(P["zones"])]
    basins = [BasinAgent(int(b), P["R"][j], float(P["R_bar"][j])) for j, b in enumerate(A.columns)]
    bidx = A.values.argmax(axis=1)                                   # each facility sits in one basin
    facs = [FacilityAgent(fid, int(P["zone_idx"][i]), int(bidx[i]), arr["k_carbon"][i], arr["u_scarcity"][i],
                          arr["u_onsite"][i], bool(arr["banned"][i])) for i, fid in enumerate(A.index)]
    return grids, basins, facs


def simulate(P: dict, policy: str, seed: int = 0, V: float | None = None, solver: str | None = None) -> dict:
    rp, arr, A = _rp(P), P["arr"], P["A"].values
    V = float(rp["V"]) if V is None else V
    solver = rp.get("solver", "price_decomposition") if solver is None else solver
    if solver == "price_decomposition" and policy not in ("static", "status_quo"):
        return _simulate_agents(P, policy, seed, V)
    flex = float(rp["flexible_share"])
    pools = _pools(P, seed, float(rp["demand_noise"]), flex)
    D = np.zeros(P["B"])
    X = np.zeros((P["F"], 12))
    Dhist = np.zeros((P["B"], 12))
    for t in range(12):
        fixed = (1 - flex) * arr["e_it_mwh"][:, t]
        head = np.maximum(arr["max_e_it"][:, t] - fixed, 0.0)
        head[arr["banned"]] = 0.0
        if policy == "static":
            room = head.sum()
            add = min(pools[t], room) * head / room if room > 0 else np.zeros_like(head)
        elif policy == "status_quo":                                         # load stays where it is
            own = flex * arr["e_it_mwh"][:, t]
            add = np.minimum(pools[t] * own / own.sum(), head)
        else:
            cost = V * (arr["cost_true"][:, t] if policy == "lyapunov_pf" else arr["cost_hat"][:, t])
            if policy in ("lyapunov", "lyapunov_pf"):
                q = D / P["R_bar"]                                           # backlog in months of basin DC draw
                cost = cost + (A @ q) * arr["w_norm"][:, t]
            add = _lp_month(cost, head, pools[t])
        X[:, t] = fixed + add
        W_b = A.T @ (X[:, t] * arr["u_onsite"][:, t])                         # exact basin load
        D = np.maximum(D + W_b - P["R"][:, t], 0.0)
        Dhist[:, t] = D
    return _score(P, policy, X, Dhist, pools)


def _simulate_agents(P: dict, policy: str, seed: int, V: float) -> dict:
    """Same controller as simulate(), solved by price decomposition (routing/agents.py)."""
    from dcfootprint.routing.agents import run_month
    rp, arr, A = _rp(P), P["arr"], P["A"].values
    flex, lam = float(rp["flexible_share"]), float(rp["lambda"])
    pools = _pools(P, seed, float(rp["demand_noise"]), flex)
    grids, basins, facs = _agents(P, perfect_foresight=(policy == "lyapunov_pf"))
    X = np.zeros((P["F"], 12))
    Dhist = np.zeros((P["B"], 12))
    use_queue = policy in ("lyapunov", "lyapunov_pf")
    for t in range(12):
        fixed = (1 - flex) * arr["e_it_mwh"][:, t]
        head = np.maximum(arr["max_e_it"][:, t] - fixed, 0.0)
        head[arr["banned"]] = 0.0
        add, _ = run_month(t, facs, grids, basins, head, pools[t], V, lam, P["norms"], use_queue)
        X[:, t] = fixed + add
        W_b = A.T @ (X[:, t] * arr["u_onsite"][:, t])
        for j, b in enumerate(basins):
            b.settle(t, float(W_b[j]))
        Dhist[:, t] = [b.queue for b in basins]
    return _score(P, policy, X, Dhist, pools)


def oracle(P: dict, qcap: np.ndarray, seed: int = 0) -> dict:
    """Offline LP over all 12 months, perfect foresight, D_b(t) <= qcap_b."""
    rp, arr, A = _rp(P), P["arr"], P["A"].values
    flex = float(rp["flexible_share"])
    pools = _pools(P, seed, float(rp["demand_noise"]), flex)
    F, B, T = P["F"], P["B"], 12
    nx, nd = F * T, B * T
    xi = lambda f, t: t * F + f                                   # add-on a_{f,t}
    di = lambda b, t: nx + t * B + b                              # queue D_{b,t}
    fixed = (1 - flex) * arr["e_it_mwh"]
    head = np.maximum(arr["max_e_it"] - fixed, 0.0)
    head[arr["banned"], :] = 0.0

    c = np.zeros(nx + nd)
    for t in range(T):
        c[t * F:(t + 1) * F] = arr["cost_true"][:, t]
    Aeq = sparse.lil_matrix((T, nx + nd)); beq = np.zeros(T)
    for t in range(T):
        Aeq[t, t * F:(t + 1) * F] = 1.0
        beq[t] = min(pools[t], head[:, t].sum())
    # D_{b,t-1} - D_{b,t} + sum_f A[f,b] u[f,t] a[f,t] <= R[b,t] - fixedW[b,t]
    Aub = sparse.lil_matrix((B * T, nx + nd)); bub = np.zeros(B * T)
    for t in range(T):
        for b in range(B):
            r = t * B + b
            for f in np.nonzero(A[:, b])[0]:
                Aub[r, xi(f, t)] = arr["u_onsite"][f, t]
            Aub[r, di(b, t)] = -1.0
            if t > 0:
                Aub[r, di(b, t - 1)] = 1.0
            bub[r] = P["R"][b, t] - P["fixed_w"][b, t]
    bounds = [(0.0, head[f, t]) for t in range(T) for f in range(F)] + \
             [(0.0, qcap[b] * (1 + 1e-9) + 1e-6) for t in range(T) for b in range(B)]
    res = linprog(c, A_ub=Aub.tocsr(), b_ub=bub, A_eq=Aeq.tocsr(), b_eq=beq, bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"oracle LP failed: {res.message}")
    X = fixed + res.x[:nx].reshape(T, F).T
    # recompute realised queues from X (the LP D is an upper envelope of the true queue)
    D = np.zeros(B); Dhist = np.zeros((B, T))
    for t in range(T):
        D = np.maximum(D + A.T @ (X[:, t] * arr["u_onsite"][:, t]) - P["R"][:, t], 0.0)
        Dhist[:, t] = D
    return _score(P, "oracle", X, Dhist, pools)


def _unserved(demand: float, served: float) -> float:
    """Demand not placed (MWh). Differences below float precision of the totals (~1e-10 MWh on
    ~1e7 MWh) are summation residue, not unserved load, and are reported as exactly 0."""
    gap = demand - served
    return float(gap) if gap > 1e-9 * max(abs(demand), 1.0) else 0.0


def _score(P, policy, X, Dhist, pools):
    arr = P["arr"]
    return {"policy": policy,
            "carbon_tco2": float((X * arr["u_carbon"]).sum()),
            "scarcity_m3eq": float((X * arr["u_scarcity"]).sum() / 1000.0),
            "penalty": float((X * arr["cost_true"]).sum() / arr["e_it_mwh"].sum()),   # per MWh-IT, normalised
            "peak_basin_queue_m3": float(Dhist.max() / 1000.0),
            "end_backlog_m3": float(Dhist[:, -1].sum() / 1000.0),
            "unserved_mwh": _unserved(pools.sum() + (1 - float(_rp(P)["flexible_share"]))
                                      * arr["e_it_mwh"].sum(), X.sum()),
            "_qpeak_by_basin": Dhist.max(axis=1)}


def compare(account: pd.DataFrame, seeds: int | None = None, legal: bool = True,
            budget_alpha: float | None = None, A_basin: pd.DataFrame | None = None,
            overrides: dict | None = None) -> pd.DataFrame:
    P = prepare(account, legal=legal, budget_alpha=budget_alpha, A_basin=A_basin, overrides=overrides)
    rp = _rp(P)
    seeds = int(rp["seeds"]) if seeds is None else seeds
    runs = []
    for s in range(seeds):
        for pol in ["status_quo", "static", "greedy", "lyapunov", "lyapunov_pf"]:
            r = simulate(P, pol, seed=s)
            runs.append({**r, "seed": s})
            if pol == "lyapunov":
                runs.append({**oracle(P, r["_qpeak_by_basin"], seed=s), "seed": s})
    df = pd.DataFrame(runs).drop(columns="_qpeak_by_basin")
    out = df.groupby("policy", sort=False).agg(
        carbon_tco2=("carbon_tco2", "mean"), scarcity_m3eq=("scarcity_m3eq", "mean"),
        scarcity_sd=("scarcity_m3eq", "std"), penalty=("penalty", "mean"), penalty_sd=("penalty", "std"),
        peak_basin_queue_m3=("peak_basin_queue_m3", "mean"), end_backlog_m3=("end_backlog_m3", "mean"),
        unserved_mwh=("unserved_mwh", "mean")).reset_index()
    def saving(values, baseline):
        # A percent change from zero is undefined; keep the absolute totals.
        return ((baseline - values) / baseline * 100).round(2) if baseline != 0 else np.nan

    base = out.set_index("policy").loc["static"]
    out["scarcity_saving_pct_vs_static"] = saving(out["scarcity_m3eq"], base["scarcity_m3eq"])
    out["carbon_saving_pct_vs_static"] = saving(out["carbon_tco2"], base["carbon_tco2"])
    sq = out.set_index("policy").loc["status_quo"]
    out["scarcity_saving_pct_vs_status_quo"] = saving(out["scarcity_m3eq"], sq["scarcity_m3eq"])
    out["carbon_saving_pct_vs_status_quo"] = saving(out["carbon_tco2"], sq["carbon_tco2"])
    orc = out.set_index("policy").loc["oracle", "penalty"]
    out["penalty_gap_pct_vs_oracle"] = ((out["penalty"] - orc) / orc * 100).round(3) if orc else np.nan
    out["legal"] = legal
    out["seeds"] = seeds
    out.attrs["n_unstabilisable_basins"] = P["n_unstabilisable"]
    out.attrs["n_basins"] = P["B"]
    out.attrs["overdraft_basin_months"] = P["overdraft_basin_months"]
    out.attrs["budget_alpha"] = P["alpha"]
    out.attrs["fixed_only_peak_queue_m3"] = P["fixed_only_peak_queue_m3"]
    return out


def v_sweep(account: pd.DataFrame, seeds: int | None = None, A_basin: pd.DataFrame | None = None) -> pd.DataFrame:
    """Lyapunov penalty vs peak queue across V (theory: gap O(1/V), queue O(V))."""
    rp = _params()
    seeds = int(rp["seeds"]) if seeds is None else seeds
    P = prepare(account, legal=True, A_basin=A_basin)
    rows = []
    for V in rp["v_sweep"]:
        rs = [simulate(P, "lyapunov", seed=s, V=float(V)) for s in range(seeds)]
        rows.append({"V": V, "penalty": np.mean([r["penalty"] for r in rs]),
                     "peak_basin_queue_m3": np.mean([r["peak_basin_queue_m3"] for r in rs]),
                     "end_backlog_m3": np.mean([r["end_backlog_m3"] for r in rs])})
    return pd.DataFrame(rows)


def budget_sweep(account: pd.DataFrame, alphas=None, seeds: int = 5, A_basin: pd.DataFrame | None = None) -> pd.DataFrame:
    """Q3 is conditional on R_hat: how the comparison moves with the sector share alpha."""
    alphas = _params()["budget_sweep_alpha"] if alphas is None else alphas
    rows = []
    for al in alphas:
        r = compare(account, seeds=seeds, legal=True, budget_alpha=float(al), A_basin=A_basin).set_index("policy")
        rows.append({"budget_alpha": al, "unstabilisable_basins": r.attrs["n_unstabilisable_basins"],
                     "overdraft_basin_months": r.attrs["overdraft_basin_months"],
                     "fixed_only_peak_queue_m3": r.attrs["fixed_only_peak_queue_m3"],
                     "n_basins": r.attrs["n_basins"],
                     "greedy_scarcity_saving_pct": r.loc["greedy", "scarcity_saving_pct_vs_static"],
                     "lyapunov_scarcity_saving_pct": r.loc["lyapunov", "scarcity_saving_pct_vs_static"],
                     "lyapunov_carbon_saving_pct": r.loc["lyapunov", "carbon_saving_pct_vs_static"],
                     "lyapunov_gap_vs_oracle_pct": r.loc["lyapunov", "penalty_gap_pct_vs_oracle"],
                     "static_peak_queue_m3": r.loc["static", "peak_basin_queue_m3"],
                     "greedy_peak_queue_m3": r.loc["greedy", "peak_basin_queue_m3"],
                     "lyapunov_peak_queue_m3": r.loc["lyapunov", "peak_basin_queue_m3"]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    acct = pd.read_parquet(_repo_root() / "dcfootprint" / "outputs" / "account_facility_month.parquet")
    for legal in (True, False):
        res = compare(acct, legal=legal)
        print(f"\nQ3 ROUTING legal={legal} (mean of {res['seeds'].iloc[0]} seeds; "
              f"{res.attrs['n_unstabilisable_basins']}/{res.attrs['n_basins']} basins unstabilisable by fixed load alone):")
        print(res.drop(columns=["legal", "seeds"]).round(4).to_string(index=False))
    print("\nV sweep (lyapunov):\n", v_sweep(acct).to_string(index=False))
