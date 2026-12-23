"""L0 — Ember monthly electricity data (India, US, EU; load_raw). Two products per grid zone and month
(zone = state for India and the US, country for the EU; grid.zone):
  * FUEL SHARES -> power-plant (scope-2) water through the Macknick coefficients and the generation
    basins (account/build.grid_tables, geo/generation_basins.py);
  * CO2 INTENSITY of generation -> EU carbon; India's generation-basis carbon, the sensitivity (the India
    account charges consumption CI from Electricity Maps, io/electricitymaps.py; CEA's national factor is a
    cross-check, io/cea.py); the routing CI forecasts; the siting small-grid screen.
US: since round 6 the account takes US carbon and power-plant water from eGRID + EIA (io/us_grid.py); Ember
US gives state names and the Ember-basis sensitivity. Ember retired its US long-format file, so load_raw
reads release_us_subnational_generation_monthly.csv when the old file is absent. The national_* functions
are kept for national cross-checks; shares are ratios, so aggregating Ember's rows is scale-safe.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from dcfootprint.io.facilities import _repo_root
from dcfootprint.settings import params as _cfg_params

# Ember atomic-fuel Variable names that map 1:1 to parameters.yaml ewif_coeff keys.
_FUELS = ["Coal", "Gas", "Nuclear", "Bioenergy", "Hydro", "Solar", "Wind",
          "Other Fossil", "Other Renewables"]


EMBER_FILES = {"India": "india_monthly_full_release_long_format.csv",
               "US": "us_monthly_full_release_long_format.csv",
               "EU": "europe_monthly_full_release_long_format.csv"}


def load_raw(region: str = "India", path: str | Path | None = None) -> pd.DataFrame:
    """Ember monthly release for a region, normalised to ONE long format and unit set:
    columns State, date, Category, Variable, Unit, Value; generation in GWh, emissions in
    ktCO2, intensity labelled gCO2/kWh; the aggregate row named '<X> Total'
      India  as released (states + 'India Total'; 'Others' is not a zone)
      US     as released (states incl. 'Washington, D.C.' + 'US Total')
      EU     country-level release filtered to the EU-27 members; the Ember 'EU' region row
             becomes 'EU Total'. Ember Europe reports TWh / MtCO2e / gCO2e per kWh: converted
             (x1000) and relabelled — note the EU emissions are CO2-EQUIVALENT (flagged)."""
    folder = _repo_root() / "data" / "ember"
    if path is None and region == "US" and (folder / EMBER_US_SUBNATIONAL).exists():      # Ember's current releases first:
        return _drop_impossible_zero_ci(_us_subnational_to_long(pd.read_csv(folder / EMBER_US_SUBNATIONAL)))
    if path is None and region == "EU" and (folder / EMBER_EU_MONTHLY).exists():          # the long files are retired
        return _drop_impossible_zero_ci(_eu_monthly_to_long(pd.read_csv(folder / EMBER_EU_MONTHLY)))
    path = Path(path) if path else folder / EMBER_FILES[region]
    if region == "US" and _retired(path):
        sub = path.parent / EMBER_US_SUBNATIONAL
        if not sub.exists():
            raise FileNotFoundError(f"{path.name} is retired by Ember; download {EMBER_US_SUBNATIONAL} into {sub.parent}")
        return _drop_impossible_zero_ci(_us_subnational_to_long(pd.read_csv(sub)))
    if region == "EU" and _retired(path):
        path = path.parent / EMBER_EU_MONTHLY
    df = pd.read_csv(path)
    if region == "EU" and "Electricity source" in df.columns:
        return _drop_impossible_zero_ci(_eu_monthly_to_long(df))
    df["date"] = pd.to_datetime(df["Date"])
    if region == "EU":
        member = df["EU"].astype(str).str.lower().isin(["true", "1", "1.0"])
        countries = df["Area type"].eq("Country or economy") & member
        agg = df["Area"].eq("EU") & df["Area type"].eq("Region")
        df = df[countries | agg].copy()
        df["State"] = df["Area"].where(~agg, "EU Total")
        conv = {"TWh": ("GWh", 1000.0), "MtCO2e": ("ktCO2", 1000.0), "gCO2e per kWh": ("gCO2/kWh", 1.0)}
        for u, (new, k) in conv.items():
            m = df["Unit"].eq(u)
            df.loc[m, "Value"] = df.loc[m, "Value"] * k
            df.loc[m, "Unit"] = new
        # Ember Europe splits fuels finer than India/US: fold onto the 9-fuel set (lignite takes
        # the coal EWIF coefficient — flagged), and build 'Total emissions' as the fuel sum.
        fuel_map = {"Hard coal": "Coal", "Lignite": "Coal", "Onshore wind": "Wind", "Offshore wind": "Wind",
                    "Other fossil": "Other Fossil", "Other renewables": "Other Renewables"}
        df["Variable"] = df["Variable"].replace({"Total generation": "Total Generation"})
        fuel = df["Subcategory"].eq("Fuel") & df["Unit"].isin(["GWh", "ktCO2"])
        f = df[fuel].assign(Variable=lambda d: d["Variable"].replace(fuel_map))
        keys = ["State", "date", "Date", "Category", "Subcategory", "Variable", "Unit"]
        f = f.groupby(keys, as_index=False)["Value"].sum()
        tot_em = (f[f["Category"].eq("Power sector emissions")].groupby(["State", "date", "Date"], as_index=False)["Value"].sum()
                  .assign(Category="Power sector emissions", Subcategory="Total", Variable="Total emissions", Unit="ktCO2"))
        # the release also carries aggregate rows named Coal and Wind; the parts above already add up to them
        rest = df[~fuel & ~df["Unit"].eq("%")]
        rest = rest[~(rest["Subcategory"].eq("Aggregate fuel") & rest["Variable"].isin(_FUELS))]
        df = pd.concat([rest, f, tot_em], ignore_index=True)
    return _drop_impossible_zero_ci(df)


# Ember retired us_monthly_full_release_long_format.csv (the file now holds only a notice) in
# favour of this subnational release, which reports LIFECYCLE CO2e (e.g. solar 48, nuclear ~5
# gCO2e/kWh), not the direct CO2 of the old file. It is read only when the old file is absent,
# and the US account itself takes its carbon from eGRID/EIA (io/us_grid.py), not from Ember.
EMBER_US_SUBNATIONAL = "release_us_subnational_generation_monthly.csv"
_US_FUELS = {"Bioenergy": "Bioenergy", "Coal": "Coal", "Gas": "Gas", "Hydro": "Hydro", "Nuclear": "Nuclear",
             "Other fossil": "Other Fossil", "Other renewables": "Other Renewables", "Solar": "Solar",
             "Wind": "Wind", "Fossil": "Fossil", "Total generation": "Total Generation"}


def _retired(path: Path) -> bool:
    """True if the old US file is absent or is Ember's retirement notice (header 'notice,new_url')."""
    if not path.exists():
        return True
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.readline().strip().lower().startswith("notice")


