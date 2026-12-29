"""Chart table: the six industries' value added, next to what the UK spends importing all critical minerals.

Question:  how large are the industries that depend on critical minerals, against the value of the critical
           minerals the UK imports?
Decisions: the industries' aGVA in 2024 from pipeline/sectors.py, and one more row: UK imports of all 34
           critical minerals in the same year (HMRC, every partner, graphite with its natural graphite codes only),
           by value. Value added and the value of goods are different measures, and the imports also serve other
           users (steel, for one), so the comparison shows scale, not a link from inputs to outputs (see DATA.md).
Output:    data/processed/sector_value_and_mineral_imports.csv
           (date, category, value_gbp_bn, measure), seven rows, where date is the first day of the year and measure
           is "Approximate gross value added" or "Value of imports"

Build it on its own from the project folder: python pipeline/build_charts.py sector_value_and_mineral_imports
"""

import pandas as pd

from processing import critical_imports, load_interim, single_period
from sectors import YEAR, agva_rows, sector_values

CHART_ID = "sector_value_and_mineral_imports"
SOURCE = "ons_abs"                  # key in config/sources.toml, and the interim table select() receives
CREDITS = ["hmrc_ots", "dbt_tfg"]   # also credited in the caption: the imports, and the industries
IMPORTS = "UK imports of critical minerals"


def select(abs_table):
    """The aGVA rows for the pinned year (pipeline/sectors.py) in the ONS table."""
    return agva_rows(abs_table)


def build(records):
    """The chart table, built from the selected records."""
    industries = sector_values(records)[["sector", "agva_gbp_bn"]]
    industries.columns = ["category", "value_gbp_bn"]
    industries["measure"] = "Approximate gross value added"

    ots = load_interim(columns=["direction", "mineral", "year", "month", "CommodityId", "Value"])
    imports = critical_imports(ots)
    if not (imports["year"] == YEAR).any() or imports.loc[imports["year"] == YEAR, "month"].nunique() != 12:
        raise ValueError(f"the HMRC trade data does not hold all twelve months of {YEAR}")
    total = imports.loc[imports["year"] == YEAR, "Value"].sum() / 1e9
    imported = pd.DataFrame([{"category": IMPORTS, "value_gbp_bn": round(total, 1),
                              "measure": "Value of imports"}])

    table = pd.concat([industries, imported], ignore_index=True)
    table.insert(0, "date", single_period(pd.to_datetime(records["year"].astype(str), format="%Y")))
    return table.sort_values("value_gbp_bn", ascending=False)
