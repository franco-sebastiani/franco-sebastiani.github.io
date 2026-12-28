"""The UK import price index of the critical minerals: the method, in one place (see DATA.md, Import prices).

Used by the price chart scripts and notebook 06, so every price figure comes from the same calculation.

Selection: imports of the 34 critical minerals from 2022, every partner, including confidential; graphite with
its natural graphite codes only (HS chapter 25), as the critical list names natural graphite.
Method:    a geometric Laspeyres index, 2022 = 100. Each CN8 code's price per kg (import value / net mass, or
           grams for the platinum group metals of HS 7110) is taken relative to its own 2022 price, and a
           mineral's index is the geometric mean of these, weighted by each code's share of the mineral's 2022
           import value. Fixed 2022 weights keep a shift between cheap and dear products from showing up as a
           price change; the geometric mean keeps a one-off odd price (a 1 kg parcel, say) from dominating.
           Codes with no 2022 imports have no base price and are left out; a period averages over the codes
           imported in it; a mineral with no priced imports in a period has no index for it; records without a
           quantity or value are left out of the index.
"""

import numpy as np

from processing import load_minerals

BASE_YEAR = 2022
NATURAL_GRAPHITE = 25          # HS chapter of natural graphite, the only graphite on the critical list
PRECIOUS_METALS = 7110         # HS heading of platinum group metals, whose supplementary unit is grams
CONTROLS, NO_CONTROLS = "Yes", "No"   # china_export_controls: is the mineral under Chinese export controls?


def critical_imports(ots):
    """Imports of the critical minerals from BASE_YEAR on, graphite with its natural graphite codes only."""
    critical = [key for key, mineral in load_minerals().items() if "critical" in mineral["lists"]]
    imports = ots[(ots["direction"] == "import") & ots["mineral"].isin(critical) & (ots["year"] >= BASE_YEAR)]
    return imports[(imports["mineral"] != "graphite")
                   | (imports["CommodityId"] // 1_000_000 == NATURAL_GRAPHITE)]


def price_index(records):
    """Each mineral's price index (2022 = 100) in each period of the records' `period` column.

    Returns one row per mineral and period with an index: mineral, period, price_index (unrounded), and what
    lies behind it, value_gbp (the period's import value, all records) and kg (the quantity of the records in
    the index).
    """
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
    index = (np.exp(sums["weighted_log"] / sums["weight"]) * 100).rename("price_index").reset_index()

    value = records.groupby(["mineral", "period"])["Value"].sum().rename("value_gbp")
    kg = priced.groupby(["mineral", "period"])["kg"].sum().rename("kg")
    return index.join(value, on=["mineral", "period"]).join(kg, on=["mineral", "period"])


def add_mineral_labels(table):
    """Add mineral_name, china_export_controls ("Yes" if the mineral is under Chinese export controls, "No" if not)
    and china_controls_announced (the date they were announced) to a table with `mineral`."""
    minerals = load_minerals()
    announced = {key: mineral.get("china_controls_announced", "") for key, mineral in minerals.items()}
    return table.assign(
        mineral_name=table["mineral"].map(lambda key: minerals[key]["name"]),
        china_export_controls=table["mineral"].map(lambda key: CONTROLS if announced[key] else NO_CONTROLS),
        china_controls_announced=table["mineral"].map(announced),
    )
