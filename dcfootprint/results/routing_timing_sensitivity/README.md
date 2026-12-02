# Carbon-price timing and routing structure

These replays use the archived Round 7 facility accounts and ten matched demand
seeds. They vary the carbon decision price, not the realized carbon charge. The
upstream snapshots were not changed.

- In India, the direct archived forecasts give about 2.0% more carbon and 21.7%
  less scarcity-weighted water against the static allocation at 45% utilization
  and 30% flexible load. The carbon effect changes sign for both forecast models
  only when utilization and flexible load fall together, to 21% and 10%:
  0.24–0.46% less carbon and 8.33–8.35% less scarcity-weighted water. These are
  ranges across model means, not uncertainty intervals.
- In the US, the 3- and 6-month charged-CI lag scenarios give 0.44–1.49% less
  carbon and 24.88–26.62% less scarcity-weighted water versus no load shifting.

"Direct" uses the archived generation forecasts without the original
target-month error transfer. The experiment does not recreate the point-in-time
availability of the inputs. India forecast prices and emissions charges also use
different carbon bases. Report these as retrospective sensitivities, not a
real-time scheduler validation or replacement headline results. No canonical
raw-data rebuild or forecast-model refit is claimed.

## Reproduce

With the project installed, add the AWARE 2.0 v1.0.0 intermediate workbook from
https://zenodo.org/records/15133241 under
`data/aware/AWARE20_Intermediate_Variables.xlsx`. Run each command from the
repository root with a new output directory.

```sh
python dcfootprint/experiments/routing_ci_timing.py --out /tmp/climate-routing-timing
python dcfootprint/experiments/india_timing_structure.py /tmp/climate-india-structure
```

The CSVs contain aggregate and per-seed outputs, with inputs and code hashes in the
manifests. The timing script also writes a grid-month signal trace locally. No
raw input files or provider caches are included in this snapshot.
