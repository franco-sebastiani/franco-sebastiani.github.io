"""Chart table: UK import prices of the critical minerals, by half-year, with 2022 = 100.

Question:  did UK import prices rise more for the critical minerals China put under export control than
           for the other critical minerals?
Decisions: imports of all 34 critical minerals, graphite with its natural graphite codes only (HS chapter
           25), as in notebook 05; every partner, including confidential; complete half-years from 2022.
           The index is a geometric Laspeyres index. Each CN8 code's price per kg (value / net mass, or
           grams for the platinum group metals of HS 7110) is taken relative to its own 2022 price, and the
           mineral's index is the geometric mean of these, weighted by each code's share of the mineral's
           2022 import value. Fixed 2022 weights keep a shift between cheap and dear products from showing
           up as a price change; the geometric mean keeps a one-off odd price (a 1 kg parcel, say) from
           dominating. Codes with no 2022 imports have no base price and are left out; a half-year averages
           over the codes imported in it; records without a quantity or value are left out of the index.
           The minerals under Chinese export controls, and the month each control was announced, come from
           china_export_controls in config/minerals.toml.
Output:    data/processed/import_prices_critical_minerals.csv
           (mineral, mineral_name, half_year, date, price_index, china_controls, controls_announced,
            value_gbp_m, tonnes), one row per mineral and half-year with an index

Build it on its own from the project folder: python pipeline/build_charts.py import_prices_critical_minerals
"""

import numpy as np

from processing import load_minerals

CHART_ID = "import_prices_critical_minerals"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["china_controls"]   # also credited in the caption, as the source of the control dates

BASE_YEAR = 2022
NATURAL_GRAPHITE = 25          # HS chapter of natural graphite, the only graphite on the critical list
PRECIOUS_METALS = 7110         # HS heading of platinum group metals, whose supplementary unit is grams
CONTROLS = "Chinese export controls"
NO_CONTROLS = "No Chinese export controls"


def half_year(months):
    """The half-year of each month, as '2022 H1'."""
    return months.dt.year.astype(str) + " H" + (months.dt.month.gt(6) + 1).astype(str)


def select(ots):
    """Imports of the critical minerals, in the complete half-years from 2022."""
    critical = [key for key, mineral in load_minerals().items() if "critical" in mineral["lists"]]
    imports = ots[(ots["direction"] == "import") & ots["mineral"].isin(critical) & (ots["year"] >= BASE_YEAR)]
    imports = imports[(imports["mineral"] != "graphite")
                      | (imports["CommodityId"] // 1_000_000 == NATURAL_GRAPHITE)]

    # A half-year is complete when the trade data holds all six of its months
    months = ots["month"].drop_duplicates()
    months_per_half = months.groupby(half_year(months)).size()
    complete = months_per_half[months_per_half == 6].index
    return imports[half_year(imports["month"]).isin(complete)]


def build(records):
    """The chart table, built from the selected records."""
    minerals = load_minerals()
    records = records.assign(half_year=half_year(records["month"]))

    # Quantity in kg: net mass, except for the precious metals of HS 7110 (platinum group), which HMRC
    # records more precisely in grams as their supplementary unit
    precious = records["CommodityId"] // 10_000 == PRECIOUS_METALS
    records = records.assign(kg=records["NetMass"].where(~precious, records["SuppUnit"] / 1000))
    priced = records[(records["kg"] > 0) & (records["Value"] > 0)]

    # Each code's 2022 price per kg, and its share of its mineral's 2022 import value
    base = (priced[priced["year"] == BASE_YEAR]
            .groupby(["mineral", "CommodityId"], as_index=False)
            .agg(base_value=("Value", "sum"), base_kg=("kg", "sum")))
    base["base_price"] = base["base_value"] / base["base_kg"]
    base["weight"] = base["base_value"] / base.groupby("mineral")["base_value"].transform("sum")

    # Each code's price per kg in each half-year, relative to its 2022 price (codes with a 2022 price only)
    codes = (priced.groupby(["mineral", "half_year", "CommodityId"], as_index=False)[["Value", "kg"]].sum()
             .merge(base[["mineral", "CommodityId", "base_price", "weight"]], on=["mineral", "CommodityId"]))
    codes["weighted_log"] = np.log(codes["Value"] / codes["kg"] / codes["base_price"]) * codes["weight"]
    sums = codes.groupby(["mineral", "half_year"])[["weighted_log", "weight"]].sum()
    table = (np.exp(sums["weighted_log"] / sums["weight"]) * 100).round(1).rename("price_index").reset_index()

    # What lies behind each index: the half-year's import value (all records) and mass (records in the index)
    value = records.groupby(["mineral", "half_year"])["Value"].sum().div(1e6).round(2).rename("value_gbp_m")
    tonnes = priced.groupby(["mineral", "half_year"])["kg"].sum().div(1e3).round(1).rename("tonnes")
    table = table.join(value, on=["mineral", "half_year"]).join(tonnes, on=["mineral", "half_year"])

    announced = {key: mineral.get("china_export_controls", "") for key, mineral in minerals.items()}
    table["mineral_name"] = table["mineral"].map(lambda key: minerals[key]["name"])
    table["controls_announced"] = table["mineral"].map(announced)
    table["china_controls"] = table["controls_announced"].map(lambda month: CONTROLS if month else NO_CONTROLS)
    table["date"] = table["half_year"].str.replace(" H1", "-01-01").str.replace(" H2", "-07-01")  # its first day

    columns = ["mineral", "mineral_name", "half_year", "date", "price_index", "china_controls",
               "controls_announced", "value_gbp_m", "tonnes"]
    return table[columns].sort_values(["mineral_name", "date"])
