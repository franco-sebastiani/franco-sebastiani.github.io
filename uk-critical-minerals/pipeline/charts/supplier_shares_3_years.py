"""Chart table: each country's share of UK imports of each critical mineral, latest three years, for a map.

Question:  where do UK imports of each critical mineral come from, and how concentrated are they?
Decisions: the method of pipeline/supplier_shares.py (see DATA.md, The 60% test): each named country of
           origin's imports of a mineral over all of its imports, by weight, confidential ones included, with the
           imports of the latest three complete calendar years added together, as for the 60% test chart. Wide, as
           the course's dropdown map (Lecture 9): one row per supplier country and one column per mineral, 0 where
           the country supplied none of it. country_iso_numeric is the country's ISO 3166-1 numeric code as three
           digits, the id the world map uses: from HMRC's two-letter code with pycountry, except Serbia, which HMRC
           codes XS, the pre-ISO code, where ISO uses RS; Kosovo (XK) has no ISO code, so it has no id and cannot
           be drawn.
Output:    data/processed/supplier_shares_3_years.csv
           (date, country_name, country_iso_numeric, then one column per critical mineral, by name, with the
            country's share in percent), where date is the first day of the three years

Build it on its own from the project folder: python pipeline/build_charts.py supplier_shares_3_years
"""

import pycountry

from processing import complete_years, critical_imports, load_minerals, period_start
from supplier_shares import supplier_shares

CHART_ID = "supplier_shares_3_years"
SOURCE = "hmrc_ots"            # key in config/sources.toml, and the interim table select() receives
CREDITS = ["world_atlas"]      # also credited in the caption, as the source of the base map
YEARS = 3
HMRC_CODES = {"XS": "RS"}      # HMRC's pre-ISO code for Serbia, and the ISO code


def iso_numeric(alpha_2):
    """The ISO 3166-1 numeric code of a country, as three digits, or "" if it has none."""
    country = pycountry.countries.get(alpha_2=HMRC_CODES.get(alpha_2, alpha_2))
    return country.numeric if country else ""


def select(ots):
    """Imports of the critical minerals in the latest three complete calendar years."""
    imports = critical_imports(ots)
    return imports[imports["year"].isin(complete_years(ots)[-YEARS:])]


def build(records):
    """The chart table, built from the selected records."""
    minerals = load_minerals()
    shares = supplier_shares(records.assign(window="latest years"), "window")
    shares["mineral_name"] = shares["mineral"].map(lambda key: minerals[key]["name"])
    table = (shares.pivot_table(index=["country_name", "country_iso2"], columns="mineral_name", values="share",
                                aggfunc="sum", fill_value=0)
             .round(1).reset_index())
    table.columns.name = None
    table.insert(0, "date", period_start(records["month"]).min())   # the first day of the three years
    table.insert(2, "country_iso_numeric", table.pop("country_iso2").map(iso_numeric))
    return table.sort_values("country_name")
