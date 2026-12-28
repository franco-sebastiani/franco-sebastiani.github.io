"""Fetch ONS price indices that can benchmark the import prices: consumer prices and the prices of materials.

Run from the project folder:  python pipeline/fetch_ons_prices.py
Output:   data/raw/ons_<cdid>.json, one file per series exactly as published (overwritten on each run)
Logging:  one line per series in data/raw/retrieval_log.jsonl (via retrieval.py)
Source:   ONS time series, each identified by its four-character code (CDID), through the JSON version of
          the series page (the page address followed by /data). Each series' latest release, under the Open
          Government Licence v3.0:
          D7BT  CPI index, all items, 2015 = 100 (dataset MM23, Consumer price inflation)
          GD74  PPI index, imported materials and fuels purchased by UK manufacturing, 2015 = 100 (dataset PPI)
          GHIP  PPI index, all materials and fuels purchased by UK manufacturing, 2015 = 100 (dataset PPI)
          The producer price series also sit in dataset MM22, but that copy stops at January 2025, when ONS
          paused its producer price publications; since they resumed, ONS publishes them in dataset PPI. A
          series whose latest month is more than six months old is flagged, in case it moves again.
"""

import time
from datetime import datetime, timezone

import requests

from retrieval import log_retrieval, save_file_and_log

SERIES = {  # CDID: (dataset, what the series measures)
    "d7bt": ("mm23", "CPI index, all items, 2015 = 100"),
    "gd74": ("ppi", "PPI index, imported materials and fuels purchased, 2015 = 100"),
    "ghip": ("ppi", "PPI index, all materials and fuels purchased, 2015 = 100"),
}
URL = "https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/{cdid}/{dataset}/data"
SOURCE = "ONS - price index time series"
HEADERS = {"User-Agent": "uk-critical-minerals data pipeline (https://franco-sebastiani.github.io)"}
PAUSE = 1.0   # seconds between requests
STALE_AFTER_DAYS = 183   # flag a series whose latest month is older than about six months


def main():
    failed = []
    for cdid, (dataset, title) in SERIES.items():
        started = datetime.now(timezone.utc)
        url = URL.format(cdid=cdid, dataset=dataset)
        subject = f"{cdid.upper()} {title}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=60)
            response.raise_for_status()
            months = response.json().get("months")   # an error page is not JSON, so this fails on one
            if not months:
                raise ValueError("the response holds no monthly values")
            record = save_file_and_log(response.content, f"ons_{cdid}.json", SOURCE, url, subject,
                                       timestamp=started)
            print(f"{cdid.upper()}: {len(months)} months, the last {months[-1]['date']} -> {record['file']}")
            latest = datetime.strptime(months[-1]["date"], "%Y %b").replace(tzinfo=timezone.utc)
            if (started - latest).days > STALE_AFTER_DAYS:
                print(f"{cdid.upper()}: warning, the latest month is {months[-1]['date']}; check whether ONS now "
                      "publishes the series in another dataset")
        except Exception as err:
            log_retrieval(SOURCE, url, subject, status=f"error: {err}", timestamp=started)
            print(f"{cdid.upper()}: failed: {err}")
            failed.append(cdid.upper())
        time.sleep(PAUSE)
    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}")  # non-zero exit, so automated runs show it


if __name__ == "__main__":
    main()
