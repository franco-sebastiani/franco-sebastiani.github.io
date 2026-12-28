"""Chart table: change in UK import prices of each critical mineral, from 2022 to the latest month.

Question:  which critical minerals became dearer for UK importers, and are they the ones under Chinese export
           controls?
Decisions: the monthly price index of pipeline/prices.py, whose selection and method are documented there and
           in DATA.md. Each mineral's change is its index in the latest month against its 2022 average price,
           the index's base: price_change = index - 100, in percent. A mineral with no priced imports in the
           latest month takes its own latest month with an index, and its row's date says which month that is.
           One month can rest on a few small shipments (see DATA.md).
Output:    data/processed/import_price_change_critical_minerals.csv
           (date, mineral, mineral_name, price_change, china_export_controls, china_controls_announced,
            value_gbp_m, net_mass_tonnes), one row per critical mineral, where date is the first day of the month
           compared with 2022, and value_gbp_m and net_mass_tonnes are that month's imports

Build it on its own from the project folder: python pipeline/build_charts.py import_price_change_critical_minerals
"""

from prices import add_mineral_labels, critical_imports, price_index
from processing import period_start

CHART_ID = "import_price_change_critical_minerals"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["china_controls"]   # also credited in the caption, as the source of the control dates


def select(ots):
    """Imports of the critical minerals, every month from 2022."""
    return critical_imports(ots)


def build(records):
    """The chart table, built from the selected records."""
    # One period per month, labelled by its first day (ISO dates sort in time order)
    monthly = price_index(records.assign(period=period_start(records["month"])))

    # Each mineral's latest month with an index: the most recent month, unless it had no priced imports then
    latest = monthly.sort_values("period").groupby("mineral").tail(1)
    table = add_mineral_labels(latest).rename(columns={"period": "date"})
    table["price_change"] = (table["price_index"] - 100).round(1)
    table["value_gbp_m"] = (table["value_gbp"] / 1e6).round(2)
    table["net_mass_tonnes"] = (table["kg"] / 1e3).round(1)

    columns = ["date", "mineral", "mineral_name", "price_change", "china_export_controls",
               "china_controls_announced", "value_gbp_m", "net_mass_tonnes"]
    return table[columns].sort_values("price_change", ascending=False)
