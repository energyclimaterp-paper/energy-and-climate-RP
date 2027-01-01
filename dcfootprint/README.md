# dcfootprint

The Python package behind the paper: a facility-month account of datacenter carbon and scarcity-weighted water,
with a reporting test and a load-shifting procedure on top. Start with the [repository README](../README.md) and
[`docs/methodology.md`](../docs/methodology.md).

```
dcfootprint/
├── pyproject.toml
├── config/
│   ├── parameters.yaml           every numeric assumption and modelling choice, with its source and band
│   ├── datasets.yaml             registry of every input: path, role, the module that reads it
│   ├── eu_member_state_2023.csv  EU per-country energy and water (from the EED report)
│   ├── reported_footprints.csv   what operators publish about their own sites, each figure with its page
│   ├── us_site_checks.csv        corrections and confirmations of the US list, one source per site
│   ├── laws.csv                  the reporting laws tested, coded from their official texts
│   ├── legal_constraints.csv     the 7 legal rules applied in siting and routing, with links
│   ├── policy_sources.csv        the 15 collected policy documents, with links
│   └── place_name_crosswalk.csv  place-name gazetteer (renames, spellings, city→district), each row sourced
├── src/dcfootprint/
│   ├── io/              L0  ingest (Ember, GEM, AWARE, Electricity Maps, CEA, facility lists)
│   ├── geo/             L1  linkage to grid zones, basins and districts; coastline distance; L4 incidence
│   ├── account/         L2  energy, carbon, water account; L2.5 calibration; EU account; seasonality
│   ├── project/         L3  carbon forecasts, 2030/2050 water and carbon scenarios, basin budgets
│   ├── policy/          L5  policy registry and four-axis gap matrix
│   ├── reporting.py         what each report and each reporting rule reveals about a site
│   ├── shifting.py          load shifting by scarce water, carbon emissions or both
│   ├── routing/         L6  Lyapunov controller, perfect plan, price decomposition
│   ├── counterfactual/  L7  mitigation levers
│   ├── decisions/       L7  harm scorecard, groundwater overlay, siting, ranking with exact ties
│   ├── uncertainty/     L8  Monte Carlo and Sobol
│   ├── viz/             L9  figures and maps
│   ├── validation/     L2.5 data contracts, validation against reported figures, diagnostics
│   ├── settings.py          loads and validates parameters.yaml
│   ├── pipeline.py          India: all layers
│   └── regions.py           US and EU
├── tests/               pytest suite
├── experiments/         the study's tables, figures and tests, checks, forecasting benchmark (see experiments/README.md)
└── results/             the study's results (see results/README.md)
```

## Run

The study's results come from `experiments/paper_tables.py`. The commands below run all layers of the package, also those that the study doesn't use,
from the repository root:

```bash
PYTHONPATH=dcfootprint/src python -m dcfootprint.pipeline         # India
PYTHONPATH=dcfootprint/src python -m dcfootprint.regions US EU    # US and EU
PYTHONPATH=dcfootprint/src python -m pytest dcfootprint/tests -q  # tests
```

Outputs go to `dcfootprint/results/` (India), `results/us/` and `results/eu/`, with account tables in
`dcfootprint/outputs/` (git-ignored). The optional `forecast-tsfm` extra installs Chronos-2 for the forecasting
benchmark only.
