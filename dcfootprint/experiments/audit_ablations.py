"""Audit ablations: one factor at a time on the frozen round-7 accounts — what each factor moves, and why.

Every ablation names the red-team risk it tests (context/ROUND7_RED_TEAM_DOSSIER.md, R1-R12), changes ONE
factor away from the round-7 default, and re-runs the outputs that factor can move. The default setting
is always re-run through the same code path, so a change is attributable to the factor alone.

How a factor is applied:
  account scalars   the facility-month account is linear in utilisation, PUE, WUE, EWIF and the hydro
                    share, so these are applied by exact rescaling of the frozen accounts
                    (uncertainty/routing_mc.scale_account, or per facility for a type or basis change);
  config values     run with parameters.yaml + the one change (`overrides`), validated like the real file;
  decision layers   levers, Q2 scorecard, groundwater overlay, routing and siting are re-run in full.

Inputs: the committed accounts (results/round7_fixes/{india,us}/account_*.parquet, the round-5 EU account).
The siting ablation re-runs the library ranking, so it needs that module's raw inputs (GEM, Ember, AWARE,
the Electricity Maps and NASA POWER caches, Aqueduct); the US account-year ablation needs Compute Atlas;
the location and scope-2 cap diagnostics need the AWARE basins and the grid tables. What could not run, and
why, is recorded in ablation_meta.json (e.g. US routing needs EIA-923).

Writes dcfootprint/results/audit_ablations/:
  ablations.csv        one row per (ablation, region, setting, output): value, the default's value, change
  ablations.md         the same as tables, one per ablation
  ablation_meta.json   what ran, the draws, what could not run and why

    PYTHONPATH=dcfootprint/src python dcfootprint/experiments/audit_ablations.py
"""
from __future__ import annotations

import copy
import json
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from dcfootprint.io.facilities import _repo_root

ROOT = _repo_root()
RES = ROOT / "dcfootprint" / "results"
R5, R7 = RES / "round5_final", RES / "round7_fixes"
OUT = RES / "audit_ablations"
POLICIES = ("greedy", "lyapunov", "lyapunov_pf", "oracle")
AIR_COOLED_WUE = 0.2            # L/kWh: an air-side-economised or closed-loop facility (ASSUMPTION, swept via p)
COOLING_DRAWS = 40              # random assignments per air-cooled share
ROUTING_MC_DRAWS = 200

ROWS: list[dict] = []
META: dict = {"not_run": {}, "draws": {"cooling_heterogeneity": COOLING_DRAWS, "routing_mc": ROUTING_MC_DRAWS}}


# ============================================================================ plumbing
@contextmanager
def overrides(changes: dict):
    """Run with parameters.yaml plus `changes` ({"dotted.key": value}). The edited copy is written to a
    temporary file and settings.config_path points at it, so every module reads it (and it is validated)."""
    import yaml

    from dcfootprint import settings
    p = copy.deepcopy(settings.params())
    for dotted, v in changes.items():
        *path, last = dotted.split(".")
        d = p
        for k in path:
            d = d.setdefault(k, {})
        d[last] = v
    tmp = Path(tempfile.mkdtemp()) / "parameters.yaml"
    tmp.write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True), encoding="utf-8")
    original = settings.config_path
    settings.config_path = lambda: tmp
    try:
        settings.params()                       # validate before use
        yield p
    finally:
        settings.config_path = original


def record(ablation: str, risk: str, region: str, factor: str, setting, is_default: bool, outputs: dict) -> None:
    for k, v in outputs.items():
        ROWS.append({"ablation": ablation, "risk": risk, "region": region, "factor": factor,
                     "setting": str(setting), "is_default": bool(is_default), "output": k, "value": v})


def accounts() -> dict[str, pd.DataFrame]:
    return {"India": pd.read_parquet(R7 / "india" / "account_india.parquet"),
            "US": pd.read_parquet(R7 / "us" / "account_us.parquet"),
            "EU": pd.read_parquet(R5 / "outputs" / "account_eu.parquet")}


