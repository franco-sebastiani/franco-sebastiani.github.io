"""Chart table: the UK's largest supplier's share of UK imports, against the largest producer's world share.

Question:  is the UK's supply of each critical mineral as concentrated as the world's production of it, or does
           buying through other countries make it look more diversified than it is?
Decisions: both over 2023 to 2025, by weight. The UK side is the 60% test of pipeline/supplier_shares.py, as in
           the 60% chart. The world side is the largest producer's share of world output from
           pipeline/world_production.py, whose 2025 figures are USGS estimates; seven critical minerals have no
           comparable USGS figures and are left out. same_country marks the minerals whose largest UK supplier is
           also the largest world producer, comparing the two sources' country names with USGS_TO_HMRC, where they
           write a country differently. world_top_producer_iso2 is the producer's two-letter code, from
           USGS_ISO2, for the stability chart's World Bank lookup; the build stops if a largest producer has none,
           or if the UK years are not 2023 to 2025.
Output:    data/processed/world_vs_uk_concentration.csv
           (date, mineral, mineral_name, uk_top_supplier, uk_top_supplier_share, world_top_producer,
            world_top_producer_share, world_top_producer_iso2, same_country, production_stage, note), one row per
           mineral, for the scatter and the stability chart's producer view,
           where date is the first day of 2023, shares are in percent, same_country is "Yes" or "No",
           production_stage is the USGS stage of the world figures, and note marks that they include 2025
           estimates

Build it on its own from the project folder: python pipeline/build_charts.py world_vs_uk_concentration
"""

from processing import complete_years, critical_imports, load_minerals, period_start
from supplier_shares import top_supplier_shares
from world_production import USGS_ISO2, USGS_SERIES, USGS_TO_HMRC, WORLD_YEARS, world_shares

CHART_ID = "world_vs_uk_concentration"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["usgs_mcs"]         # also credited in the caption, as the source of world production
YEARS = 3
ESTIMATE_NOTE = "2025 figures are USGS estimates"


def select(ots):
    """Imports of the critical minerals in the latest three complete calendar years."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    if sorted(records["year"].unique()) != WORLD_YEARS:
        raise ValueError("the UK years are not 2023 to 2025: add the matching USGS editions before rebuilding")
    uk = top_supplier_shares(records.assign(window="latest years"), "window")
    uk = (uk[uk["mineral"].isin(USGS_SERIES)][["mineral", "top_supplier", "top_supplier_share"]]
          .rename(columns={"top_supplier": "uk_top_supplier", "top_supplier_share": "uk_top_supplier_share"}))
    world = (world_shares()
             .rename(columns={"country": "world_top_producer", "share": "world_top_producer_share"}))
    table = uk.merge(world, on="mineral", how="inner", validate="one_to_one").assign(note=ESTIMATE_NOTE)
    same = table["world_top_producer"].replace(USGS_TO_HMRC).eq(table["uk_top_supplier"])
    table["same_country"] = same.map({True: "Yes", False: "No"})
    missing = sorted(set(table["world_top_producer"]) - set(USGS_ISO2))
    if missing:
        raise ValueError(f"no two-letter code in USGS_ISO2 for {missing}: add them for the stability chart")
    table["world_top_producer_iso2"] = table["world_top_producer"].map(USGS_ISO2)

    names = load_minerals()
    table["mineral_name"] = table["mineral"].map(lambda key: names[key]["name"])
    for column in ["uk_top_supplier_share", "world_top_producer_share"]:
        table[column] = table[column].round(1)
    table.insert(0, "date", period_start(records["month"]).min())   # the first day of the three years
    columns = ["date", "mineral", "mineral_name", "uk_top_supplier", "uk_top_supplier_share", "world_top_producer",
               "world_top_producer_share", "world_top_producer_iso2", "same_country", "production_stage", "note"]
    return table[columns].sort_values("mineral_name")
