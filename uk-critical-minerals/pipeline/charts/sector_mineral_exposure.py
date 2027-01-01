"""Chart table: the six industries' key minerals, how concentrated their UK supply is, and their other risks.

Question:  which of the industries that depend on critical minerals rely on minerals whose UK supply is
           concentrated in one country, and which rely on minerals with the other risks the page shows?
Decisions: the industries, their key minerals and their size (aGVA in 2024) from pipeline/sectors.py; each
           mineral's largest supplier and its share of UK imports by weight over the latest three complete
           calendar years, by the method of pipeline/supplier_shares.py, as in the 60% chart. Two flags let readers
           highlight the minerals with each risk: world_above_60 (one country produces over 60% of world supply,
           from pipeline/world_production.py, as in the world comparison; "No data" where USGS has no comparable
           series) and china_export_controls (from config/minerals.toml, as in the price chart). The third risk, a
           largest supplier below the world's average political stability, is looked up live from the World Bank
           in the spec, with top_supplier_iso2. The build stops if the UK years are not the USGS years, 2023 to
           2025.
Output:    data/processed/sector_mineral_exposure.csv
           (date, sector, sector_label, agva_gbp_bn, mineral, mineral_name, top_supplier, top_supplier_iso2,
            top_supplier_share, world_above_60, china_export_controls), one row per industry and key mineral, where
           date is the first day of the three years the shares cover (the industries' size is for 2024),
           top_supplier_share is in percent, the flags are "Yes", "No" or "No data", and sector_label is the row
           label: the industry's name and aGVA, with an asterisk after the name when ONS withholds part of the
           industry, so its value is a minimum, e.g. "Energy* (£33.2bn)"

Build it on its own from the project folder: python pipeline/build_charts.py sector_mineral_exposure
"""

from prices import add_mineral_labels
from processing import complete_years, critical_imports, load_abs, period_start
from sectors import MINIMUM, agva_rows, sector_values
from supplier_shares import top_supplier_shares
from world_production import USGS_SERIES, WORLD_YEARS, world_shares

CHART_ID = "sector_mineral_exposure"
SOURCE = "hmrc_ots"                 # key in config/sources.toml, and the interim table select() receives
CREDITS = ["ons_abs", "dbt_tfg", "usgs_mcs", "wb_wdi"]   # also credited: industries, minerals, world, stability
YEARS = 3


def select(ots):
    """Imports of the critical minerals in the latest three complete calendar years."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    if sorted(records["year"].unique()) != WORLD_YEARS:
        raise ValueError("the UK years are not the USGS years, 2023 to 2025: add the matching USGS editions")
    shares = top_supplier_shares(records.assign(window="latest years"), "window")
    pairs = (sector_values(agva_rows(load_abs()))
             .explode("mineral_keys").rename(columns={"mineral_keys": "mineral"}))
    supplier = shares[["mineral", "top_supplier", "top_supplier_iso2", "top_supplier_share"]]
    table = add_mineral_labels(pairs.merge(supplier, on="mineral", how="left", validate="many_to_one"))
    if table["top_supplier_share"].isna().any():
        raise ValueError("a key mineral has no imports in the three years")
    table["top_supplier_share"] = table["top_supplier_share"].round(1)
    minimum = table["ons_coverage"].eq(MINIMUM).map({True: "*", False: ""})
    table["sector_label"] = table["sector"] + minimum + " (£" + table["agva_gbp_bn"].map("{:.1f}".format) + "bn)"
    world = world_shares().set_index("mineral")["share"]
    table["world_above_60"] = (table["mineral"].map(world).gt(60).map({True: "Yes", False: "No"})
                               .where(table["mineral"].isin(USGS_SERIES), "No data"))
    table["date"] = period_start(records["month"]).min()   # the first day of the three years

    columns = ["date", "sector", "sector_label", "agva_gbp_bn", "mineral", "mineral_name", "top_supplier",
               "top_supplier_iso2", "top_supplier_share", "world_above_60", "china_export_controls"]
    return table[columns].sort_values(["agva_gbp_bn", "mineral_name"], ascending=[False, True])