def rebuild_totals(a: pd.DataFrame) -> pd.DataFrame:
    a = a.copy()
    a["water_phys_l"] = a["water_onsite_l"] + a["water_grid_l"]
    a["water_scarcity_l_eq"] = a["water_scarcity_onsite_l_eq"] + a["water_scarcity_grid_l_eq"]
    return a


def scale_rows(a: pd.DataFrame, mask, k_it, k_grid, k_cap=1.0) -> pd.DataFrame:
    """Rows in `mask`: IT energy and on-site water x k_it, grid energy, carbon and grid water x k_grid,
    capacity x k_cap (k_it and k_grid already include k_cap). Exact: the account is linear in these."""
    a = a.copy()
    m = np.asarray(mask, bool)
    ki = np.where(m, k_it, 1.0)
    kg = np.where(m, k_grid, 1.0)
    for c in ("e_it_mwh", "water_onsite_l", "water_scarcity_onsite_l_eq"):
        a[c] = a[c] * ki
    for c in ("e_grid_mwh", "carbon_tco2", "water_grid_l", "water_scarcity_grid_l_eq",
              "water_grid_hydro_l", "water_scarcity_grid_hydro_l_eq"):
        if c in a.columns:
            a[c] = a[c] * kg
    a["capacity_mw"] = a["capacity_mw"] * np.where(m, k_cap, 1.0)
    return rebuild_totals(a)


def jaccard(x: set, y: set) -> float:
    return round(len(x & y) / len(x | y), 3) if (x | y) else 1.0


# ============================================================================ outputs a factor can move
def totals(a: pd.DataFrame) -> dict:
    s = float(a["water_scarcity_l_eq"].sum())
    return {"carbon_mt": float(a["carbon_tco2"].sum()) / 1e6,
            "water_phys_mm3": float(a["water_phys_l"].sum()) / 1e9,
            "scarcity_mm3eq": s / 1e9,
            "offsite_share_of_scarcity_pct": 100 * float(a["water_scarcity_grid_l_eq"].sum()) / s,
            "carbon_intensity_t_per_mwh": float(a["carbon_tco2"].sum() / a["e_grid_mwh"].sum())}


def q2(a: pd.DataFrame, ref: pd.DataFrame | None = None) -> tuple[dict, pd.DataFrame]:
    """Harm flags (and, against a reference scorecard, flag overlap and facility-rank agreement)."""
    from dcfootprint.decisions.scorecard import scorecard
    sc = scorecard(a)
    out = {"q2_n_flagged": int(sc["harm_flag"].sum())}
    if ref is not None:
        out["q2_jaccard_vs_default"] = jaccard(set(sc.loc[sc["harm_flag"], "facility_id"]),
                                               set(ref.loc[ref["harm_flag"], "facility_id"]))
        m = sc[["facility_id", "scarcity_m3eq_yr"]].merge(ref[["facility_id", "scarcity_m3eq_yr"]], on="facility_id")
        out["q2_spearman_scarcity_vs_default"] = round(float(m.iloc[:, 1:].corr("spearman").iloc[0, 1]), 4)
    return out, sc


def levers(a: pd.DataFrame) -> dict:
    from dcfootprint.counterfactual.levers import rank_lever_savings
    t = rank_lever_savings(a)
    base_s, base_c = float(a["water_scarcity_l_eq"].sum()) / 1000, float(a["carbon_tco2"].sum())
    out = {"top_lever": t["lever"].iloc[0]}
    for _, r in t[t["type"] == "reduction"].iterrows():
        out[f"lever_{r['lever']}_scarcity_saved_pct"] = 100 * r["water_scarcity_saved_m3eq_yr"] / base_s
        out[f"lever_{r['lever']}_carbon_saved_pct"] = 100 * r["carbon_saved_tco2_yr"] / base_c
    return out


