"""Chart table: UK imports by partner country in 2025, with the number of minerals each supplies.

Week 01.
Question:  which countries supply the UK, and is each one a broad supplier (many minerals) or a
           concentrated one (few)?
Decisions: imports only; calendar year 2025; real countries only (no confidential, stores or UK
           partners); value counts records under shared codes once; minerals_supplied counts
           minerals with positive imports, so a shared code counts for each of its minerals;
           partner_group (EU or non-EU) comes from the flow type; value in GBP million.
Output:    data/processed/imports_by_country_2025.csv
           (date, country_name, country_iso2, partner_group, value_gbp_m, minerals_supplied), where date
           is the year's first day

Build it on its own from the project folder: python pipeline/build_charts.py imports_by_country_2025
"""

from processing import single_period, unique_records

CHART_ID = "imports_by_country_2025"
SOURCE = "hmrc_ots"  # key in config/sources.toml


def select(ots):
    """The trade records this chart uses."""
    return ots[(ots["direction"] == "import") & (ots["year"] == 2025) & (ots["partner_type"] == "country")]


def build(records):
    """The chart table, built from the selected records."""
    value = (unique_records(records)
             .groupby(["country_name", "country_iso2", "partner_group"], as_index=False)["Value"].sum())
    assert value["country_name"].is_unique, "a country appears in both EU and non-EU flows"
    minerals = (records[records["Value"] > 0]
                .groupby("country_name")["mineral"].nunique()
                .rename("minerals_supplied").reset_index())

    table = value.merge(minerals, on="country_name", how="left")
    table["minerals_supplied"] = table["minerals_supplied"].fillna(0).astype(int)
    table["value_gbp_m"] = (table["Value"] / 1e6).round(2)
    table["date"] = single_period(records["month"])
    return (table[["date", "country_name", "country_iso2", "partner_group", "value_gbp_m", "minerals_supplied"]]
            .sort_values("value_gbp_m", ascending=False))
