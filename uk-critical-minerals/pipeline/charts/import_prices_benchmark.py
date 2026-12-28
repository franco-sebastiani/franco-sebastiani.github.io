"""Chart table: the benchmark line on the price chart, the typical change in prices of all imported materials.

Question:  how did prices of imported materials in general move against 2022, over the same months as the
           critical minerals in import_prices_critical_minerals?
Decisions: ONS series GD74, the price index of imported materials and fuels bought by UK manufacturing, the
           closest official match to the minerals' import prices (in pounds, at the border). Its change from
           its 2022 average in each month from January 2022 to the latest month the HMRC trade data also
           covers, in percent, and the median of those monthly changes, as for each mineral's box.
Output:    data/processed/import_prices_benchmark.csv (date, benchmark, median_price_change), one row, where
           date is the first day of the months covered, as in every chart table

Build it on its own from the project folder: python pipeline/build_charts.py import_prices_benchmark
"""

import pandas as pd

from processing import load_interim, period_start

CHART_ID = "import_prices_benchmark"
SOURCE = "ons_prices"          # key in config/sources.toml, and the interim table select() receives

SERIES = "GD74"
BENCHMARK = "Imported materials and fuels bought by UK manufacturers (ONS)"
BASE_YEAR = 2022


def select(prices):
    """The benchmark series' months from 2022 to the last month in the HMRC trade data."""
    last_trade_month = load_interim(columns=["month"])["month"].max()
    series = prices[prices["cdid"] == SERIES]
    return series[(series["year"] >= BASE_YEAR) & (series["month"] <= last_trade_month)]


def build(records):
    """The chart table, built from the selected records."""
    base = records.loc[records["year"] == BASE_YEAR, "value"].mean()
    changes = records["value"] / base * 100 - 100
    return pd.DataFrame([{"date": period_start(records["month"]).min(), "benchmark": BENCHMARK,
                          "median_price_change": round(changes.median(), 1)}])
