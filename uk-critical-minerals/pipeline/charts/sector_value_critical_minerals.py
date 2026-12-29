"""Chart table: the size of the UK industries that depend on critical minerals, with each one's key minerals.

Question:  how much UK economic activity rests on industries that need critical minerals?
Decisions: the industries, their size and its year come from pipeline/sectors.py: the six sectors of
           config/sectors.toml, approximate gross value added (aGVA) from the ONS Annual Business Survey for 2024,
           the strategy's starting year, from published figures only (a sector with withheld parts is a minimum,
           and the withheld parts are named); value in GBP billion.
Output:    data/processed/sector_value_critical_minerals.csv
           (date, sector, agva_gbp_bn, ons_coverage, industries_missing, minerals), where date is the first day
           of the year the figures cover; ons_coverage says whether ONS published the sector's full value ("Full
           value published") or withheld part of it, so the value is a minimum ("Part withheld by ONS
           (minimum)"); and industries_missing lists the SIC classes whose figures ONS withheld

Build it on its own from the project folder: python pipeline/build_charts.py sector_value_critical_minerals
"""

import pandas as pd

from processing import single_period
from sectors import agva_rows, sector_values

CHART_ID = "sector_value_critical_minerals"
SOURCE = "ons_abs"     # key in config/sources.toml, and the interim table select() receives
CREDITS = ["dbt_tfg"]  # also credited in the caption, as the source of the sectors and their minerals


def select(abs_table):
    """The aGVA rows for the pinned year (pipeline/sectors.py) in the ONS table."""
    return agva_rows(abs_table)


def build(records):
    """The chart table, built from the selected records."""
    table = sector_values(records).drop(columns=["sector_key", "mineral_keys"])
    table.insert(0, "date", single_period(pd.to_datetime(records["year"].astype(str), format="%Y")))
    return table.sort_values("agva_gbp_bn", ascending=False)