EMBER_EU_MONTHLY = "release_generation_monthly_lower.csv"


def _eu_monthly_to_long(raw: pd.DataFrame) -> pd.DataFrame:
    """Ember July 2026 wide CSV to the pipeline's EU columns (generation and lifecycle CO2e)."""
    member = raw["EU member"].astype(str).str.lower().isin(["true", "1", "1.0"])
    agg = raw["Area"].eq("EU") & raw["Area type"].eq("Region")
    d = raw.loc[(raw["Area type"].eq("Country or economy") & member) | agg].copy()
    d["State"] = d["Area"].where(~agg, "EU Total")
    d["date"] = pd.to_datetime(d["Date"])
    canonical = d["Electricity source"].map(_US_FUELS)
    base = ["State", "ISO 3 code", "date", "Date"]
    if d.duplicated(["State", "date", "Electricity source"]).any():
        raise ValueError("duplicate state-month-source rows in the Ember EU release")
    # Parent rows Coal and Wind already include their children. Never count both.
    gen = d.loc[canonical.notna(), base].assign(
        Variable=canonical, Category="Electricity generation", Unit="GWh",
        Value=d["Generation (TWh)"] * 1000,
    )
    totals = d[d["Electricity source"].eq("Total generation")]
    em = totals[base].assign(Category="Power sector emissions", Variable="Total emissions",
                             Unit="ktCO2", Value=totals["Emissions (MtCO2e)"] * 1000)
    ci = totals[base].assign(Category="Power sector emissions", Variable="CO2 intensity",
                             Unit="gCO2/kWh", Value=totals["Emissions intensity (gCO2e/kWh)"])
    return pd.concat([gen, em, ci], ignore_index=True)


