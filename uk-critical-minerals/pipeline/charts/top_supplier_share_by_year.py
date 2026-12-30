"""Chart table: the largest supplier's share of UK imports of each critical mineral, per calendar year.

Question:  in each year, how close did each critical mineral come to the Vision 2035 cap of 60% from any one
           country, and is the UK moving towards it?
Decisions: the method of pipeline/supplier_shares.py (see DATA.md, The 60% test), per complete calendar year from
           2022, as the target is set on annual demand.
Output:    data/processed/top_supplier_share_by_year.csv
           (date, mineral, mineral_name, imports_tonnes, imports_gbp_m, top_supplier, top_supplier_iso2,
            top_supplier_share, confidential_share, cap_test, top_supplier_by_value, top_supplier_share_by_value),
           one row per critical mineral and year, where date is the year's first day, top_supplier_iso2 is the
           largest supplier's ISO two-letter code, the test is by weight (the last two columns give it by value, as
           a check), shares are in percent, and cap_test is "Above 60%", "Uncertain" or "Below 60%"

Build it on its own from the project folder: python pipeline/build_charts.py top_supplier_share_by_year
"""

from processing import complete_years, critical_imports, load_minerals, period_start
from supplier_shares import test_table

CHART_ID = "top_supplier_share_by_year"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives


def select(ots):
    """Imports of the critical minerals in the complete calendar years from 2022."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots))]


def build(records):
    """The chart table, built from the selected records."""
    table = test_table(records, "year", load_minerals())
    starts = records.groupby("year")["month"].min()
    table["date"] = period_start(table["year"].map(starts), 12)

    columns = ["date", "mineral", "mineral_name", "imports_tonnes", "imports_gbp_m", "top_supplier",
               "top_supplier_iso2", "top_supplier_share", "confidential_share", "cap_test",
               "top_supplier_by_value", "top_supplier_share_by_value"]
    return table[columns].sort_values(["date", "top_supplier_share"], ascending=[True, False])
