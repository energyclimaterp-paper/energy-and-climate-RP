"""Writes docs/architecture_flow.svg: the L0-L9 layers, the modules in each, what each does, the config it reads
and what it produces. The content is the LAYERS table below (keep it in step with docs/methodology.md);
the drawing is plain SVG with pre-wrapped text, so it renders the same everywhere.

    python docs/architecture_flow.py
"""
from __future__ import annotations

import textwrap
from html import escape
from pathlib import Path

# group -> (row tint, chip fill, chip text)
GROUPS = {
    "data":      ("#f3f7fd", "#2563eb", "#ffffff"),
    "account":   ("#f0faf6", "#047857", "#ffffff"),
    "structure": ("#f6f3fd", "#6d28d9", "#ffffff"),
    "policy":    ("#fdf8ee", "#b45309", "#ffffff"),
    "decisions": ("#fdf2f4", "#be123c", "#ffffff"),
    "uncert":    ("#f3f4fd", "#4338ca", "#ffffff"),
    "outputs":   ("#f4f5f7", "#374151", "#ffffff"),
}

# (layer, name, group, modules, what it does, config read, produces, reads)
LAYERS = [
    ("L0", "Ingest", "data",
     "io/facilities.py  io/us_facilities.py  io/ember.py  io/gem.py  io/aware.py  io/electricitymaps.py  io/us_grid.py  io/cea.py",
     "Reads each source into a checked table: the India facility list and Compute Atlas (US), grid generation "
     "and carbon intensity (Ember, Electricity Maps, eGRID + EIA), power plants (GEM), AWARE 2.0 factors. "
     "Nothing is estimated here.",
     "region_config.*  grid.gem_*",
     "facility spine: coordinates, capacity and its basis, geocode precision", "raw data/"),
    ("L1", "Spatial linkage", "data",
     "geo/join.py  geo/generation_basins.py  geo/locate.py  geo/location_sensitivity.py",
     "Point-in-polygon: each facility and plant to its grid zone and AWARE basin; plant basins give each zone's "
     "generation-basin factor. Districts, distance to the coast and the place-name gazetteer; a placement is "
     "never finer than its geocode.",
     "grid.zone  config/place_name_crosswalk.csv",
     "zone and basin of every facility; zone-month generation-basin factor", "L0"),
    ("L2", "Account", "account",
     "account/energy.py  account/wue.py  account/carbon.py  account/build.py  account/eu.py  account/seasonal.py",
     "Facility-month equations (1)-(6): E_IT = C·u·h, E_grid = E_IT·PUE, CO2 = E_grid·CI, W_on = WUE·E_IT, "
     "W_off = E_grid·Σ s·EWIF; scarcity-weighted water at the facility basin (scope 1) and the generation "
     "basins (scope 2). EU: measured country energy and water. seasonal.py: which months peak.",
     "energy.*  water_onsite.*  water_grid.*  grid.carbon_basis",
     "★ facility-month account (India, US); country-month (EU)", "L0, L1"),
    ("L2.5", "Validation", "account",
     "account/calibrate.py  validation/reported.py  validation/diagnostics.py  validation/schemas.py",
     "Totals against independent aggregates; the model against operator-reported figures; the share of "
     "scarcity-weighted water resting on AWARE-capped factors; data contracts at every hand-over.",
     "scarcity.cap",
     "calibration and validation tables, cap diagnostics", "L2"),
    ("L3", "Projection", "structure",
     "project/forecast.py  project/hierarchy.py  project/carbon_future.py  project/scarcity_future.py",
     "One-month-ahead grid-carbon forecasts by a pre-registered rule (for routing); official 2030/2050 carbon "
     "paths and Aqueduct 4.0 water stress (for siting).",
     "siting.carbon_future  siting.aqueduct_gdb_path",
     "carbon forecasts, 2030/2050 scenario factors", "L0, L2"),
    ("L4", "Coupling", "structure",
     "geo/incidence.py  project/recharge.py",
     "Facility × basin incidence matrices; monthly basin water budgets (AWARE availability left after human "
     "and environmental use, × α).",
     "routing.budget_alpha  routing.aware_intermediate_path",
     "incidence matrix, basin budgets", "L0, L1"),
    ("L5", "Policy", "policy",
     "policy/registry.py  policy/gap.py  policy/rag_bridge.py",
     "One registry of 22 instruments (plus 4 reference documents) from which the four-axis gap matrix is "
     "derived; binding rules become model effects (bans, ZLD, renewable share, PUE caps). rag_bridge.py: "
     "optional link to an external retrieval project.",
     "config/legal_constraints.csv  config/policy_sources.csv",
     "★ four-axis regulatory gap; legal effects by region", "—"),
    ("L6", "Routing (Q3)", "decisions",
     "routing/lyapunov.py  routing/agents.py  routing/forecast_value.py",
     "Monthly linear programme moving flexible load between facilities to cut carbon + λ·scarcity; "
     "Lyapunov basin queues against static, greedy, perfect-foresight and oracle policies; solved by price "
     "decomposition (= the central LP). A diagnostic bound.",
     "routing.*  grid.re_supply_carbon_credit",
     "carbon and scarcity change against static and status quo", "L2, L3, L4, L5"),
    ("L7", "Levers and decisions (Q1, Q2)", "decisions",
     "counterfactual/levers.py  decisions/scorecard.py  decisions/equity.py  decisions/siting.py  decisions/ranking.py",
     "Levers (ZLD, efficiency standard, coastal cooling, disclosure); the Q2 harm scorecard with the CGWB "
     "groundwater overlay; Q1 siting by minimax regret over Dirichlet weights; ties broken the same way on "
     "every platform.",
     "levers.*  scorecard.*  equity.*  siting.*",
     "★ ranked levers, harm flags, siting ranking", "L1, L2, L3, L4, L5"),
    ("L8", "Uncertainty", "uncert",
     "uncertainty/monte_carlo.py  uncertainty/routing_mc.py",
     "Monte Carlo over every parameter band (4,000 draws); Saltelli/Jansen Sobol indices with bootstrap "
     "intervals; the routing comparison re-run in every draw.",
     "uncertainty.*  each parameter's band",
     "intervals, sensitivity indices", "L2, L6"),
    ("L9", "Runs and reports", "outputs",
     "pipeline.py  regions.py  viz/figures.py  experiments/",
     "India through every layer (pipeline.py), the US and EU (regions.py); figures and tables; a run "
     "manifest with the config hash and commit; robustness runs and one-factor ablations (experiments/).",
     "—",
     "results/, figures/, tables/", "all"),
]

