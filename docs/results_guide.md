# Results guide: from the paper to the files

Every table, figure and number of the paper, with the file it comes from and the script that writes it. Unless another folder is named, the files are in
[`dcfootprint/results/paper/`](../dcfootprint/results/paper/), and the scripts in [`dcfootprint/experiments/`](../dcfootprint/experiments/).

- `paper_tables.py` builds the three accounts from the raw data and writes the tables `01` to `10g`.
- `paper_tests/` holds the longer tests. Their printed results are in `tests/`, with the name of the script and the region.
- `paper_figures.py` draws the figures into `figures/`. A CSV file beside each figure holds the values that it shows.
- `10h_all_tests.csv` gathers all robustness tests, from the tables `10` to `10g`, `08g`, `08j` and `08k` and from `tests/`.

The code and the result files use some working names: "combined rule" is the paper's combined method, "main run" its main analysis, "versions" are its
simulated variants, and "grid side known" or "settled" means that the power plant data are known.

## Tables

| Table | Content | File |
|---|---|---|
| 1 | Accounts in the literature | the studies themselves |
| 2 | Datasets | [`data_sources.md`](data_sources.md), `config/datasets.yaml` |
| 3 | Parameters, their ranges and reported values | `config/parameters.yaml`, `config/reported_footprints.csv`, `02b_measured_ratios.csv` |
| 4 | The reporting test for one site | `04c_one_site_as_an_example.csv` |
| 5 | Nine reporting rules | `config/laws.csv`, `09_laws_india.csv`; for the public also `tests/rules_for_the_public.txt`; the same rules at the US sites: `09b_laws_us.csv` |
| 6 | Seven ways of steering load shifting | `08j_do_the_rules_hold.csv` |
| 7 | The nine main findings and their weakest tests | `10h_all_tests.csv` |
| A.1 | Scarce water per kWh by state and supplying plants | `07_states_by_grid_reading.csv`, `01_burden_by_state.csv`, `10_robustness_headlines.csv` |
| A.2 | Estimates against the reports of three operators | `02_our_estimates_against_reports.csv`, `02c_carbon_against_reports.csv` |
| B.1 | Status and reach of the nine rules | `config/laws.csv`, `09_laws_india.csv` |
| B.2 | National laws in the EU | the official texts, linked in `config/laws.csv` and in the paper |
| C.1 | Parts of the combined rule, supplying plants | `08j_do_the_rules_hold.csv`, `tests/shifting_versions_india.txt` |
| C.2 | Share that can move, data of the planner | `08e_moving_load.csv`, `tests/shifting_versions_*.txt` |
| D.3 | Tests of the account | `10h_all_tests.csv`, from `10`, `10c`, `10d` and `10g` |
| D.4 | Tests of the reporting test | `10h_all_tests.csv`, from `tests/reporting_tests_*.txt` |
| D.5 | Tests of load shifting | `10h_all_tests.csv`, from `tests/shifting_tests_*.txt` and `tests/reporting_tests_*.txt` |

## Figures

| Figure | Name in `paper_figures.py` | Values from |
|---|---|---|
| 1 | drawn by hand | – |
| 2 | `sites` | the two accounts, AWARE 2.0 |
| 3 | `how_it_works` | the reporting test for one site, as in `04c` |
| 4 | `shifting` | the account of one operator in May |
| 5 | `burden` | `02_our_estimates_against_reports.csv`, `03_three_regions.csv` |
| 6 | `remaining` | `04_what_each_number_reveals_india.csv`, `04b_what_each_number_reveals_us.csv` |
| 7 | `tradeoff` | 600 versions of each country's sites (`figures/versions_*.csv`) |
| 8 | `months` | `08n_where_the_computing_goes.csv` |
| A.1 | `states_and_months` | `07_states_by_grid_reading.csv`, the accounts |
| B.1 | `use_known` | `10f_how_well_must_the_use_level_be_known.csv`, `10h_all_tests.csv` |
| B.2 | `sites_found` | `08_right_sites_first.csv` |
| B.3 | `size_limits` | `05_size_limits.csv` |
| C.1 | `by_supply` | `figures/versions_*.csv` |
| C.2 | `measures` | `08l_against_the_usual_measures.csv` |
| C.3 | `planners` | `08g_moving_load_other_assumptions.csv` |
| C.4 | `states` | `08m_which_states_carry_more.csv` |
| D.1, D.2 | `all_tests`, `what_matters` | `10h_all_tests.csv` |

## Numbers in the text

| Section | Number | File |
|---|---|---|
| 4.1 | electricity, carbon emissions, scarce water, share of the power plants | `03_three_regions.csv` |
| 4.1 | range of the two sums, 2.5 to 6.1 million t and 360 to 950 million m³-eq | `tests/range_of_the_sums.txt` |
| 4.1 | 42 to 293 L-eq per kWh, ten sites with 36% of the scarce water | `tests/single_sites.txt` |
| 4.2 | the test with the reports of CtrlS and STT GDC | `tests/real_reports.csv` |
| 4.2 | contracts for renewable power; the state of a site | `10e_if_contracts_count.csv`; `06b_does_the_place_matter.csv` |
| 4.2 | the ten sites with the most scarce water | `08_right_sites_first.csv` |
| 4.3 | sites from 5 MW | `05_size_limits.csv`, `09_laws_india.csv` |
| 4.4 | the lead of the combined rule and where it comes from | `tests/rule_by_rule_*.txt` |
| 4.5 | single operators, empty servers | `tests/reporting_tests_*.txt` |
| 4.5 | the US sites with the values for colocation | `tests/us_colocation_values.txt` |
| B.3 | what the totals leave in each case of India's grid | `tests/grid_cases.txt` |

`run_manifest.json` holds the settings, their SHA-256, the commit and the package versions behind the tables. The files of the project's earlier phase are
described in [`earlier_rounds.md`](earlier_rounds.md).
