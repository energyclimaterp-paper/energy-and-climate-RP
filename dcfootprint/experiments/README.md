# experiments/

Scripts outside the main pipeline: verification checks, tables for the paper and the forecasting benchmark.
The paper needs `paper_tables.py`, `paper_figures.py` and the tests in `paper_tests/`. Run them from the repository root, for example
`PYTHONPATH=dcfootprint/src python dcfootprint/experiments/method_rerank.py`.

## The paper's results

| Script | What it does |
|---|---|
| `paper_tables.py` | builds the three accounts from the raw data and writes every results table → `results/paper/` (about a minute) |
| `paper_figures.py [names]` | draws the paper's charts (Matplotlib, Seaborn) and maps (Cartopy, GeoPandas) from these tables and the input data, each as PDF and PNG with the values it shows as CSV → `results/paper/figures/` (about three minutes, and two more the first time for the 600 versions of the load-shifting test, which are kept). `10h_all_tests.csv` gathers every test of the paper's Tables D.3 to D.5 |

## The paper's longer tests: `paper_tests/`

They use the functions of the package and of `paper_tables.py`, whose results they need, and print their results. The printed results behind the paper are in
`results/paper/tests/`, with the name of the script and the region. Times are for four processes.

| Script | What it tests | In the paper | Time |
|---|---|---|---|
| `single_sites.py` | how far scarce water per kWh differs between India's sites | 4.1 | seconds |
| `range_of_the_sums.py` | the range of India's two sums | 4.1, D.2 | seconds |
| `real_reports.py` | the reporting test with two real reports | 4.2, B.2 | half a minute |
| `grid_cases.py` | what both totals leave in each case of India's grid | B.3 | half a minute |
| `rules_for_the_public.py` | what each reporting rule leaves for the public | Table 5 | half a minute |
| `rule_by_rule.py <region>` | the combined rule against each other steering rule, version by version | 4.4 | half a minute |
| `shifting_versions.py <region>` | load shifting by India's grid cases, and the data of the planner | Tables C.1, C.2 | half a minute |
| `reporting_tests.py <region> [lists]` | the reporting test under other assumptions, single operators, empty servers | 4.5, Table D.4 | minutes |
| `shifting_tests.py <region> [lists]` | load shifting under other assumptions | 4.5, Table D.5 | minutes |
| `us_colocation_values.py` | the US sites with the PUE and the WUE that a national report gives for colocation | 4.5 | minutes |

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

## Tables and inputs of the earlier phase

| Script | What it does |
|---|---|
| `method_rerank.py` | physical vs scarcity-weighted ranking (paper Table 5) → `tables/method_rerank.csv` |
| `extract_eu_tables.py` | rebuilds `config/eu_member_state_2023.csv` from the EED report PDF and checks it against the report's totals |

## Forecasting benchmark (earlier phase)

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