def _us_subnational_to_long(raw: pd.DataFrame) -> pd.DataFrame:
    """Ember US subnational release -> the long format of load_raw (State, State code, date,
    Category, Variable, Unit, Value), generation in GWh, emissions in kt, intensity in g/kWh;
    Ember's 'US (total)' row becomes 'US Total'. Values are lifecycle CO2e (see above)."""
    # Puerto Rico is its own grid and is not in Ember's 'US (total)': dropped, so states sum to the total
    d = raw[raw["Electricity source"].isin(_US_FUELS) & (raw["State"] != "Puerto Rico")].copy()
    d["date"] = pd.to_datetime(d["Date"])
    d["Variable"] = d["Electricity source"].map(_US_FUELS)
    base = ["State", "State code", "date", "Date"]
    gen = d[base + ["Variable"]].assign(Category="Electricity generation", Unit="GWh",
                                       Value=d["Generation (TWh)"] * 1000.0)
    tot = d[d["Variable"] == "Total Generation"]
    em = tot[base].assign(Category="Power sector emissions", Variable="Total emissions", Unit="ktCO2",
                          Value=tot["Emissions (MtCO2e)"] * 1000.0)
    long = pd.concat([gen, em], ignore_index=True)
    long["State"] = long["State"].replace({"US (total)": "US Total"})      # Ember's own national row
    g = long[long["Variable"] == "Total Generation"].set_index(["State", "date"])["Value"]
    e = long[long["Variable"] == "Total emissions"].set_index(["State", "date"])["Value"]
    ci = (e / g * 1000.0).rename("Value").dropna().reset_index()          # kt/GWh -> g/kWh
    ci = ci.merge(long[["State", "State code", "date", "Date"]].drop_duplicates(["State", "date"]), on=["State", "date"])
    ci = ci.assign(Category="Power sector emissions", Variable="CO2 intensity", Unit="gCO2/kWh")
    return pd.concat([long, ci], ignore_index=True)


def _drop_impossible_zero_ci(df: pd.DataFrame) -> pd.DataFrame:
    """Drop CO2-intensity rows that read exactly 0 in a zone-month with positive FOSSIL generation:
    fossil generation always emits, so these are data errors, not clean months. Evidence (raw files):
    Ember Europe lists EU CO2 intensity 0.00 for Jan-Apr 2026 next to ~94 TWh/month of fossil
    generation (emissions not yet published), and Luxembourg 0.00 in 4 months (2 in 2023) with fossil
    generation. Dropped rows fall back to the documented national/EU fill in zone_month_ci(). Zero
    intensity with zero fossil generation (Goa, Lakshadweep, Luxembourg Oct 2025) is kept as genuine."""
    fos = df[df["Variable"].eq("Fossil") & df["Unit"].eq("GWh")]
    if fos.empty:
        fos = df[df["Variable"].isin(["Coal", "Gas", "Other Fossil"]) & df["Unit"].eq("GWh")]
    fos = fos.groupby(["State", "date"])["Value"].sum()
    zero_ci = df["Variable"].eq("CO2 intensity") & df["Value"].eq(0)
    if not zero_ci.any():
        return df
    key = pd.MultiIndex.from_frame(df.loc[zero_ci, ["State", "date"]])
    bad = zero_ci.copy()
    bad[zero_ci] = fos.reindex(key).fillna(0).to_numpy() > 0
    return df[~bad].reset_index(drop=True)


def load_india_raw(path: str | Path | None = None) -> pd.DataFrame:
    return load_raw("India", path)


def national_of(raw: pd.DataFrame) -> str:
    """The aggregate row's name ('India Total', 'US Total', 'EU Total')."""
    tot = [x for x in raw["State"].dropna().unique() if str(x).endswith(" Total")]
    if len(tot) != 1:
        raise ValueError(f"expected one '<X> Total' row, found {tot}")
    return tot[0]


