"""Chart table: the size of the UK industries that depend on critical minerals, with each one's key minerals.

Question:  how much UK economic activity rests on industries that need critical minerals?
Decisions: the six sectors, their SIC codes and three key minerals each come from config/sectors.toml;
           size is approximate gross value added (aGVA) from the ONS Annual Business Survey, for the
           latest year in the table; published figures only, so where ONS withholds part of a sector,
           the sector's value is a minimum and the withheld parts are named; value in GBP billion.
Output:    data/processed/sector_value_critical_minerals.csv
           (date, sector, agva_gbp_bn, ons_coverage, industries_missing, minerals), where date is the first day
           of the year the figures cover; ons_coverage says whether ONS published the sector's full value ("Full
           value published") or withheld part of it, so the value is a minimum ("Part withheld by ONS
           (minimum)"); and industries_missing lists the SIC classes whose figures ONS withheld

Build it on its own from the project folder: python pipeline/build_charts.py sector_value_critical_minerals
"""

import pandas as pd

from processing import load_minerals, load_sectors, single_period

CHART_ID = "sector_value_critical_minerals"
SOURCE = "ons_abs"     # key in config/sources.toml, and the interim table select() receives
CREDITS = ["dbt_tfg"]  # also credited in the caption, as the source of the sectors and their minerals
MEASURE = "agva_gbp_m"


def select(abs_table):
    """The aGVA rows for the latest year in the ONS table."""
    agva = abs_table[abs_table["measure"] == MEASURE]
    return agva[agva["year"] == agva["year"].max()]


def digits(code):
    """A SIC code without its dot, so the parts of a code are the codes with one more digit."""
    return code.replace(".", "")


def published(records, code):
    """A SIC code's value from published figures, and the codes ONS withholds within it.

    If ONS publishes the code's own value, that is the answer. Otherwise the parts one level down are added up
    the same way. A value marked [low] (less than half the rounding unit) counts as zero.
    """
    row = records[records["sic"] == code]
    if row.empty:
        raise ValueError(f"SIC {code} is not in the ONS table")
    value, marker = row["value"].iloc[0], row["marker"].iloc[0]
    if pd.notna(value):
        return value, []
    if marker == "[low]":
        return 0.0, []
    parts = [part for part in records["sic"]
             if digits(part).startswith(digits(code)) and len(digits(part)) == len(digits(code)) + 1]
    results = [published(records, part) for part in parts]
    if all(value == 0 and withheld for value, withheld in results):
        return 0.0, [code]  # nothing published below it either, so name the code itself
    return sum(value for value, _ in results), [part for _, withheld in results for part in withheld]


def build(records):
    """The chart table, built from the selected records."""
    minerals = load_minerals()
    descriptions = dict(zip(records["sic"], records["description"]))
    rows = []
    for sector in load_sectors().values():
        total, withheld = 0.0, []
        for code in sector["sic"]:
            value, missing = published(records, code)
            total += value
            withheld += missing
        for code in sector.get("exclude", []):
            value, missing = published(records, code)
            if missing:
                raise ValueError(f"{sector['name']}: can't take out {code}, because ONS withholds part of it")
            total -= value
        rows.append({
            "sector": sector["name"],
            "agva_gbp_bn": round(total / 1000, 1),
            "ons_coverage": "Part withheld by ONS (minimum)" if withheld else "Full value published",
            "industries_missing": "; ".join(f"{code} {descriptions[code]}" for code in withheld),
            "minerals": ", ".join(minerals[key]["name"] for key in sector["minerals"]),
        })
    table = pd.DataFrame(rows)
    table.insert(0, "date", single_period(pd.to_datetime(records["year"].astype(str), format="%Y")))
    return table.sort_values("agva_gbp_bn", ascending=False)
