# The project's earlier phase

Until November 2026 the project asked another question: whether load shifting lowers carbon emissions and scarcity-weighted water at the same time, and
where data centres should be built. Its pipeline, its frozen results and its map of files are kept here as a record. **The paper's results don't rest on
them.** They come from the checked data of December 2026 and stand in [`dcfootprint/results/paper/`](../dcfootprint/results/paper/)
(map: [`results_guide.md`](results_guide.md)). Please don't quote the figures below.

## Results of the earlier rounds

All figures below come from the snapshot [`dcfootprint/results/round5_final/`](../dcfootprint/results/round5_final/).

| Result | India | United States | European Union |
|---|---:|---:|---:|
| Annual carbon emissions | 3.63 Mt CO₂ | 16.0 Mt CO₂ | 3.35 Mt CO₂e |
| Annual scarcity-weighted water | 847 million m³-eq | 2.51 billion m³-eq | 137 million m³-eq |
| Load shifting: water change (30% of load movable) | −21.7% | −29.3% | Not run (no site locations) |
| Load shifting: carbon change (30% of load movable) | +1.9% | −10.2% | Not run (no site locations) |

Key findings:

- **60–82%** of scarcity-weighted water use occurs off-site, at power plants.
- **59%** of the water India's datacenters draw on site (scarcity-weighted) falls on over-exploited aquifers (round 7; round 5 reported 63% by also counting power-plant water drawn in other basins).
- None of the 22 instruments in the policy registry mandates carbon intensity, marginal carbon, scarcity-weighted water, or AI-inference attribution (the registry's other 4 rows are reference documents).

### Corrections since the canonical snapshot

Two later rounds revise the numbers above; `round5_final/` itself is frozen.
[`round6_robustness/`](../dcfootprint/results/round6_robustness/) adds validation against operator reports, US eGRID/EIA plant data, a routing Monte Carlo and climate-dependent WUE.
[`round7_fixes/`](../dcfootprint/results/round7_fixes/) fixes six bugs: India capacities stated as total facility power were treated as IT capacity, zero liquid discharge was credited with 92% of on-site water instead of the recovered blowdown (18%), siting used a different carbon basis from the account, the climate WUE rose in cold weather, the Sobol estimator was biased, and the groundwater overlay counted power-plant water against local aquifers.

| Result (round 7) | India | United States |
|---|---:|---:|
| Annual carbon emissions | 3.29 Mt CO₂ | 16.2 Mt CO₂ |
| Annual scarcity-weighted water | 699 million m³-eq | 2.25 billion m³-eq |
| Load shifting, Lyapunov: carbon change (90% Monte Carlo interval) | +1.3% (+0.4 to +1.8%) | −2.7% (−4.1 to −1.6%) |
| Load shifting, Lyapunov: scarcity-weighted water change | −22.6% | −30.0% |
| Load shifting, offline oracle: carbon change | +0.7% (carbon up in 90% of draws) | −3.4% |

## Running the earlier pipeline

Execute these commands from the repository root.

**India:**

```bash
PYTHONPATH=dcfootprint/src .venv/bin/python -m dcfootprint.pipeline
```

**United States and European Union:**

```bash
PYTHONPATH=dcfootprint/src .venv/bin/python -m dcfootprint.regions US EU
```

On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`. If `PYTHONPATH` is not set in your shell, use the equivalent environment-variable syntax for your platform.

Fresh runs write results to `dcfootprint/results/`. The frozen `round5_final/` snapshot is not overwritten.
A failed stage leaves an exit status of 1, even if other stages produced artifacts. Do not use a partial run
for paper tables; check the stage summary and start from a clean checkout to avoid mixing in older outputs.

### Its figures

```bash
.venv/bin/python figures/scripts/fig1_framework.py
.venv/bin/python figures/scripts/make_figures.py
```

On Windows, replace `.venv/bin/python` with `.venv\Scripts\python`.

Each run prints a stage-by-stage status table. Every hand-off between pipeline stages is validated against a data contract using Pandera. A failed contract causes the relevant stage to fail.

## Checks of that phase

The project includes the following checks and supporting records:

- **Determinism:** Two clean runs produced identical outputs across 60 text files and six Parquet tables. See [`DETERMINISM.md`](../dcfootprint/results/round5_final/DETERMINISM.md).
- **Independent traceability check:** Three Indian facilities were recomputed directly from source files without using the pipeline's own functions, with zero discrepancies. See [`SPOTCHECK.md`](../dcfootprint/results/round5_final/SPOTCHECK.md).
- **Calibration:** Bottom-up totals were compared with CEEW/JLL for Indian capacity, LBNL for US energy, and EU reporting coverage. See [`docs/results_guide.md`](results_guide.md).
- **Uncertainty analysis:** 4,000 Monte Carlo draws per region, with first-order and total Sobol indices from a Saltelli design and bootstrap intervals (round 7). See `uncertainty.json` in the relevant results.
- **Run manifest:** every pipeline and robustness run writes `run_manifest.json` with the exact `parameters.yaml`, its SHA-256, the commit and the package versions.

## Scope of that phase

- **Load shifting:** The routing analysis is a diagnostic bound based on stylised demand, not a deployable scheduler.
- **Coverage:** Absolute totals are lower bounds because facility and reporting coverage is partial in every region.
- **Carbon accounting:** India uses the regional grid's fuel mix and the measured emissions of its own power stations (CEA); until round 7 it used Electricity Maps. The US uses eGRID plant output rates and EIA monthly generation. Both count burning fuel only. The EU is a separate country-tier account in life-cycle CO₂e. Compare like with like.
- **Forecasting and routing:** India's consumption-basis routing transfers a forecast's relative error onto the observed CI for the evaluation month. It is a retrospective sensitivity, not a forward-only test. See the [code review and rerun checklist](review_followups.md).
- **Policy review:** The policy registry reflects English-language sources accessible in September 2026.
- **EU load shifting:** The analysis was not run because site-level locations were unavailable.

## Map of that phase's draft to its files

Every number in that draft came from the canonical snapshot
[`dcfootprint/results/round5_final/`](../dcfootprint/results/round5_final/) (below: `R5/`), unless another file is
named. India files sit at the top of `R5/`; US and EU files are in `R5/us/` and `R5/eu/`.

### Tables

| Paper | Content | Source |
|---|---|---|
| Table 1 | Datasets | [`docs/data_sources.md`](data_sources.md) |
| Table 2 | Account parameters | `dcfootprint/config/parameters.yaml` |
| Table 3 | Routing results against a static allocation | `R5/routing_comparison.csv`, `R5/us/routing_comparison.csv` |
| Table 4 | The account by region | `R5/RESULTS_FULL.md`, `R5/us/RESULTS_FULL.md`, `R5/eu/RESULTS_FULL.md`, `R5/india_account_summary.csv`, `R5/us/us_account_summary.csv`, `R5/eu/eu_account_summary.csv` |
| Table 5 | Physical vs scarcity-weighted ranking | [`tables/method_rerank.csv`](../tables/method_rerank.csv) (`experiments/method_rerank.py`) |
| Table 6 | Mandates by axis and region | `R5/regulation_matrix.csv`, `R5/policy_registry.csv` |
| Table 7 | Lever savings | `R5/lever_savings.csv`, `R5/us/lever_savings.csv`, `R5/eu/lever_savings.csv` |
| Table 8 | Forecast skill vs seasonal naive | `R5/forecast_simple_vs_complex.md` / `.csv` |
| Appendix A | Ember, Electricity Maps, Aqueduct and ATLAS coverage | raw inputs in `data/` (see `data/README.md`) |
| Appendix B | Preliminary graph-based forecasting experiment | reported in the paper only; not part of this release |
| Appendix C | LLM forecaster | [`runs/nexus_llm_2026-09-28/`](../runs/nexus_llm_2026-09-28/) |

### Figures

All figures are in [`figures/`](../figures/) and are redrawn by `figures/scripts/`.

| Paper | File | Data |
|---|---|---|
| Figure 1 | `fig1_framework.png` | diagram (`fig1_framework.py`) |
| Figure 2 | `fig2a_india_routing.png`, `fig2b_us_routing.png` | `R5/routing_*.csv`, `R5/us/routing_*.csv` |
| Figure 3 | `fig3_india_scarcity_map.png` | `R5/outputs/account_facility_month.parquet`, AWARE |
| Figure 4 | `fig4a_us_scarcity_map.png`, `fig4b_eu_scarcity_map.png` | `R5/outputs/account_us.parquet`, `account_eu.parquet` |
| Figure 5 | `fig5_levers.png` | `lever_savings.csv` (three regions) |
| Figure 6 | `fig6a_india_siting_map.png`, `fig6b_us_siting_map.png`, `fig6c_eu_siting_map.png` | `q1_siting.csv` (three regions) |

### Headline numbers

| Claim | Value | Source |
|---|---|---|
| Account totals | India 3.63 Mt CO₂, 847 M m³-eq; US 16.0 Mt, 2.51 bn m³-eq; EU 3.35 Mt CO₂e, 137 M m³-eq | `R5/cross_region_summary.md`, `*_account_summary.csv` |
| Off-site share of scarcity-weighted water | 60%–82% | `R5/cross_region_summary.md` |
| Routing, US | water −29.3%, carbon −10.2% | `R5/us/routing_comparison.csv`; `R5/ROUND5_REPORT.md` |
| Routing, India | water −21.7%, carbon +1.9%, peak overdraft 545,700 m³ | `R5/routing_comparison.csv`; `R5/ROUND5_REPORT.md` |
| India burden on over-exploited aquifers | 63% (536 of 846.6 M m³-eq) | `R5/q2_equity_groundwater.md` |
| Concentration | Tamil Nadu 36% of India's burden on 21% of capacity; Arizona 38% of the US burden on 6% | `R5/india_account_summary.csv`, `R5/us/us_account_summary.csv` |
| Mandates | 0 of 4 axes in every region | `R5/regulation_matrix.csv` |
| Levers, India | efficiency standard −36.6% water, −18.8% carbon; zero liquid discharge −36.9% water; coastal cooling −17.3% water | `R5/lever_savings.csv` |
| Levers, US | efficiency standard −31.4% water, −12.9% carbon; zero liquid discharge −29.3% water | `R5/us/lever_savings.csv` |
| Levers, EU | zero liquid discharge −16.4%; efficiency standard −6.9% | `R5/eu/lever_savings.csv` |
| Calibration and coverage | India vs CEEW/JLL, US vs LBNL, EU coverage | `R5/RESULTS_FULL.md`, `R5/us/calibration.json`, `R5/eu/calibration.json` |
| Uncertainty | Monte Carlo bands, Sobol indices, no-hydro variant | `R5/uncertainty.json`, `R5/us/uncertainty.json`, `R5/eu/uncertainty.json` |
| Seasonality | monthly profile of carbon and water | `R5/seasonal_profile.md` / `.csv` (and `us/`, `eu/`) |
| Siting | ranks and scenario ranks | `R5/q1_siting.csv`, `q1_siting_scenarios.csv`, `q1_siting_small_grids.csv` (each region) |
| Harm scorecard | flagged facilities and recommended lever | `R5/q2_scorecard.csv` (each region) |
| India carbon, generation basis | sensitivity to the carbon basis | [`results/generation_basis_check/`](../dcfootprint/results/generation_basis_check/) |
| US coverage of frontier AI campuses | Epoch AI cross-check | `R5/us/epoch_crosscheck.md` |
| Forecasting benchmark | all models, 66 series | `R5/forecast_simple_vs_complex.md`, [`runs/forecast_benchmark_2026-09-28/`](../runs/forecast_benchmark_2026-09-28/) |
| Retrieval check of the gap matrix | 15 documents, 1,056 passages | `R5/rag_axis_audit.md`, `R5/policy_corpus.csv` |

### Run evidence

| File | What it shows |
|---|---|
| `R5/DETERMINISM.md` | two clean runs identical file by file |
| `R5/SPOTCHECK.md` | three Indian facilities recomputed independently, 0 discrepancies |
| `R5/ROUND5_REPORT.md` | every result file compared with the previous snapshot under a rule fixed before the run |
| `R5/logs/` | console logs of both runs |

### Note on the policy registry

`dcfootprint/config/legal_constraints.csv` and `policy/registry.py` now carry a source link for every registry
entry, and the Minnesota entry describes the law as enacted. The frozen `R5/policy_registry.csv` predates these
edits. They change no number, legal limit or matrix cell.

### Revisions after the canonical snapshot

The paper draft quotes `R5/`.
Two later rounds revise it, and the paper should move to the round-7 numbers before submission.
Below, `R7/` is [`dcfootprint/results/round7_fixes/`](../dcfootprint/results/round7_fixes/).

| Paper item | Revised value | File |
|---|---|---|
| Table 3, routing | India Lyapunov +1.3% carbon, -22.6% water; oracle +0.7%; US -2.7% (static) or -1.9% (status quo) | `R7/headline_steps.csv`, `R7/*/routing_comparison.csv` |
| Routing intervals | India Lyapunov carbon up in 98% of 1,000 draws, oracle in 90% | `R7/*/routing_mc_summary.json` |
| Carbon-water basis check | India on the generation basis for both: Lyapunov +1.4%, oracle +1.3% | `R7/headline_steps.csv` |
| Table 4, India account | 872 MW IT, 3.29 Mt CO2, 21.2 Mm3, 699 Mm3-eq, off-site 66% | `R7/india/account_totals.json` |
| Table 7, levers | ZLD 6.3% / 4.3% / 3.3%; efficiency standard 30.0% / 21.8% / 6.9% | `R7/*/lever_savings.csv` |
| Harm scorecard | efficiency standard recommended for 16/16 India, 50/53 US, 4/4 EU flagged facilities | `R7/*/q2_scorecard_summary.json` |
| Siting | top cells flip with the carbon basis and with Gujarat's renewable rule; existing hubs mostly bottom half | `R7/india/q1_siting_rerank.csv` |
| Groundwater | 59.0% over-exploited, 70.6% semi-critical or worse (on-site water) | `R7/india/groundwater_equity.json` |
| Sobol indices | Saltelli/Jansen with intervals; India utilisation 0.66, WUE 0.16; US hydro 0.29 | `R7/*/uncertainty.json` |
| Table 8, forecasting | scale-free skill with Holm-corrected tests | `R7/forecast_significance.md` |
| Registry | 22 instruments + 4 reference documents | `policy/registry.py` |

The full list of changes, and what is still open, is in [`R7/README.md`](../dcfootprint/results/round7_fixes/README.md).
