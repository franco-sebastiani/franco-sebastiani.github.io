"""Build the interim datasets: one labelled table per source, from the raw files.

Run from the project folder:  python pipeline/build_interim.py
Output (local, not committed; overwritten on each run), each beside a provenance file naming the logged
retrieval behind every raw file it uses:
  data/interim/ots_minerals.parquet  every mineral's HMRC OTS trade records, labelled
  data/interim/ots_recyclable.parquet  the HMRC trade records of the recyclable waste streams, labelled alike
  data/interim/ons_abs.parquet       the ONS Annual Business Survey industry table, in long form
  data/interim/ons_prices.parquet    the ONS price index series (data/raw/ons_<cdid>.json), monthly values

OTS. Every raw record is kept with its original fields unchanged, and nothing is aggregated or filtered.
Added columns (lowercase): mineral, cn8_description, country_name, country_iso2, partner_type,
flow, direction, partner_group, month, year. Records under shared codes appear once per mineral
(see DATA.md, 'Shared codes').
ABS. One row per SIC code, year and measure, with the value in its published unit, and ONS's marker where
the value is withheld: [c] confidential, [low] less than half the rounding unit, [x] no data.
ONS prices. One row per series and month: cdid, title, month, year, value (the index as published).
"""

import json

import pandas as pd

from processing import (ABS_FILE, ABS_PROVENANCE_FILE, INTERIM_FILE, ONS_PRICES_FILE, ONS_PRICES_PROVENANCE_FILE,
                        PROVENANCE_FILE, RECYCLABLE_FILE, RECYCLABLE_PROVENANCE_FILE, interim_retrieved,
                        load_minerals, load_raw, load_recyclable)
from retrieval import PROJECT_ROOT, RAW_DIR, logged_retrieval, read_log

# Partners that are not foreign countries, by CountryId in the HMRC Country lookup (see DATA.md)
SPECIAL_PARTNERS = {977: "confidential", 951: "stores_provisions", 952: "stores_provisions", 6: "uk"}

ABS_RAW = "ons_abs_sections_a_to_s.xlsx"
RECYCLABLE_RAW = "hmrc_ots_recyclable.json"
# The ABS tables' column headings, and the short measure names used in the interim table
ABS_MEASURES = {
    "Number of enterprises": "enterprises",
    "Total turnover": "turnover_gbp_m",
    "Approximate gross value added at basic prices (aGVA)": "agva_gbp_m",
    "Total purchases of goods, materials and services": "purchases_gbp_m",
    "Total employment costs": "employment_costs_gbp_m",
    "Total capital expenditure acquisitions": "capex_acquisitions_gbp_m",
    "Total capital expenditure disposals": "capex_disposals_gbp_m",
    "Total stocks and work in progress value at end of year": "stocks_end_gbp_m",
    "Total stocks and work in progress value at beginning of year": "stocks_start_gbp_m",
}
ABS_MARKERS = {"[c]", "[low]", "[x]"}


def provenance_of(files, log):
    """The logged retrieval behind each raw file, matched by file name and hash. Raises if a file changed."""
    provenance = {}
    for key, path in files.items():
        record = logged_retrieval(path, log)
        provenance[key] = {"file": record["file"], "retrieved": record["timestamp"], "sha256": record["sha256"]}
    return provenance


