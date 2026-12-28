"""Chart table: change in UK import prices of the critical minerals against 2022, every month since 2022.

Question:  how far, and how steadily, have UK import prices of each critical mineral moved from 2022, and did
           the minerals under Chinese export controls change after the controls? The price chart draws this
           table as box plots: one per mineral, and two for a mineral under controls, before and after them.
Decisions: the price index of pipeline/prices.py, whose selection and method are documented there and in
           DATA.md, as its change from the 2022 average: price_change = index - 100, in percent. Complete
           periods from 2022, each period one month, quarter or half-year as PERIOD sets (months for now).
           For a mineral under controls, a period counts as after them only if it starts on or after the day
           they were announced, so the period of the announcement counts as before.
Output:    data/processed/import_prices_critical_minerals.csv
           (date, mineral, mineral_name, price_change, median_price_change, china_export_controls,
            china_controls_announced, china_controls_period, value_gbp_m, net_mass_tonnes), one row per period
           and mineral with an index, where date is the period's first day, as in every chart table, and
           china_controls_period is "Before controls", "After controls" or "No controls". median_price_change
           is the mineral's median price_change over all its periods, repeated on each of its rows: it only
           orders the box plots, since Vega-Lite drops a median sort for box plots (see DATA.md).

The latest-month table (import_price_change_critical_minerals) is kept for now but no longer drawn.
Build it on its own from the project folder: python pipeline/build_charts.py import_prices_critical_minerals
"""

import numpy as np

from prices import add_mineral_labels, critical_imports, price_index
from processing import period_start

CHART_ID = "import_prices_critical_minerals"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["china_controls"]   # also credited in the caption, as the source of the control dates

PERIOD = "month"               # what each point covers: "month", "quarter" or "half" (a half-year)
MONTHS_IN = {"month": 1, "quarter": 3, "half": 6}


def period_of(months):
    """The period each month falls in, labelled '2022-01', '2022 Q1' or '2022 H1' as PERIOD sets (for grouping)."""
    if PERIOD == "month":
        return months.dt.strftime("%Y-%m")
    if PERIOD == "quarter":
        return months.dt.year.astype(str) + " Q" + months.dt.quarter.astype(str)
    return months.dt.year.astype(str) + " H" + (months.dt.month.gt(6) + 1).astype(str)


def select(ots):
    """Imports of the critical minerals, in the complete periods from 2022."""
    imports = critical_imports(ots)

    # A period is complete when the trade data holds all of its months
    months = ots["month"].drop_duplicates()
    months_per_period = months.groupby(period_of(months)).size()
    complete = months_per_period[months_per_period == MONTHS_IN[PERIOD]].index
    return imports[period_of(imports["month"]).isin(complete)]


def build(records):
    """The chart table, built from the selected records."""
    records = records.assign(period=period_of(records["month"]),
                             date=period_start(records["month"], MONTHS_IN[PERIOD]))
    table = add_mineral_labels(price_index(records))
    table["date"] = table["period"].map(records.groupby("period")["date"].first())
    announced = table["china_controls_announced"]
    after = table["date"] >= announced   # ISO dates compare in time order
    table["china_controls_period"] = np.where(announced == "", "No controls",
                                              np.where(after, "After controls", "Before controls"))
    table["price_change"] = (table["price_index"] - 100).round(1)
    table["median_price_change"] = table.groupby("mineral")["price_change"].transform("median").round(1)
    table["value_gbp_m"] = (table["value_gbp"] / 1e6).round(2)
    table["net_mass_tonnes"] = (table["kg"] / 1e3).round(1)

    columns = ["date", "mineral", "mineral_name", "price_change", "median_price_change", "china_export_controls",
               "china_controls_announced", "china_controls_period", "value_gbp_m", "net_mass_tonnes"]
    return table[columns].sort_values(["date", "mineral_name"])
