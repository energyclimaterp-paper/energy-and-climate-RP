"""L2 build — assemble the facility-month account (product ②, the dataset).

Wires the layers on real data:
  energy (E_IT, E_grid)  ->  carbon   E_grid x carbon per kWh of the grid that supplies the site, by month
                          ->  water    on site: WUE x E_IT; at the power plants: E_grid x litres per kWh of that grid
                          ->  scarcity on-site water x AWARE factor of the site's basin, by month
                                       power-plant water x factors of the basins where the grid's plants stand
                                       (geo/generation_basins.py)
                          ->  inference scoping scalar (column)
India: the five regional grids (fuel mix Ember, carbon CEA's station data, plants GEM). US: eGRID regions, plant by
plant (io/us_grid.py). EU: account/eu.py. Output validated against schemas.FacilityMonthAccount, then written; a
small git-committed summary goes to results/.

Present-account scope: Operational, costed (capacity known), basin-resolved facilities.
Pipeline (announced/under-construction) is held for the L3 projection, not the present account.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from dcfootprint.account import carbon as carbon_mod
from dcfootprint.account import energy as energy_mod
from dcfootprint.io import ember, gem
from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params as _cfg_params

_CONTRACT_COLS = ["facility_id", "date", "region", "e_it_mwh", "e_grid_mwh", "carbon_tco2",
                  "water_onsite_l", "water_grid_l", "water_phys_l",
                  "water_scarcity_onsite_l_eq", "water_scarcity_grid_l_eq", "water_scarcity_l_eq",
                  "inference_share"]


def load_params() -> dict:
    return _cfg_params()


@lru_cache(maxsize=8)
def grid_tables(zone: str, year: int, region: str = "India", water_zone: str | None = None, only: tuple | None = None) -> dict:
    """Zone-month grid inputs shared by the account, routing and siting:
    ci [zone_id, month, ci_gco2_per_kwh, ci_source], grid_water [zone_id, month, ewif...,
    sewif...], plants (GEM operating, with basin_id), fuel_cf. For India, water_zone 'region' (grid.water_zone)
    takes the water of the whole regional grid a state belongs to, the grid its carbon intensity already uses. `only`: the
    power comes from plants of these fuels alone, in the proportions they have in the zone (shifting.py)."""
    from dcfootprint.geo import generation_basins as gb
    from dcfootprint.geo import join as gj
    params = load_params()
    raw = ember.load_raw(region)
    ci = ember.zone_month_ci(raw, year, zone)
    net = params["region_config"][region].get("net_per_gross")
    shares = _only(ember.net_shares(ember.zone_month_fuel_shares(raw, year, zone), net), only)
    basins = gj.load_aware_basins()
    cf = gj.basin_monthly_cf(basins)
    plants = gb.plant_basins(gem.region_plants(region), basins, shore=bool(params["water_grid"].get("sea_cooled_within_km")))
    fuel_cf = gb.fuel_basin_cf(plants, cf, params["grid"]["gem_type_to_fuel"], zone)
    from dcfootprint.settings import ewif_coefficients
    gw = gb.zone_month_grid_water(shares, fuel_cf, ewif_coefficients(region, params), zone)
    if region == "India" and zone == "state" and (water_zone or params["grid"].get("water_zone", "zone")) == "region":
        from dcfootprint.io.electricitymaps import STATE_TO_EM
        pool = lambda s: s.map(lambda x: STATE_TO_EM.get(x, x))            # a state outside the five grids keeps its own
        rs = _only(ember.net_shares(ember.zone_month_fuel_shares(raw.assign(State=pool(raw["State"])), year, zone), net), only)
        where = pool(plants["state"].fillna(plants["gadm_state"]))         # a plant between two states of one grid counts
        rf = gb.fuel_basin_cf(plants.assign(state=where), cf, params["grid"]["gem_type_to_fuel"], zone)
        rw = gb.zone_month_grid_water(rs, rf, ewif_coefficients(region, params), zone).rename(columns={"zone_id": "_grid"})
        gw = (gw[["zone_id", "month"]].assign(_grid=pool(gw["zone_id"])).merge(rw, on=["_grid", "month"], how="left")
              .drop(columns="_grid"))
        mix = (gw[["zone_id", "month"]].assign(_grid=pool(gw["zone_id"]))
               .merge(rs.rename(columns={"zone_id": "_grid"}), on=["_grid", "month"]).drop(columns="_grid"))
    else:
        mix = shares
    if region == "India" and params["grid"].get("carbon_basis") == "measured":
        ci = measured_ci(mix, year, zone)
    from dcfootprint.validation import schemas
    schemas.GridWater.validate(gw)
    schemas.GemPlants.validate(plants)
    return {"ci": ci, "shares": shares, "grid_water": gw, "plants": plants, "fuel_cf": fuel_cf, "basin_cf": cf}


def _only(shares: pd.DataFrame, fuels: tuple | None) -> pd.DataFrame:
    """Fuel shares of a zone and month limited to `fuels`, adding up to 1 again. A zone without any of them drops out."""
    if fuels is None:
        return shares
    s = shares[shares["fuel"].isin(fuels) & (shares["share"] > 0)].copy()
    s["share"] /= s.groupby(["zone_id", "month"])["share"].transform("sum")
    return s


def measured_ci(mix: pd.DataFrame, year: int, zone: str = "state") -> pd.DataFrame:
    """[zone_id, month, ci_gco2_per_kwh, ci_source] for India: the same fuel mix as the power-plant water, times what
    India's own stations emit per kWh sent out (io/cea.fuel_factors, by regional grid; combustion CO2 only)."""
    from dcfootprint.io import cea
    from dcfootprint.io.electricitymaps import STATE_TO_EM
    ef = cea.fuel_factors(year)
    m = mix.assign(grid="India" if zone == "national" else mix["zone_id"].map(lambda s: STATE_TO_EM.get(s, "India")))
    m = m.merge(ef, on=["grid", "month", "fuel"], how="left")
    oil = m["fuel"].eq("Other Fossil")                        # diesel sets, on the islands only: taken as coal
    coal = m[["grid", "month"]].merge(ef[ef["fuel"].eq("Coal")], on=["grid", "month"], how="left")["t_per_mwh"].to_numpy()
    m["g"] = m["share"] * np.where(oil, coal, m["t_per_mwh"].fillna(0.0)) * 1000.0
    return m.groupby(["zone_id", "month"], as_index=False)["g"].sum().rename(columns={"g": "ci_gco2_per_kwh"}).assign(ci_source="ember_mix_cea_measured")


