# Methodology

This page names the module that implements each step. Every assumed number of the account lives in
[`dcfootprint/config/parameters.yaml`](../dcfootprint/config/parameters.yaml), with its source, and is validated on
load (`settings.py`, pydantic). A few published totals that serve only as checks are written where they are used
(LBNL's 176 TWh in `regions.py`, CEEW and JLL's 1.5–1.8 GW in `account/calibrate.py`).

![Layer diagram](architecture_flow.svg)

## Design rules

- The atomic unit is the **facility-month**. Each resource keeps its native spatial unit (grid zone for
  electricity and carbon, river basin for water), and the facility is the join key.
- Regional data are applied to facilities but never forecast at the facility level.
- Every hand-over between stages is checked by a data contract (`validation/schemas.py`, pandera).
- The pipeline is deterministic: two clean runs give identical outputs. Every results folder carries a
  `run_manifest.json` with the git commit, the exact `parameters.yaml`, package versions and the size and
  SHA-256 of every raw input under `data/`, so a rerun on a different download of a living dataset is visible. Ranks and percentiles treat values equal
  up to floating-point noise as exact ties (tied entries share the average rank, and a stable sort with explicit
  keys orders them), so they do not change with the platform or library version (`decisions/ranking.py`).
- **The method, not the dataset, is the reproducible artifact.** The account's code refers to no particular
  facility, city or operator. Location rules take coordinates and a polygon or line layer (zone, basin,
  district, coastline); names are used only through a sourced gazetteer of official renames and spelling
  variants (`config/place_name_crosswalk.csv`, `geo/locate.py`). Lists that encode a judgement (which operators
  run hyperscale sites, which places can use seawater cooling) are config entries.
- **A placement is never finer than its geocode.** A facility geocoded to a city centroid is placed by its city;
  only a researched site coordinate places it in a sub-city unit.

## Layers

| Layer | Step | Module |
|---|---|---|
| L0 | Ingest: facilities, Ember, GEM, AWARE, Electricity Maps, CEA | `io/` |
| L1 | Spatial linkage: facility and power plant → grid zone (state or country) and AWARE basin; districts, coastline distance and the place-name gazetteer | `geo/join.py`, `geo/generation_basins.py`, `geo/locate.py` |
| L2 | Monthly account: energy, carbon, physical and scarcity-weighted water | `account/` |
| L2.5 | Calibration against independent totals; validation against reported figures; diagnostics (share resting on capped AWARE factors) | `account/calibrate.py`, `validation/reported.py`, `validation/diagnostics.py` |
| L3 | Forecasts and 2030/2050 scenarios | `project/` |
| L4 | Incidence matrices, basin budgets | `geo/incidence.py`, `project/recharge.py` |
| L5 | Policy registry and regulatory gap | `policy/` |
| L6 | Load shifting: the paper's rule; the earlier phase's controller | `shifting.py`; `routing/` |
| L7 | Levers, harm scorecard, groundwater overlay, siting; ranking with deterministic ties | `counterfactual/levers.py`, `decisions/` (`ranking.py`) |
| L8 | Uncertainty: Monte Carlo and Sobol | `uncertainty/monte_carlo.py` |
| L9 | Reports and figures | `viz/figures.py`, `pipeline.py`, `regions.py` |

`pipeline.py` runs India through all layers. `regions.py` runs the US (facility level) and the EU (country level).

## Account (paper Section 4.2 to 4.5)

For facility $f$ in month $m$, supplied by zone $z$ (an Indian or US state, or an EU country):

$$E^{IT}_{f,m} = C_f \, u_f \, h_m \qquad (1)$$

$$E^{grid}_{f,m} = E^{IT}_{f,m} \, \mathrm{PUE}_f \qquad (2)$$

$$CO_{2,f,m} = E^{grid}_{f,m} \, CI_{z,m} \qquad (3)$$

$$W^{on}_{f,m} = \mathrm{WUE} \, E^{IT}_{f,m} \qquad (4)$$

$$W^{off}_{f,m} = E^{grid}_{f,m} \sum_k s_{z,m,k} \, \mathrm{EWIF}_k \qquad (5)$$

$$W^{scarce}_{f,m} = W^{on}_{f,m} \, CF_{b,m} + E^{grid}_{f,m} \sum_k s_{z,m,k} \, \mathrm{EWIF}_k \, \overline{CF}^{gen}_{z,m,k} \qquad (6)$$

where $C_f$ is installed capacity, $u_f$ utilisation, $h_m$ hours in the month, $CI_{z,m}$ the grid carbon
intensity, $s_{z,m,k}$ the share of fuel $k$ in the zone's generation, $\mathrm{EWIF}_k$ the water consumed per
MWh sent out with fuel $k$ (fresh water only, see below), $CF_{b,m}$ the AWARE 2.0 scarcity factor of the facility's
basin, and $\overline{CF}^{gen}_{z,m,k}$ the capacity-weighted factor of the basins that hold the zone's plants
of fuel $k$ (a plant that cools with sea water counts as zero). Physical water ($W^{on} + W^{off}$) and scarcity-weighted water (m³-eq) are reported separately.

