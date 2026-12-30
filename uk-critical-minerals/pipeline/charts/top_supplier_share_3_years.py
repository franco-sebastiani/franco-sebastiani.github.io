"""Chart table: the largest supplier's share of UK imports of each critical mineral, over the latest three years.

Question:  over the latest three complete calendar years together, which critical minerals breach the Vision 2035
           cap of 60% from any one country?
Decisions: the method of pipeline/supplier_shares.py (see DATA.md, The 60% test), with the imports of the latest
           three complete calendar years added together, as the technical annex estimates current consumption from
           a 3-year average of UK imports (Annex 4). The three years move forward as each year completes.
Output:    data/processed/top_supplier_share_3_years.csv
           (date, mineral, mineral_name, imports_tonnes, imports_gbp_m, top_supplier, top_supplier_iso2,
            top_supplier_share, confidential_share, cap_test, top_supplier_by_value, top_supplier_share_by_value),
           one row per critical mineral, where date is the first day of the three years, imports are the three
           years' totals, top_supplier_iso2 is the largest supplier's ISO two-letter code (for the World Bank
           lookup in the supplier stability chart), the test is by weight (the last two columns give it by value,
           as a check), shares are in percent, and cap_test is "Above 60%", "Uncertain" or "Below 60%"

Build it on its own from the project folder: python pipeline/build_charts.py top_supplier_share_3_years
"""

from processing import complete_years, critical_imports, load_minerals, period_start
from supplier_shares import test_table

CHART_ID = "top_supplier_share_3_years"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
YEARS = 3


def select(ots):
    """Imports of the critical minerals in the latest three complete calendar years."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    table = test_table(records.assign(window="latest years"), "window", load_minerals())
    table["date"] = period_start(records["month"]).min()   # the first day of the three years

    columns = ["date", "mineral", "mineral_name", "imports_tonnes", "imports_gbp_m", "top_supplier",
               "top_supplier_iso2", "top_supplier_share", "confidential_share", "cap_test",
               "top_supplier_by_value", "top_supplier_share_by_value"]
    return table[columns].sort_values("top_supplier_share", ascending=False)