def carbon_note(basis: str) -> str:
    """One sentence on where India's grid carbon comes from, for the reports."""
    if basis.startswith("measured"):
        return ("grid carbon: the regional grid's fuel mix times what India's own stations emit per kWh sent out (CEA), from burning "
                "fuel only, like the US figures (eGRID). Ember's EU figures are life-cycle.")
    if basis.startswith("consumption"):
        return ("grid carbon: Electricity Maps, regional, imports included, life-cycle. It values coal at the world median "
                "(820 g/kWh), which puts India about 15 % below its measured average.")
    return "grid carbon: each state's own generation (Ember, life-cycle factors); a small grid that imports power shows a value its users don't see."


def charged_ci(ci: pd.DataFrame, region: str, year: int, params: dict | None = None) -> tuple[pd.DataFrame, str]:
    """The zone-month CI a load is charged in the account, from the Ember generation table `ci`,
    and a label for its basis. India on grid.carbon_basis: consumption takes the Electricity Maps
    flow-traced regional CI (R2). Shared by the account and the siting analysis, so a new facility
    is scored on the same carbon basis as the existing ones."""
    params = load_params() if params is None else params
    carbon_basis = params["grid"].get("carbon_basis", "generation")
    if carbon_basis == "measured":                     # grid_tables has already used India's measured factors
        return ci, "measured (fuel mix of the regional grid x CEA station data)" if region == "India" else "generation"
    if carbon_basis == "consumption" and region == "India":
        try:                                           # R2: consumption-based India carbon (Electricity Maps)
            from dcfootprint.io import electricitymaps as em
            return em.apply_consumption_ci(ci, year), carbon_basis
        except OSError as exc:                         # data access only: no EM key (HTTP 401), no network, no cache
            # any other error (a parsing or code error) propagates: it must not switch the basis
            if not params["grid"].get("allow_generation_fallback", True):
                raise RuntimeError("India consumption CI unavailable and grid.allow_generation_fallback is false: "
                                   "add the Electricity Maps key or its cache (data/README.md)") from exc
            print(f"[account] WARNING: India consumption CI unavailable ({exc!r}); using Ember generation CI")
            return ci, f"generation (consumption unavailable: {type(exc).__name__})"
    if carbon_basis == "consumption":                  # consumption CI exists for India's grids only
        return ci, "generation (consumption basis is India-only)"
    return ci, carbon_basis


