"""Fetch the USGS Mineral Commodity Summaries data release, which includes annual prices of most minerals.

Run from the project folder:  python pipeline/fetch_usgs_mcs.py
Output:   data/raw/usgs_mcs2026.csv, the release's data file exactly as published (overwritten on each run)
Logging:  one line in data/raw/retrieval_log.jsonl (via retrieval.py)
Source:   USGS National Minerals Information Center, Mineral Commodity Summaries 2026 data release
          (https://doi.org/10.5066/P1WKQ63T), public domain (CC0 1.0). The file sits on ScienceBase, whose
          item API lists the item's files and their download links. Each year's release is a new item, so a
          new edition means updating ITEM_ID, DATA_FILE and FILENAME.
"""

from datetime import datetime, timezone

import requests

from retrieval import log_retrieval, save_file_and_log

ITEM_ID = "69837e43b66b01367d7ec7c7"   # ScienceBase item of the 2026 release's commodity chapter data
ITEM_URL = f"https://www.sciencebase.gov/catalog/item/{ITEM_ID}?format=json"
DATA_FILE = "MCS2026_Commodities_Data.csv"   # the data file's name on ScienceBase
SOURCE = "USGS - Mineral Commodity Summaries 2026 data release (ScienceBase)"
FILENAME = "usgs_mcs2026.csv"
HEADERS = {"User-Agent": "uk-critical-minerals data pipeline (https://franco-sebastiani.github.io)"}


def file_url(item):
    """The download link of DATA_FILE among the item's files."""
    files = {file["name"]: file for file in item.get("files", [])}
    if DATA_FILE not in files:
        raise ValueError(f"{DATA_FILE} not among the item's files: {sorted(files) or 'none'}")
    return files[DATA_FILE].get("downloadUri") or files[DATA_FILE]["url"]


def main():
    started = datetime.now(timezone.utc)
    url = ITEM_URL
    try:
        item = requests.get(ITEM_URL, headers=HEADERS, timeout=60)
        item.raise_for_status()
        url = file_url(item.json())
        response = requests.get(url, headers=HEADERS, timeout=120)
        response.raise_for_status()
        # A CSV file's first line holds comma-separated column names. An HTML or XML page starts with "<".
        first_line = response.content.split(b"\n", 1)[0]
        if first_line.lstrip().startswith(b"<") or b"," not in first_line:
            raise ValueError("the response is not a CSV file")
        record = save_file_and_log(response.content, FILENAME, SOURCE, url, "prices", timestamp=started)
        print(f"saved {len(response.content):,} bytes -> {record['file']}")
    except Exception as err:
        log_retrieval(SOURCE, url, "prices", status=f"error: {err}", timestamp=started)
        raise SystemExit(f"failed: {err}")  # non-zero exit, so automated runs show it


if __name__ == "__main__":
    main()