**What the account year means.** The account covers the fleet operational at the inventory snapshot (the India
list and Compute Atlas, both 2026), evaluated on the account year's (2024) grid and climate: an annualised
footprint of today's fleet, not a record of 2024. With `energy.count_from_operational_date` (a sensitivity), a
facility whose Compute Atlas status history dates its start (a proposed or under-construction entry before the
first operational one) counts only from that month, and one not yet operating in 2024 is left out; a history
with operational entries alone (an expansion, an acquisition, a listing date) gives no start date. The India
list has no dates.

**Site lists.** India: every running site was checked against its operator's page, a filing or, for 11 of them, a trade source, and each operator's sites
add up to the running capacity it publishes ([`datasets/india_dc_facilities/`](../datasets/india_dc_facilities/)).
US: Compute Atlas, colocation sites only, like India's list. Its sizes were checked at the source for 112 sites
([`config/us_site_checks.csv`](../dcfootprint/config/us_site_checks.csv)): 15 left out, 33 corrected, 64 confirmed.
The checked sites hold 78 % of the account's IT power. A building counts once a source says it runs.

**Capacity basis.** $C_f$ is IT capacity. A size given as total facility power is converted with
$C_f = C^{stated}_f / \mathrm{PUE}_f$ (`account/energy.py`, `io/us_facilities.py`). Where a US source doesn't say which kind
it means (99 of 204 sites), the size is read as IT capacity; reading it as total power lowers US carbon by 13 %.

**Use level.** Sites run far below their capacity. The EU's 770 reporting sites use 32 % of their IT capacity, CtrlS
34 % and STT GDC India 35 % (IT energy over IT capacity in service). The account uses 33 %. Other studies assume 40 % for
India (TERI and Grundfos 2026, p. 8), 50 % (Shehabi et al. 2024, p. 7) or 75 % (Guidi et al. 2024, section S.1.4.1) for the
US. The comparison with operators' reports (table 02) tries 45 % with cooling towers at every site, about 1.5 L per IT kWh
in India, as the assumption of someone without reports. That is on the careful side: Siddik et al. (2021) take 1.8 L for the
US, TERI and Grundfos (p. 20) give 1.5 to 2.5 L for India.

**On-site water.** Facilities without a figure of their own take the cooling-tower WUE of their monthly wet-bulb
temperature (Gupta et al. 2024; `account/wue.py`) times the tower share, because not every site has cooling towers. The
share is measured: 0.61 in India (CtrlS and STT GDC together, 0.91 L per IT kWh), 0.43 in the US (LBNL's average), 0.49 in
the EU's reports. The fitted quadratic has its minimum at 9.3 °C wet-bulb, and below that it rises again, which is an
extrapolation artefact. Below 9.3 °C the WUE is held at the minimum (1.17 L/kWh), which removes the spurious winter rise
without crediting free-cooling hours.

**Power-plant water: fresh water of the plants that ran.**
- A plant counts if it ran in the account year (GEM's start and retirement years).
- Coal, gas and nuclear plants within 5 km of the coast cool with sea water and use no fresh water (`io/gem.sea_cooled`).
  Against the water type US plants report, this is right for 96 % of the generation. In India it finds 31.4 GW of coal
  plants; a survey of 154 GW counts 31 GW (CSE 2021).
- India's coal plants use 3,080 L per MWh sent out: NTPC, about 30 % of the country's coal power, FY 2022–23. Other fuels
  take the medians of Macknick et al. (2012).
- Ember gives India's electricity as generated; it is converted to electricity sent out with CEA's net figures.
- US plants report their cooling water to the EIA. Saline and brackish water counts as zero, and a reported intensity above
  1,500 gallons per MWh, more than cooling can use, is treated as a gap (`io/us_grid.py`).

**Carbon basis.** India: the regional grid's monthly fuel mix (Ember) times what India's own stations emit per kWh sent out
(CEA station data, by grid and month; `io/cea.py`), from burning fuel only. The national average for 2024 comes out at
0.719 t per MWh, and CEA's official one is 0.714. Ember and Electricity Maps value coal at the world median of 820 g per
kWh; India's stations emit about 980, so those sources put India about 15 % too low (`grid.carbon_basis: consumption`
keeps Electricity Maps as a check). The same regional grid supplies the water (`grid.water_zone`). The US uses eGRID
plant rates with EIA generation (burning fuel only), the EU Ember's country values (life-cycle).

**Why the regional grid, in India.** Official sources point in different directions. The CEA has counted the country as one
grid since the regional grids were joined in December 2013 (user guide of its database, version 22, p. 1). But the Ministry
of Power's guidelines allot 85 % of the output of central stations to states of their own region (press release of 27 May
2013, for contracts signed until January 2011), and these stations make 38 % of the net generation in the CEA's list
(2024–25). The regional grid is the reference case, the middle one of three readings. Each state's own plants and one
national grid are tested beside it in every table that depends on them.

**EU.** Facility data are confidential, so the measured energy and water input reported by 21 member states
replace equations (1), (2) and (4). IT energy uses the EU-average PUE of 1.36 (`region_config.EU.reported_pue`).

**What the account leaves out.** It covers running the sites and making their electricity, counted at the site's meter as
scope 2 of the GHG Protocol does. Left out, with how much each would change:

