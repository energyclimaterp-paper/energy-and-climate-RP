# Datacenter Carbon and Scarcity-Weighted Water: India, United States, European Union

Code, data, and results for the paper **"Co-benefit or trade-off: the limits of shifting datacenter load for carbon and scarcity-weighted water in India, the United States and the European Union"** (*Energy and Climate Change*, special issue on computing and digitalization).

> **Visibility:** this repository is private while the paper is being prepared, and **it will be made public when
> the paper is submitted**. The version the paper uses will also be archived with a DOI.
>
> **Team notes:** the team's session notes and paper materials are kept in a separate private repository,
> `energyclimaterp-paper/counterfactual-policy`. Team members clone it into `context/`, which this repository
> ignores.

The pipeline builds a monthly account of energy, carbon, and water for every datacenter, weights water consumption by scarcity in the river basin where it is used (both on-site and at the power plants supplying the grid), and uses that account to evaluate load shifting, mitigation levers, siting, and the reach of current regulation.

| Region | Unit | Coverage | Year |
|---|---|---|---|
| India | Facility | 105 colocation facilities (from the list released here) | 2024 |
| United States | Facility | 204 colocation facilities (Compute Atlas, sizes checked) | 2024 |
| European Union | Country | 21 reporting member states (Energy Efficiency Directive reports) | 2023 |

## Current Results

The paper's results on the checked data are in [`dcfootprint/results/paper/RESULTS.md`](dcfootprint/results/paper/RESULTS.md):
105 Indian sites, 204 US colocation sites and 21 EU countries. In December 2026 every running Indian site and the larger
US sites were checked at the source, and the power plants' carbon and water were corrected ([`docs/methodology.md`](docs/methodology.md)).
Load shifting was rebuilt on these data (tables 08e to 08o): its earlier figures below, a trade-off in India among them, no longer hold.
**The figures below are from the project's earlier rounds and are kept as a record; don't quote them.**

## Earlier Rounds

All figures below come from the snapshot [`dcfootprint/results/round5_final/`](dcfootprint/results/round5_final/).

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

The paper's tables, figures, and reported values are mapped to their source files in [`docs/results_guide.md`](docs/results_guide.md).

### Corrections since the canonical snapshot

Two later rounds revise the numbers above; `round5_final/` itself is frozen.
[`round6_robustness/`](dcfootprint/results/round6_robustness/) adds validation against operator reports, US eGRID/EIA plant data, a routing Monte Carlo and climate-dependent WUE.
[`round7_fixes/`](dcfootprint/results/round7_fixes/) fixes six bugs: India capacities stated as total facility power were treated as IT capacity, zero liquid discharge was credited with 92% of on-site water instead of the recovered blowdown (18%), siting used a different carbon basis from the account, the climate WUE rose in cold weather, the Sobol estimator was biased, and the groundwater overlay counted power-plant water against local aquifers.

| Result (round 7) | India | United States |
|---|---:|---:|
| Annual carbon emissions | 3.29 Mt CO₂ | 16.2 Mt CO₂ |
| Annual scarcity-weighted water | 699 million m³-eq | 2.25 billion m³-eq |
| Load shifting, Lyapunov: carbon change (90% Monte Carlo interval) | +1.3% (+0.4 to +1.8%) | −2.7% (−4.1 to −1.6%) |
| Load shifting, Lyapunov: scarcity-weighted water change | −22.6% | −30.0% |
| Load shifting, offline oracle: carbon change | +0.7% (carbon up in 90% of draws) | −3.4% |

## Repository Layout

```text
.
├── README.md                         # This file
├── LICENSE                           # MIT licence (code)
├── LICENSE-DATA.md                   # CC BY 4.0 (India list, results, figures)
├── docs/
│   ├── methodology.md                # Pipeline layers and equations
│   ├── data_sources.md               # Input datasets, versions, and licence notes
│   ├── results_guide.md              # Paper table/figure/value -> source file
│   └── architecture_flow.svg         # Architecture diagram
├── data/                             # Raw third-party inputs (not included)
│   └── README.md                     # Data acquisition instructions
├── datasets/
│   └── india_dc_facilities/          # Open India datacenter list
├── dcfootprint/                      # Python package
│   ├── pyproject.toml                # Dependencies and project configuration
│   ├── config/                       # Assumptions, parameters, legal limits, policy sources
│   ├── src/dcfootprint/              # Pipeline implementation, layers L0-L9
│   ├── tests/                        # pytest suite
│   ├── experiments/                  # Checks, robustness runs, ablations, forecasting benchmark
│   └── results/
│       ├── paper/                    # The paper's results tables, on the checked data
│       ├── round5_final/             # Frozen snapshot of the earlier phase
│       ├── round7_fixes/             # Round-7 bug fixes and consistency checks
│       ├── audit_ablations/          # One-factor ablations on the round-7 accounts
│       └── generation_basis_check/   # India generation-carbon-basis sensitivity
├── runs/
│   ├── forecast_benchmark_2026-09-28/
│   │                                   # Seven models, 66 account-zone series
│   └── nexus_llm_2026-09-28/
│                                       # LLM multi-agent forecaster (Appendix C)
├── figures/                          # Paper figures (PNG, 300 dpi) and scripts
└── tables/                           # Tables generated from the canonical snapshot
```

## Working on This Repository

The team's full rules, with the checks to run before each commit and the checklist for going public, are in the
private notes (`context/GITHUB_RULES.md`). In short:

