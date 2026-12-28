"""Chart table: each critical mineral's typical import price change, before and after China's export controls.

Question:  did UK import prices of the minerals under Chinese export controls rise after the controls, and how
           do they compare with the other critical minerals?
Decisions: the monthly price index of pipeline/prices.py, whose selection and method are documented there and
           in DATA.md, as its change from the 2022 average (index - 100, in percent), every month since 2022. A
           mineral under controls has two rows, the median of its monthly changes before and after the controls;
           a month counts as after only if it starts on or after the day they were announced, so the month of
           the announcement counts as before. A mineral without controls has one row, the median of all its
           months.
Output:    data/processed/import_prices_before_after_controls.csv
           (date, mineral, mineral_name, china_export_controls, china_controls_announced, china_controls_period,
            median_price_change, months), one row per mineral and period, where date is the first day of the
           months the row covers, as in every chart table; china_controls_period is "Before controls", "After
           controls" or "No controls"; and months is the number of months with an index in that period

Build it on its own from the project folder: python pipeline/build_charts.py import_prices_before_after_controls
"""

import numpy as np

from prices import add_mineral_labels, critical_imports, price_index
from processing import period_start

CHART_ID = "import_prices_before_after_controls"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["china_controls"]   # also credited in the caption, as the source of the control dates


def select(ots):
    """Imports of the critical minerals, every month from 2022."""
    return critical_imports(ots)


def build(records):
    """The chart table, built from the selected records."""
    # One period per month, labelled by its first day (ISO dates sort, and compare, in time order)
    monthly = add_mineral_labels(price_index(records.assign(period=period_start(records["month"]))))
    monthly["price_change"] = monthly["price_index"] - 100
    announced = monthly["china_controls_announced"]
    monthly["china_controls_period"] = np.where(announced == "", "No controls",
                                                np.where(monthly["period"] >= announced, "After controls",
                                                         "Before controls"))

    keys = ["mineral", "mineral_name", "china_export_controls", "china_controls_announced",
            "china_controls_period"]
    table = (monthly.groupby(keys, as_index=False)
             .agg(date=("period", "min"), median_price_change=("price_change", "median"),
                  months=("price_change", "size")))
    table["median_price_change"] = table["median_price_change"].round(1)

    columns = ["date", "mineral", "mineral_name", "china_export_controls", "china_controls_announced",
               "china_controls_period", "median_price_change", "months"]
    return table[columns].sort_values(["mineral_name", "date"])