def save(table, path, provenance, provenance_path):
    """Write an interim table and its provenance file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(path, index=False)
    with open(provenance_path, "w", encoding="utf-8") as f:
        json.dump(provenance, f, indent=1)


def label_ots(ots, raw_rows):
    """OTS trade records labelled with commodity descriptions, partner countries, flows and dates."""
    # 2. Commodity descriptions
    commodity = load_raw("hmrc_commodity_lookup.json")[["CommodityId", "Cn8LongDescription"]]
    commodity = commodity.rename(columns={"Cn8LongDescription": "cn8_description"})
    ots = ots.merge(commodity, on="CommodityId", how="left", validate="many_to_one")

    # 3. Country names and ISO codes, and the type of partner
    country = load_raw("hmrc_country_lookup.json")[["CountryId", "CountryName", "CountryCodeAlpha"]]
    country = country.rename(columns={"CountryName": "country_name", "CountryCodeAlpha": "country_iso2"})
    ots = ots.merge(country, on="CountryId", how="left", validate="many_to_one")
    ots["partner_type"] = ots["CountryId"].map(SPECIAL_PARTNERS).fillna("country")

    # 4. Flow type, split into direction (import/export) and partner group (EU/non-EU).
    #    The EU split comes from the flow type, not the Country lookup's historic area fields (see DATA.md).
    flowtype = load_raw("hmrc_flowtype_lookup.json")[["FlowTypeId", "FlowTypeDescription"]]
    flowtype["flow"] = flowtype["FlowTypeDescription"].str.strip()  # descriptions are padded with spaces
    flowtype["direction"] = flowtype["flow"].str.contains("Imports").map({True: "import", False: "export"})
    flowtype["partner_group"] = flowtype["flow"].str.startswith("Non-EU").map({True: "non-EU", False: "EU"})
    ots = ots.merge(flowtype.drop(columns="FlowTypeDescription"), on="FlowTypeId", how="left",
                    validate="many_to_one")

    # 5. Dates
    ots["month"] = pd.to_datetime(ots["MonthId"].astype(str), format="%Y%m")
    ots["year"] = ots["month"].dt.year

    # Checks: nothing lost or duplicated by the joins, and every record labelled
    assert len(ots) == raw_rows, f"row count changed: {raw_rows:,} raw, {len(ots):,} interim"
    for column in ["cn8_description", "country_name", "flow"]:
        missing = ots[column].isna().sum()
        assert missing == 0, f"{missing:,} rows without {column}"
    return ots


def build_ots(log):
    """Every mineral's OTS trade records in one labelled table."""
    minerals = load_minerals()
    # Provenance first, so a raw file that no longer matches the log stops the build before anything is written
    provenance = provenance_of({key: RAW_DIR / f"hmrc_ots_{key}.json" for key in minerals}, log)

    # 1. All trade records, tagged with their mineral
    frames = [load_raw(f"hmrc_ots_{key}.json").assign(mineral=key) for key in minerals]
    raw_rows = sum(len(frame) for frame in frames)
    ots = pd.concat(frames, ignore_index=True)

    ots = label_ots(ots, raw_rows)

    save(ots, INTERIM_FILE, provenance, PROVENANCE_FILE)
    print(f"OTS: {len(ots):,} rows, {ots['mineral'].nunique()} minerals, "
          f"{ots['MonthId'].min()} to {ots['MonthId'].max()} -> {INTERIM_FILE.relative_to(PROJECT_ROOT)}")
    print(f"     retrieved {interim_retrieved('hmrc_ots')}")
    print(ots["partner_type"].value_counts().to_string())


def build_recyclable(log):
    """The trade records of the recyclable waste streams (config/recyclable.toml), labelled like the minerals'."""
    provenance = provenance_of({RECYCLABLE_RAW: RAW_DIR / RECYCLABLE_RAW}, log)
    streams = load_recyclable()
    stream_of = {int(code): key for key, stream in streams.items() for code in stream["cn8"]}

    ots = load_raw(RECYCLABLE_RAW)
    ots["stream"] = ots["CommodityId"].map(stream_of)
    unmatched = ots["stream"].isna().sum()
    assert unmatched == 0, f"{unmatched:,} records with a code that is in no stream"
    ots = label_ots(ots, len(ots))

    save(ots, RECYCLABLE_FILE, provenance, RECYCLABLE_PROVENANCE_FILE)
    print(f"Recyclable streams: {len(ots):,} rows, {ots['stream'].nunique()} streams with trade, "
          f"{ots['MonthId'].min()} to {ots['MonthId'].max()} -> {RECYCLABLE_FILE.relative_to(PROJECT_ROOT)}")
    print(f"     retrieved {interim_retrieved('hmrc_ots_recyclable')}")


