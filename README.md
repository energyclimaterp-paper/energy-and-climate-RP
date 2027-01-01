# Carbon emissions and water scarcity: data centres in India and the United States

[![tests](https://github.com/energyclimaterp-paper/energy-and-climate-RP/actions/workflows/tests.yml/badge.svg)](https://github.com/energyclimaterp-paper/energy-and-climate-RP/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
[![Code: MIT](https://img.shields.io/badge/code-MIT-2A9D8F)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-E9C46A)](LICENSE-DATA.md)

**What do data centres have to report before anyone can know their real carbon and water burden, and how can this burden be reduced?**

This repository holds the code, the data and the results of a study of 309 colocation data centres, 105 in India and 204 in the United States. It includes an
open, checked list of data centres in India. The paper itself is not part of it.

![How the study works: from the input data to the estimates of every site, the reporting test and load shifting](docs/images/architecture.png)

**Contents:** [What is in here](#what-is-in-here) · [Main results](#main-results) · [How to use it](#how-to-use-it) · [Folders](#folders) ·
[Data made for this study](#data-made-for-this-study) · [Notebooks](#notebooks) · [Checks](#how-the-results-are-checked) · [Limits](#limits) ·
[Licence](#licence-and-citation)

## What is in here

| Part | Question | Code |
|---|---|---|
| **1. Estimates of every site** | How much electricity, carbon and water does a site cause in each month, at the site and at the power plants behind it? Each litre is weighted by the water scarcity of its river basin (AWARE 2.0). | [`account/`](dcfootprint/src/dcfootprint/account/) |
| **2. Reporting test** | How much better is a site known once it reports PUE and WUE, or its yearly electricity and on-site water? What do nine existing reporting rules achieve? | [`reporting.py`](dcfootprint/src/dcfootprint/reporting.py) |
| **3. Load shifting** | How much scarce water and carbon is saved when a part of the computing moves between an operator's own sites? | [`shifting.py`](dcfootprint/src/dcfootprint/shifting.py) |

## Main results

| | India | United States |
|---|---|---|
| Sites | 105 | 204 |
| Electricity a year | 5.9 TWh | 16 TWh |
| Scarce water a year (litres weighted by scarcity) | 692 million m³-eq | 746 million m³-eq |
| Share of the scarce water that is used at power plants | 80% | 87% |
| Uncertainty left by PUE and WUE (carbon / scarce water) | 95% / 95% | 94% / 94% |
| Uncertainty left by yearly electricity and on-site water (carbon / scarce water) | 26% / 67% | 10% / 53% |
| Moving 10% of the computing by scarce water and carbon | scarce water −4.3%, carbon −1.0% | scarce water −4.8%, carbon −1.2% |
| Moving 10% of the computing by carbon alone | scarce water **+1.6%**, carbon −2.0% | scarce water **+2.4%**, carbon −2.3% |

<p align="center">
  <img src="dcfootprint/results/paper/figures/remaining.png" width="49%" alt="Uncertainty that remains after each report, in India and the US">
  <img src="dcfootprint/results/paper/figures/tradeoff.png" width="49%" alt="Change in scarce water and carbon emissions when computing moves">
</p>

*Left: how much uncertainty each report leaves. Right: what happens when 10% of the computing moves.* All tables are in
[`RESULTS.md`](dcfootprint/results/paper/RESULTS.md), all charts and maps in [`figures/`](dcfootprint/results/paper/figures/), and
[`docs/results_guide.md`](docs/results_guide.md) names the file behind each number.

## How to use it

### Only look at the results

Nothing to install: open [`RESULTS.md`](dcfootprint/results/paper/RESULTS.md) or any CSV file in
[`dcfootprint/results/paper/`](dcfootprint/results/paper/).

### Use the list of Indian data centres

```python
import pandas as pd

sites = pd.read_csv("datasets/india_dc_facilities/india_dc_facilities_v1.csv")
running = sites[(sites["status"] == "Operational") & sites["capacity_mw"].notna()]
print(len(running))  # 105
```

The [README of the list](datasets/india_dc_facilities/README.md) explains every column. The estimates of each site are in
[`01b_burden_by_site.csv`](dcfootprint/results/paper/01b_burden_by_site.csv).

### Install the code and run the tests

You need Python 3.11 or newer and Git.

```bash
git clone https://github.com/energyclimaterp-paper/energy-and-climate-RP.git
cd energy-and-climate-RP
python -m venv .venv
```

Activate the environment, on Windows with `.venv\Scripts\activate`, on macOS and Linux with `source .venv/bin/activate`. Then:

```bash
pip install -e "dcfootprint[test]"
python -m pytest dcfootprint/tests -q
```

The tests run without any download. Those that need the raw data are skipped.

### Rebuild all results

1. Download the raw data, about 1.2 GB, as described in [`data/README.md`](data/README.md). Most sources are open, and a few ask for a free account.
2. Run the scripts from the main folder:

```bash
python dcfootprint/experiments/paper_tables.py     # estimates of every site and all tables, one to five minutes
python dcfootprint/experiments/paper_figures.py    # charts and maps, about five minutes
```

3. The longer tests are in [`paper_tests/`](dcfootprint/experiments/paper_tests/), and the
   [README of the scripts](dcfootprint/experiments/README.md) says what each one tests and how long it takes.

### Try another assumption

Every assumed value, such as the average use of the servers or the PUE, stands in [`parameters.yaml`](dcfootprint/config/parameters.yaml) with its source and
its range. Change it there and run `paper_tables.py` again.

## Folders

```text
.
├── dcfootprint/             the Python package
│   ├── src/dcfootprint/     the code: account/, reporting.py, shifting.py and their helpers
│   ├── config/              assumptions, reporting rules, corrections of the US list
│   ├── experiments/         scripts for the tables, the figures and the longer tests
│   ├── results/paper/       all results: tables, charts, maps, printed tests
│   └── tests/               automatic tests
├── datasets/                the open list of data centres in India
├── data/                    place for the raw data (not included, with instructions)
├── docs/                    method, data sources, guide to the results, diagram
├── notebooks/               Jupyter notebooks with forecasting experiments
└── runs/                    saved forecasts behind the notebooks
```

[`docs/methodology.md`](docs/methodology.md) explains every step with its equations and the module behind it.

## Data made for this study

| File | What it is |
|---|---|
| [`india_dc_facilities_v1.csv`](datasets/india_dc_facilities/india_dc_facilities_v1.csv) | 198 data centres in India, 105 of them running with a known size. Every running site was checked by hand, with its source |
| [`geocodes.csv`](datasets/india_dc_facilities/geocodes.csv) | the place of each running site, with its source |
| [`us_site_checks.csv`](dcfootprint/config/us_site_checks.csv) | corrections and confirmations of the sizes in the US list (Compute Atlas) |
| [`laws.csv`](dcfootprint/config/laws.csv) | the reporting rules that are compared, read from their official texts |
| [`reported_footprints.csv`](dcfootprint/config/reported_footprints.csv) | what operators publish about their own sites, with the page |

All other inputs belong to their providers. [`docs/data_sources.md`](docs/data_sources.md) lists them with version and licence.

## Notebooks

The [notebooks](notebooks/README.md) hold forecasting experiments with SARIMA, xLSTM, TimesFM and language models for electricity, carbon intensity and
groundwater. They come from the start of the project, and the results above don't rest on them.

## How the results are checked

- **Automatic tests:** about 250 tests of the calculations and the input data.
- **One site by hand:** `spotcheck_trace.py` works out a site from the raw files without the project's functions and compares it with the estimates.
- **Operators' reports:** the estimates are set against what Indian operators publish. These reports also inform the averages, so this is a consistency
  check and no independent validation.
- **Other assumptions:** [`10h_all_tests.csv`](dcfootprint/results/paper/10h_all_tests.csv) lists every robustness check, also those in which a finding gets
  weaker.
- **Same input, same output:** `run_manifest.json` holds the settings, the commit and the package versions behind the tables.

## Limits

- Only colocation sites are covered, where operators rent out space and power. Sites without a published size are left out.
- The use of the servers, PUE and WUE are averages, as operators rarely publish them. The values for single sites are estimates and no measurements.
- Load shifting uses the average carbon and water of each grid, month by month.
- The EU is included for comparison, by country and for water only.

## Licence and citation

The code is under the [MIT licence](LICENSE). The list of Indian data centres, the results and the figures are under [CC BY 4.0](LICENSE-DATA.md). Data of
third parties keep their own licences. Until the paper is published, please cite this repository.