def zones_of(raw: pd.DataFrame) -> list[str]:
    nat = national_of(raw)
    return sorted(z for z in raw["State"].dropna().unique() if z not in {nat, "Others"})


def national_monthly_fuel_shares(raw: pd.DataFrame) -> pd.DataFrame:
    """[date, fuel, share] — national generation share per fuel per month.
    Shares are ratios, so summing across state (and any national) rows is safe."""
    gen = raw[(raw["Category"] == "Electricity generation")
              & (raw["Variable"].isin(_FUELS))
              & (raw["Unit"] == "GWh")].copy()
    national = gen[gen["State"] == national_of(raw)]        # exact national row
    if national.empty:                                       # fallback: sum states (skip 'total' to avoid double-count)
        national = gen[gen["State type"].isin(["state", "Union territory"])]
    nat = (national.groupby(["date", "Variable"], as_index=False)["Value"].sum()
              .rename(columns={"Variable": "fuel", "Value": "gwh"}))
    nat["gwh"] = nat["gwh"].clip(lower=0)
    tot = nat.groupby("date")["gwh"].transform("sum")
    nat["share"] = (nat["gwh"] / tot).fillna(0.0)
    return nat[["date", "fuel", "share"]]


def national_monthly_ci(raw: pd.DataFrame) -> pd.DataFrame:
    """[date, ci_gco2_per_kwh] — generation-based national CI (flagged sensitivity)."""
    ci = raw[(raw["Variable"] == "CO2 intensity") & (raw["Unit"] == "gCO2/kWh")].copy()
    national = ci[ci["State"] == national_of(raw)]
    if national.empty:
        national = ci
    return (national.groupby("date", as_index=False)["Value"].mean()
              .rename(columns={"Value": "ci_gco2_per_kwh"}))


def monthly_ewif_l_per_mwh(shares: pd.DataFrame, ewif_coeff: dict[str, float]) -> pd.DataFrame:
    """[month(1-12), ewif_l_per_mwh] — climatological monthly scope-2 water intensity,
    averaged across available years (the account is a representative-year panel)."""
    s = shares.copy()
    s["coeff"] = s["fuel"].map(ewif_coeff)
    missing = sorted(s.loc[s["coeff"].isna(), "fuel"].unique())
    if missing:
        raise KeyError(f"Fuels with no EWIF coefficient (add to parameters.yaml): {missing}")
    s["contrib"] = s["share"] * s["coeff"]
    per_date = s.groupby("date", as_index=False)["contrib"].sum().rename(columns={"contrib": "ewif"})
    per_date["month"] = per_date["date"].dt.month
    return (per_date.groupby("month", as_index=False)["ewif"].mean()
                    .rename(columns={"ewif": "ewif_l_per_mwh"}))


# --------------------------------------------------------------------------- #
# Zone-month tables (zone = Ember state/country, or the aggregate for every zone)
# --------------------------------------------------------------------------- #


def zone_month_ci(raw: pd.DataFrame, year: int, zone: str = "state") -> pd.DataFrame:
    """[zone_id, month, ci_gco2_per_kwh, ci_source] for `year`.
    zone='state': Ember state generation CI (generation-based; R2 caveat), with the national
    value filling any state-month Ember leaves blank. zone='national': India Total for all."""
    ci = raw[(raw["Variable"] == "CO2 intensity") & (raw["Unit"] == "gCO2/kWh")
             & (raw["date"].dt.year == year)].copy()
    ci["month"] = ci["date"].dt.month
    nat = (ci[ci["State"] == national_of(raw)].groupby("month")["Value"].mean()
           .rename("ci_national"))
    states = zones_of(raw)
    grid = pd.MultiIndex.from_product([states, range(1, 13)], names=["zone_id", "month"]).to_frame(index=False)
    grid = grid.merge(nat, on="month", how="left")
    if zone == "state":
        st = (ci[ci["State"].isin(states)].groupby(["State", "month"])["Value"].mean()
              .rename("ci_state").reset_index().rename(columns={"State": "zone_id"}))
        grid = grid.merge(st, on=["zone_id", "month"], how="left")
        grid["ci_gco2_per_kwh"] = grid["ci_state"].fillna(grid["ci_national"])
        grid["ci_source"] = grid["ci_state"].notna().map({True: "ember_state", False: "ember_national_fill"})
    elif zone == "national":
        grid["ci_gco2_per_kwh"] = grid["ci_national"]
        grid["ci_source"] = "ember_national"
    else:
        raise ValueError(f"unknown grid zone {zone!r} (state | national)")
    from dcfootprint.validation import schemas
    return schemas.EmberZoneMonth.validate(grid[["zone_id", "month", "ci_gco2_per_kwh", "ci_source"]])