def facility_month_account(config: dict | None = None, region: str = "India") -> pd.DataFrame:
    """Facility-month account for a facility-tier region (India, US), always built from the site list."""
    params = load_params()
    zone = params["grid"]["zone"]
    year = int(params["region_config"][region]["account_year"])
    basins = None
    if region == "India":
        from dcfootprint.geo import join as gj
        fac = gj.build()
        acct_fac = fac[(fac["status"] == "Operational") & fac["capacity_mw"].notna() & fac["basin_id"].notna()].copy()
        n_op_total = int((fac["status"] == "Operational").sum())
        # Hyperscale cloud regions are EXCLUDED (decision 2026-09-27): no region-level capacity is
        # publicly disclosed; announced investment figures are multi-year capital commitments, not
        # operational MW, and are not used as a proxy. They drop out via capacity_mw = NaN; counted here.
        op = fac[fac["status"] == "Operational"]
        hyperscale_regions = op["operator_family"].fillna("").str.contains("hyperscale", case=False)
        extra_meta = {
            "n_hyperscale_regions_excluded": int(hyperscale_regions.sum()),
            "n_hyperscale_regions_with_capacity": int((hyperscale_regions & op["capacity_mw"].notna()).sum()),
            "n_operational_uncosted_other": int((~hyperscale_regions & op["capacity_mw"].isna()).sum()),
            "n_operational_no_basin": int((op["capacity_mw"].notna() & op["basin_id"].isna()).sum()),
        }
    elif region == "US":
        from dcfootprint.geo import join as gj
        from dcfootprint.io import us_facilities
        spine = us_facilities.build()
        basins = gj.load_aware_basins()                # reused below for the eGRID/EIA grid tables
        fac = gj.assign_basin(spine, basins)
        acct_fac = fac[fac["basin_id"].notna()].copy()
        n_op_total = int(spine.attrs["meta"]["n_operational_datacenters"])
        extra_meta = {"us_capacity_basis": spine.attrs["meta"]["basis_counts"],
                      "us_unspecified_basis_treated_as": spine.attrs["meta"]["unspecified_as"],
                      "n_operational_uncosted": n_op_total - int(spine.attrs["meta"]["n_with_capacity"]),
                      "n_costed_no_basin": int(fac["basin_id"].isna().sum())}
    else:
        raise ValueError(f"facility_month_account: region {region!r} is not facility-tier")

    grid_source = params["region_config"][region].get("grid_source", "ember_macknick")
    if grid_source == "eia_egrid":                     # US: eGRID subregions, EIA plant data (io/us_grid.py)
        from dcfootprint.geo import join as gj
        from dcfootprint.io import us_grid
        basins = basins if basins is not None else gj.load_aware_basins()
        cf = gj.basin_monthly_cf(basins)
        sm = us_grid.subregion_month(year, cf, basins)
        acct_fac["zone_id"] = us_grid.assign_subregion(acct_fac).astype("string")
        n_no_zone = int(acct_fac["zone_id"].isna().sum())
        acct_fac = acct_fac[acct_fac["zone_id"].notna()].copy()
        extra_meta["n_costed_no_egrid_subregion"] = n_no_zone
        ci = sm[["zone_id", "month", "ci_gco2_per_kwh", "ci_source"]]
        grid_water = sm[["zone_id", "month", "ewif_l_per_mwh", "ewif_hydro_l_per_mwh",
                         "sewif_l_eq_per_mwh", "sewif_hydro_l_eq_per_mwh"]]
        zone = "egrid_subregion"
    else:
        g = grid_tables(zone, year, region)
        cf = g["basin_cf"].copy()
        ci, grid_water = g["ci"], g["grid_water"]
    extra_meta["grid_source"] = grid_source

    if grid_source == "eia_egrid":
        carbon_basis = "generation (eGRID subregion, location-based; EIA-923 x eGRID plant rates)"
    else:
        ci, carbon_basis = charged_ci(ci, region, year, params)

    e = energy_mod.energy_account(acct_fac, params, year)
    e["zone_id"] = (e["zone_id"] if grid_source == "eia_egrid" else e["state"]).astype(str)
    e = carbon_mod.carbon_account(e, ci)

    # --- scope-1 (on-site) water, scarcity at the facility's own basin ---
    # WUE is constant or climate-dependent (water_onsite.wue_model)
    from dcfootprint.account.wue import facility_month_wue
    e = e.merge(facility_month_wue(acct_fac, params, year), on=["facility_id", "month"], how="left",
                validate="many_to_one")
    e["water_onsite_l"] = e["wue_l_per_kwh"] * e["e_it_mwh"] * 1000.0          # MWh -> kWh
    e["basin_id"] = e["basin_id"].astype("int64")
    cf["basin_id"] = cf["basin_id"].astype("int64")
    e = e.merge(cf, on=["basin_id", "month"], how="left", validate="many_to_one")
    missing_cf = int(e["cf"].isna().sum())
    e = e[e["cf"].notna()].copy()
    e["water_scarcity_onsite_l_eq"] = e["water_onsite_l"] * e["cf"]

    # --- scope-2 (grid) water, scarcity at the generation basins of the zone ---
    e = e.merge(grid_water, on=["zone_id", "month"], how="left", validate="many_to_one")
    e["water_grid_l"] = e["ewif_l_per_mwh"] * e["e_grid_mwh"]
    e["water_grid_hydro_l"] = e["ewif_hydro_l_per_mwh"] * e["e_grid_mwh"]
    e["water_scarcity_grid_l_eq"] = e["sewif_l_eq_per_mwh"] * e["e_grid_mwh"]
    e["water_scarcity_grid_hydro_l_eq"] = e["sewif_hydro_l_eq_per_mwh"] * e["e_grid_mwh"]
    e["cf_grid_eff"] = (e["sewif_l_eq_per_mwh"] / e["ewif_l_per_mwh"]).where(e["ewif_l_per_mwh"] > 0, 0.0)

    e["water_phys_l"] = e["water_onsite_l"] + e["water_grid_l"]
    e["water_scarcity_l_eq"] = e["water_scarcity_onsite_l_eq"] + e["water_scarcity_grid_l_eq"]

    e["inference_share"] = float(params["inference"]["sectoral_share"]["default"])
    e["date"] = e["month"].map(lambda m: pd.Timestamp(year, int(m), 1))
    e["region"] = region

    keep = _CONTRACT_COLS + ["state", "zone_id", "basin_id", "facility_type", "capacity_mw", "operator", "city",
                             "cf", "cf_grid_eff", "ci_gco2_per_kwh", "ci_source", "pue", "wue_l_per_kwh", "wue_source",
                             "water_grid_hydro_l", "water_scarcity_grid_hydro_l_eq", "month"]
    keep += [c for c in ("capacity_recorded_mw", "capacity_basis") if c in e.columns]
    account = e[keep].reset_index(drop=True)

    from dcfootprint.validation import schemas
    schemas.FacilityMonthAccount.validate(account[_CONTRACT_COLS])   # contract enforced

    account.attrs["meta"] = {
        "account_year": year, "grid_zone": zone,
        "ci_mean_gco2_per_kwh": round(float((account["carbon_tco2"].sum() * 1000) / account["e_grid_mwh"].sum()), 1),
        "region": region,
        "n_facilities": int(acct_fac["facility_id"].nunique()), "n_operational_total": n_op_total,
        **extra_meta,
        "dropped_facility_months_no_cf": missing_cf,
        "carbon_basis": carbon_basis,
        "ci_state_fill_months": int((~account["ci_source"].isin(["ember_state", "em_consumption", "ember_mix_cea_measured"])).sum()) if zone == "state" else 0,
        "water_grid_source": ("EIA reported cooling water (gaps filled by technology x cooling intensity); Macknick for "
                              "non-reporting plants; AWARE CF at each plant's basin") if grid_source == "eia_egrid"
                             else "Ember fuel mix, sent out, x litres per MWh (Macknick 2012; India's coal: NTPC); fresh water only; AWARE CF at GEM plant basins",
    }
    try:                                           # optional cross-check, CEA not required
        from dcfootprint.io import cea
        account.attrs["meta"]["cea_national_ef_crosscheck"] = round(cea.official_average(year), 4) if region == "India" else None
    except (OSError, KeyError, ValueError):        # CEA workbook absent or reshaped: cross-check only
        account.attrs["meta"]["cea_national_ef_crosscheck"] = None
    return account