def routing(a: pd.DataFrame, **kw) -> dict:
    from dcfootprint.routing import lyapunov
    t = lyapunov.compare(a, legal=True, **kw).set_index("policy")
    out = {}
    for p in POLICIES:
        out[f"routing_{p}_carbon_change_pct"] = -float(t.loc[p, "carbon_saving_pct_vs_static"])
        out[f"routing_{p}_scarcity_change_pct"] = -float(t.loc[p, "scarcity_saving_pct_vs_static"])
    out["routing_lyapunov_equals_greedy"] = bool(
        np.isclose(t.loc["lyapunov", "scarcity_m3eq"], t.loc["greedy", "scarcity_m3eq"], rtol=1e-9)
        and np.isclose(t.loc["lyapunov", "carbon_tco2"], t.loc["greedy", "carbon_tco2"], rtol=1e-9))
    out["routing_peak_queue_lyapunov_over_greedy"] = float(t.loc["lyapunov", "peak_basin_queue_m3"]
                                                           / t.loc["greedy", "peak_basin_queue_m3"])
    return out


# ============================================================================ the ablations
def uniform_scalars(A: dict) -> None:
    """R1: utilisation (default 0.45 colocation, band 0.30-0.65) sits above what operator validation implies
    (model electricity ~1.5x reported -> ~0.21-0.30); WUE has a wide band too. A uniform scalar moves every
    absolute total in proportion; the claim to test is that the RELATIVE outputs (flags, ranks, lever shares)
    do not move. Routing may: its water budgets and headroom are absolute."""
    from dcfootprint.uncertainty.routing_mc import scale_account
    from dcfootprint.settings import params
    p = params()
    u0 = p["energy"]["utilisation"]["by_facility_type"]["colocation"]["default"]
    w0 = p["water_onsite"]["wue_default"]["default"]
    lo, hi = p["water_onsite"]["wue_default"]["band"]
    for region in ("India", "US"):
        a0 = A[region]
        _, ref = q2(a0)
        for target in (0.21, 0.30, u0, 0.65):
            k = target / u0
            a = rebuild_totals(scale_account(a0, {"util_colocation": k, "util_hyperscale": k}))
            out = {**totals(a), **q2(a, ref)[0], **levers(a)}
            if region == "India":
                out.update(routing(a))
            record("uniform_scalars", "R1", region, "utilisation (colocation; hyperscale scaled alike)",
                   f"{target:.2f} (x{k:.2f})", target == u0, out)
        for w in (lo, w0, hi):
            a = rebuild_totals(scale_account(a0, {"wue": w / w0}))
            record("uniform_scalars", "R1", region, "WUE level (all facilities)", f"{w:.2f} L/kWh",
                   w == w0, {**totals(a), **q2(a, ref)[0], **levers(a)})


def cooling_heterogeneity(A: dict) -> None:
    """R2: WUE error is not uniform — it follows the cooling technology. A random share p of facilities is
    made air-cooled (WUE -> AIR_COOLED_WUE); does the Q2 relative picture survive? (p = 0 is round 7.)"""
    for region in ("India", "US"):
        a0 = A[region]
        _, ref = q2(a0)
        top0 = levers(a0)["top_lever"]
        fac = a0["facility_id"].unique()
        for share in (0.0, 0.25, 0.5):
            draws = []
            for seed in range(COOLING_DRAWS if share > 0 else 1):
                rng = np.random.default_rng(seed)
                air = set(rng.choice(fac, size=int(round(share * len(fac))), replace=False))
                m = a0["facility_id"].isin(air).to_numpy()
                w = a0["wue_l_per_kwh"].to_numpy(float)
                k = np.where(m & (w > 0), AIR_COOLED_WUE / np.where(w > 0, w, 1.0), 1.0)
                a = scale_rows(a0, m, k, 1.0)
                o, _ = q2(a, ref)
                draws.append({**o, "onsite_scarcity_change_pct":
                              100 * (a["water_scarcity_onsite_l_eq"].sum() / a0["water_scarcity_onsite_l_eq"].sum() - 1),
                              "top_lever_changed": levers(a)["top_lever"] != top0})
            d = pd.DataFrame(draws)
            record("cooling_heterogeneity", "R2", region, "share of facilities air-cooled (random)", f"{share:.2f}",
                   share == 0.0,
                   {"q2_jaccard_mean": float(d["q2_jaccard_vs_default"].mean()),
                    "q2_jaccard_min": float(d["q2_jaccard_vs_default"].min()),
                    "q2_spearman_scarcity_mean": float(d["q2_spearman_scarcity_vs_default"].mean()),
                    "onsite_scarcity_change_pct_mean": float(d["onsite_scarcity_change_pct"].mean()),
                    "share_draws_top_lever_changed": float(d["top_lever_changed"].mean())})


