"""Archive Caltrans PeMS public 5-minute aggregate files before they roll off.

The public feed (https://pems.dot.ca.gov/feeds/D<n>/Data/5min/) keeps only ~35 minutes
of files (verified 2026-12-09), so history must be saved continuously. Caltrans states
site information is public domain unless otherwise indicated (Use Policy, dated 2000-12-07).

Behaviour: list the district's directory, download every timestamped file not yet
archived, gzip it under <out>/D<n>/YYYY-MM-DD/, and log failures. Idempotent and safe
to run from cron every 5 minutes (one directory listing + at most ~7 small files).
Standard library only, so it runs on any small VM.

Usage:  python collect.py --out /data/pems --district 4 [--once]
        (without --once it loops forever with a 300 s sleep)
"""
from __future__ import annotations

import argparse
import gzip
import logging
import re
import time
import urllib.request
from pathlib import Path

BASE = "https://pems.dot.ca.gov/feeds/D{d}/Data/5min/"
NAME_RE = re.compile(r'href="(5minagg_(\d{8})(\d{6})\.txt)"')
UA = "TrafficTwin-AI-academic-collector/0.1"
TIMEOUT_S = 60


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return r.read()


def collect_once(out: Path, district: int) -> int:
    base = BASE.format(d=district)
    listing = fetch(base).decode("utf-8", "replace")
    saved = 0
    for name, ymd, _hms in sorted(set(NAME_RE.findall(listing))):
        day_dir = out / f"D{district}" / f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
        target = day_dir / (name + ".gz")
        if target.exists():
            continue
        try:
            body = fetch(base + name)
        except Exception as exc:  # keep going; next run retries while the file is listed
            logging.warning("download failed %s: %s", name, exc)
            continue
        if not body.strip():
            logging.warning("empty file %s skipped", name)
            continue
        day_dir.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".gz.part")
        with gzip.open(tmp, "wb") as fh:
            fh.write(body)
        tmp.replace(target)
        saved += 1
    return saved


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--district", type=int, default=4)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=a.out / "collector.log", level=logging.INFO,
                        format="%(asctime)sZ %(levelname)s %(message)s")
    logging.Formatter.converter = time.gmtime
    while True:
        try:
            n = collect_once(a.out, a.district)
            logging.info("saved %d new file(s)", n)
        except Exception as exc:
            logging.error("run failed: %s", exc)
        if a.once:
            break
        time.sleep(300)


if __name__ == "__main__":
    main()