def zone_month_fuel_shares(raw: pd.DataFrame, year: int, zone: str = "state") -> pd.DataFrame:
    """[zone_id, month, fuel, share] generation shares for `year`; a state-month with no
    generation in Ember takes the national shares (flagged via share_source)."""
    gen = raw[(raw["Category"] == "Electricity generation") & (raw["Variable"].isin(_FUELS))
              & (raw["Unit"] == "GWh") & (raw["date"].dt.year == year)].copy()
    gen["month"] = gen["date"].dt.month
    gen["Value"] = gen["Value"].clip(lower=0)

    def _shares(df, key):
        g = df.groupby([key, "month", "Variable"], as_index=False)["Value"].sum()
        g["share"] = g["Value"] / g.groupby([key, "month"])["Value"].transform("sum")
        return g.rename(columns={key: "zone_id", "Variable": "fuel"})[["zone_id", "month", "fuel", "share"]]

    nat = _shares(gen[gen["State"] == national_of(raw)], "State").drop(columns="zone_id")
    states = zones_of(raw)
    if zone == "national":
        out = pd.concat([nat.assign(zone_id=s) for s in states], ignore_index=True)
        out["share_source"] = "ember_national"
        from dcfootprint.validation import schemas
        return schemas.FuelShares.validate(out)
    st = _shares(gen[gen["State"].isin(states)], "State").dropna(subset=["share"])
    have = set(map(tuple, st[["zone_id", "month"]].drop_duplicates().values))
    missing = [(s, m) for s in states for m in range(1, 13) if (s, m) not in have]
    fill = pd.concat([nat[nat["month"] == m].assign(zone_id=s) for s, m in missing]
                     or [nat.iloc[0:0].assign(zone_id="")], ignore_index=True)
    st["share_source"] = "ember_state"
    fill["share_source"] = "ember_national_fill"
    from dcfootprint.validation import schemas
    return schemas.FuelShares.validate(
        pd.concat([st, fill], ignore_index=True)[["zone_id", "month", "fuel", "share", "share_source"]])


def net_shares(shares: pd.DataFrame, net_per_gross: dict | None) -> pd.DataFrame:
    """Shares of the electricity SENT OUT instead of the electricity generated: stations use part of their own output
    (region_config.<R>.net_per_gross, by fuel; a fuel not named there counts as 1)."""
    if not net_per_gross:
        return shares
    s = shares.copy()
    s["share"] = s["share"] * s["fuel"].map(net_per_gross).fillna(1.0)
    s["share"] /= s.groupby(["zone_id", "month"])["share"].transform("sum")
    return s


if __name__ == "__main__":
    raw = load_india_raw()
    print("States:", sorted(map(str, raw["State"].dropna().unique()))[:30])
    print("State type:", raw["State type"].dropna().unique().tolist())
    shares = national_monthly_fuel_shares(raw)
    latest = shares[shares["date"] == shares["date"].max()].set_index("fuel")["share"].round(3)
    print(f"\nfuel shares @ {shares['date'].max().date()} (sum={latest.sum():.2f}):\n{latest.to_dict()}")
    params = _cfg_params()
    ewif = monthly_ewif_l_per_mwh(shares, params["water_grid"]["ewif_coeff_L_per_MWh"])
    print("\nmonthly EWIF (L/MWh):\n", ewif.to_string(index=False))
    ci = national_monthly_ci(raw)
    print(f"\nnational CI (gen-proxy) range: {ci['ci_gco2_per_kwh'].min():.0f}-{ci['ci_gco2_per_kwh'].max():.0f} gCO2/kWh")