def carbon_basis(A: dict) -> None:
    """R3: India is charged CONSUMPTION CI (Electricity Maps, flow-traced), the US and EU generation-based
    CI. Put India on Ember state generation CI (the basis the others use) and see what moves."""
    from dcfootprint.io import ember
    from dcfootprint.settings import params
    a0 = A["India"]
    yr = int(params()["region_config"]["India"]["account_year"])
    gen = ember.zone_month_ci(ember.load_raw("India"), yr, zone="state")[["zone_id", "month", "ci_gco2_per_kwh"]]
    m = a0[["zone_id", "month"]].merge(gen, on=["zone_id", "month"], how="left")["ci_gco2_per_kwh"].to_numpy(float)
    k = np.where(np.isfinite(m), m / a0["ci_gco2_per_kwh"].to_numpy(float), 1.0)
    a1 = a0.copy()
    a1["carbon_tco2"] = a1["carbon_tco2"] * k
    a1["ci_gco2_per_kwh"] = np.where(np.isfinite(m), m, a1["ci_gco2_per_kwh"])
    for label, a, d in (("consumption (Electricity Maps)", a0, True), ("generation (Ember state)", a1, False)):
        t = totals(a)
        record("carbon_basis", "R3", "India", "India carbon basis", label, d,
               {"carbon_mt": t["carbon_mt"], "carbon_intensity_t_per_mwh": t["carbon_intensity_t_per_mwh"], **routing(a)})
    for region in ("US", "EU"):
        record("carbon_basis", "R3", region, "own basis (reference)", "generation", True,
               {"carbon_intensity_t_per_mwh": totals(A[region])["carbon_intensity_t_per_mwh"]})


def siting(A: dict) -> None:
    """R5/R11: the India siting headline (top 10 all Gujarat), from the library ranking (decisions/siting.
    rank_sites) — how much rests on crediting a state's renewable-supply mandate against the new facility's
    carbon (grid.re_supply_carbon_credit), on the decision rule, on the new facility's type, and on its WUE
    (the account's climate WUE at the cell vs the round-7 constant 1.9 L/kWh)?"""
    from dcfootprint.decisions.siting import rank_sites
    a = A["India"]
    ref = rank_sites(a)["headline"]
    top1 = tuple(ref.loc[0, ["state", "basin_id"]])
    for factor, key, settings in (("RE-mandate carbon credit", "grid.re_supply_carbon_credit", (1.0, 0.5, 0.0)),
                                  ("decision rule", "siting.decision_rule", ("minimax_regret", "expected_value")),
                                  ("new facility type", "siting.new_facility_type", ("colocation", "hyperscale")),
                                  ("new facility's WUE", "water_onsite.wue_model", ("climate", "constant"))):
        for s in settings:
            with overrides({key: s}):
                r = rank_sites(a)["headline"]
            top10 = r.head(10)["state"].value_counts().to_dict()
            m = r.merge(ref[["state", "basin_id", "rank"]], on=["state", "basin_id"], suffixes=("", "_default"))
            pos = r.index[(r["state"] == top1[0]) & (r["basin_id"] == top1[1])]
            record("siting", "R5", "India", factor, s, s == settings[0],
                   {"top10_states": json.dumps(top10), "top10_gujarat": int(top10.get("Gujarat", 0)),
                    "top1": f"{r.loc[0, 'state']} {int(r.loc[0, 'basin_id'])}",
                    "rank_of_default_top1": int(pos[0]) + 1 if len(pos) else -1,
                    "spearman_vs_default": round(float(m[["rank", "rank_default"]].corr("spearman").iloc[0, 1]), 4)})


