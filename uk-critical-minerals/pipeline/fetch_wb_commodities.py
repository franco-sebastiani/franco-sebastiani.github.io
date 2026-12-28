"""Fetch the World Bank's monthly commodity price data (the Pink Sheet), which includes a metals price index.

Run from the project folder:  python pipeline/fetch_wb_commodities.py
Output:   data/raw/wb_cmo_monthly.xlsx, the workbook exactly as published (overwritten on each run)
Logging:  one line in data/raw/retrieval_log.jsonl (via retrieval.py)
Source:   World Bank Commodity Markets, CMO-Historical-Data-Monthly.xlsx: monthly commodity prices and price
          indices (2010 = 100, in nominal US dollars), under CC BY 4.0. The workbook's address changes with
          each release, so the script reads the current link from the Commodity Markets page, and falls back
          to the last known address if the page cannot be read.
"""

import re
from datetime import datetime, timezone

import requests

from retrieval import log_retrieval, save_file_and_log

PAGE = "https://www.worldbank.org/en/research/commodity-markets"
FALLBACK = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
            "CMO-Historical-Data-Monthly.xlsx")   # the address of the February 2026 release
LINK = re.compile(r"https://thedocs\.worldbank\.org/[^\"'\s]*CMO-Historical-Data-Monthly\.xlsx")
SOURCE = "World Bank - Commodity Markets (Pink Sheet), monthly prices and indices"
FILENAME = "wb_cmo_monthly.xlsx"
HEADERS = {"User-Agent": "uk-critical-minerals data pipeline (https://franco-sebastiani.github.io)"}


def workbook_url():
    """The current workbook's address, read from the Commodity Markets page, or the last known one."""
    try:
        page = requests.get(PAGE, headers=HEADERS, timeout=60)
        page.raise_for_status()
        found = LINK.search(page.text)
        if found:
            return found.group(0)
        print("no workbook link on the Commodity Markets page, so using the last known address")
    except requests.RequestException as err:
        print(f"could not read the Commodity Markets page ({err}), so using the last known address")
    return FALLBACK


def main():
    started = datetime.now(timezone.utc)
    url = PAGE
    try:
        url = workbook_url()
        response = requests.get(url, headers=HEADERS, timeout=120)
        response.raise_for_status()
        # An .xlsx file is a zip archive, so it starts with "PK". Anything else is an error page.
        if not response.content.startswith(b"PK"):
            raise ValueError("the response is not a spreadsheet")
        record = save_file_and_log(response.content, FILENAME, SOURCE, url, "commodity prices", timestamp=started)
        print(f"saved {len(response.content):,} bytes from {url} -> {record['file']}")
    except Exception as err:
        log_retrieval(SOURCE, url, "commodity prices", status=f"error: {err}", timestamp=started)
        raise SystemExit(f"failed: {err}")  # non-zero exit, so automated runs show it


if __name__ == "__main__":
    main()
