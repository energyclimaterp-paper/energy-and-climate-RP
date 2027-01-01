# India datacenter facility list

An open list of Indian datacenter facilities, compiled for this study from operators' pages, filings and market reports.
It is the site list behind the India account.

| File | Content |
|---|---|
| `india_dc_facilities_v1.csv` | **the list the account uses**: 198 rows, checked on 23 December 2026 |
| `geocodes.csv` | one point per running site, at its locality, each with its source |
| `operator_totals.csv` | the running capacity six operators publish, which their sites have to add up to |
| `India_DC_Facilities_v0.xlsx`, `india_dc_facilities.psv` | the first version (194 rows), kept so that every correction can be traced |

## What was checked

Every running site was compared with its operator's page, a filing or, where neither gives a size, a trade source.

| Result | Rows |
|---|---|
| size and kind of power confirmed | 50 |
| corrected (size, kind of power, city or status); ten of them turned out not to run | 61 |
| new sites | 4 |
| running, but no size found | 25 |
| running, and counted within a neighbouring row | 2 |
| not running (being built, announced or uncertain), not checked again | 56 |

**105 running sites have a size, 1,264 MW of IT power in all.** A market survey counts 1,789 MW in the seven largest
markets (Cushman & Wakefield, first half of 2026), where the list has 1,232 MW. For 94 sites the size was read at the
operator's page or in a filing, for 11 at a trade source. Where an operator publishes its total running capacity (NTT, CtrlS,
Sify, AdaniConneX, Iron Mountain, Anant Raj), its sites add up to it within 2 %; a test checks this.

## Columns of `india_dc_facilities_v1.csv`

| Column | Meaning |
|---|---|
| `facility_name`, `operator`, `operator_family` | facility and operator |
| `city`, `state`, `cea_grid_region` | place and regional grid |
| `status` | Operational, Under-construction, Announced or Uncertain |
| `capacity_mw`, `capacity_basis` | running capacity, and what it is: `operational_IT` or `operational_total` (total facility power, which the code divides by the PUE) |
| `printed_mw` | the figure as printed at the source, where it differs from `capacity_mw` |
| `check`, `checked_on`, `check_source_url`, `check_note` | result of the check (match, corrected, new, no size published, counted with a neighbour), date, source and what it says |
| `source_url`, `notes`, `area_sqft`, `confidence` | from the first version |

## Limits

- Yotta, Techno Digital, PDG and Digital Connexion publish design or first-phase figures, not a running total.
- CtrlS's and Sify's sites are scaled to the running capacity the company reports; Iron Mountain's small sites share its total.
- For 25 running entries no published size was found, and they are not in the account. Ten cloud regions (Amazon, Microsoft,
  Google and others) are among them: their operators publish no size by region.

## Licence

CC BY 4.0 ([`LICENSE-DATA.md`](../../LICENSE-DATA.md)): free to share and adapt with credit to the paper. The
pages linked in the list remain under their owners' terms.
