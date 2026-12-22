# Code review and next experiments

Scope: the Python pipeline, regional runners, data ingestion and joins, routing and
forecasting, policy and siting, uncertainty, and the paper's saved results. This pass
does not reproduce raw-source values, reassess the legal registry, or verify the submitted
manuscript against the repository.

## Fixed without rewriting the result snapshots

- Routing accepts the status-quo baseline added in Round 7. The old output schema
  rejected it after the comparison had completed, before the main runners saved it.
- Zero grid CI no longer makes routing costs nonfinite. Zero headroom leaves demand
  unserved. Malformed facility-month panels and incomplete basin budgets fail before solving.
- Duplicate zone-month CI or grid-water rows and duplicate basin-month scarcity
  factors cannot silently multiply facility rows at the account joins.
- Both CLI runners retain their stage summaries and return a nonzero status if any
  stage fails. The offline tests exercise these paths and are wired into CI.

## Highest-priority paper checks

1. **Rerun routing with an information cutoff.** The archived India consumption run
   calculates `charged_actual[t] * ember_forecast[t] / ember_actual[t]`. Both actuals
   are from the month being evaluated. The forecast-value exhibit also fills missing
   ratios with perfect foresight. Keep those exhibits as retrospective scenarios, not
   operational forecast skill. For new evidence, freeze what was available at each
   decision date, select the model on earlier folds, and use a past-only fallback.
   Account for publication delays, including for US EIA inputs. Compare forecast,
   seasonal naive, and perfect CI on the same sites, demand seeds, water signals and
   budgets. Report coverage, unserved MWh, carbon, scarcity water, and queue peaks.
   A carbon-only chronology check does not make the water or demand inputs prospective.
2. **Separate a positive queue from a change in the routing decision.** In the
   saved US Round 7 legal-limit run, greedy and Lyapunov have matching reported
   outcomes, yet the average peak queue is about 1.58 million m³. Say the queue
   did not change the reported outcome in this run, not that basin budgets were
   never exceeded. To test constraint activity, inspect per-basin monthly queue
   paths and compare allocations or active offline constraints, not just totals.
3. **Close the input and vintage gaps before adopting new headline values.** Record
   a hash and vintage for each raw input. Confirm US commissioning dates and
   time-in-service for the large capacity rows identified in Round 7. Rebuild
   India with the registered GEM workbook and authorized Electricity Maps input,
   or disclose that the replay starts from the frozen account. Align US siting
   sensitivity with the account's eGRID geography and test the cooling assumptions.
   Report legal scenario flags as modeled scenarios until checked against their
   sources, effective dates, and actual applicability.

See the [results guide](results_guide.md) and the
[Round 7 notes](../dcfootprint/results/round7_fixes/README.md) for archived values.
Do not overwrite those snapshots with a new experiment.