def efficiency_penalty(A: dict) -> None:
    """R6: the efficiency standard caps PUE and WUE together, but reaching the WUE cap means dry/air
    cooling, which RAISES PUE. Round 7 charges no penalty (0); sweep it."""
    for pen in (0.0, 0.05, 0.1, 0.2):
        with overrides({"levers.efficiency_standard.dry_cooling_pue_penalty": pen}):
            for region, a in A.items():
                o = levers(a)
                record("efficiency_penalty", "R6", region, "dry-cooling PUE penalty", pen, pen == 0.0,
                       {k: v for k, v in o.items() if "efficiency" in k or k == "top_lever"})


def routing_structural(A: dict) -> None:
    """R7/R9: flexible_share (0.3), max_util (0.9) and lambda (1.0) were never swept; and the controller's
    value over greedy. One at a time, India, legal effects on."""
    a = A["India"]
    from dcfootprint.settings import params
    rp = params()["routing"]
    for key, values in (("flexible_share", (0.1, 0.2, 0.3, 0.5)), ("max_util", (0.8, 0.9, 1.0)),
                        ("lambda", (0.0, 0.5, 1.0, 2.0))):
        for v in values:
            record("routing_structural", "R7", "India", key, v, v == float(rp[key]), routing(a, overrides={key: v}))


def us_inputs(A: dict) -> None:
    """R11-type input choices for the US: 192 of 235 facilities state capacity without saying IT or total
    (read as IT in round 7); facility type comes from an operator list (AI-training campus operators are not
    on it) with no size rule; and the account covers the fleet at the inventory snapshot (2026) on 2024 grid
    data, so facilities that started after 2024 count in full (energy.count_from_operational_date)."""
    from dcfootprint.account.energy import correct_capacity_basis, operating_flag
    from dcfootprint.io import us_facilities
    from dcfootprint.settings import params
    p = params()
    a0 = A["US"]
    _, ref = q2(a0)
    basis = a0.drop_duplicates("facility_id").set_index("facility_id")["capacity_basis"]
    fac = correct_capacity_basis(a0, basis, {"energy": {"facility_power_capacity_bases": ["unspecified"]}})
    for label, a, d in (("it (round 7)", a0, True), ("facility (divide by PUE)", fac, False)):
        record("us_inputs", "R11", "US", "unspecified capacity basis", label, d, {**totals(a), **q2(a, ref)[0], **levers(a)})

    # the account year: the same rule as account/energy.energy_account with count_from_operational_date
    yr = int(p["region_config"]["US"]["account_year"])
    start = us_facilities.build().set_index("facility_id")["operational_from"]
    op_from = pd.to_datetime(a0["facility_id"].map(start))
    k = operating_flag(op_from, a0["month"], yr)
    late = (op_from > pd.Timestamp(year=yr, month=12, day=1)).to_numpy()
    part = a0.loc[~late & (k == 0), "facility_id"].nunique()
    av = scale_rows(a0, np.ones(len(a0), dtype=bool), k, k)[~late]
    for label, a, d in (("fleet at the inventory snapshot (round 7)", a0, True),
                        ("count from the first operational month", av, False)):
        out = {**totals(a), **q2(a, ref)[0], **levers(a)}
        if not d:
            out.update({"n_facilities_not_yet_operating": int(a0.loc[late, "facility_id"].nunique()),
                        "it_mw_not_yet_operating": round(float(a0.loc[late].drop_duplicates("facility_id")["capacity_mw"].sum()), 1),
                        "n_facilities_part_year": int(part)})
        record("us_inputs", "R11", "US", "account year", label, d, out)

    util = {t: v["default"] for t, v in p["energy"]["utilisation"]["by_facility_type"].items()}
    pue = {t: v["default"] for t, v in p["energy"]["pue"]["by_facility_type"].items()}
    first = a0.drop_duplicates("facility_id").set_index("facility_id")
    ai_ops = ("xai", "crusoe", "coreweave", "lambda", "nebius", "applied digital")
    for label, switch in (
            ("operator list (round 7)", pd.Series(False, index=first.index)),
            ("+ AI-campus operators", first["operator"].str.lower().str.contains("|".join(ai_ops), na=False)),
            ("+ size rule >= 100 MW", first["capacity_recorded_mw"].fillna(0) >= 100)):
        sw = switch & (first["facility_type"] == "colocation")
        m = a0["facility_id"].map(sw).fillna(False).to_numpy(bool)
        conv = a0["capacity_basis"].eq("facility").to_numpy()             # IT capacity = recorded / PUE
        k_cap = np.where(conv, pue["colocation"] / pue["hyperscale"], 1.0)
        k_it = util["hyperscale"] / util["colocation"] * k_cap
        k_grid = k_it * pue["hyperscale"] / pue["colocation"]
        a = scale_rows(a0, m, k_it, k_grid, k_cap)
        record("us_inputs", "R11", "US", "facility-type registry", label, not sw.any() and label.startswith("operator"),
               {"n_switched_to_hyperscale": int(sw.sum()), **totals(a), **q2(a, ref)[0]})


