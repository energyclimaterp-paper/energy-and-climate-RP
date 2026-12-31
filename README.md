# Carbon emissions and water-scarcity impacts of data centres in India and the United States

Code, data and results behind the paper **"Reporting and reducing the carbon emissions and water-scarcity impacts of data centres: A site-level analysis
of India and the United States"**, written for the special issue on computing and digitalization of *Energy and Climate Change*.

The paper asks what data centres need to report for their carbon emissions and their use of scarce water to be assessed. Its three parts are three steps
in the code:

1. **Account.** The electricity, carbon emissions and water of every site in every month. Each litre, at the site and at the power plants behind its
   electricity, is weighted by the water scarcity of its river basin and month (AWARE 2.0).
2. **Reporting test.** How much of the uncertainty about a site is left once it reports a given figure, and under nine existing reporting rules.
3. **Load shifting.** What happens when a part of the computing moves between an operator's own sites, steered by scarce water, carbon emissions or both.

| Region | Unit | Coverage | Year |
|---|---|---|---|
| India | Site | 105 colocation sites (from the list released here) | 2024 |
| United States | Site | 204 colocation sites (Compute Atlas, sizes checked) | 2024 |
| European Union | Country | 21 reporting member states (Energy Efficiency Directive reports) | 2023 |

## Results

The tables are in [`dcfootprint/results/paper/`](dcfootprint/results/paper/), all of them in one file in
[`RESULTS.md`](dcfootprint/results/paper/RESULTS.md). [`docs/results_guide.md`](docs/results_guide.md) names the file behind each table, figure and number
of the paper, and [`docs/methodology.md`](docs/methodology.md) describes the method.

## Layout

```text
.
├── README.md                         # This file
├── LICENSE                           # MIT licence (code)
├── LICENSE-DATA.md                   # CC BY 4.0 (India list, results, figures)
├── docs/
│   ├── methodology.md                # Pipeline layers and equations
│   ├── data_sources.md               # Input datasets, versions, and licence notes
│   ├── results_guide.md              # Each table, figure and number of the paper -> its file
│   ├── earlier_rounds.md             # The project's earlier phase, kept as a record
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
│   ├── experiments/                  # paper_tables.py, paper_figures.py, paper_tests/ and earlier checks
│   └── results/
│       ├── paper/                    # The paper's results: tables, figures/ and tests/
│       ├── round5_final/             # Frozen snapshot of the earlier phase
│       ├── round7_fixes/             # Round-7 bug fixes and consistency checks
│       ├── audit_ablations/          # One-factor ablations on the round-7 accounts
│       └── generation_basis_check/   # India generation-carbon-basis sensitivity
├── runs/
│   ├── forecast_benchmark_2026-09-28/
│   │                                   # Seven models, 66 account-zone series
│   └── nexus_llm_2026-09-28/
│                                       # LLM multi-agent forecaster (Appendix C)
├── figures/                          # Figures of the earlier phase and their scripts
└── tables/                           # Tables of the earlier phase
```

## Quick start

### Requirements

- Python 3.11
- Git
- Raw input datasets, downloaded separately as described in [`data/README.md`](data/README.md)

### 1. Create a virtual environment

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

### 2. Run the tests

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

### 3. Download the raw data

Follow the instructions in [`data/README.md`](data/README.md) and place the required input files in `data/`.

### 4. Build the paper's results

```bash
PYTHONPATH=dcfootprint/src .venv/bin/python dcfootprint/experiments/paper_tables.py      # the accounts and all tables, about a minute
PYTHONPATH=dcfootprint/src .venv/bin/python dcfootprint/experiments/paper_figures.py     # the charts and maps, about five minutes
```

The longer tests behind Sections 4.2 to 4.5 and Appendices B to D are in
[`dcfootprint/experiments/paper_tests/`](dcfootprint/experiments/paper_tests/), each with its usage at the top of the file. On Windows, use
`.venv\Scripts\python` instead of `.venv/bin/python`.

## How the results are checked

- **Test suite:** about 250 tests of the calculations and of the input data. Those that need the raw data are
  skipped without them.
- **One site by hand:** `spotcheck_trace.py` works out a site from the raw files, step by step and without the project's functions, and compares all sites
  with the account.
- **Operators' reports:** the estimates are set against the figures that three Indian operators publish (`02`, `02c`), and the reporting test is repeated
  with two real reports (`tests/real_reports.csv`). These reports also inform the averages of the account, so this is no independent validation.
- **Other assumptions:** `10h_all_tests.csv` lists every robustness test, also those in which a finding gets weaker or turns.
- **Run manifest:** `run_manifest.json` holds the settings, the commit and the package versions behind the tables.

## Scope

- The sites are colocation sites, for which operators rent out space and power. India's list covers the sites with a published size.
- Sizes, locations and grids are data. Utilisation, PUE and WUE are averages, as operators rarely publish them for single sites, so the values for single
  sites are estimates.
- Carbon emissions in India and the US count the burning of fuel. The EU's figures cover the whole life cycle of its power plants, so the two can't be
  compared.
- Load shifting uses the average carbon and water of each grid, month by month.

## The project's earlier phase

The folders `results/round5_final/` to `results/round7_fixes/`, `figures/`, `tables/` and `runs/` belong to an earlier question of the project. They are
kept as a record and described in [`docs/earlier_rounds.md`](docs/earlier_rounds.md). The paper's results don't rest on them.

## Licence and citation

- **Code:** MIT licence. See [`LICENSE`](LICENSE).
- **India facility list, result tables, figures, and benchmark outputs:** CC BY 4.0. See [`LICENSE-DATA.md`](LICENSE-DATA.md).
- **Third-party datasets:** Retain their respective licences; restrictions may also apply to derived values. See [`docs/data_sources.md`](docs/data_sources.md).

Citation details will be added upon publication.
