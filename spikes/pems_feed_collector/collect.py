"""Archive Caltrans PeMS public 5-minute aggregate files before they roll off.

The public feed (https://pems.dot.ca.gov/feeds/D<n>/Data/5min/) keeps only ~35 minutes
of files (verified 2026-12-09), so history must be saved continuously. Caltrans states
site information is public domain unless otherwise indicated (Use Policy, 2000-12-07).

Raw files are stored byte-for-byte (gzipped). Column meanings are NOT assigned here:
the feed's field layout is unverified (see docs/discovery/FEASIBILITY_AND_DATA.md §4).
Validation is structural only:
  * first line is a timestamp equal to the timestamp in the file name;
  * at least --min-rows data rows, all with the same field count;
  * first field of every row is an integer ID, with no duplicate IDs;
  * body length equals Content-Length when the server sends it.
A file that fails is not accepted. Its raw bytes go to _rejected/ for inspection, and
the next run fetches it again while the server still lists it.

Writes are atomic (temp file + rename). A file already accepted is never re-downloaded.
Each accepted file is appended to <day>/manifest.csv (sha256, bytes, rows, fields,
fetch time, collector id). `--report` checks every day for the 288 expected 5-minute
slots (Pacific local time; no DST change falls in Dec 2026 - Jan 2027) and writes
completeness.csv plus the missing slots.

Run two independent instances (different machines, different --id) for backup;
archives can be merged by file name, comparing sha256 when both hold a file.

Usage:
  python collect.py --out <dir> [--district 4] [--id NAME] [--once] [--min-rows 3500]
  python collect.py --out <dir> --report
Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import logging
import os
import re
import socket
import time
import urllib.request
from pathlib import Path

BASE = "https://pems.dot.ca.gov/feeds/D{d}/Data/5min/"
NAME_RE = re.compile(r'href="(5minagg_(\d{8})(\d{6})\.txt)"')
FILE_RE = re.compile(r"5minagg_(\d{8})(\d{6})\.txt\.gz$")
UA = "TrafficTwin-AI-academic-collector/0.2"
TIMEOUT_S = 60
SLOTS_PER_DAY = 288
MANIFEST_FIELDS = ["file", "sha256", "bytes", "rows", "fields", "fetched_utc", "collector_id"]


def fetch(url: str) -> tuple[bytes, int | None]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        length = r.headers.get("Content-Length")
        return r.read(), int(length) if length and length.isdigit() else None


def validate(name_ts: str, body: bytes, declared_len: int | None, min_rows: int) -> tuple[bool, str, int, int]:
    """Structural checks only. Returns (ok, reason, rows, fields)."""
    if declared_len is not None and declared_len != len(body):
        return False, f"length {len(body)} != Content-Length {declared_len}", 0, 0
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        text = body.decode("latin-1")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return False, "empty", 0, 0
    expected = dt.datetime.strptime(name_ts, "%Y%m%d%H%M%S").strftime("%m/%d/%Y %H:%M:%S")
    if lines[0].strip() != expected:
        return False, f"header {lines[0][:40]!r} != {expected!r}", 0, 0
    rows = lines[1:]
    if len(rows) < min_rows:
        return False, f"only {len(rows)} rows (< {min_rows})", len(rows), 0
    fields = len(rows[0].split(","))
    ids = set()
    for i, row in enumerate(rows):
        parts = row.split(",")
        if len(parts) != fields:
            return False, f"row {i + 2} has {len(parts)} fields, expected {fields}", len(rows), fields
        if not parts[0].strip().isdigit():
            return False, f"row {i + 2} first field not an integer ID", len(rows), fields
        if parts[0] in ids:
            return False, f"duplicate ID {parts[0]} at row {i + 2}", len(rows), fields
        ids.add(parts[0])
    return True, "ok", len(rows), fields


def write_atomic(target: Path, body: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.{os.getpid()}.part")
    with gzip.open(tmp, "wb") as fh:
        fh.write(body)
    os.replace(tmp, target)


def append_manifest(day_dir: Path, row: dict) -> None:
    path = day_dir / "manifest.csv"
    new = not path.exists()
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def collect_once(out: Path, district: int, collector_id: str, min_rows: int) -> tuple[int, int]:
    base = BASE.format(d=district)
    listing, _ = fetch(base)
    saved = rejected = 0
    for name, ymd, hms in sorted(set(NAME_RE.findall(listing.decode("utf-8", "replace")))):
        day_dir = out / f"D{district}" / f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
        target = day_dir / (name + ".gz")
        if target.exists():
            continue  # accepted earlier; never overwritten
        try:
            body, declared = fetch(base + name)
        except Exception as exc:
            logging.warning("download failed %s: %s", name, exc)
            continue
        ok, reason, rows, fields = validate(ymd + hms, body, declared, min_rows)
        if not ok:
            rejected += 1
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            write_atomic(out / f"D{district}" / "_rejected" / f"{name}.{stamp}.gz", body)
            logging.warning("rejected %s: %s (will retry while listed)", name, reason)
            continue
        write_atomic(target, body)
        append_manifest(day_dir, {
            "file": target.name, "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body),
            "rows": rows, "fields": fields,
            "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "collector_id": collector_id,
        })
        saved += 1
    return saved, rejected


def report(out: Path, district: int) -> Path:
    root = out / f"D{district}"
    present: dict[str, set[dt.datetime]] = {}
    for f in root.glob("*/5minagg_*.txt.gz"):
        m = FILE_RE.search(f.name)
        if m:
            ts = dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
            present.setdefault(ts.strftime("%Y-%m-%d"), set()).add(ts)
    latest = max((t for s in present.values() for t in s), default=None)
    first = min((t for s in present.values() for t in s), default=None)
    path = root / "completeness.csv"
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["day_pacific", "expected_slots", "present", "missing", "pct_complete", "missing_slots"])
        for day in sorted(present):
            start = dt.datetime.strptime(day, "%Y-%m-%d")
            slots = [start + dt.timedelta(minutes=5 * i) for i in range(SLOTS_PER_DAY)]
            # partial days at either end of collection: only count slots inside the collected range
            slots = [s for s in slots if first <= s <= latest]
            missing = [s for s in slots if s not in present[day]]
            w.writerow([day, len(slots), len(slots) - len(missing), len(missing),
                        round(100 * (len(slots) - len(missing)) / len(slots), 1) if slots else "",
                        " ".join(s.strftime("%H:%M") for s in missing)])
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--district", type=int, default=4)
    ap.add_argument("--id", default=socket.gethostname(), help="collector instance name")
    ap.add_argument("--min-rows", type=int, default=3500)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--report", action="store_true", help="write completeness.csv and exit")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=a.out / "collector.log", level=logging.INFO,
                        format="%(asctime)sZ %(levelname)s %(message)s")
    logging.Formatter.converter = time.gmtime
    if a.report:
        print(report(a.out, a.district))
        return
    while True:
        try:
            saved, rejected = collect_once(a.out, a.district, a.id, a.min_rows)
            logging.info("[%s] saved %d, rejected %d", a.id, saved, rejected)
        except Exception as exc:
            logging.error("[%s] run failed: %s", a.id, exc)
        if a.once:
            break
        time.sleep(300)


if __name__ == "__main__":
    main()