def aware_cap(A: dict) -> None:
    """R12: AWARE caps its factor at 100 (max scarcity, also where demand exceeds availability). How much of
    the scarcity-weighted water rests on capped basin-months, and what a lower bound (capped scope-1
    months at 0) does to the Q2 picture."""
    from dcfootprint.validation.diagnostics import scarcity_cap_diagnostics
    for region, a0 in A.items():
        grid = None
        if region == "India":
            try:
                from dcfootprint.account.build import grid_tables
                from dcfootprint.settings import params
                p = params()
                grid = grid_tables(p["grid"]["zone"], int(p["region_config"]["India"]["account_year"]), "India")
            except Exception as exc:                       # optional raw inputs (GEM workbook, ...)
                META["not_run"]["aware_cap.India.scope2"] = f"{type(exc).__name__}: {exc}"
        diag = scarcity_cap_diagnostics(a0, grid=grid)
        q0, ref = q2(a0)
        record("aware_cap", "R12", region, "AWARE cap", "100 as given (round 7)", True,
               {**{k: v for k, v in diag.items() if k != "cap"}, "scarcity_mm3eq": totals(a0)["scarcity_mm3eq"], **q0})
        at = a0["cf"].to_numpy(float) >= float(diag["cap"])
        a = a0.copy()
        a["water_scarcity_onsite_l_eq"] = np.where(at, 0.0, a["water_scarcity_onsite_l_eq"])
        a = rebuild_totals(a)
        record("aware_cap", "R12", region, "AWARE cap", "capped scope-1 months set to 0 (lower bound)", False,
               {"scarcity_mm3eq": totals(a)["scarcity_mm3eq"], **q2(a, ref)[0]})


def grid_water(A: dict) -> None:
    """Scope-2 water: the hydro reservoir-evaporation share (hydro_multiplier, band 0-1) and the EWIF
    table (+-20 %). How much of the scarcity total and the off-site share rests on them?"""
    from dcfootprint.uncertainty.routing_mc import scale_account
    for region, a0 in A.items():
        _, ref = q2(a0)
        for factor, key, values in (("hydro multiplier", "hydro", (0.0, 0.5, 1.0)), ("EWIF scale", "ewif", (0.8, 1.0, 1.2))):
            for v in values:
                a = rebuild_totals(scale_account(a0, {key: v}))
                record("grid_water", "-", region, factor, v, v == 1.0, {**totals(a), **q2(a, ref)[0]})


def q2_thresholds(A: dict) -> None:
    """The Q2 harm gate: top-quartile scarcity AND top-40 % basin factor. Both cut-offs are judgement."""
    for key, values in (("scorecard.harm_scarcity_quantile", (0.70, 0.75, 0.80)),
                        ("scorecard.harm_cf_quantile", (0.50, 0.60, 0.70))):
        for region, a0 in A.items():
            _, ref = q2(a0)
            for v in values:
                with overrides({key: v}):
                    record("q2_thresholds", "-", region, key.split(".")[-1], v, v in (0.75, 0.60), q2(a0, ref)[0])