def build_abs(log):
    """The ONS Annual Business Survey tables, every sheet, in one long table."""
    raw_file = RAW_DIR / ABS_RAW
    provenance = provenance_of({ABS_RAW: raw_file}, log)

    frames = []
    for name, sheet in pd.read_excel(raw_file, sheet_name=None, header=None).items():
        # Data sheets have a units row starting "SIC" under the column headings; cover and notes sheets don't
        units = sheet.index[sheet[0].astype(str).str.strip() == "SIC"]
        if len(units) == 0:
            continue
        headings = [str(heading).split("\n")[0].strip() for heading in sheet.iloc[units[0] - 1]]
        unknown = [heading for heading in headings[3:] if heading not in ABS_MEASURES]
        if headings[1:3] != ["Description", "Year"] or unknown:
            raise ValueError(f"sheet {name!r} has an unexpected layout: {headings}")
        data = sheet.iloc[units[0] + 1:]
        data = data[pd.to_numeric(data[2], errors="coerce").notna()]  # data rows have a year
        data.columns = ["sic", "description", "year"] + [ABS_MEASURES[heading] for heading in headings[3:]]
        frames.append(data.melt(id_vars=["sic", "description", "year"], var_name="measure", value_name="raw")
                      .assign(sheet=name))
    table = pd.concat(frames, ignore_index=True)

    table["sic"] = table["sic"].astype(str).str.strip()
    table["description"] = table["description"].astype(str).str.strip()
    table["year"] = table["year"].astype(int)
    is_marker = table["raw"].isin(ABS_MARKERS)
    text = table["raw"].map(lambda value: isinstance(value, str)) & ~is_marker
    assert not text.any(), f"unexpected text among the values: {table.loc[text, 'raw'].unique()[:5]}"
    table["value"] = pd.to_numeric(table["raw"].where(~is_marker)).astype(float)
    table["marker"] = table["raw"].where(is_marker).astype("string")
    table = table.drop(columns="raw")

    # Section totals appear on two sheets (the overview and the section's own); they must agree
    keys = ["sic", "year", "measure"]
    repeated = table[table.duplicated(keys, keep=False)]
    differing = repeated.groupby(keys)[["value", "marker"]].nunique(dropna=False).gt(1).any(axis=1)
    assert not differing.any(), f"{differing.sum()} codes have different values on different sheets"
    table = table.drop_duplicates(keys)

    save(table, ABS_FILE, provenance, ABS_PROVENANCE_FILE)
    print(f"ABS: {len(table):,} rows, {table['sic'].nunique()} SIC codes, {table['year'].min()} to "
          f"{table['year'].max()} -> {ABS_FILE.relative_to(PROJECT_ROOT)}")
    print(f"     retrieved {interim_retrieved('ons_abs')}; withheld values: "
          f"{table['marker'].value_counts().to_dict()}")


def build_ons_prices(log):
    """The ONS price index series fetched by fetch_ons_prices.py, monthly values, in one long table."""
    files = {path.name: path for path in sorted(RAW_DIR.glob("ons_*.json"))}
    if not files:
        raise FileNotFoundError("no ONS price series in data/raw/: run pipeline/fetch_ons_prices.py first")
    provenance = provenance_of(files, log)

    frames = []
    for path in files.values():
        series = json.loads(path.read_text(encoding="utf-8"))
        months = pd.DataFrame(series["months"])[["date", "value"]]
        months["cdid"] = series["description"]["cdid"]
        months["title"] = series["description"]["title"]
        frames.append(months)
    table = pd.concat(frames, ignore_index=True)
    table["month"] = pd.to_datetime(table["date"], format="%Y %b")
    table["year"] = table["month"].dt.year
    table["value"] = pd.to_numeric(table["value"], errors="raise")   # stops on anything but a number
    table = table[["cdid", "title", "month", "year", "value"]]
    assert not table.duplicated(["cdid", "month"]).any(), "a series has the same month twice"

    save(table, ONS_PRICES_FILE, provenance, ONS_PRICES_PROVENANCE_FILE)
    ranges = table.groupby("cdid")["month"].agg(["min", "max"])
    print(f"ONS prices: {len(table):,} rows, series " + ", ".join(
        f"{cdid} {row['min']:%Y-%m} to {row['max']:%Y-%m}" for cdid, row in ranges.iterrows())
        + f" -> {ONS_PRICES_FILE.relative_to(PROJECT_ROOT)}")
    print(f"     retrieved {interim_retrieved('ons_prices')}")


def main():
    log = read_log()
    build_ots(log)
    build_recyclable(log)
    build_abs(log)
    build_ons_prices(log)


if __name__ == "__main__":
    main()
