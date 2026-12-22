"""One-time download: ESPN's NFL transactions log, 2010 to today (the CEO, 2026-12-22: "I give the go-ahead to download
the ESPN's transactions log once"). Saves <data>/raw/espn_transactions/year=<YYYY>.parquet. A finished past season is
skipped on a rerun; the current one is read again.

ESPN's `season` parameter is the calendar year. Each move has a day, no time: treat it as known from the next day.
Usage: python fetch_espn_transactions.py <data folder>
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import polars as pl
import requests

URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions"
FIRST, LAST = 2010, 2026


def page(season: int, n: int) -> dict:
    for attempt in range(5):
        try:
            r = requests.get(URL, params={"limit": 100, "season": season, "page": n}, timeout=60,
                             headers={"User-Agent": "pcf-research/0.1"})  # fmt: skip
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"giving up on {season} page {n}")


def season(s: int, out: Path) -> str:
    f = out / f"year={s}.parquet"
    if f.exists() and s < LAST:
        return f"{s}: already saved"
    d = page(s, 1)
    pages, count = d.get("pageCount") or 1, d.get("count")
    rows = list(d.get("transactions", []))
    for n in range(2, pages + 1):
        time.sleep(0.3)
        rows += page(s, n).get("transactions", [])
    t = pl.DataFrame([{"year": s, "date": x.get("date"), "team_id": x.get("team", {}).get("id"),
                       "team": x.get("team", {}).get("abbreviation"), "description": x.get("description")}
                      for x in rows])  # fmt: skip
    t.write_parquet(f)
    return f"{s}: {t.height} rows, the feed says {count}; {t['date'].min()} to {t['date'].max()}; {t.n_unique()} different"


if __name__ == "__main__":
    out = Path(sys.argv[1]) / "raw" / "espn_transactions"
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:  # three seasons at a time
        for line in ex.map(lambda s: season(s, out), range(FIRST, LAST + 1)):
            print(line, flush=True)
