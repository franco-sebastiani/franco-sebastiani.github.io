"""Chart table: the scrap of each critical metal the UK sends abroad, as a share of UK demand for the metal.

Question:  Vision 2035 aims for 20% of total annual UK industrial demand for critical minerals to be met through
           recycling of products by 2035. Does the UK export, each year, enough scrap of each metal to cover 20% of
           its demand for it, scrap that could count towards the target if it were recycled in the UK?
Decisions: in tonnes, the strategy's unit for demand (technical annex, Annex 2). Demand follows the annex's method
           (Annex 4) applied to all imports: the yearly average of UK imports of the metal's Annex 5 codes over the
           latest three complete calendar years, every partner. Net scrap exports are the yearly average of exports
           minus imports of the metal's scrap stream in config/recyclable.toml over the same years. Records without
           a net mass are left out of both. Only the seven metals whose scrap records passed the price check in
           DATA.md (Recycling) are included; the reasons for leaving out the other streams are there too.
Output:    data/processed/scrap_exports_share_of_demand.csv
           (date, mineral, mineral_name, demand_tonnes, scrap_exports_tonnes, scrap_imports_tonnes,
            net_scrap_exports_share), one row per metal, where date is the first day of the three years, tonnes
           are yearly averages, and net_scrap_exports_share is net scrap exports as a percent of demand

Build it on its own from the project folder: python pipeline/build_charts.py scrap_exports_share_of_demand
"""

import pandas as pd

from processing import complete_years, critical_imports, load_interim, load_minerals, period_start

CHART_ID = "scrap_exports_share_of_demand"
SOURCE = "hmrc_ots"                 # key in config/sources.toml: the trade data's source
DATASET = "hmrc_ots_recyclable"     # the interim table select() receives: the recyclable streams' trade records
CREDITS = ["eurostat_rrm"]          # also credited in the caption, as the source of the scrap codes
YEARS = 3
# The metals whose scrap records passed the price check (DATA.md, Recycling): their stream, and their mineral
METALS = {"iron_steel": "iron", "aluminium": "aluminium", "nickel": "nickel", "cobalt": "cobalt",
          "titanium": "titanium", "tungsten": "tungsten", "zinc": "zinc"}


def select(trade):
    """The seven metals' scrap trade in the latest three complete calendar years."""
    trade = trade[trade["year"].isin(complete_years(trade)[-YEARS:])]
    return trade[trade["stream"].isin(METALS)]


def tonnes_per_year(records, keys, years):
    """Yearly average net mass in tonnes, by `keys`, from records with a net mass."""
    return records[records["NetMass"] > 0].groupby(keys)["NetMass"].sum() / 1e3 / years


def build(records):
    """The chart table, built from the selected records."""
    years = sorted(records["year"].unique())
    scrap = tonnes_per_year(records, ["stream", "direction"], len(years)).unstack(fill_value=0)

    ots = load_interim(columns=["direction", "mineral", "year", "CommodityId", "NetMass"])
    imports = critical_imports(ots)
    demand = tonnes_per_year(imports[imports["year"].isin(years)], "mineral", len(years))

    names = load_minerals()
    table = pd.DataFrame({"stream": list(METALS), "mineral": list(METALS.values())})
    table["mineral_name"] = table["mineral"].map(lambda key: names[key]["name"])
    table["demand_tonnes"] = table["mineral"].map(demand)
    table["scrap_exports_tonnes"] = table["stream"].map(scrap["export"]).fillna(0)
    table["scrap_imports_tonnes"] = table["stream"].map(scrap["import"]).fillna(0)
    net = table["scrap_exports_tonnes"] - table["scrap_imports_tonnes"]
    table["net_scrap_exports_share"] = (net / table["demand_tonnes"] * 100).round(1)
    for column in ["demand_tonnes", "scrap_exports_tonnes", "scrap_imports_tonnes"]:
        table[column] = table[column].round(0).astype(int)
    table.insert(0, "date", period_start(records["month"]).min())   # the first day of the three years

    columns = ["date", "mineral", "mineral_name", "demand_tonnes", "scrap_exports_tonnes", "scrap_imports_tonnes",
               "net_scrap_exports_share"]
    return table[columns].sort_values("net_scrap_exports_share", ascending=False)
