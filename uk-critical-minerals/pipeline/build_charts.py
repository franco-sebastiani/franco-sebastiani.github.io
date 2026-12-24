"""Rebuild the chart tables in data/processed/ from the interim data, and the manifest that describes them.

Run from the project folder:  python pipeline/build_charts.py                every chart
                              python pipeline/build_charts.py <chart_id> ...  only those charts

Each script in pipeline/charts/ is named after its chart ID and defines
  CHART_ID         the chart ID, the same as the file name
  SOURCE           its data source, a key in config/sources.toml
  select(ots)      the trade records the chart uses
  build(records)   the chart table, built from those records
This loads the interim data once, saves each table to data/processed/<CHART_ID>.csv, and records in
data/processed/manifest.json each chart's source, its table's path from the website's root, the months its
records cover and when they were retrieved, for the line under each chart on the project page.
"""

import importlib.util
import sys
from pathlib import Path

from processing import interim_retrieved, load_interim, load_sources, save_processed, update_manifest
from retrieval import PROJECT_ROOT, SITE_ROOT

CHARTS_DIR = Path(__file__).resolve().parent / "charts"


def load_chart(script):
    """Import a chart script as a module, so its CHART_ID, SOURCE, select() and build() can be used."""
    spec = importlib.util.spec_from_file_location(script.stem, script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.CHART_ID != script.stem:
        raise SystemExit(f"{script.name}: CHART_ID is {module.CHART_ID!r}, but must match the file name")
    return module


def main(chart_ids):
    scripts = {script.stem: script for script in sorted(CHARTS_DIR.glob("*.py"))}
    unknown = [chart_id for chart_id in chart_ids if chart_id not in scripts]
    if unknown:
        raise SystemExit(f"no chart script for: {', '.join(unknown)}")

    sources = load_sources()
    ots = load_interim()
    retrieved = interim_retrieved()
    entries = {}
    for chart_id in chart_ids or scripts:
        chart = load_chart(scripts[chart_id])
        if chart.SOURCE not in sources:
            raise SystemExit(f"{chart_id}: SOURCE {chart.SOURCE!r} is not in config/sources.toml")
        records = chart.select(ots)
        if records.empty:
            raise SystemExit(f"{chart_id}: select() found no records")
        table = chart.build(records)
        path = save_processed(table, chart_id)
        entries[chart_id] = {
            "source": chart.SOURCE,
            "data": path.relative_to(SITE_ROOT).as_posix(),  # as the project page requests it
            "first_month": f"{records['month'].min():%Y-%m}",
            "last_month": f"{records['month'].max():%Y-%m}",
            "retrieved": retrieved,
        }
        print(f"{chart_id}: {len(table):,} rows, {entries[chart_id]['first_month']} to "
              f"{entries[chart_id]['last_month']} -> {entries[chart_id]['data']}")

    manifest = update_manifest(entries, live=False, replace_all=not chart_ids)
    print(f"manifest: {len(entries)} chart(s), retrieved {retrieved} -> {manifest.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
