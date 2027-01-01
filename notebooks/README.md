# Notebooks: forecasting experiments

These notebooks try out how well electricity generation, the carbon intensity of the grids and groundwater can be forecast. They are exploratory work from
the start of the project, and no result of the study rests on them.

| Notebook | What it does | Region | State |
|---|---|---|---|
| [`01`](01_electricity_sarima_xlstm_india.ipynb) | electricity generation with SARIMA and xLSTM | India | run up to the comparison table |
| [`02`](02_electricity_sarima_xlstm_us.ipynb) | the same | US | run, without the comparison table |
| [`03`](03_electricity_sarima_xlstm_eu.ipynb) | the same | EU | code, not run to the end |
| [`04`](04_electricity_carbon_nexus_all_regions.ipynb) | electricity and carbon intensity with SARIMA, xLSTM and the multi-agent forecaster Nexus | EU, India, US | run |
| [`05`](05_electricity_carbon_timesfm_nexus_all_regions.ipynb) | the same with TimesFM added | EU, India, US | run |
| [`06`](06_groundwater_arima_xlstm.ipynb) | groundwater storage and water stress with ARIMA and xLSTM | river basins | run |
| [`07`](07_groundwater_sarima_xlstm_timesfm_nexus.ipynb) | the same with TimesFM and Nexus added | river basins | run in part |
| [`08`](08_nexus_llm_gemma_kaggle.ipynb) | Nexus with a real language model (Gemma, by Ollama) | all | run on a Kaggle GPU |
| [`earlier_versions/`](earlier_versions/) | first drafts of 05 and 06 | – | not run |

The scored forecasts of all models stand in [`runs/`](../runs/).

## How to run them

1. Open a notebook on [Kaggle](https://www.kaggle.com/) or in Jupyter. Notebook 08 needs a GPU.
2. Attach the inputs: the monthly electricity data of [Ember](https://ember-energy.org/data/) for 01 to 05, and G3P groundwater storage and the Aqueduct
   water risk data for 06 and 07. The notebooks look for them under `/kaggle/input/`, so change the paths at the top when you work elsewhere.
3. Notebooks 04, 05 and 07 can read a Gemini key, and 08 a Kaggle key, from Kaggle's secrets. No key is stored in this repository.