def _write_results(account: pd.DataFrame) -> Path:
    """Small, git-committed summary artefacts in dcfootprint/results/."""
    meta = account.attrs["meta"]
    ann = account.groupby(["facility_id", "operator", "city", "state", "basin_id"], as_index=False).agg(
        carbon_tco2_yr=("carbon_tco2", "sum"),
        water_phys_m3_yr=("water_phys_l", lambda s: s.sum() / 1000.0),
        water_onsite_m3_yr=("water_onsite_l", lambda s: s.sum() / 1000.0),
        water_scarcity_m3eq_yr=("water_scarcity_l_eq", lambda s: s.sum() / 1000.0),
        water_scarcity_onsite_m3eq_yr=("water_scarcity_onsite_l_eq", lambda s: s.sum() / 1000.0),
        water_scarcity_grid_m3eq_yr=("water_scarcity_grid_l_eq", lambda s: s.sum() / 1000.0),
        capacity_mw=("capacity_mw", "first"),
    ).sort_values("water_scarcity_m3eq_yr", ascending=False)

    resdir = _repo_root() / "dcfootprint" / "results"
    resdir.mkdir(parents=True, exist_ok=True)
    ann.to_csv(resdir / "india_account_summary.csv", index=False)

    inf = account["inference_share"].iloc[0]
    tot_c = ann["carbon_tco2_yr"].sum()
    tot_wp, tot_w1 = ann["water_phys_m3_yr"].sum(), ann["water_onsite_m3_yr"].sum()
    tot_ws = ann["water_scarcity_m3eq_yr"].sum()
    tot_ws1 = ann["water_scarcity_onsite_m3eq_yr"].sum()
    by_state = ann.groupby("state")["water_scarcity_m3eq_yr"].sum().sort_values(ascending=False)

    carbon_caveat = "- " + carbon_note(str(meta.get("carbon_basis", "generation"))) + "\n"
    md = [
        "# India data-centre account — v2 results (present, operational)\n",
        (f"*Generated by `dcfootprint.account.build` on real data. Account year {meta['account_year']}; "
        f"grid zone = **{meta['grid_zone']}**; carbon basis = **{meta.get('carbon_basis', 'generation')}** "
        f"(energy-weighted mean {meta['ci_mean_gco2_per_kwh']} gCO2/kWh).*\n"),
        (f"- **Facilities in account:** {meta['n_facilities']} (operational, costed, basin-resolved) "
        f"of {meta['n_operational_total']} operational total — coverage gap = un-costed / un-geocoded."),
        f"- **Total carbon:** {tot_c:,.0f} tCO2/yr  (inference-attributed ~{tot_c*inf:,.0f} tCO2/yr at {inf:.0%})",
        f"- **Total physical water:** {tot_wp:,.0f} m3/yr  (scope-1 on-site {tot_w1:,.0f} = {tot_w1/tot_wp:.0%})",
        (f"- **Total scarcity-weighted water:** {tot_ws:,.0f} m3-eq/yr  *(primary metric)* — "
        f"scope-1 {tot_ws1:,.0f} ({tot_ws1/tot_ws:.0%}), scope-2 at generation basins {tot_ws-tot_ws1:,.0f}\n"),
        "## Scarcity-weighted water by state (top 6)\n",
        by_state.head(6).apply(lambda v: f"{v:,.0f} m3-eq/yr").to_string(),
        "\n\n## Top 8 facilities by scarcity-weighted water\n",
        ann.head(8)[["operator", "city", "state", "capacity_mw", "carbon_tco2_yr", "water_scarcity_m3eq_yr"]].to_string(index=False),
        "\n\n### Caveats (v2)\n",
        "- util/PUE are modeled scalars (R1) -> absolutes are indicative; lead with spatial/relative results.\n"
        + carbon_caveat +
        "- scope-2 scarcity uses capacity-weighted CF of the zone's GEM plants per fuel (proxy for generation weighting).\n"
        "- every site is placed at its own locality (datasets/india_dc_facilities/geocodes.csv).\n",
    ]
    (resdir / "RESULTS.md").write_text("\n".join(md), encoding="utf-8")
    return resdir


if __name__ == "__main__":
    account = facility_month_account()
    meta = account.attrs["meta"]
    out = _repo_root() / "dcfootprint" / "outputs" / "account_facility_month.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    account.to_parquet(out)
    resdir = _write_results(account)

    ann_c = account["carbon_tco2"].sum()
    ann_wp = account["water_phys_l"].sum() / 1000.0
    ann_ws = account["water_scarcity_l_eq"].sum() / 1000.0
    print(f"ACCOUNT rows: {len(account)}  facilities: {meta['n_facilities']}  months: {account['date'].nunique()}")
    print(f"meta: {meta}")
    print(f"TOTAL carbon:  {ann_c:,.0f} tCO2/yr")
    print(f"TOTAL water:   {ann_wp:,.0f} m3/yr physical | {ann_ws:,.0f} m3-eq/yr scarcity-weighted")
    print(f"contract: PASS (FacilityMonthAccount)  | wrote {out.name} + results/RESULTS.md + india_account_summary.csv")
