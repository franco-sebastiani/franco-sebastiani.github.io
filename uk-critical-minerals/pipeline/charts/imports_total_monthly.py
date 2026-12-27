"""Chart table: total UK imports of critical and growth minerals, by month.

Week 01.
Question:  how has the value of UK imports of these minerals changed since January 2022?
Decisions: imports only; all partners, including confidential; records under shared codes
           counted once; value in GBP million.
Output:    data/processed/imports_total_monthly.csv (date, value_gbp_m)

Build it on its own from the project folder: python pipeline/build_charts.py imports_total_monthly
"""

from processing import period_start, unique_records

CHART_ID = "imports_total_monthly"
SOURCE = "hmrc_ots"  # key in config/sources.toml


def select(ots):
    """The trade records this chart uses."""
    return ots[ots["direction"] == "import"]


def build(records):
    """The chart table, built from the selected records."""
    imports = unique_records(records)
    table = imports.groupby("month", as_index=False)["Value"].sum()
    table["date"] = period_start(table["month"])
    table["value_gbp_m"] = (table["Value"] / 1e6).round(2)
    return table[["date", "value_gbp_m"]]
