"""Shared paths, loaders and rules for the pipeline scripts, the chart scripts and the notebooks.

Exploration and the final charts load data through these functions, so they apply exactly the same rules.
Decisions are added here as they are made, and documented in DATA.md. This module also writes the chart
manifest (data/processed/manifest.json), which the project page reads for the line under each chart.
"""

import json
import tomllib
import zipfile

import pandas as pd

from retrieval import PROJECT_ROOT, RAW_DIR

MINERALS_FILE = PROJECT_ROOT / "config" / "minerals.toml"
SECTORS_FILE = PROJECT_ROOT / "config" / "sectors.toml"
SOURCES_FILE = PROJECT_ROOT / "config" / "sources.toml"
RECYCLABLE_CONFIG = PROJECT_ROOT / "config" / "recyclable.toml"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
INTERIM_FILE = INTERIM_DIR / "ots_minerals.parquet"
PROVENANCE_FILE = INTERIM_DIR / "ots_minerals_provenance.json"
ABS_FILE = INTERIM_DIR / "ons_abs.parquet"
ABS_PROVENANCE_FILE = INTERIM_DIR / "ons_abs_provenance.json"
RECYCLABLE_FILE = INTERIM_DIR / "ots_recyclable.parquet"
RECYCLABLE_PROVENANCE_FILE = INTERIM_DIR / "ots_recyclable_provenance.json"
ONS_PRICES_FILE = INTERIM_DIR / "ons_prices.parquet"
ONS_PRICES_PROVENANCE_FILE = INTERIM_DIR / "ons_prices_provenance.json"
USGS_FILE = RAW_DIR / "usgs_mcs2026.csv"   # saved by fetch_usgs_mcs.py
USGS_2025_WORLD_FILE = RAW_DIR / "usgs_mcs2025_world.zip"   # saved by fetch_usgs_mcs2025_world.py
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MANIFEST_FILE = PROCESSED_DIR / "manifest.json"

# The provenance file build_interim.py writes beside each source's interim table
PROVENANCE = {"hmrc_ots": PROVENANCE_FILE, "hmrc_ots_recyclable": RECYCLABLE_PROVENANCE_FILE,
              "ons_abs": ABS_PROVENANCE_FILE, "ons_prices": ONS_PRICES_PROVENANCE_FILE}

# The original HMRC fields that identify one trade record
RECORD_COLUMNS = ["MonthId", "FlowTypeId", "SuppressionIndex", "CommodityId", "CommoditySitcId",
                  "CountryId", "PortId", "Value", "NetMass", "SuppUnit"]

# Country names as the charts show them. HMRC and USGS write some countries differently, and some of their names
# read awkwardly on a chart; both sources' names pass through this list as the tables are built, so the same
# country has the same name everywhere, and the two sources can be compared country by country
COUNTRY_NAMES = {
    "Congo (Dem. Rep)": "DR Congo",                    # HMRC
    "Congo (Kinshasa)": "DR Congo",                    # USGS
    "Congo (Republic)": "Republic of the Congo",       # HMRC
    "Congo (Brazzaville)": "Republic of the Congo",    # USGS
    "Burma": "Myanmar",                                # USGS
    "Korea, Republic of": "South Korea",               # USGS
}


def load_minerals():
    """Load the minerals config: names, list membership and CN8 codes, keyed by mineral."""
    with open(MINERALS_FILE, "rb") as f:
        return tomllib.load(f)["minerals"]


def load_sectors():
    """Load the sectors config: each sector's name, SIC codes and key minerals, keyed by sector."""
    with open(SECTORS_FILE, "rb") as f:
        return tomllib.load(f)["sectors"]


def load_recyclable():
    """Load the recyclable streams config: each stream's name, kind, minerals and CN8 codes, keyed by stream."""
    with open(RECYCLABLE_CONFIG, "rb") as f:
        return tomllib.load(f)["streams"]


def load_sources():
    """Load the sources config: name, access route, link and licence of each data source, keyed by source."""
    with open(SOURCES_FILE, "rb") as f:
        return tomllib.load(f)