| Left out | How much it would change | Where |
|---|---|---|
| Power lost in the wires (scope 3, category 3 for the user) | India's lines lose about 17 % of the power in all (Energy Statistics India 2025); counting all of it raises India's carbon by 20 % and its scarce water by 16 %. The high-voltage lines alone lose about 3.5 % (Ministry of Power, as the press reports it). US lines: 4.2 % (eGRID 2023) | table 10 |
| Renewable power bought by contract | the site still draws on the same grid, so the account doesn't change. Companies count it as zero carbon: with that rule the account gives what CtrlS, Nxtra and STT GDC publish within about 8 %; without it, STT GDC's electricity comes to 2.2 times its published carbon | table 02c |
| Backup diesel and leaking refrigerants | about 1 % of the carbon CtrlS publishes, 7 % of Nxtra's (many small edge sites) | operators' reports |
| Where the on-site water comes from | all of it counts as fresh water of the site's own river basin. If none were fresh, India's scarce water would be 20 % lower (table 10c); if every litre came from a basin at the highest factor, 30 % higher | table 10c, own calculation |
| Building the sites and making the equipment | not estimated | |

### What a report reveals (`reporting.py`, the paper's central test)

Six things about a site are unknown from outside: its use level, its PUE, its on-site water per IT kWh, which power
plants supply it, how much water those plants use, and how reservoir evaporation is counted. Each has a range, taken
from reports or the literature (table below). The test asks what is left of a site's 5–95 % range after a report:

1. draw many possible sites from the ranges: their spread is the range before the report;
2. pick one as the true site and let it report, for example, its total electricity (reports carry a ±5 % error);
3. keep the possible sites that agree with the report and measure the range again;
4. average over many true sites. The share left is the range after the report divided by the range before it.

The grid side is settled in steps: which plants supply the site (its state's own, the regional grid or one national grid,
equally likely), how much water they use, and how much reservoir evaporation is counted (any share, equally likely).
The test starts from a world without reports, so in it no company has figures of its own. Each outcome is averaged over
the sites by their share of that outcome (carbon by carbon, scarce water by scarce water), here and in `laws`.
**If contracts count.** A rule may let renewable power bought by contract count as zero carbon. `if_contracts_count` repeats
the test for a site's carbon under that rule, with the contracted share anywhere from 0 to 60 % (CtrlS 0.2 %, STT GDC
58.9 %). Unless the share is reported too, both totals then leave about two-thirds of the range (table 10e).

**How detailed.** `totals_only` asks how wrong one site's scarce water is when only country, state or company totals are
published and have to be shared out by size (table 06). For company totals it matters how alike a company's sites are: the
typical error in India is 19 % if they resemble one another no more than any two sites, and 13 % if half of the differences
between sites are the company's. `without_place` does the same for a site that reports both totals but not where it is
(table 06b): its scarce water is off by 52 % on average in India and by 99 % in the US. Knowing its state brings this down
to 1.5 % and 8 %.

**Awkward cases** (table 10b). The test assumes that an outsider knows a site's IT capacity, that the middle of each range is
the most likely, and that a site's use level and PUE are unrelated. It is repeated without each of these: sizes as uncertain
as in our first, unchecked list of India (28 of 78 were off by more than 2 %), flat ranges, and busy sites that are much more
efficient (correlation -0.8). In every case ratios leave 86 to 98 % of a site's carbon range and both totals 17 to 36 %. A
second method, a large pool of possible sites weighted by how well each fits the report, gives the same shares within 2
points (`tests/test_reporting.py`).

**One site as an example** (table 04c, `one_site`): the site of 10 MW or more whose shares lie closest to India's average, a 10 MW site in
Kolkata. From outside its carbon could be 23 to 60 thousand tonnes a year, 24 to 60 with PUE and WUE, 32 to 44 with both totals, and 41 to
44 once it is settled which plants supply it.

**What would overturn it** (table 10f). For carbon, ratios come close to the totals only if outsiders already know how hard
every site runs to within one or two percentage points. For scarce water about five points are enough as long as nobody says
which power plants supply a site, because that is then most of what is left. Reports show 14 to 54 %. With three assumptions against the finding at once
(a use level known to lie at 24 to 44 %, busy sites much more efficient, reports off by 10 %) ratios still leave 98 % of the
carbon range and both totals 73 % (table 10b, last row).

**Totals and shares** (table 10) are also worked out with the fuel mix and station emissions of 2022 and 2023, and with the 25
running sites that publish no size: as large as it takes to reach the 1,789 MW a market survey counts, each like the average
MW of its state. India's carbon would then be 5.9 instead of 4.2 Mt. The share of the four largest
states falls from 83 to 75 %; the other shares move by about three points or less.

**The same checks for every part** (tables 08j and 10g). What the paper says about the account and about reports, and what each rule of
load shifting saves, is worked out again on other grids and years, under other data choices, for 1,000 redrawn lists of sites and with each
operator left out, for India and the US.

