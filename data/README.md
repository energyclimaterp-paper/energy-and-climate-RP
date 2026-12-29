# data/ (raw inputs, not included)

The raw third-party files are not redistributed. Download them from the sources in
[`docs/data_sources.md`](../docs/data_sources.md) and place them as below. Everything in this folder except this
README is git-ignored. Derived caches (parquet copies, forecast caches) are written next to the raw files and
rebuilt automatically.

```
data/
├── ember/          india_monthly_full_release_long_format.csv
│                   release_generation_monthly_lower.csv      (Europe, current release)
│                   release_us_subnational_generation_monthly.csv
│                   {europe,us}_monthly_full_release_long_format.csv   (retired; read only without the two above)
├── gem/            Global-Integrated-Power-September-2026-V2.xlsx
│                   Global-Integrated-Power-March-2026-II.xlsx         (only to reproduce rounds 5-7)
├── aware/          AWARE20_Native_CFs_geospatial.gpkg
│                   AWARE20_Intermediate_Variables.xlsx
│                   AWARE20_Countries_and_Regions.xlsx
├── aqueduct/       Aq40_Y2023D07M05.gdb                      (2030/2050 siting scenarios)
├── carbon_future/  Cambium22_LRMER_states.xlsx               (US 2030/2050 grid carbon)
│                   ref2020_energy-transport-ghg.xlsx         (EU 2030/2050 grid carbon)
├── em/             ci_IN-{NO,WE,SO,EA,NE}_2024.parquet       (Electricity Maps cache: a check, table 10c)
├── cea/            CEA_Database_V22.xlsx                     (what each Indian power station emits)
├── cgwb/           India_Groundwater_Availability_Utilization_and_E.csv
│                   Major_Cities_Groundwater_Availability_Utilizatio.csv
│                   <State>_Groundwater_Availability_Utiliz*.csv      (district tables; every one on disk is used,
│                                                                     a state without one takes its state value)
├── gadm/           gadm41_IND.gpkg, gadm41_USA.gpkg
├── compute_atlas/  facilities_v1.34.0.json                   (US facilities)
├── atlas/          datacenters.parquet                       (Global Datacenter Atlas: only rounds 5-7)
├── g3p/            G3P_v1.12_tws_rivbas.csv                  (groundwater context)
├── eu_eed/         EU datacenter assessment report (PDF)     (source of config/eu_member_state_2023.csv)
├── epoch/          data_centers.csv                          (optional US cross-check)
├── egrid/          egrid2023_data_rev2.xlsx                  (US plant CO2 rates, subregion rates)
│                   subregions/eGRID2023_Subregions.shp       (unzipped egrid2023_subregions.zip)
├── eia/            f923_{2023,2024}/EIA923_Schedules_2_3_4_5_M_12_{year}_Final*.xlsx   (unzipped f923_{year}.zip)
│                   Cooling_Boiler_Generator_Data_Summary_{2023,2024}.xlsx
│                   eia860_2024/2___Plant_Y2024.xlsx           (unzipped eia8602024.zip)
├── climate/        nasa_power_t2mwet_<year>.parquet          (written on first run from the NASA POWER API, no key:
│                                                             wet-bulb per facility and per siting cell)
├── natural_earth/  ne_10m_coastline.shp (+ .shx .dbf .prj)   (which power plants cool with sea water)
│                   SR_LR.tif, ne_50m_lakes.shp, ne_50m_rivers_lake_centerlines.shp   (terrain, lakes and rivers of the
│                                                             paper's maps, from naturalearthdata.com; only paper_figures.py reads them)
└── electricitymaps.key                                       (your API key; never commit it)
```

Every results folder's `run_manifest.json` lists the size and SHA-256 of each file in this folder at run time
(the key file excluded), so it is clear which download a result came from.

The India facility list is not here: it is part of this release, in
[`datasets/india_dc_facilities/`](../datasets/india_dc_facilities/).
