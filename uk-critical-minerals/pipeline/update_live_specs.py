"""Check the live World Bank specs and record them in the manifest.

Run from the project folder, after build_charts.py:  python pipeline/update_live_specs.py

Live specs load data straight from the World Bank API in the browser, so new World Bank releases appear without
running the pipeline. Each requests a URL that never changes (every country's latest value, mrnev=1) and joins it
to HMRC chart tables in the browser. This script checks that each spec still requests its URL, then records it in
data/processed/manifest.json (sources, indicator, data URL and the HMRC table it joins), for the line under the
chart on the project page. It makes no API calls itself.
"""

from processing import load_sources, update_manifest
from retrieval import PROJECT_ROOT

SPECS_DIR = PROJECT_ROOT / "specs"
WB_BASE = "https://api.worldbank.org/v2"
WB_INDICATOR_PAGE = "https://data.worldbank.org/indicator"  # human-readable page for each indicator

LIVE_SPECS = [
    {
        "spec": "supplier_stability",
        "sources": ["wb_wdi", "hmrc_ots", "usgs_mcs"],   # keys in config/sources.toml (USGS: the producer view)
        "indicator": "GOV_WGI_PV_EST",      # Worldwide Governance Indicators: political stability estimate
        "url": f"{WB_BASE}/country/all/indicator/GOV_WGI_PV_EST?format=json&mrnev=1&per_page=300",
        "table": "top_supplier_share_3_years",
    },
]


def main():
    sources = load_sources()
    entries = {}
    for live in LIVE_SPECS:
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
