"""Fetch the world production data of the USGS Mineral Commodity Summaries 2025 data release (for 2023).

Run from the project folder:  python pipeline/fetch_usgs_mcs2025_world.py
Output:   data/raw/usgs_mcs2025_world.zip, the release's world data file exactly as published (overwritten on
          each run)
Logging:  one line in data/raw/retrieval_log.jsonl (via retrieval.py)
Source:   USGS National Minerals Information Center, Mineral Commodity Summaries 2025 data release
          (https://doi.org/10.5066/P13XCP3R), public domain (CC0 1.0), on ScienceBase, whose item API lists the
          item's files and their download links. Each edition gives world production for two years, the earlier
          final and the later estimated: the 2026 edition (fetch_usgs_mcs.py) has 2024 and 2025, so 2023 comes
          from this one.
"""

from datetime import datetime, timezone

import requests

from fetch_usgs_mcs import HEADERS
from retrieval import log_retrieval, save_file_and_log

ITEM_ID = "677eaf95d34e760b392c4970"   # ScienceBase item of the 2025 data release
ITEM_URL = f"https://www.sciencebase.gov/catalog/item/{ITEM_ID}?format=json"
DATA_FILE = "World_Data_Release_MCS_2025.zip"   # the world data file's name on ScienceBase
SOURCE = "USGS - Mineral Commodity Summaries 2025 data release (ScienceBase)"
FILENAME = "usgs_mcs2025_world.zip"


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
        # A zip file starts with the bytes PK. Anything else (an HTML page, say) is an error.
        if not response.content.startswith(b"PK"):
            raise ValueError("the response is not a zip file")
        record = save_file_and_log(response.content, FILENAME, SOURCE, url, "world production", timestamp=started)
        print(f"saved {len(response.content):,} bytes -> {record['file']}")
    except Exception as err:
        log_retrieval(SOURCE, url, "world production", status=f"error: {err}", timestamp=started)
        raise SystemExit(f"failed: {err}")  # non-zero exit, so automated runs show it


if __name__ == "__main__":
    main()
