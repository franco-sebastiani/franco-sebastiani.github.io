"""Chart table: UK import prices of the critical minerals, by month (or quarter or half-year), with 2022 = 100.

Question:  how did UK import prices of each critical mineral move, period by period, against 2022?
Decisions: the price index of pipeline/prices.py, whose selection and method are documented there and in
           DATA.md; complete periods from 2022, each period one month, quarter or half-year as PERIOD sets
           (months for now).
Output:    data/processed/import_prices_critical_minerals.csv
           (date, mineral, mineral_name, price_index, china_export_controls, china_controls_announced,
            value_gbp_m, net_mass_tonnes), one row per period and mineral with an index, where date is the
           period's first day, as in every chart table.

Kept for now: the price chart shows each mineral's latest change instead (import_price_change_critical_minerals).
Build it on its own from the project folder: python pipeline/build_charts.py import_prices_critical_minerals
"""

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
    table["price_index"] = table["price_index"].round(1)
    table["value_gbp_m"] = (table["value_gbp"] / 1e6).round(2)
    table["net_mass_tonnes"] = (table["kg"] / 1e3).round(1)

    columns = ["date", "mineral", "mineral_name", "price_index", "china_export_controls",
               "china_controls_announced", "value_gbp_m", "net_mass_tonnes"]
    return table[columns].sort_values(["date", "mineral_name"])