def load_raw(filename):
    """Load a raw JSON file from data/raw/ (a list of records) into a DataFrame."""
    with open(RAW_DIR / filename, encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


def load_interim(columns=None):
    """Load the interim trade table (HMRC OTS) built by build_interim.py, optionally only some columns."""
    return pd.read_parquet(INTERIM_FILE, columns=columns)


def load_abs(columns=None):
    """Load the interim industry table (ONS Annual Business Survey) built by build_interim.py, in long form."""
    return pd.read_parquet(ABS_FILE, columns=columns)


def load_ons_prices(columns=None):
    """Load the interim table of ONS price index series (data/interim/), one row per series and month."""
    return pd.read_parquet(ONS_PRICES_FILE, columns=columns)


def load_recyclable_trade(columns=None):
    """Load the interim table of the recyclable streams' trade records (data/interim/), labelled like OTS."""
    return pd.read_parquet(RECYCLABLE_FILE, columns=columns)


def load_usgs():
    """Load the USGS Mineral Commodity Summaries data file from data/raw/, one row per published figure.

    The file is Windows-1252 text, not UTF-8. `Value` keeps each figure as published, and `value` holds it
    as a number: thousands separators are dropped, a dash (zero) becomes 0, and codes (W withheld, NA not
    available, E net exporter and so on) and ranges such as 500–16,000 become missing.
    """
    usgs = pd.read_csv(USGS_FILE, encoding="cp1252", dtype=str)
    figures = usgs["Value"].str.replace(",", "", regex=False).replace("—", "0")
    usgs["value"] = pd.to_numeric(figures, errors="coerce")
    return usgs


def load_usgs_world_2025():
    """Load the world production table of the USGS Mineral Commodity Summaries 2025 (data/raw/, inside its zip).

    One row per commodity, country and type of production, with production in PROD_2023 and PROD_EST_ 2024 as
    published. Text is stripped of the stray spaces the file has, and prod_2023 holds 2023 production as a number
    (codes such as W, withheld, become missing).
    """
    with zipfile.ZipFile(USGS_2025_WORLD_FILE) as archive:
        with archive.open("MCS2025_World_Data.csv") as f:
            world = pd.read_csv(f, dtype=str)
    for column in ["COMMODITY", "COUNTRY", "TYPE", "UNIT_MEAS"]:
        world[column] = world[column].str.strip()
    world["prod_2023"] = pd.to_numeric(world["PROD_2023"].str.replace(",", "", regex=False), errors="coerce")
    return world


def load_dataset(source):
    """The interim table for a data source, as chart scripts receive it in select()."""
    loaders = {"hmrc_ots": load_interim, "hmrc_ots_recyclable": load_recyclable_trade, "ons_abs": load_abs,
               "ons_prices": load_ons_prices}
    if source not in loaders:
        raise ValueError(f"no interim table for source {source!r}")
    return loaders[source]()


def interim_retrieved(source="hmrc_ots"):
    """When the data in a source's interim table was retrieved, from the provenance file build_interim.py writes.

    Returns one ISO date, or 'first/last' if the retrievals span more than one day.
    """
    with open(PROVENANCE[source], encoding="utf-8") as f:
        provenance = json.load(f)
    dates = sorted({entry["retrieved"][:10] for entry in provenance.values()})
    return dates[0] if len(dates) == 1 else f"{dates[0]}/{dates[-1]}"


PRECIOUS_METALS = 7110   # HS heading of the platinum group metals, whose supplementary unit is grams


def quantity_kg(records):
    """Each OTS record's quantity in kg: its net mass, except for the platinum group metals of HS 7110, whose
    quantity HMRC records in grams, as a supplementary unit."""
    precious = records["CommodityId"] // 10_000 == PRECIOUS_METALS
    return records["NetMass"].where(~precious, records["SuppUnit"] / 1000)


def critical_imports(ots, from_year=2022):
    """Imports of the 34 critical minerals from from_year on, graphite with its natural graphite codes only.

    The critical list (technical annex, Annex 1) names natural graphite alone, whose codes are in HS chapter 25.
    """
    critical = [key for key, mineral in load_minerals().items() if "critical" in mineral["lists"]]
    imports = ots[(ots["direction"] == "import") & ots["mineral"].isin(critical) & (ots["year"] >= from_year)]
    return imports[(imports["mineral"] != "graphite") | (imports["CommodityId"] // 1_000_000 == 25)]


def complete_years(ots):
    """The calendar years for which the trade data holds all twelve months."""
    months = ots["month"].drop_duplicates()
    per_year = months.groupby(months.dt.year).size()
    return sorted(per_year[per_year == 12].index)


def period_start(months, size=1):
    """The first day of the period of `size` months (1, 3, 6 or 12) that each month falls in, as ISO 8601 text.

    Every chart table dates a period by its first day (2022-01-01 for January 2022, and for the first quarter,
    the first half or the whole of 2022), so the same period has the same date in every table. See DATA.md.
    """
    first_month = months.dt.month - (months.dt.month - 1) % size
    starts = pd.to_datetime(pd.DataFrame({"year": months.dt.year, "month": first_month, "day": 1}))
    return starts.dt.strftime("%Y-%m-%d")


def single_period(months, size=12):
    """The date of the one period (a year, by default) that all these months fall in, for tables covering one.

    Raises ValueError if the months fall in more than one period.
    """
    starts = period_start(months, size).unique()
    if len(starts) != 1:
        raise ValueError(f"the records fall in {len(starts)} periods, not one")
    return starts[0]


def unique_records(df):
    """Keep one copy of each trade record, so totals across minerals count shared codes once.

    Records under the four shared codes appear once per mineral in the interim table (see DATA.md).
    """
    return df.drop_duplicates(subset=RECORD_COLUMNS)


def save_processed(table, chart_id):
    """Save a chart's table to data/processed/<chart_id>.csv and return the path."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    path = PROCESSED_DIR / f"{chart_id}.csv"
    table.to_csv(path, index=False)
    return path


def update_manifest(entries, live, replace_all=False):
    """Write chart entries to the manifest and return its path.

    Two scripts write the manifest, build_charts.py for chart tables (live=False) and update_live_specs.py
    for live specs (live=True), and each keeps the other's entries. With replace_all, existing entries of its
    own kind that are not in `entries` are dropped, so a chart that no longer exists leaves the manifest.
    The file holds no timestamp of its own, so rebuilding unchanged data leaves it unchanged.
    """
    charts = {}
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, encoding="utf-8") as f:
            charts = json.load(f)["charts"]
    if replace_all:
        charts = {chart_id: entry for chart_id, entry in charts.items() if entry["live"] != live}
    charts.update({chart_id: {**entry, "live": live} for chart_id, entry in entries.items()})
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
        json.dump({"charts": charts, "sources": load_sources()}, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    return MANIFEST_FILE
