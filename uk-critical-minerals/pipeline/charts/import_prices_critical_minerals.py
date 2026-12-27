"""Chart table: UK import prices of the critical minerals, by month (or quarter or half-year), with 2022 = 100.

Question:  did UK import prices rise more for the critical minerals China put under export control than
           for the other critical minerals?
Decisions: imports of all 34 critical minerals, graphite with its natural graphite codes only (HS chapter
           25), as in notebook 05; every partner, including confidential; complete periods from 2022, each
           period one month, quarter or half-year as PERIOD sets (months for now).
           The index is a geometric Laspeyres index. Each CN8 code's price per kg (value / net mass, or
           grams for the platinum group metals of HS 7110) is taken relative to its own 2022 price, and the
           mineral's index is the geometric mean of these, weighted by each code's share of the mineral's
           2022 import value. Fixed 2022 weights keep a shift between cheap and dear products from showing
           up as a price change; the geometric mean keeps a one-off odd price (a 1 kg parcel, say) from
           dominating. Codes with no 2022 imports have no base price and are left out; a period averages
           over the codes imported in it, and a mineral with no priced imports in a period has no row for it;
           records without a quantity or value are left out of the index.
           The minerals under Chinese export controls, and the month each control was announced, come from
           china_export_controls in config/minerals.toml.
Output:    data/processed/import_prices_critical_minerals.csv
           (mineral, mineral_name, period, date, price_index, china_controls, controls_announced,
            value_gbp_m, tonnes), one row per mineral and period with an index. period labels the period
           ('2025-03', '2025 Q1' or '2025 H1') and date is its middle, where the chart draws its point.

Build it on its own from the project folder: python pipeline/build_charts.py import_prices_critical_minerals
"""

import numpy as np
import pandas as pd

from processing import load_minerals

CHART_ID = "import_prices_critical_minerals"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["china_controls"]   # also credited in the caption, as the source of the control dates

PERIOD = "month"               # what each point covers: "month", "quarter" or "half" (a half-year)
MONTHS_IN = {"month": 1, "quarter": 3, "half": 6}
BASE_YEAR = 2022
NATURAL_GRAPHITE = 25          # HS chapter of natural graphite, the only graphite on the critical list
PRECIOUS_METALS = 7110         # HS heading of platinum group metals, whose supplementary unit is grams
CONTROLS = "Chinese export controls"
NO_CONTROLS = "No Chinese export controls"


def period_of(months):
    """The period each month falls in, labelled '2022-01', '2022 Q1' or '2022 H1' as PERIOD sets."""
    if PERIOD == "month":
        return months.dt.strftime("%Y-%m")
    if PERIOD == "quarter":
        return months.dt.year.astype(str) + " Q" + months.dt.quarter.astype(str)
    return months.dt.year.astype(str) + " H" + (months.dt.month.gt(6) + 1).astype(str)


def middle_of(months):
    """The middle day of the period each month falls in (the 16th of a month, 15 February for a first quarter)."""
    size = MONTHS_IN[PERIOD]
    start = pd.to_datetime(pd.DataFrame({"year": months.dt.year,
                                         "month": months.dt.month - (months.dt.month - 1) % size, "day": 1}))
    return (start + pd.to_timedelta(size * 365.25 / 24, unit="D")).dt.floor("D")


def select(ots):
    """Imports of the critical minerals, in the complete periods from 2022."""
    critical = [key for key, mineral in load_minerals().items() if "critical" in mineral["lists"]]
    imports = ots[(ots["direction"] == "import") & ots["mineral"].isin(critical) & (ots["year"] >= BASE_YEAR)]
    imports = imports[(imports["mineral"] != "graphite")
                      | (imports["CommodityId"] // 1_000_000 == NATURAL_GRAPHITE)]

    # A period is complete when the trade data holds all of its months
    months = ots["month"].drop_duplicates()
    months_per_period = months.groupby(period_of(months)).size()
    complete = months_per_period[months_per_period == MONTHS_IN[PERIOD]].index
    return imports[period_of(imports["month"]).isin(complete)]


def build(records):
    """The chart table, built from the selected records."""
    minerals = load_minerals()
    records = records.assign(period=period_of(records["month"]), date=middle_of(records["month"]))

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

    # Each code's price per kg in each period, relative to its 2022 price (codes with a 2022 price only)
    codes = (priced.groupby(["mineral", "period", "CommodityId"], as_index=False)[["Value", "kg"]].sum()
             .merge(base[["mineral", "CommodityId", "base_price", "weight"]], on=["mineral", "CommodityId"]))
    codes["weighted_log"] = np.log(codes["Value"] / codes["kg"] / codes["base_price"]) * codes["weight"]
    sums = codes.groupby(["mineral", "period"])[["weighted_log", "weight"]].sum()
    table = (np.exp(sums["weighted_log"] / sums["weight"]) * 100).round(1).rename("price_index").reset_index()

    # What lies behind each index: the period's import value (all records) and mass (records in the index)
    value = records.groupby(["mineral", "period"])["Value"].sum().div(1e6).round(2).rename("value_gbp_m")
    tonnes = priced.groupby(["mineral", "period"])["kg"].sum().div(1e3).round(1).rename("tonnes")
    table = table.join(value, on=["mineral", "period"]).join(tonnes, on=["mineral", "period"])

    announced = {key: mineral.get("china_export_controls", "") for key, mineral in minerals.items()}
    table["mineral_name"] = table["mineral"].map(lambda key: minerals[key]["name"])
    table["controls_announced"] = table["mineral"].map(announced)
    table["china_controls"] = table["controls_announced"].map(lambda month: CONTROLS if month else NO_CONTROLS)
    middles = records.groupby("period")["date"].first()
    table["date"] = table["period"].map(middles).dt.strftime("%Y-%m-%d")

    columns = ["mineral", "mineral_name", "period", "date", "price_index", "china_controls",
               "controls_announced", "value_gbp_m", "tonnes"]
    return table[columns].sort_values(["mineral_name", "date"])
