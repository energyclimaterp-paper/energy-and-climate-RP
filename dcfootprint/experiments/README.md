# experiments/

Scripts outside the main pipeline: verification checks, tables for the paper and the forecasting benchmark.
Only `paper_tables.py` and `paper_figures.py` are needed for the paper's results. Run them from the repository root, for example
`PYTHONPATH=dcfootprint/src python dcfootprint/experiments/method_rerank.py`.

## The paper's results

| Script | What it does |
|---|---|
| `paper_tables.py` | builds the three accounts from the raw data and writes every results table → `results/paper/` (about a minute) |
| `paper_figures.py [names]` | draws the paper's charts (Matplotlib, Seaborn) and maps (Cartopy, GeoPandas) from these tables and the input data, each as PDF and PNG with the values it shows as CSV → `results/paper/figures/` (about three minutes, and two more the first time for the 600 versions of the load-shifting test, which are kept). `10h_all_tests.csv` gathers every test of the paper's Tables D.1 to D.3 |

## Verification

| Script | What it does |
|---|---|
| `determinism_check.py` | compares two clean runs file by file (writes `DETERMINISM.md`) |
| `spotcheck_trace.py "<site>" --month 4` | works out one Indian site by hand from the raw files, step by step, without the project's functions, then all sites against the paper's account (under a minute) |
| `compare_results.py <dir_a> <dir_b>` | compares two results folders file by file, CSVs numerically |
| `gadm_gem_state_check.py` | checks GEM power-plant state labels against GADM boundaries |
| `robustness_round6.py` | validation against operator reports, US on eGRID + EIA, routing Monte Carlo, forecast value for routing, climate WUE, location sensitivity → `results/round6_robustness/` |
| `robustness_round7.py` | round-7 fixes (capacity basis, ZLD physics, cold-weather WUE, siting carbon basis, Sobol, groundwater scope, status-quo baseline) and consistency checks → `results/round7_fixes/` |
| `audit_ablations.py` | one factor at a time on the frozen round-7 accounts (utilisation, WUE, cooling technology, carbon basis, renewable-mandate credit, decision rule, dry-cooling penalty, routing structure, US capacity basis and facility type, AWARE cap, hydro and EWIF, Q2 cut-offs, ZLD physics, routing MC bands, geocode radius, groundwater placement): what each factor moves → `results/audit_ablations/` |
| `routing_ci_timing.py --out DIR` | Matched India and US routing replays with alternative carbon decision prices |
| `india_timing_structure.py DIR` | India forecast timing crossed with utilization and flexible load |
| `epoch_crosscheck.py` | US coverage of the Epoch AI frontier datacenter list (`us/epoch_crosscheck.md`) |

## Paper tables and inputs

| Script | What it does |
|---|---|
| `method_rerank.py` | physical vs scarcity-weighted ranking (paper Table 5) → `tables/method_rerank.csv` |
| `extract_eu_tables.py` | rebuilds `config/eu_member_state_2023.csv` from the EED report PDF and checks it against the report's totals |

## Forecasting benchmark (paper Section 4.9, Table 8, Appendix C)

| Script | What it does |
|---|---|
| `forecast_metrics.py` | the 10 metrics (MAE, RMSE, WMAPE, bias, MASE, sMAPE, MedAE, Pearson r, PICP, CRPS) |
| `forecast_benchmark.py` | runs every model on one grid and one set of windows → `runs/forecast_benchmark_2026-09-28/` |
| `score_nexus_llm.py` | scores the LLM forecaster's runs → `runs/nexus_llm_2026-09-28/` |
| `forecast_exhibit.py` | builds `results/forecast_simple_vs_complex.{md,csv}` from the benchmark run |
| `forecast_significance.py` | scale-free skill (geometric mean of relative RMSE) and Holm-corrected Wilcoxon tests across series, with the SARIMA naive fallback → `results/round7_fixes/forecast_significance.{md,csv}` |

The benchmark needs a Python environment with torch, chronos-forecasting and timesfm, and reads its input series
from the preliminary experiment's series file (`DCF_GAT_DIR`), which is not part of this release. The scored
outputs are included in `runs/`.
