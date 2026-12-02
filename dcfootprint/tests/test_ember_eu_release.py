import pandas as pd
import pytest

from dcfootprint.io import ember


def test_current_eu_csv_replaces_notice_without_double_counting(tmp_path):
    legacy = tmp_path / "europe_monthly_full_release_long_format.csv"
    legacy.write_text("notice,new_url\nretired,example\n")
    rows = []
    for area, iso, kind, member in [("EU", "EU", "Region", False),
                                    ("Germany", "DEU", "Country or economy", True),
                                    ("Norway", "NOR", "Country or economy", False)]:
        for fuel, g in [("Coal", 4), ("Hard coal", 1), ("Lignite", 3),
                        ("Wind", 3), ("Onshore wind", 2), ("Offshore wind", 1),
                        ("Other renewables", 1), ("Total generation", 8), ("Net imports", 7)]:
            rows.append({"Area": area, "ISO 3 code": iso, "Area type": kind,
                         "EU member": member, "Date": "2023-01-01", "Electricity source": fuel,
                         "Generation (TWh)": g, "Emissions (MtCO2e)": 2,
                         "Emissions intensity (gCO2e/kWh)": 250})
    source = tmp_path / ember.EMBER_EU_MONTHLY
    pd.DataFrame(rows).to_csv(source, index=False)
    result = ember.load_raw("EU", legacy)
    assert set(result.State) == {"EU Total", "Germany"}
    germany = result[result.State == "Germany"].set_index("Variable").Value
    assert germany.to_dict() == {"Coal": 4000, "Wind": 3000, "Other Renewables": 1000,
                                "Total Generation": 8000, "Total emissions": 2000,
                                "CO2 intensity": 250}
    pd.DataFrame(rows + rows[:1]).to_csv(source, index=False)
    with pytest.raises(ValueError, match="duplicate state-month-source"):
        ember.load_raw("EU", legacy)