1. **No AI attribution** in commits, pull requests, comments or releases:
   - no `Co-Authored-By` or `Claude-Session` lines;
   - no "Generated with" footers;
   - commits under the author's own name, never an AI identity.
2. **Never commit** keys, tokens, data, downloaded papers, team notes or personal information (email addresses,
   personal file paths). `.gitignore` covers `data/`, `*.key`, `.env` and `context/`, but check `git status` and the
   staged files before every commit.
3. **One verified change per commit**, with a before-and-after comparison when numbers move.
4. **Result snapshots in `dcfootprint/results/` are immutable**: a new canonical run gets a new folder.
5. **Code changes go through a branch and a pull request.** Never push to or merge into `main` without the team's
   agreement.
6. **Visibility:** private until the paper is submitted, then public. Only the owner account `energyclimaterp-paper`
   can change it.
7. **Starting a work session (team members):** with the notes cloned into `context/`, read
   `context/HANDOVER_BRIEF.md`, then `context/GITHUB_RULES.md`, then `context/handoff_2026-12-22/00_START_HERE.md`.

## Quick Start

### Requirements

- Python 3.11
- Git
- Raw input datasets, downloaded separately as described in [`data/README.md`](data/README.md)

### 1. Create a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e "dcfootprint[dev]"
```

**macOS/Linux:**

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -e "dcfootprint[dev]"
```

### 2. Run the Tests

The default checks run without raw inputs; tests that need external data are skipped with a reason.
GitHub Actions runs the offline suite and Ruff on Python 3.11 and 3.12.

**Windows (PowerShell):**

```powershell
.venv\Scripts\python -m pytest dcfootprint/tests -q
```

**macOS/Linux:**

```bash
.venv/bin/python -m pytest dcfootprint/tests -q
```

### 3. Download the Raw Data

Follow the instructions in [`data/README.md`](data/README.md) and place the required input files in `data/`.

### 4. The Paper's Results, in One Command

```bash
PYTHONPATH=dcfootprint/src .venv/bin/python dcfootprint/experiments/paper_tables.py
```

It builds the three accounts from the raw data, checks them against operators' reports, tests what each reported number
reveals, applies each reporting law, and writes every table to `dcfootprint/results/paper/` (about a minute). Any failure
stops the run. `paper_figures.py`, in the same folder, then draws the charts and maps from these tables into
`dcfootprint/results/paper/figures/`, with the values behind each of them as CSV. The pipeline below also runs the siting, load-shifting and forecasting modules of the project's earlier
phase; the paper uses three of them as examples of decisions that need the missing numbers.

### 5. Run the Pipeline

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

### 6. Generate the Figures

```bash
.venv/bin/python figures/scripts/fig1_framework.py
.venv/bin/python figures/scripts/make_figures.py
```

On Windows, replace `.venv/bin/python` with `.venv\Scripts\python`.

Each run prints a stage-by-stage status table. Every hand-off between pipeline stages is validated against a data contract using Pandera. A failed contract causes the relevant stage to fail.

## Validation and Reproducibility

The project includes the following checks and supporting records:

- **Determinism:** Two clean runs produced identical outputs across 60 text files and six Parquet tables. See [`DETERMINISM.md`](dcfootprint/results/round5_final/DETERMINISM.md).
- **Independent traceability check:** Three Indian facilities were recomputed directly from source files without using the pipeline's own functions, with zero discrepancies. See [`SPOTCHECK.md`](dcfootprint/results/round5_final/SPOTCHECK.md).
- **Calibration:** Bottom-up totals were compared with CEEW/JLL for Indian capacity, LBNL for US energy, and EU reporting coverage. See [`docs/results_guide.md`](docs/results_guide.md).
- **Uncertainty analysis:** 4,000 Monte Carlo draws per region, with first-order and total Sobol indices from a Saltelli design and bootstrap intervals (round 7). See `uncertainty.json` in the relevant results.
- **Run manifest:** every pipeline and robustness run writes `run_manifest.json` with the exact `parameters.yaml`, its SHA-256, the commit and the package versions.

## Scope and Limitations

- **Load shifting:** The routing analysis is a diagnostic bound based on stylised demand, not a deployable scheduler.
- **Coverage:** Absolute totals are lower bounds because facility and reporting coverage is partial in every region.
- **Carbon accounting:** India uses the regional grid's fuel mix and the measured emissions of its own power stations (CEA); until round 7 it used Electricity Maps. The US uses eGRID plant output rates and EIA monthly generation. Both count burning fuel only. The EU is a separate country-tier account in life-cycle CO₂e. Compare like with like.
- **Forecasting and routing:** India's consumption-basis routing transfers a forecast's relative error onto the observed CI for the evaluation month. It is a retrospective sensitivity, not a forward-only test. See the [code review and rerun checklist](docs/review_followups.md).
- **Policy review:** The policy registry reflects English-language sources accessible in September 2026.
- **EU load shifting:** The analysis was not run because site-level locations were unavailable.

## Licence and Citation

- **Code:** MIT licence. See [`LICENSE`](LICENSE).
- **India facility list, result tables, figures, and benchmark outputs:** CC BY 4.0. See [`LICENSE-DATA.md`](LICENSE-DATA.md).
- **Third-party datasets:** Retain their respective licences; restrictions may also apply to derived values. See [`docs/data_sources.md`](docs/data_sources.md).

Citation details will be added upon publication.
