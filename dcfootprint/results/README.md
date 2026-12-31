# results/

| Folder | What it is |
|---|---|
| [`paper/`](paper/) | **The paper's results**, on the checked data (December 2026): one CSV per table, `RESULTS.md`, the three accounts (`experiments/paper_tables.py`), the figures (`figures/`) and the printed results of the longer tests (`tests/`). Rewritten by each run until it is frozen for the submission |
| [`round5_final/`](round5_final/) | The earlier phase's snapshot, India, US and EU. Frozen: never edited |
| [`round6_robustness/`](round6_robustness/) | Robustness run: validation against operator reports, US on eGRID + EIA plant data, routing Monte Carlo, forecast value for routing, climate WUE, location sensitivity (`experiments/robustness_round6.py`) |
| [`round7_fixes/`](round7_fixes/) | Round-7 bug fixes and consistency checks: capacity basis, ZLD physics, cold-weather WUE, siting carbon basis, Sobol, groundwater scope, status-quo routing baseline (`experiments/robustness_round7.py`) |
| [`audit_ablations/`](audit_ablations/) | One-factor ablations on the round-7 accounts: what each assumption moves and what it does not (`experiments/audit_ablations.py`; summary in `docs/methodology.md`) |
| [`generation_basis_check/`](generation_basis_check/) | India rerun with carbon on the generation basis (Ember) instead of the consumption basis, used for the carbon-basis sensitivity |
| [`routing_timing_sensitivity/`](routing_timing_sensitivity/) | Retrospective forecast timing and India utilization/flexible-load interaction on frozen Round 7 accounts |

A new run of the pipeline writes its outputs directly into `results/` (India), `results/us/` and `results/eu/`.
It does not touch the frozen folders. To compare a new run with the snapshot, use
`experiments/compare_results.py`.

The paper's tables, figures and numbers are mapped to these files in
[`docs/results_guide.md`](../../docs/results_guide.md).
