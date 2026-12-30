"""Chart table: whether recyclable waste containing critical minerals leaves the UK or stays, by stream.

Question:  Vision 2035 aims for 20% of UK industrial demand for critical minerals to be met through recycling of
           products by 2035; does the recyclable material that carries critical minerals stay in the UK, where it
           could count towards that, or leave it?
Decisions: the recyclable waste streams of config/recyclable.toml (Eurostat's list of recyclable raw materials,
           narrowed by the rules there and in DATA.md, Recycling), traded with every partner, confidential
           ones included, in the latest three complete calendar years, by value. Each stream's balance is
           (exports - imports) / (exports + imports), in percent: +100 when the UK only exports the stream,
           -100 when it only imports it. Streams with no trade in the three years are left out.
Output:    data/processed/scrap_trade_balance.csv
           (date, stream, kind, minerals, exports_gbp_m, imports_gbp_m, balance_share), one row per stream, where
           date is the first day of the three years, kind is "Metal scrap" or "Product waste", and minerals names
           the critical minerals a metal scrap stream is made of

Build it on its own from the project folder: python pipeline/build_charts.py scrap_trade_balance
"""

import pandas as pd

from processing import complete_years, load_minerals, load_recyclable, period_start

CHART_ID = "scrap_trade_balance"
SOURCE = "hmrc_ots"                 # key in config/sources.toml: the trade data's source
DATASET = "hmrc_ots_recyclable"     # the interim table select() receives: the recyclable streams' trade records
CREDITS = ["eurostat_rrm"]          # also credited in the caption, as the source of the recyclable codes
YEARS = 3


def select(trade):
    """The recyclable streams' trade in the latest three complete calendar years."""
    return trade[trade["year"].isin(complete_years(trade)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    streams, minerals = load_recyclable(), load_minerals()
    totals = (records.pivot_table(index="stream", columns="direction", values="Value", aggfunc="sum", fill_value=0)
              .reindex(columns=["export", "import"], fill_value=0))
    totals = totals[totals.sum(axis=1) > 0]
    exports, imports = totals["export"], totals["import"]

    table = pd.DataFrame({
        "stream": [streams[key]["name"] for key in totals.index],
        "kind": [streams[key]["kind"] for key in totals.index],
        "minerals": [", ".join(minerals[m]["name"] for m in streams[key]["minerals"]) for key in totals.index],
        "exports_gbp_m": (exports / 1e6).round(2).to_numpy(),
        "imports_gbp_m": (imports / 1e6).round(2).to_numpy(),
        "balance_share": ((exports - imports) / (exports + imports) * 100).round(1).to_numpy(),
    })
    table.insert(0, "date", period_start(records["month"]).min())   # the first day of the three years
    return table.sort_values("balance_share", ascending=False)
