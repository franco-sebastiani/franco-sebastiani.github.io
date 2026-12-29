"""The UK industries that depend on critical minerals, sized by the ONS Annual Business Survey: in one place.

Used by the industry chart scripts, so every figure for the six industries comes from the same calculation (see
DATA.md, Industries that depend on critical minerals).

Industries: the six sectors of the Critical Minerals Task and Finish Group, with their SIC codes and three key
            minerals each, from config/sectors.toml.
Size:       approximate gross value added (aGVA), from published figures only: where ONS withholds part of a
            sector, its published parts are added up and the withheld parts are named, so the sector's value is a
            minimum.
Year:       2024, the starting year of the strategy's demand estimates (technical annex, Annex 2, Table 1), pinned
            so the charts stay a snapshot of the strategy's starting point when later years are published.
"""

import pandas as pd

from processing import load_minerals, load_sectors

MEASURE = "agva_gbp_m"
YEAR = 2024
MINIMUM, COMPLETE = "Part withheld by ONS (minimum)", "Full value published"


def agva_rows(abs_table):
    """The aGVA rows for YEAR in the ONS table."""
    agva = abs_table[abs_table["measure"] == MEASURE]
    if YEAR not in set(agva["year"]):
        raise ValueError(f"the ONS table has no aGVA figures for {YEAR}")
    return agva[agva["year"] == YEAR]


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


def sector_values(records):
    """Each sector's aGVA from the aGVA rows of one year, one row per sector in the config's order.

    Returns sector_key, sector, agva_gbp_bn (to 0.1), ons_coverage, industries_missing, minerals (their names, as
    text) and mineral_keys (a list).
    """
    minerals = load_minerals()
    descriptions = dict(zip(records["sic"], records["description"]))
    rows = []
    for key, sector in load_sectors().items():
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
            "sector_key": key,
            "sector": sector["name"],
            "agva_gbp_bn": round(total / 1000, 1),
            "ons_coverage": MINIMUM if withheld else COMPLETE,
            "industries_missing": "; ".join(f"{code} {descriptions[code]}" for code in withheld),
            "minerals": ", ".join(minerals[mineral]["name"] for mineral in sector["minerals"]),
            "mineral_keys": sector["minerals"],
        })
    return pd.DataFrame(rows)
