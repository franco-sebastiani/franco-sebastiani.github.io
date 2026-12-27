"""Fetch the ONS Annual Business Survey table of UK industries, by SIC 2007 class.

Run from the project folder:  python pipeline/fetch_ons_abs.py
Output:   data/raw/ons_abs_sections_a_to_s.xlsx, the spreadsheet exactly as published (overwritten on each run)
Logging:  one line in data/raw/retrieval_log.jsonl (via retrieval.py)
Source:   ONS, Non-financial business economy, UK: Sections A to S. The link points at the dataset's
          current edition, so a rerun picks up each new release without editing this script.
"""

from datetime import datetime, timezone

import requests

from retrieval import log_retrieval, save_file_and_log

URL = ("https://www.ons.gov.uk/file?uri=/businessindustryandtrade/business/businessservices/datasets/"
       "uknonfinancialbusinesseconomyannualbusinesssurveysectionsas/current/abssectionsas.xlsx")
SOURCE = "ONS - Non-financial business economy, UK: Sections A to S (Annual Business Survey)"
FILENAME = "ons_abs_sections_a_to_s.xlsx"
HEADERS = {"User-Agent": "uk-critical-minerals data pipeline (https://franco-sebastiani.github.io)"}


def main():
    started = datetime.now(timezone.utc)
    try:
        response = requests.get(URL, headers=HEADERS, timeout=120)
        response.raise_for_status()
        # An .xlsx file is a zip archive, so it starts with "PK". Anything else is an error page.
        if not response.content.startswith(b"PK"):
            raise ValueError("the response is not a spreadsheet")
        record = save_file_and_log(response.content, FILENAME, SOURCE, URL, "sectors", timestamp=started)
        print(f"saved {len(response.content):,} bytes -> {record['file']}")
    except Exception as err:
        log_retrieval(SOURCE, URL, "sectors", status=f"error: {err}", timestamp=started)
        raise SystemExit(f"failed: {err}")  # non-zero exit, so automated runs show it


if __name__ == "__main__":
    main()
