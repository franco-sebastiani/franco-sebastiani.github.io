"""Fetch HMRC overseas trade statistics (OTS) for the recyclable waste streams in config/recyclable.toml.

Run from the project folder:  python pipeline/fetch_ots_recyclable.py
Output:   data/raw/hmrc_ots_recyclable.json, every stream's records in one file, saved untouched but sorted by
          every field (all flows, countries and ports; overwritten on each run)
Logging:  one line in data/raw/retrieval_log.jsonl (via retrieval.py), listing every URL requested
Coverage: from January 2022, as for the minerals (fetch_ots.py and DATA.md)
"""

import tomllib
from datetime import datetime, timezone

from fetch_ots import SOURCE, fetch_mineral
from hmrc_api import BASE_URL, OTS_FIELDS
from retrieval import PROJECT_ROOT, log_retrieval, save_and_log

CONFIG = PROJECT_ROOT / "config" / "recyclable.toml"
FILENAME = "hmrc_ots_recyclable.json"
SUBJECT = "recyclable"


def main():
    with open(CONFIG, "rb") as f:
        streams = tomllib.load(f)["streams"]
    codes = sorted({code for stream in streams.values() for code in stream["cn8"]})
    print(f"{len(streams)} recyclable streams: {len(codes)} codes")

    started = datetime.now(timezone.utc)
    try:
        records, pages, urls = fetch_mineral(codes)   # any list of codes, in batches the API accepts
        record = save_and_log(records, FILENAME, SOURCE, urls, SUBJECT, pages=pages, timestamp=started,
                              sort_by=OTS_FIELDS)
        print(f"  saved {record['rows']:,} rows -> {record['file']}")
    except Exception as err:
        log_retrieval(SOURCE, f"{BASE_URL}/OTS", SUBJECT, status=f"error: {err}", timestamp=started)
        raise SystemExit(f"error: {err}")   # non-zero exit, so automated runs show it


if __name__ == "__main__":
    main()
