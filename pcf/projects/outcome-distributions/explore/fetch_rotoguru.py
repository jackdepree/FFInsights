"""One-time download of past DFS salaries from RotoGuru (the CEO's sign-off, 2026-12-22: "Yes, use
Roto Guru as a one-time download"). Research only: the site is copyrighted, so the pages and the
table stay in data/ (gitignored). One run at a time, with a 4-second pause; pages already saved
are not asked for again. Argument: `dk` (DraftKings) or `fd` (FanDuel)."""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import polars as pl
import requests

OUT = Path(__file__).resolve().parents[3] / "data" / "raw" / "rotoguru"
URL = "http://rotoguru1.com/cgi-bin/fyday.pl"
ROW = re.compile(r"^\s*\d+;\d{4};")


def main() -> None:
    site = sys.argv[1]
    pages = OUT / site
    pages.mkdir(parents=True, exist_ok=True)
    rows = []
    for year in range(2014, 2022):
        for week in range(1, 19 if year == 2021 else 18):
            path = pages / f"{year}_{week:02d}.html"
            if not path.exists():
                r = requests.get(URL, params={"week": week, "year": year, "game": site, "scsv": 1}, timeout=30)
                r.raise_for_status()
                path.write_text(r.text, encoding="utf-8")
                time.sleep(4)  # the site dropped the connection at 0.5 s with two runs at once (2026-12-22)
            text = re.sub(r"<[^>]*>", "\n", path.read_text(encoding="utf-8"))
            got = [x.strip().split(";") for x in text.splitlines() if ROW.match(x)]
            rows += [x for x in got if len(x) == 10 and int(x[0]) == week and int(x[1]) == year]
    cols = ["week", "season", "gid", "name", "position", "team", "home_away", "opponent", "points", "salary"]
    d = pl.DataFrame(rows, schema=cols, orient="row").with_columns(
        pl.col("week", "season", "gid").cast(pl.Int64), pl.col("points", "salary").cast(pl.Float64, strict=False))
    d.write_parquet(OUT / f"{site}.parquet")
    print(site, d.height, "rows")
    print(d.group_by("season").agg(pl.len(), pl.col("week").n_unique(), pl.col("salary").null_count().alias("no_salary"),
                                   pl.col("salary").max().alias("top")).sort("season"))


if __name__ == "__main__":
    main()
