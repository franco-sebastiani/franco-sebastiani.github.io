"""Chart table: the six industries' key minerals and how concentrated their UK supply is, for a matrix.

Question:  which of the industries that depend on critical minerals rely on minerals whose UK supply is
           concentrated in one country?
Decisions: the industries, their key minerals and their size (aGVA in 2024) from pipeline/sectors.py; each
           mineral's largest supplier and its share of UK imports by weight over the latest three complete calendar
           years, by the method of pipeline/supplier_shares.py, as in the 60% chart.
Output:    data/processed/sector_mineral_exposure.csv
           (date, sector, sector_label, agva_gbp_bn, mineral, mineral_name, top_supplier, top_supplier_share,
            china_export_controls), one row per industry and key mineral, where date is the first day of the three
           years the shares cover (the industries' size is for 2024), top_supplier_share is in percent, and
           sector_label is the row label: the industry's name and aGVA, with an asterisk after the name when ONS
           withholds part of the industry, so its value is a minimum, e.g. "Energy* (£33.2bn)"

Build it on its own from the project folder: python pipeline/build_charts.py sector_mineral_exposure
"""

from prices import add_mineral_labels
from processing import complete_years, critical_imports, load_abs, period_start
from sectors import MINIMUM, agva_rows, sector_values
from supplier_shares import top_supplier_shares

CHART_ID = "sector_mineral_exposure"
SOURCE = "hmrc_ots"                 # key in config/sources.toml, and the interim table select() receives
CREDITS = ["ons_abs", "dbt_tfg"]    # also credited in the caption: the industries' size, and their key minerals
YEARS = 3


def select(ots):
    """Imports of the critical minerals in the latest three complete calendar years."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    shares = top_supplier_shares(records.assign(window="latest years"), "window")
    pairs = (sector_values(agva_rows(load_abs()))
             .explode("mineral_keys").rename(columns={"mineral_keys": "mineral"}))
    table = add_mineral_labels(pairs.merge(shares[["mineral", "top_supplier", "top_supplier_share"]], on="mineral",
                                           how="left", validate="many_to_one"))
    if table["top_supplier_share"].isna().any():
        raise ValueError("a key mineral has no imports in the three years")
    table["top_supplier_share"] = table["top_supplier_share"].round(1)
    minimum = table["ons_coverage"].eq(MINIMUM).map({True: "*", False: ""})
    table["sector_label"] = table["sector"] + minimum + " (£" + table["agva_gbp_bn"].map("{:.1f}".format) + "bn)"
    table["date"] = period_start(records["month"]).min()   # the first day of the three years

    columns = ["date", "sector", "sector_label", "agva_gbp_bn", "mineral", "mineral_name", "top_supplier",
               "top_supplier_share", "china_export_controls"]
    return table[columns].sort_values(["agva_gbp_bn", "mineral_name"], ascending=[False, True])
