"""Point the live World Bank specs at the current top partners in the HMRC chart tables, and record them all.

Run from the project folder, after build_charts.py:  python pipeline/update_live_specs.py

Live specs load data straight from the World Bank API in the browser. For LIVE_SPECS, what the pipeline decides
is which countries they request: the largest partners in an HMRC chart table. This script recomputes that list
and rewrites only the spec's data URL, leaving the rest of the spec (styling, transforms, titles) as edited by
hand. FIXED_LIVE_SPECS request a URL that never changes (every country's latest value), so the script only
checks that the spec still uses it. It makes no API calls itself. It records every live spec in
data/processed/manifest.json (sources, indicator and data URL), for the line under the chart on the project page.
"""

import json
from datetime import date

import pandas as pd

from processing import PROCESSED_DIR, load_sources, update_manifest
from retrieval import PROJECT_ROOT

SPECS_DIR = PROJECT_ROOT / "specs"
WB_BASE = "https://api.worldbank.org/v2"
WB_INDICATOR_PAGE = "https://data.worldbank.org/indicator"  # human-readable page for each indicator

# World Bank API limits on URL length
MAX_URL = 4000
MAX_SEGMENT = 1500  # characters between two slashes

# HMRC partner codes that differ from the World Bank's ISO2 codes
HMRC_TO_WB = {"XS": "RS"}  # Serbia

# HMRC partners the World Bank does not publish (see notebooks/04_worldbank_api.ipynb).
# Skipped so that a code the World Bank doesn't know can't break the whole request.
NOT_IN_WB = {"TW", "BL", "FK", "CK", "IO", "NU"}

LIVE_SPECS = [
    {
        "spec": "wb_ores_exports_by_country_latest",
        "source": "wb_wdi",  # key in config/sources.toml
        "partners_from": "imports_by_country_2025",  # HMRC chart table that ranks the partners
        "rank_by": "value_gbp_m",
        "top_n": 15,
        "indicator": "TX.VAL.MMTL.ZS.UN",
        "start_year": 2000,
        "extra_codes": [],  # requested after the partners, e.g. ["WLD"] for a world benchmark
    },
]

# Live specs whose World Bank URL never changes: every country's most recent value (mrnev=1), joined in the
# browser to an HMRC chart table, which is credited too
FIXED_LIVE_SPECS = [
    {
        "spec": "supplier_stability",
        "sources": ["wb_wdi", "hmrc_ots", "usgs_mcs"],   # keys in config/sources.toml (USGS: the producer view)
        "indicator": "GOV_WGI_PV_EST",      # Worldwide Governance Indicators: political stability estimate
        "url": f"{WB_BASE}/country/all/indicator/GOV_WGI_PV_EST?format=json&mrnev=1&per_page=300",
        "table": "top_supplier_share_3_years",
    },
]


def top_partners(table, rank_by, n):
    """World Bank ISO2 codes of the n largest partners in an HMRC chart table."""
    # keep_default_na=False stops pandas reading Namibia's code "NA" as missing
    df = pd.read_csv(PROCESSED_DIR / f"{table}.csv", keep_default_na=False, na_values=[""])
    df["wb_code"] = df["country_iso2"].replace(HMRC_TO_WB)
    df = df[~df["wb_code"].isin(NOT_IN_WB)]
    top = df.nlargest(n, rank_by)
    if len(top) < n:
        raise ValueError(f"{table} has only {len(top)} partners the World Bank covers, fewer than {n}")
    return top["wb_code"].tolist()


def wb_url(indicator, codes, start_year, end_year):
    """World Bank API URL for one indicator, with per_page large enough for a single page."""
    segment = ";".join(codes)
    # One record per country and year, empty years included
    per_page = len(codes) * (end_year - start_year + 1)
    url = (f"{WB_BASE}/country/{segment}/indicator/{indicator}"
           f"?format=json&date={start_year}:{end_year}&per_page={per_page}")
    if len(segment) > MAX_SEGMENT or len(url) > MAX_URL:
        raise ValueError(f"URL too long for the World Bank API ({len(url):,} characters)")
    return url


def set_data_url(spec_id, url):
    """Replace a spec's data URL in place, keeping the rest of the file exactly as written.

    Returns True if the file changed.
    """
    path = SPECS_DIR / f"{spec_id}.json"
    text = path.read_text(encoding="utf-8")
    try:
        old = json.loads(text)["data"]["url"]
    except KeyError:
        raise ValueError(f"{path.name}: no top-level data.url to update") from None
    if old == url:
        return False
    quoted = json.dumps(old, ensure_ascii=False)  # the URL as written in the file, quotes included
    if text.count(quoted) != 1:
        raise ValueError(f"{path.name}: expected the data URL to appear exactly once")
    path.write_text(text.replace(quoted, json.dumps(url, ensure_ascii=False)), encoding="utf-8")
    return True


def main():
    # Request up to the current year, so new World Bank releases appear without editing the spec
    end_year = date.today().year
    sources = load_sources()
    entries = {}
    for live in LIVE_SPECS:
        if live["source"] not in sources:
            raise SystemExit(f"{live['spec']}: source {live['source']!r} is not in config/sources.toml")
        codes = top_partners(live["partners_from"], live["rank_by"], live["top_n"]) + live["extra_codes"]
        url = wb_url(live["indicator"], codes, live["start_year"], end_year)
        changed = set_data_url(live["spec"], url)
        entries[live["spec"]] = {
            "sources": [live["source"]],
            "data": url,
            "indicator": live["indicator"],
            "indicator_url": f"{WB_INDICATOR_PAGE}/{live['indicator']}",
        }
        print(f"{live['spec']}: {'updated' if changed else 'unchanged'}, "
              f"{len(codes)} countries ({';'.join(codes)})")

    for live in FIXED_LIVE_SPECS:
        missing = [source for source in live["sources"] if source not in sources]
        if missing:
            raise SystemExit(f"{live['spec']}: sources {missing} are not in config/sources.toml")
        path = SPECS_DIR / f"{live['spec']}.json"
        if not path.exists():
            raise SystemExit(f"{live['spec']}: no spec at {path.relative_to(PROJECT_ROOT)}")
        if live["url"] not in path.read_text(encoding="utf-8"):
            raise SystemExit(f"{live['spec']}: the spec no longer requests {live['url']}")
        entries[live["spec"]] = {
            "sources": live["sources"],
            "data": live["url"],
            "table": f"uk-critical-minerals/data/processed/{live['table']}.csv",
            "indicator": live["indicator"],
            "indicator_url": f"{WB_INDICATOR_PAGE}/{live['indicator']}",
        }
        print(f"{live['spec']}: recorded, every country's latest {live['indicator']}")

    manifest = update_manifest(entries, live=True, replace_all=True)
    print(f"manifest: {len(entries)} live spec(s) -> {manifest.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
