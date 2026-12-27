"""Shared helpers for pipeline scripts: save raw data untouched, log every retrieval, and trace a file back to it.

Every pipeline script that writes to data/raw/ goes through save_and_log() for API records,
save_file_and_log() for downloaded files (or log_retrieval() when a retrieval fails), so the
retrieval log is complete and every line has the same fields. logged_retrieval() finds the log
line that saved a file as it is now, matched by file name and hash, which is how build_interim.py
records when the data it combines was retrieved.

Log: data/raw/retrieval_log.jsonl (JSON Lines: one record per retrieval, never edited)
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

# Paths are built from this file's location, so scripts work from any folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent  # uk-critical-minerals/
SITE_ROOT = PROJECT_ROOT.parent  # the repository, which GitHub Pages publishes as the website
RAW_DIR = PROJECT_ROOT / "data" / "raw"
LOG_FILE = RAW_DIR / "retrieval_log.jsonl"


def file_sha256(path):
    """SHA-256 fingerprint of a file's bytes. It ties the file to its log line and shows when the data changed."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def log_retrieval(source, url, mineral, file=None, rows=0, pages=0, sha256=None,
                  status="success", timestamp=None):
    """Append one record to the retrieval log and return it.

    `url` is the URL requested, or a list of URLs when one retrieval needs several requests.
    """
    record = {
        "timestamp": (timestamp or datetime.now(timezone.utc)).isoformat(),
        "source": source,
        "url": url,
        "mineral": mineral,
        "file": str(Path(file).relative_to(PROJECT_ROOT)) if file else None,
        "rows": rows,
        "pages": pages,
        "sha256": sha256,
        "status": status,
    }
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record


def save_and_log(records, filename, source, url, mineral, pages=0, timestamp=None, sort_by=None):
    """Save records to data/raw/<filename> exactly as received, hash the file, and log it.

    With `sort_by` (a list of field names), records are sorted by those fields first. The API returns rows in
    no guaranteed order, so sorting is what makes identical data produce an identical file and hash.
    """
    if sort_by:
        records = sorted(records, key=lambda record: [(record.get(f) is None, record.get(f)) for f in sort_by])
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RAW_DIR / filename
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=1)
    return log_retrieval(source, url, mineral, file=out_file, rows=len(records), pages=pages,
                         sha256=file_sha256(out_file), timestamp=timestamp)


def save_file_and_log(content, filename, source, url, subject, timestamp=None):
    """Save a downloaded file (its bytes) to data/raw/<filename> exactly as received, hash it, and log it.

    `subject` fills the log's mineral field for files that aren't about one mineral, e.g. "sectors".
    Rows are logged as null, since they aren't known until the file is read.
    """
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RAW_DIR / filename
    out_file.write_bytes(content)
    return log_retrieval(source, url, subject, file=out_file, rows=None, pages=1,
                         sha256=file_sha256(out_file), timestamp=timestamp)


def read_log():
    """Every record in the retrieval log, oldest first."""
    with open(LOG_FILE, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def logged_retrieval(path, log):
    """The log record of the retrieval that saved this file as it is now, matched by file name and hash.

    `log` is the list from read_log(). Matching on the name as well as the hash matters, because iridium
    and ruthenium share their codes and so have identical files. If the same content was saved more than
    once, the latest retrieval is returned. Raises ValueError if no record matches, which means the file
    changed after it was saved.
    """
    file = str(Path(path).resolve().relative_to(PROJECT_ROOT))
    sha256 = file_sha256(path)
    matches = [record for record in log if record.get("file") == file and record.get("sha256") == sha256]
    if not matches:
        raise ValueError(f"{file}: no retrieval in the log matches this file; re-run the script that fetches it")
    return matches[-1]
