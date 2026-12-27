"""Chart table: UK imports by mineral in 2025.

Week 01.
Question:  which critical and growth minerals does the UK import the most of, by value?
Decisions: imports only; calendar year 2025; all partners, including confidential; each mineral's
           own total, so records under shared codes count towards each of their minerals;
           value in GBP million.
Output:    data/processed/imports_by_mineral_2025.csv (date, mineral, mineral_name, value_gbp_m), where date is
           the year's first day

Build it on its own from the project folder: python pipeline/build_charts.py imports_by_mineral_2025
"""

from processing import load_minerals, single_period

CHART_ID = "imports_by_mineral_2025"
SOURCE = "hmrc_ots"  # key in config/sources.toml


def select(ots):
    """The trade records this chart uses."""
    return ots[(ots["direction"] == "import") & (ots["year"] == 2025)]


def build(records):
    """The chart table, built from the selected records."""
    names = {key: mineral["name"] for key, mineral in load_minerals().items()}

    table = records.groupby("mineral", as_index=False)["Value"].sum()
    table["mineral_name"] = table["mineral"].map(names)
    table["value_gbp_m"] = (table["Value"] / 1e6).round(2)
    table["date"] = single_period(records["month"])
    return (table[["date", "mineral", "mineral_name", "value_gbp_m"]]
            .sort_values("value_gbp_m", ascending=False))