def zld_physics(A: dict) -> None:
    """ZLD saves recovered blowdown only = recovery / cycles of concentration (round 7: 0.92 / 5)."""
    from dcfootprint.counterfactual.levers import zld_saving_fraction
    for key, values, d in (("levers.zero_liquid_discharge.cycles_of_concentration", (3, 5, 7), 5),
                           ("levers.zero_liquid_discharge.blowdown_recovery", (0.90, 0.92, 0.95), 0.92)):
        for v in values:
            with overrides({key: v}) as p:
                f = zld_saving_fraction(p)
                for region, a in A.items():
                    o = levers(a)
                    record("zld_physics", "-", region, key.split(".")[-1], v, v == d,
                           {"zld_saving_fraction": f,
                            "lever_zero_liquid_discharge_scarcity_saved_pct": o["lever_zero_liquid_discharge_scarcity_saved_pct"]})


def routing_mc_bands(A: dict) -> None:
    """The routing Monte Carlo's grid-CI band per CI group (default +-10 %), and what drawing a
    structural parameter (flexible_share 0.1-0.5) adds. India, legal effects on."""
    from dcfootprint.uncertainty.routing_mc import routing_monte_carlo
    a = A["India"]
    for label, ch, d in (("ci band 1.00 (none)", {"uncertainty.ci_zone_band": [1.0, 1.0]}, False),
                         ("ci band +-5 %", {"uncertainty.ci_zone_band": [0.95, 1.05]}, False),
                         ("ci band +-10 % (round 7)", {}, True),
                         ("ci band +-20 %", {"uncertainty.ci_zone_band": [0.8, 1.2]}, False),
                         ("+-10 % and flexible_share 0.1-0.5", {"uncertainty.routing_structural_bands":
                                                                 {"flexible_share": [0.1, 0.5]}}, False)):
        with overrides(ch):
            _, s = routing_monte_carlo(a, n=ROUTING_MC_DRAWS)
        ly = s["lyapunov"]
        record("routing_mc_bands", "R7", "India", "routing MC bands", label, d,
               {"lyapunov_share_draws_carbon_up": ly["share_draws_carbon_up"],
                "lyapunov_carbon_change_p05": ly["carbon_change_pct"]["p05"],
                "lyapunov_carbon_change_p50": ly["carbon_change_pct"]["p50"],
                "lyapunov_carbon_change_p95": ly["carbon_change_pct"]["p95"],
                "lyapunov_scarcity_change_p50": ly["scarcity_change_pct"]["p50"],
                "top_first_order": json.dumps(dict(list(s["lyapunov_carbon_first_order"].items())[:3]))})


def location(A: dict) -> None:
    """R10: every India facility is geocoded to an ATLAS city centroid. (a) Which AWARE basins lie within
    10 / 25 km, and how far scope-1 scarcity could move; (b) the groundwater overlay if a centroid were
    (wrongly) read as a site, and by name only."""
    from dcfootprint.decisions.equity import equity_overlay
    a = A["India"]
    try:
        from dcfootprint.geo import location_sensitivity as ls
        from dcfootprint.geo.join import basin_monthly_cf, load_aware_basins
        from dcfootprint.geo.locate import _spine
        basins = load_aware_basins()
        cf = basin_monthly_cf(basins)
        fac = _spine("India")
        for r in (10.0, 25.0):
            _, s = ls.centroid_bounds(a, fac, basins, cf, radius_km=r)
            record("location", "R10", "India", "centroid radius (km)", r, r == 25.0,
                   {"n_centroid_facilities": s["n_centroid_facilities"],
                    "n_facilities_with_alternative_basin": s["n_facilities_with_alternative_basin"],
                    "total_scarcity_range_pct_low": s["total_scarcity_range_pct"][0],
                    "total_scarcity_range_pct_high": s["total_scarcity_range_pct"][1]})
    except Exception as exc:
        META["not_run"]["location.basins"] = f"{type(exc).__name__}: {exc}"
    for label, ch, d in (("site geocodes only (default)", {}, True),
                         ("centroids read as sites", {"equity.point_geocodes":
                                                      ["site_address", "site_campus", "site_locality", "atlas_city_centroid"]}, False),
                         ("city names only", {"equity.location_method": "name"}, False)):
        with overrides(ch):
            _, s = equity_overlay(a)
        record("location", "R10", "India", "groundwater placement", label, d,
               {k: s[k] for k in ("pct_onsite_over_exploited", "pct_onsite_critical_or_worse",
                                  "pct_onsite_semicritical_or_worse", "pct_burden_over_exploited")})


