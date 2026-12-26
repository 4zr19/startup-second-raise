"""Download quarterly Form D zip files from sec.gov.

Usage:  python scripts/download.py 2019q1 2019q2 ...
        python scripts/download.py 2011q1-2018q4 2021q2-2025q4
Files land in data/raw/ unchanged. Already-downloaded files are skipped.
"""
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
BASES = [
    "https://www.sec.gov/files/structureddata/data/form-d-data-sets/",
    "https://www.sec.gov/files/datastandardsinnovation/data/form-d-data-sets/",
]
# The SEC asks scripts to say who they are: "Project Name email@example.com".
# You set that yourself in the SEC_CONTACT environment variable before running.
# It is never stored in this project, and is sent to sec.gov only.
CONTACT = os.environ.get("SEC_CONTACT", "").strip()
HEADERS = {"User-Agent": CONTACT}


def expand(args):
    """Turn 2011q1-2011q4 into each quarter in between."""
    for a in args:
        start, _, end = a.lower().partition("-")
        for y in range(int(start[:4]), int((end or start)[:4]) + 1):
            for n in range(1, 5):
                if start <= f"{y}q{n}" <= (end or start):
                    yield f"{y}q{n}"


def fetch(quarter: str) -> None:
    dest = RAW / f"{quarter}_d.zip"
    if any(RAW.glob(f"{quarter}_d*.zip")):
        print(f"{quarter}: already have it")
        return
    # The SEC keeps files in two folders, and some old files end in "_d_0.zip".
    for url in [b + quarter + s for b in BASES for s in ("_d.zip", "_d_0.zip")]:
        time.sleep(0.5)  # be polite; the SEC limit is 10 requests a second
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise SystemExit(f"{quarter}: SEC answered {e.code} for {url}")
        tmp = dest.with_suffix(".part")
        tmp.write_bytes(body)
        if not zipfile.is_zipfile(tmp):
            tmp.unlink()
            raise SystemExit(f"{quarter}: {url} did not return a zip file")
        tmp.replace(dest)
        print(f"{quarter}: {len(body) / 1e6:.1f} MB from {url}")
        return
    raise SystemExit(f"{quarter}: not found on sec.gov")


if __name__ == "__main__":
    if "@" not in CONTACT:
        raise SystemExit('Set SEC_CONTACT first, e.g. "Project Name email@example.com"')
    RAW.mkdir(parents=True, exist_ok=True)
    for q in expand(sys.argv[1:]):
        fetch(q)