**Would it change a decision?** `right_sites` ranks sites as an official would with the same reports. It counts how many of
the ten heaviest are found and how much of their burden the ten chosen sites carry (`reached`), for scarce water and for
carbon, and also for an official whose list has sizes as uncertain as our first one (table 08). `what_to_fix` asks whether
an official would know if a site's scarce water comes mainly from its cooling or from its power supply (table 08d). How hard
the site runs cancels out there, so PUE and WUE tell as much as the totals. Two decisions depend on the grid side alone:
which state a kWh costs least in (table 08b) and whether cooling or power leads (table 08c), both shown under every reading
of the grid. The siting module of the earlier phase (`decisions/siting.py`) isn't used here: it scores each state's own
share of fossil plants, while the account takes the whole regional grid.
`laws` applies each rule in [`config/laws.csv`](../dcfootprint/config/laws.csv) to a list of sites, each with its size
limit on the power it counts (IT power, or the whole building's: Germany and California). Two rules give the totals only by
arithmetic: Germany's asks for electricity, PUE and WUE (water = WUE x electricity / PUE), and NITI Aayog's framework for
each site's emissions with its CUE, PUE and WUE (IT electricity = emissions / CUE). Two rules are general and weren't made for
data centres: India's electricity authority asks every user of 0.5 MW or more for its yearly electricity, in confidence, and its
pollution boards ask permit holders for their yearly water. They stand in the file one by one and side by side, like California's two
laws. That the first covers data centres is our reading of its text. If the two offices shared their files, they would know as much
as New Jersey's authority; the public would learn nothing. Inside the model a complete set of perfect reports leaves nothing by construction; what matters is how much the incomplete ones leave.

### Would moving computing help? (`shifting.py`, tables 08e to 08o)

Every month, the part of each site's computing that can move goes to the sites with the lowest burden per unit of computing that still have
room (at most 90 % full; Zheng et al. 2020 let servers fill up to between 65 and 90 %). Burden is scarce water plus carbon, each over its average. Computing moves among an operator's own sites or, as
an upper limit, among all sites of a country; it never leaves the country, and among sites of equal burden it stays where it is. India and
the US. The EU's reports name no sites, so there it moves between whole countries, as if one company ran them all: an upper limit too.

**Nobody reports how much of a site's computing can move**, so the result is given per share that can. Published figures run from 7.5 % of
all work (offline data processing at Meta) to 40 % of all jobs (jobs at Google that may take a day; both in Acun et al. 2023). In
colocation the customers own the servers (Ren and Islam 2014), so even an operator's own sites are an upper limit.

| For every 10 % that can move | Scarce water | Carbon |
|---|---|---|
| India, own sites; all sites | −5.1 %; −6.6 % | 0.0 %; −0.5 % |
| US, own sites; all sites | −5.0 %; −9.3 % | −0.9 %; −2.4 % |
| EU, all countries (upper limit) | −6.1 % | −8.0 % |

**Where it goes** (table 08n by operator and month, 08o by site). The result is a plan by the month for sites that exist: which of an
operator's cities should take the computing that can move. STT GDC India, for example, would send it to Mumbai and Hyderabad in January,
to Pune from February to April, to Chennai in May, to Mumbai in June and July, to Noida and Delhi in August and September, mostly to
Kolkata in October, and to Chennai in November and December. The plan doesn't steer single requests, says nothing about where to build,
and leaves out what moving costs. Nine of the 17 Indian operators have sites in more than one city; for the others nothing changes.

**Compared with what other studies steer by** (tables 08i and 08j: the same sites, months and limits; only what the rule looks at changes;
own sites, 10 % can move). "Possible Indias" and "rises in" come from 600 possible sets of sites, whose use level, PUE and water differ
within their ranges: the 5th to 95th percentile, and the share of the sets in which scarce water rises.

| A rule that looks at | As in | India: scarce water; carbon | Possible Indias | Rises in | US: scarce water; carbon | Rises in |
|---|---|---|---|---|---|---|
| carbon | Sukprasert et al. 2024 | +8.2 %; −1.2 % | +5.4 to −1.2 % | 66 % | +4.1 %; −2.0 % | 99.5 % |
| cooling water in litres (WUE) | what sites publish | +8.4 %; −0.6 % | +3.0 to −2.1 % | 32 % | +4.3 %; +0.1 % | 57 % |
| litres, power plants included | Li et al. 2024 | −3.0 %; +0.2 % | +2.4 to −3.1 % | 36 % | −2.2 %; +0.1 % | 2 % |
| litres and carbon | Attenni et al. 2026 | +0.9 %; −0.8 % | +1.8 to −1.5 % | 47 % | −1.3 %; −0.5 % | 70 % |
| litres by the site's own yearly scarcity, and carbon | WaterWise (Jiang et al. 2025) | −2.1 %; +1.0 % | +0.4 to −2.3 % | 13 % | +2.3 %; −1.7 % | 22 % |
| the power plants' scarce water and carbon, 29 to 71 | GreenDirector (Iglesias Blanco et al. 2026) | −3.5 %; −0.5 % | −0.1 to −3.7 % | 4 % | −3.3 %; −1.6 % | 0 % |
| **scarce water where and when it is used, and carbon** | the idea of Talukder et al. 2026 | **−5.1 %; 0.0 %** | **−1.8 to −6.4 %** | **0 %** | **−5.0 %; −0.9 %** | **0 %** |

These are the rules' signals on our sites, not the studies' own results: their systems also handle delays, prices and jobs.

**The paper's rule with one part left out** (table 08i)

| Left out or changed | India: scarce water; carbon | US: scarce water; carbon |
|---|---|---|
| nothing | −5.1 %; 0.0 % | −5.0 %; −0.9 % |
| scarcity (plain litres) | +0.9 %; −0.8 % | −1.3 %; −0.5 % |
| the power plants' water | −3.0 %; −0.6 % | −3.0 %; −1.4 % |
| reservoir evaporation | −3.6 %; −0.4 % | −4.7 %; −1.0 % |
| the months (one value a year) | −4.2 %; +0.8 % | −4.9 %; −0.4 % |
| the cooling water | −4.6 %; +0.1 % | −5.0 %; −0.9 % |
| carbon | −5.4 %; +0.9 % | −5.3 %; +0.7 % |
| scarce water | +8.2 %; −1.2 % | +4.1 %; −2.0 % |

- **Carbon and water needn't be traded against each other.** With the weights of the EU's environmental footprint (29 to 71) both fall: scarce
  water by 4.3 % and carbon by 0.6 % in India, 4.4 % and 1.3 % in the US, and scarce water in every possible set of sites.
- **Does it hold?** (table 08j) Yes for the paper's rule in every case: other readings of the grid and other years, other data choices, 1,000
  redrawn lists of sites, each operator left out, 600 possible sets of sites. The saving lies between 1.4 and 6.4 % in India and between
  2.8 and 5.5 % in the US. **Its size leans on the scarcity factor:** capped at 10 instead of 100, a limit that AWARE's authors considered
  (Boulay et al. 2018), it is 2.4 % in India and 4.0 % in the US.
- **Where the carbon rule doesn't harm water:** if the extra power comes from coal and gas plants alone, it lowers India's scarce water by 3 %
  (in the US that rises by 1.9 %). If one national grid supplies India, it has nothing to choose by.
- **There is about four times as much to gain for scarce water as for carbon.** If everything could move among all sites, India's scarce water
  could fall by 60 % at most and its carbon by 14 %; in the US by 96 and 25 % (table 08i).
- **It follows the seasons.** A kWh of computing in Noida costs 968 litres-equivalent of scarce water in May and 17 in September, in Chennai
  96 in May and 406 in August (table 08f).
- **Against the usual measures** (table 08l): moving 10 % saves as much of India's scarce water as a PUE lower by 0.10 at every site, which
  would also cut carbon by 6.4 %. No water for cooling at all would save 20 %, and nothing once PUE rose by 0.41.
- **If a site may take less** (table 08g). Filled up to 65 instead of 90 %, the lower limit of Zheng et al. (2020), the sites save nearly as much.
  A site's contracts for power, cooling and network may allow less. We found no figure for that, so three limits stand side by side: with at
  most 50, 25 or 10 % on top of what a site runs itself, the saving is 4.9, 4.7 and 4.3 % in India and 5.0, 4.7 and 3.8 % in the US.
- **Groundwater** (table 08g). India's guidelines allow existing industries no increase of groundwater use where it is over-used. If the 26
  sites above such groundwater take no computing, the saving is 4.9 %, and the same if all 45 sites above groundwater that is 70 % used or
  more take none (India's carbon rises by 0.1 and 0.4 %). The class is the district's or, where the data have no district table (Uttar
  Pradesh among them), the state's. A site above such groundwater doesn't necessarily draw from it.
- **Between the EU's countries** (tables 08e, 08i, 08n) both fall. Steered by carbon alone, scarce water falls by 1.0 % instead of 6.1 %.
  The computing would go to France, and from June to October to Finland, Sweden and Denmark. Greece, Hungary and Malta (0.1 % of the power)
  report more electricity than their IT power can use; they can give computing but take none.
- **No forecast is needed:** planned on last year's grid the saving is 4.8 % instead of 5.1 % (US 5.0 %).
- **The extra power** may come only from the plants that follow demand. With coal and gas plants alone the saving is 4.4 % (US 4.2 %).
  For India these plants' average carbon agrees with CEA's official operating margin within 2 % (`tests/test_shifting.py`).
- **Which plants supply the sites** decides how much is saved: 1.2 % if one national grid does, 5.8 % if each state's own plants do.
- **Moving has a cost** of its own, the power for sending data. With 15 % more computing for every job that moves (the most that Attenni et
  al. found) scarce water still falls by 4.7 %, but India's carbon rises by 0.9 % (US: −4.8 % and −0.1 %).
- **No state is left much worse off** (table 08m). Telangana's scarce water rises by 9 %, that of all others falls. Steered by carbon, Uttar
  Pradesh would carry 23 % more.
- **Site reports add little.** With nothing reported a planner reaches 86 % of the best plan's saving in India and more than 98 % in the US
  (table 08h, 600 possible fleets as in the tests above). It never backfired.
- **The simple rule is enough.** The Lyapunov controller of the earlier phase (below), which also watches each basin's water, saves 6.4 %
  among all of India's sites against the rule's 6.6 %, whatever its own setting V, and the same in the US. It leaves the same water debt in
  the driest basins.

The rule equals the optimum of a linear programme and the controller module's own simple rule (`tests/test_shifting.py`). What it leaves
out: shifting within the day, the time it takes to move data and work, contracts, and laws on where data may be kept.

### Parameters (paper Table 2)

| Parameter | Default | Monte Carlo band |
|---|---|---|
| Use level (share of IT capacity), colocation / hyperscale | 0.33 / 0.47 (0.45 / 0.70 until round 7) | 0.15–0.55 / 0.30–0.70 |
| PUE, colocation / hyperscale | 1.6 / 1.2 | 1.2–1.9 / 1.1–1.4 (operator values override where disclosed) |
| Tower share: part of the cooling-tower curve that sites use on average | India 0.61, US 0.43, elsewhere 0.49 (1.0 until round 7) | 0–1.05 |
| WUE of the constant model (a sensitivity) | 1.9 L/kWh IT | 0.7–2.5 |
| EWIF coal / gas / nuclear (L/MWh) | 2,600 (India 3,080) / 776 / 2,544 | 0.8–1.35 times |
| EWIF hydro / solar / wind (L/MWh) | 17,000 / 4 / 0 | hydro multiplier 0–1 |
| Distance to the coast that means sea cooling | 5 km | off in table 10c |
| Renewable power bought by contract, share of an Indian operator's electricity | left out of the account | 0–0.6 (table 10e only) |
| Inference share of operational load | 0.85 | 0.80–0.90 (scoping only) |
| EU PUE | 1.36 | measured |
| Hyperscale operators (facility type) | Microsoft, Google, AWS/Amazon, Meta/Facebook, Oracle; no size rule | ablation: + AI-campus operators; ≥ 100 MW |
| US capacity stated without a basis | read as IT capacity | ablation: read as facility power (÷ PUE) |
| Renewable-supply mandate credited against carbon | 1 (full share) | ablation: 0–1 |
| Account year: count a facility from its first operational month | off (the fleet at the inventory snapshot) | ablation: on (US) |
| Dry-cooling PUE penalty (efficiency standard) | 0 | ablation: 0–0.2 |
| Routing: flexible share / max utilisation / λ | 0.3 / 0.9 / 1.0 | ablation: 0.1–0.5 / 0.8–1.0 / 0–2 |

Every row marked "ablation" is a config entry whose default reproduces round 7; its effect is reported by
`experiments/audit_ablations.py` (one factor at a time, on the frozen round-7 accounts).

## Calibration and uncertainty (Section 4.6)

- Totals are compared with CEEW/JLL (India operational capacity, 1.5–1.8 GW), LBNL (US energy, 176 TWh) and the
  estimated number of EU datacenters. The checked list holds 1,264 MW; a market survey counts 1,789 MW in India's
  seven largest markets (Cushman & Wakefield, first half of 2026), where the list has 1,232 MW. Calibration checks totals, not their spatial distribution.
- 4,000 Monte Carlo draws, each assumed parameter on a triangular distribution (mode = default, support = band).
  For the EU only the off-site water coefficients and the hydro multiplier vary.
- Sobol indices of total scarcity-weighted water: first order $S_i = \mathrm{Var}[\mathrm{E}(Y \mid X_i)] / \mathrm{Var}(Y)$ and total $S_{T,i}$, from a Saltelli design with $2^{15}$ base samples (Saltelli et al. 2010 for $S_i$, Jansen 1999 for $S_{T,i}$) and bootstrap 90% intervals (`uncertainty/monte_carlo.sobol_saltelli`).
  The round-5 indices came from 40 quantile bins of the Monte Carlo sample; that estimator is biased upward by the noise of the bin means, so the India indices summed to 1.026.
  The routing Monte Carlo, which has a single sample, keeps the binned estimator with the ANOVA bias correction.

## Sensitivity of the conclusions: one-factor ablations

`experiments/audit_ablations.py` changes one factor at a time away from its round-7 default, on the frozen
round-7 accounts, and re-runs every output that factor can move
([`results/audit_ablations/`](../dcfootprint/results/audit_ablations/)). What each factor does:

| Factor (default → tested) | Moves | Does not move |
|---|---|---|
| Utilisation, all facilities (0.45 → 0.21–0.65) | every absolute total in proportion; the routing carbon sign: Lyapunov +1.3 % at 0.45, −0.3 % at 0.30, −0.8 % at 0.21 (more headroom lets load reach sites that are better on both) | Q2 flags, facility ranks and lever shares (identical) |
| WUE level (1.9 → 0.7–2.5 L/kWh) | on-site water and its lever savings | Q2 flags (Jaccard ≥ 0.94) |
| Cooling technology: a random 25–50 % of facilities air-cooled | on-site scarcity (−22 to −43 %) | Q2 flags (mean Jaccard 0.92–0.98, minimum 0.83), the top lever (all draws) |
| India carbon basis (consumption → Ember generation) | India carbon −1 % (0.597 → 0.591 t/MWh); routing carbon +1.3 → +1.7 % | the cross-region ordering (India ≈ 1.9× US, 2.5× EU) |
| Renewable-supply mandate credited against carbon (1 → 0.5, 0) | **the siting top 10: all Gujarat at 1; Rajasthan 6 + Karnataka 4 at 0.5 or 0** (the default #1 falls to rank 26 / 55; Spearman 0.88 / 0.67) | — |
| Siting decision rule (minimax regret → expected score); new facility type (colocation → hyperscale); new facility's WUE (climate → round-7 constant 1.9) | little (Spearman 0.97; 0.9997; 0.998) | the top 10 |
| Dry-cooling PUE penalty (0 → 0.2) | the efficiency standard's carbon saving (India 18.8 → 6.3 %, US 12.7 → 1.8 %) | its rank as the top water lever |
| Routing flexible share (0.3 → 0.1–0.5) | scarcity saving almost linearly (−8 % to −34 %), and the carbon sign (−0.2 % at 0.1, +2.7 % at 0.5) | — |
| Routing λ (1 → 0–2), max utilisation (0.9 → 0.8–1.0) | λ = 0 removes most of the water saving (Lyapunov −3.6 %, greedy +10 %); max utilisation moves results by < 1.5 pp | — |
| US capacity stated without a basis (IT → facility power) | US carbon −27 %, scarcity −32 % | lever shares; Q2 flags (Jaccard 0.89) |
| US facility type (+ AI-campus operators; + ≥ 100 MW rule) | US totals +1 to +4 % | Q2 flags |
| Account year, US (fleet at the inventory snapshot → count from the first operational month) | 8 facilities (1,161 MW) left out, 2 part-year: US carbon −23.5 %, water −13 %, scarcity −4 % (the late sites sit on carbon-heavy grids) | lever shares; Q2 flags (Jaccard 0.86) |
| AWARE cap (as given → capped on-site months at 0) | India scarcity −32 %, US −18 % | Q2 flags (Jaccard 0.94 / 0.93) |
| Hydro evaporation multiplier (1 → 0); EWIF (±20 %) | scarcity −16 % India, −34 % US, −41 % EU; ±8–10 % | Q2 flags (Jaccard ≥ 0.91) |
| Q2 cut-offs (0.75 / 0.60 → 0.70–0.80 / 0.50–0.70) | the count of flags (India 12–18, US 38–65) | facility ranks |
| ZLD cycles of concentration (5 → 3–7) | ZLD saving 31–13 % of on-site water | — |
| Routing MC grid-CI band (±10 % → 0–20 %); flexible share drawn 0.1–0.5 | share of draws with carbon up 0.98 → 0.91 (±20 %), 0.88 with the flexible share drawn (then its first-order index is 0.60). The MC utilisation band (0.30–0.65) excludes 0.21, where the carbon change is negative (row 1) | the scarcity saving (median −20 to −22 %) |
| Geocode: AWARE basins within 10 / 25 km of each city centroid | total scarcity range −6.8 / −7.9 % to 0 | — |

Two diagnostics bound how the scarcity weighting should be read. **AWARE caps its factor at 100**, and in India
the factor of a datacenter basin is either low (408 of 852 facility-months at ≤ 10, the wet season) or at the cap
(373); 89 % of India's scarcity-weighted water rests on capped factors (95 % of on-site, 86 % of power-plant
water; in the US capped on-site months carry 18 % of the total, scope 2 not computed; EU none;
`validation/diagnostics.py`). And round 7's **71 India facilities sit in 8 AWARE
basins**, every one geocoded to a city centroid (the checked list: 105 sites in 11 basins, each at its own locality).

## Regulatory gap (Section 4.7)

`policy/registry.py` merges three sources into one 26-row registry: the 15 collected policy documents
(`config/policy_sources.csv`), the 7 legal rules applied in the analyses (`config/legal_constraints.csv`), and
the closest instrument for each axis.
Four of the 26 rows are reference documents rather than instruments (two methodology papers, a fact sheet and a research article: `kind = reference`); they back the retrieval check but are not counted as instruments and are never read as in force.
The registry therefore holds 22 instruments. `policy/gap.py` derives the four-axis matrix (carbon intensity, marginal
carbon, scarcity-weighted water, AI-inference attribution) from the registry rather than coding it by hand.

Legal limits applied in siting and routing:

| Region | Rule | Effect in the model |
|---|---|---|
| Rajasthan | zero liquid discharge | on-site water reduced by 18.4% (recovered blowdown, see Levers) |
| Gujarat | ≥51% renewable supply | carbon reduced accordingly |
| Ireland | ≥80% additional renewable supply | carbon reduced accordingly |
| Germany | PUE ≤ 1.2 for new facilities | efficiency cap |
| Noord-Holland | ban on new sites ≥70 MW | cell excluded, no added load |
| Minnesota | permit conditions above 100 Mgal/yr | recorded; no numeric effect |
| EU-wide | PUE and WUE reporting | disclosure only |

## Decision analyses (Section 4.8)

- **Levers** (`counterfactual/levers.py`): zero liquid discharge, an efficiency standard (PUE ≤ 1.3, WUE ≤ 0.7 L/kWh) and coastal seawater cooling (WUE 0.1 L/kWh).
  Each lever changes parameters, recomputes the account and compares it with the baseline.
  Coastal eligibility is a config choice (`levers.coastal_seawater_siting.method`): `place_list` (the round-7 rule: a list of coastal Indian cities, so the lever is zero by construction in the US and EU) or `coastline_distance` (the facility's coordinates within `max_coast_km` of a coastline layer, for any region).
  A facility moved to the WUE cap of the efficiency standard switches to dry or air cooling, which raises PUE; `dry_cooling_pue_penalty` charges that (0 in round 7; swept in the ablations).
  Zero liquid discharge reuses cooling-tower blowdown and leaves evaporation untouched.
  With make-up $M = E + B$ and blowdown $B = E/(N-1)$ at $N$ cycles of concentration, $B/M = 1/N$, so ZLD saves $r/N$ of on-site water for a blowdown recovery $r$ (0.92 / 5 = 18.4%; `levers.zld_saving_fraction`).
  Round 5 removed 92% of all on-site water, which treated evaporation as recoverable.
  Under a strictly consumptive reading the discharged blowdown is returned water, so 18.4% is an upper bound.
- **Harm scorecard** (`decisions/scorecard.py`, `decisions/equity.py`): a facility is flagged when its
  scarcity-weighted water is in the top quarter of its region and its basin factor is in the top 40% (both
  cut-offs in `scorecard:`). Each flagged facility gets the lever that saves the most water within its state's
  rules. India adds the CGWB groundwater-extraction stage of the assessment unit the facility sits in. A facility
  with a researched site coordinate is placed in its GADM district by point-in-polygon; a facility known only to
  its city (every India facility until round 7, which used one point per city) is placed by its city:
  the district(s) the city lies in, and for a city that spans several districts CGWB's own aggregate over them
  (total extraction / extractable resource; Mumbai = Mumbai City + Mumbai Suburb, as CGWB assesses it). District
  names reach the CGWB tables through the place-name gazetteer; a state without a CGWB district table on disk
  takes the state value (Uttar Pradesh, West Bengal, Odisha in this release; Delhi is assessed as the NCT).
- **Siting** (`decisions/siting.py`): a hypothetical 50 MW colocation facility is scored in every state × basin
  cell on four criteria (scarcity-weighted water, carbon at the intensity the account charges, rise in peak basin deficit, fossil share).
  Its on-site water follows the account's WUE model: the cooling-tower WUE at the cell's monthly wet-bulb
  temperature, read at the mean location of the cell's power plants (round 7 used a constant 1.9 L/kWh). The criteria are rescaled to
  [0, 1]. 500 Dirichlet weight vectors give scores $S_c(\mathbf{w})$, and cells are ranked by minimax regret
  $R_c = \max_{\mathbf{w}} [S_c(\mathbf{w}) - \min_{c'} S_{c'}(\mathbf{w})]$ (Savage 1951; `siting.decision_rule`,
  with the expected score as the alternative). A state's renewable-supply mandate reduces the new facility's
  carbon by the mandated share times `grid.re_supply_carbon_credit` (1 in round 7; the same credit applies in
  routing). The 2030/2050 version adds the Aqueduct 4.0 water-stress score (seven scenarios) and official
  grid-carbon paths.
- **Routing** (`routing/lyapunov.py`, `routing/agents.py`): 30% of each facility's monthly IT energy can move,
  sites are capped at 90% utilisation, and demand is perturbed by 5% Gaussian noise over 10 seeds. Basin budgets
  come from AWARE (water remaining after human and environmental use), and a queue tracks each basin's overdraft.
  A Lyapunov drift-plus-penalty controller is compared with a static allocation, a greedy rule, a version with
  perfect carbon knowledge and an offline full-year oracle.
  Results are also reported against a status-quo baseline in which no load moves (each facility serves its own share of the pool).
  In the US, the saved Round 7 outcomes for Lyapunov and greedy coincide. That does not imply zero
  basin overdraft: the saved Lyapunov run has a positive peak backlog. Each month's linear programme is solved
  by price decomposition among grid, basin and facility agents. The central HiGHS solver can choose a different
  allocation at tied forecast costs even when both attain the same monthly objective. **The routing analysis is a diagnostic bound on stylised demand, not a deployable
  router.** It is not run for the EU (no site locations).

## Forecasting (Section 4.9)

The generation-based state CI forecast uses a one-month-ahead method chosen by a rule fixed
before any comparison (lowest mean error over 2022–2023 among seasonal naive, bottom-up SARIMA(1,1,1)(1,0,1,12)
and MinT reconciliation, provided it beats seasonal naive). A separate benchmark
([`runs/forecast_benchmark_2026-09-28/`](../runs/forecast_benchmark_2026-09-28/)) compares seasonal naive, two
SARIMA specifications, Chronos-2, TimesFM 2.5, xLSTM (5 seeds) and the LLM multi-agent forecaster
([`runs/nexus_llm_2026-09-28/`](../runs/nexus_llm_2026-09-28/)) on 66 account-zone series, with a 12-month
holdout and rolling origins in December 2022, 2023 and 2024 (189 windows).


The routing replay on India's consumption basis multiplies that month's realized charged CI by the ratio
of the Ember forecast to that month's realized Ember CI. Missing forecast inputs can also fall back to the
charged observation. This tests routing in a retrospective error-transfer scenario; it does not show
how a forecaster performs using only information available at the decision date. The US eGRID/EIA path
uses the prior year's same subregion-month as its forecast when available, with a realized-CI fallback
for gaps. A chronological rerun should use publication dates, a past-only fallback, and separate coverage
reporting. The offline oracle and explicit perfect-CI policy should remain labeled comparators.
