"""Build the interim dataset: every mineral's OTS trade records in one labelled table.

Run from the project folder:  python pipeline/build_interim.py
Input:   data/raw/hmrc_ots_<mineral>.json and the HMRC lookups (from fetch_ots.py and fetch_lookups.py)
Output:  data/interim/ots_minerals.parquet (local, not committed; overwritten on each run)
         data/interim/ots_minerals_provenance.json, the logged retrieval behind each raw trade file

Every raw record is kept with its original fields unchanged: nothing is aggregated or filtered.
Added columns (lowercase): mineral, cn8_description, country_name, country_iso2, partner_type,
flow, direction, partner_group, month, year.
Records under shared codes appear once per mineral (see DATA.md, 'Shared codes').
"""

import json

import pandas as pd

from processing import INTERIM_FILE, PROVENANCE_FILE, interim_retrieved, load_minerals, load_raw
from retrieval import PROJECT_ROOT, RAW_DIR, logged_retrieval, read_log

# Partners that are not foreign countries, by CountryId in the HMRC Country lookup (see DATA.md)
SPECIAL_PARTNERS = {977: "confidential", 951: "stores_provisions", 952: "stores_provisions", 6: "uk"}


def main():
    minerals = load_minerals()

    # Provenance first, so a raw file that no longer matches the log stops the build before anything is written:
    # the logged retrieval behind each raw trade file, matched by file name and hash
    log = read_log()
    provenance = {}
    for key in minerals:
        record = logged_retrieval(RAW_DIR / f"hmrc_ots_{key}.json", log)
        provenance[key] = {"file": record["file"], "retrieved": record["timestamp"], "sha256": record["sha256"]}

    # 1. All trade records, tagged with their mineral
    frames = [load_raw(f"hmrc_ots_{key}.json").assign(mineral=key) for key in minerals]
    raw_rows = sum(len(frame) for frame in frames)
    ots = pd.concat(frames, ignore_index=True)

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

    INTERIM_FILE.parent.mkdir(parents=True, exist_ok=True)
    ots.to_parquet(INTERIM_FILE, index=False)
    with open(PROVENANCE_FILE, "w", encoding="utf-8") as f:
        json.dump(provenance, f, indent=1)
    print(f"{len(ots):,} rows, {ots['mineral'].nunique()} minerals, "
          f"{ots['MonthId'].min()} to {ots['MonthId'].max()} -> {INTERIM_FILE.relative_to(PROJECT_ROOT)}")
    print(f"retrieved {interim_retrieved()} (provenance -> {PROVENANCE_FILE.relative_to(PROJECT_ROOT)})")
    print(ots["partner_type"].value_counts().to_string())


if __name__ == "__main__":
    main()
