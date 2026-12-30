"""Rebuild the chart tables in data/processed/ from the interim data, and the manifest that describes them.

Run from the project folder:  python pipeline/build_charts.py                every chart
                              python pipeline/build_charts.py <chart_id> ...  only those charts

Each script in pipeline/charts/ is named after its chart ID and defines
  CHART_ID         the chart ID, the same as the file name
  SOURCE           its data source, a key in config/sources.toml, whose interim table select() receives
  CREDITS          (optional) other sources the caption credits, also keys in config/sources.toml
  DATASET          (optional) the interim table select() receives, when it is not the source's main one
  select(data)     the records the chart uses
  build(records)   the chart table, built from those records
This loads each interim table once, saves each chart table to data/processed/<CHART_ID>.csv, and records in
data/processed/manifest.json each chart's sources, its table's path from the website's root, the period its
records cover and when they were retrieved, for the line under each chart on the project page.
"""

import importlib.util
import sys
from pathlib import Path

from processing import interim_retrieved, load_dataset, load_sources, save_processed, update_manifest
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


def coverage(records):
    """The period a chart's records cover, as 'first/last' or a single period.

    Monthly records give months (2022-01), annual records give years (2024).
    """
    if "month" in records:
        first, last = f"{records['month'].min():%Y-%m}", f"{records['month'].max():%Y-%m}"
    else:
        first, last = str(records["year"].min()), str(records["year"].max())
    return first if first == last else f"{first}/{last}"


def main(chart_ids):
    scripts = {script.stem: script for script in sorted(CHARTS_DIR.glob("*.py"))}
    unknown = [chart_id for chart_id in chart_ids if chart_id not in scripts]
    if unknown:
        raise SystemExit(f"no chart script for: {', '.join(unknown)}")

    sources = load_sources()
    data, retrieved, entries = {}, {}, {}
    for chart_id in chart_ids or scripts:
        chart = load_chart(scripts[chart_id])
        keys = [chart.SOURCE, *getattr(chart, "CREDITS", [])]
        unknown = [key for key in keys if key not in sources]
        if unknown:
            raise SystemExit(f"{chart_id}: {', '.join(unknown)} not in config/sources.toml")
        dataset = getattr(chart, "DATASET", chart.SOURCE)
        if dataset not in data:
            data[dataset] = load_dataset(dataset)
            retrieved[dataset] = interim_retrieved(dataset)
        records = chart.select(data[dataset])
        if records.empty:
            raise SystemExit(f"{chart_id}: select() found no records")
        table = chart.build(records)
        path = save_processed(table, chart_id)
        entries[chart_id] = {
            "sources": keys,
            "data": path.relative_to(SITE_ROOT).as_posix(),  # as the project page requests it
            "coverage": coverage(records),
            "retrieved": retrieved[dataset],
        }
        print(f"{chart_id}: {len(table):,} rows, {entries[chart_id]['coverage']}, retrieved "
              f"{entries[chart_id]['retrieved']} -> {entries[chart_id]['data']}")

    manifest = update_manifest(entries, live=False, replace_all=not chart_ids)
    print(f"manifest: {len(entries)} chart(s) -> {manifest.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
