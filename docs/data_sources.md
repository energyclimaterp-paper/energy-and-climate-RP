# Data sources

What each dataset is for, and where it comes from. Every input, with its path and the module that reads it, is also
listed in [`dcfootprint/config/datasets.yaml`](../dcfootprint/config/datasets.yaml). Raw third-party files are not
redistributed here: download them into `data/` as listed in [`data/README.md`](../data/README.md). Each provider's
licence applies to its data and to values derived from it.

## Behind the paper's results

These are the inputs that `experiments/paper_tables.py` opens (traced on 23 December 2026; the load shifting on 24 December).

| Question it answers | Dataset | Coverage | Source |
|---|---|---|---|
| Which sites, how big (India) | India datacenter list v1 (this study) | 105 running sites with a size, checked December 2026 | [`datasets/india_dc_facilities/`](../datasets/india_dc_facilities/) |
| Which sites, how big (US) | Compute Atlas v1.34.0, with this study's checks | 204 colocation sites | https://www.compute-atlas.com (the GitHub page with release 1.34.0 no longer exists, December 2026) ; [`us_site_checks.csv`](../dcfootprint/config/us_site_checks.csv) |
| What sites report (EU) | First technical report on EU data centres (EED) | 2023, 21 countries, 770 sites | https://doi.org/10.2833/3168794 |
| What sites report (India) | Reports of Nxtra, CtrlS and STT GDC India; ICRA for capacity in service | FY 2023–24 and 2024–25 | [`reported_footprints.csv`](../dcfootprint/config/reported_footprints.csv), each figure with its page |
| Which fuels make the power (India) | Ember India, monthly | 2024, by state (the file ends in November 2025) | https://ember-energy.org/data/india-electricity-data/ |
| Which fuels make the power (EU) | Ember Europe, monthly, current release | 2023, by country, life-cycle carbon | https://ember-energy.org/data/monthly-electricity-data/ |
| What Indian power stations emit | CEA CO₂ Baseline Database V22 | FY 2023–24 and 2024–25, by station | https://cea.nic.in |
| What US power plants emit | EPA eGRID2023 (rev2): plants, subregion map | 2023, by plant | https://www.epa.gov/egrid/detailed-data |
| What US power plants generate | EIA-923; EIA-860 for the places of new plants | 2024, monthly, by plant | https://www.eia.gov/electricity/data/eia923/ ; our copies came from Catalyst Cooperative's archives, https://doi.org/10.5281/zenodo.24649295 (EIA-923) and https://doi.org/10.5281/zenodo.22710654 (EIA-860) |
| How much water US plants use | EIA thermoelectric cooling water data | 2024, monthly, by plant | https://www.eia.gov/electricity/data/water/ ; our copies came from https://doi.org/10.5281/zenodo.17563682 |
| Where the plants are (India, EU) | GEM Global Integrated Power Tracker, September 2026 | plants that ran in the account year | https://globalenergymonitor.org/projects/global-integrated-power-tracker/ |
| Which plants cool with sea water | Natural Earth coastline, 1:10m | world | https://www.naturalearthdata.com |
| How hot and humid each site is | NASA POWER wet-bulb temperature | 2024, monthly | https://power.larc.nasa.gov |
| How scarce the water is | AWARE 2.0 | monthly, 9,406 river basins | https://doi.org/10.5281/zenodo.15133241 (the factors), https://doi.org/10.1111/jiec.70023 (the paper) |
| Which state a plant is in | GADM 4.1 | India | https://gadm.org |
| What each law asks | Official texts of the laws | [`laws.csv`](../dcfootprint/config/laws.csv) | in the file |

Numbers taken from publications are in [`parameters.yaml`](../dcfootprint/config/parameters.yaml) with their source:
water per MWh by fuel (Macknick et al. 2012), India's coal plants (NTPC), US on-site water (LBNL 2024), PUE (Uptime
Institute 2024).

**Checks only:** Electricity Maps (a second estimate of India's grid carbon, table 10c), CEA's official national average,
EIA's water types (the sea-cooling rule), Epoch AI (sizes of US AI campuses).

**One table only:** load shifting (08g) reads AWARE's intermediate variables, the water
left in each basin and month, for the controller it is compared with; the published scarcity factors follow from them within 0.5 % in all
112,872 basin-months. It also reads the 2023 files of EIA-923 and of the cooling water, for a plan made on last year's grid, and the
Central Ground Water Board's assessment of 2024 (below), for a plan in which sites above over-used groundwater take no computing.

## Only in the project's earlier phase

The controller for load shifting, siting for 2030 and 2050, forecasting and the groundwater overlay (rounds 5 to 7) also used these:

| Dataset | Used for | Source |
|---|---|---|
| Global Datacenter Atlas | one point per Indian city, replaced by a point per site | https://github.com/Ringmast4r/Global-Data-Center-Map |
| CGWB groundwater resources, 2024 | stage of groundwater extraction (now also table 08g) | https://cgwb.gov.in/cgwbpnm/publication-detail/1326 |
| CEA National Electricity Plan 2022–32 | India's grid carbon in 2030 and 2050 | https://mnre.gov.in/static/uploads/2025/07/a69f4cf1b3e24624e356ccad19af44f2.pdf (CEA's own page no longer opens) |
| NREL Cambium 2022 | US grid carbon in 2030 and 2050 | https://doi.org/10.2172/1915250 |
| EU Reference Scenario 2020 | EU grid carbon in 2030 and 2050 | https://doi.org/10.2833/35750 |
| WRI Aqueduct 4.0 | water stress in 2030 and 2050 | https://doi.org/10.46830/writn.23.00061 |
| G3P water storage | groundwater context | GFZ G3P v1.12 |
| Place-name gazetteer (this study) | names of districts and states | `dcfootprint/config/place_name_crosswalk.csv` |
| Policy documents (15) and legal rules (7) | the policy registry | `dcfootprint/config/policy_sources.csv`, `legal_constraints.csv` |

## Notes

- **Electricity Maps** needs an API key: put it in `data/electricitymaps.key` or the `ELECTRICITYMAPS_API_KEY`
  environment variable. The key is never versioned. Downloaded intensities are cached in `data/em/`. Check its terms
  before redistributing the values derived from it.
- **Coal in Ember and Electricity Maps.** Both value coal power at the world median, 820 g CO₂e per kWh. India's stations
  emit about 980 g per kWh sent out, from burning alone (CEA).
- **Ember's files.** `release_generation_monthly_lower.csv` (Europe) and `release_us_subnational_generation_monthly.csv`
  (US) are the current releases and are read first; the retired long-format files are read only if they are absent. The US
  file gives only state names and a sensitivity: the US account uses eGRID and EIA.
- **Compute Atlas** doesn't say whether a size is IT or total power. The code reads it from the record's notes or from our
  checks; where neither says, it takes IT power (`region_config.US.unspecified_capacity_basis`).
- Credit Ember and GEM (CC BY 4.0) and Compute Atlas (CC BY 4.0).
- The Global Datacenter Atlas is no longer used, but the older result snapshots hold values derived from it. Its licence asks for
  this credit wherever they are shown: "Data centers (c) Ringmast4r - Global-Data-Center-Map,
  https://github.com/Ringmast4r/Global-Data-Center-Map".