W, PAD, TOP = 1240, 18, 150
COLS = [  # x, width, chars per line, font size, monospace, title
    (PAD, 92, 12, 13, False, "Layer"),
    (PAD + 100, 250, 34, 11.5, True, "Modules (dcfootprint/src/dcfootprint/)"),
    (PAD + 358, 440, 66, 13, False, "What it does"),
    (PAD + 806, 228, 32, 11.5, True, "Config it reads"),
    (PAD + 1042, 162, 24, 12, False, "Produces · reads"),
]
LINE = 16


def wrap(text: str, chars: int) -> list[str]:
    return textwrap.wrap(text, chars, break_long_words=False, break_on_hyphens=False) or [""]


def cell(x, y, lines, size, mono, color="#111827", weight="400") -> str:
    fam = "Consolas, 'Courier New', monospace" if mono else "'Segoe UI', Arial, sans-serif"
    out = []
    for i, line in enumerate(lines):
        out.append(f'<text x="{x}" y="{y + i * LINE}" font-family="{fam}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(line)}</text>')
    return "\n".join(out)


def build() -> str:
    body, y = [], TOP
    for layer, name, group, mods, job, cfg, produces, reads in LAYERS:
        tint, chip, chip_text = GROUPS[group]
        mod_lines = [ln for m in mods.split("  ") for ln in wrap(m, COLS[1][2])]
        cols = [mod_lines, wrap(job, COLS[2][2]), [ln for c in cfg.split("  ") for ln in wrap(c, COLS[3][2])],
                wrap(produces, COLS[4][2]) + [""] + wrap(f"reads: {reads}", COLS[4][2])]
        n = max(len(c) for c in cols)
        h = max(56, n * LINE + 18)
        body.append(f'<rect x="{PAD}" y="{y}" width="{W - 2 * PAD}" height="{h - 6}" rx="8" fill="{tint}" '
                    f'stroke="{chip}" stroke-opacity="0.35"/>')
        body.append(f'<rect x="{PAD}" y="{y}" width="{COLS[0][1]}" height="{h - 6}" rx="8" fill="{chip}"/>')
        body.append(cell(PAD + 10, y + 22, [layer], 15, False, chip_text, "700"))
        body.append(cell(PAD + 10, y + 40, wrap(name, 11), 11.5, False, chip_text, "600"))
        for (x, _, _, size, mono, _), lines in zip(COLS[1:], cols):
            body.append(cell(x, y + 21, lines, size, mono,
                             "#7f1d1d" if (lines and lines[0].startswith("★")) else "#111827"))
        y += h
    heads = "\n".join(cell(x, TOP - 12, [t], 12, False, "#374151", "700") for x, _, _, _, _, t in COLS)
    foot_y = y + 22
    foot = cell(PAD, foot_y, [
        "★ = paper product.  Every assumed number lives in dcfootprint/config/parameters.yaml and is validated on load "
        "(settings.py); nothing names a facility, city, operator or country in the code.",
        "Deterministic: ties in ranks and percentiles are exact (decisions/ranking.py).  Not shown: the forecasting "
        "benchmark and the LLM forecaster (runs/)."], 12, False, "#374151")
    H = foot_y + 2 * LINE + 12
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
            f'<rect width="{W}" height="{H}" fill="#ffffff"/>\n'
            + cell(PAD, 40, ["dcfootprint: layers, modules and what each one does"], 22, False, "#111827", "700") + "\n"
            + cell(PAD, 68, ["Facility-month carbon and scarcity-weighted water for India, the US and the EU, and the "
                             "decisions built on it (Q1 siting, Q2 harm scorecard, Q3 routing bound)."],
                   13.5, False, "#374151") + "\n"
            + f'<rect x="{PAD}" y="86" width="{W - 2 * PAD}" height="34" rx="8" fill="#eef2ff" stroke="#4338ca" stroke-opacity="0.4"/>\n'
            + cell(PAD + 12, 108, ["CONFIG  parameters.yaml: energy · water_onsite · water_grid · grid · scarcity · "
                                   "levers · routing · siting · scorecard · equity · uncertainty · region_config   "
                                   "+ legal_constraints.csv · policy_sources.csv · place_name_crosswalk.csv"],
                   12, False, "#312e81", "600") + "\n")
    return head + heads + "\n" + "\n".join(body) + "\n" + foot + "\n</svg>\n"


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "architecture_flow.svg"
    out.write_text(build(), encoding="utf-8")
    print("wrote", out)