ABLATIONS = (uniform_scalars, cooling_heterogeneity, carbon_basis, siting, efficiency_penalty, routing_structural,
             us_inputs, aware_cap, grid_water, q2_thresholds, zld_physics, routing_mc_bands, location)


# ============================================================================ report
def finish(df: pd.DataFrame) -> pd.DataFrame:
    """Attach each output's value under the default setting of the same (ablation, region, factor)."""
    key = ["ablation", "region", "factor", "output"]
    d = df[df["is_default"]].drop_duplicates(key)[key + ["value"]].rename(columns={"value": "default_value"})
    out = df.merge(d, on=key, how="left")
    num = pd.to_numeric(out["value"], errors="coerce")
    ref = pd.to_numeric(out["default_value"], errors="coerce")
    out["change"] = num - ref
    out["change_pct"] = np.where(ref.abs() > 0, (num / ref - 1) * 100, np.nan)
    return out


def _fmt(v) -> str:
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    if isinstance(v, (int, float, np.integer, np.floating)):
        return "" if pd.isna(v) else f"{v:.4g}"
    return str(v).replace("|", "/")


def _table(h: pd.DataFrame) -> list[str]:
    """Settings as rows, outputs as columns (a markdown table)."""
    outputs = list(dict.fromkeys(h["output"]))
    settings = list(dict.fromkeys(h["setting"]))
    v = h.set_index(["setting", "output"])["value"]
    lines = ["| setting | " + " | ".join(outputs) + " |", "|" + "---|" * (len(outputs) + 1)]
    for s in settings:
        cells = [_fmt(v.get((s, o), np.nan)) for o in outputs]
        star = " *" if h.loc[h["setting"] == s, "is_default"].any() else ""
        lines.append(f"| {s}{star} | " + " | ".join(cells) + " |")
    return lines


def markdown(df: pd.DataFrame) -> str:
    lines = ["# Audit ablations (one factor at a time, frozen round-7 accounts)", "",
             "Generated by `dcfootprint/experiments/audit_ablations.py`. `*` marks the round-7 default. "
             "The reading of each table is in the methodology notes and the paper.", ""]
    for (abl, risk), g in df.groupby(["ablation", "risk"], sort=False):
        doc = next((f.__doc__ for f in ABLATIONS if f.__name__ == abl), "") or ""
        lines += [f"## {abl} ({risk})", "", " ".join(doc.split()), ""]
        for (region, factor), h in g.groupby(["region", "factor"], sort=False):
            lines += [f"**{region} — {factor}**", "", *_table(h), ""]
    return "\n".join(lines)


def main() -> None:
    from dcfootprint.settings import write_run_manifest
    OUT.mkdir(parents=True, exist_ok=True)
    write_run_manifest(OUT, {"entry_point": "experiments/audit_ablations.py"})
    A = accounts()
    for f in ABLATIONS:
        t0 = time.time()
        f(A)
        print(f"{f.__name__:24s} {time.time() - t0:6.1f} s", flush=True)
    META["not_run"].setdefault("routing.US", "US routing needs EIA-923 plant generation (data/eia), not on disk here")
    META["not_run"].setdefault("account rebuilds", "factors are applied to the frozen accounts by exact rescaling; "
                               "a clean-commit rebuild of the accounts (GEM, EIA, NASA POWER, EM key) is not part of this run")
    df = finish(pd.DataFrame(ROWS))
    df.to_csv(OUT / "ablations.csv", index=False)
    (OUT / "ablations.md").write_text(markdown(df), encoding="utf-8")
    (OUT / "ablation_meta.json").write_text(json.dumps(META, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(df)} rows)")


if __name__ == "__main__":
    main()
