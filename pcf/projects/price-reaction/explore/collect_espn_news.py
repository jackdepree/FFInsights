"""Live collector: ESPN's NFL news, player injury notes and transactions, with the time we first saw each one.

For the `price-reaction` expert (first named `prices`) (the CEO, 2026-12-22: "I think we should start collecting ESPN's news and feed each week").
The feeds keep only recent items (about a day of league news, about two weeks of a team's, one current note a player),
so they are saved as collected data, in the private pcf-data repo (rule g's exception).

Saved append-only, one gzipped file per feed per run, holding only items not saved before:
    <data>/raw/espn_news/season=<YYYY>/<news|injuries|transactions>__<fetched_utc>.jsonl.gz
Every row carries `first_seen_utc`, our fetch time. That is the known-at time; `published`, `lastModified` and `date`
are ESPN's own and can be earlier than we could have read them.

Usage: python collect_espn_news.py
Needs: requests (no key). Prints counts only: the logs are public.
"""

# ruff: noqa: E501
from __future__ import annotations

import gzip
import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import requests

PCF_DIR = Path(__file__).resolve().parents[3]
# Temporary until this moves into the package with the prices build (rule f).
DATA_DIR = Path(os.environ.get("PCF_DATA_DIR", PCF_DIR / "data"))
RAW_DIR = DATA_DIR / "raw" / "espn_news"
BASE = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
TX_PAGES = 3  # about a month of moves at 100 a page

session = requests.Session()
session.headers["User-Agent"] = "pcf-research/0.1"


def get(path: str, params: dict | None = None, tries: int = 4) -> dict:
    for attempt in range(tries):
        try:
            r = session.get(f"{BASE}/{path}", params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as err:
            print(f"  retry {attempt + 1}/{tries} ({type(err).__name__})", flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"giving up on {path}")


def nfl_season(now: datetime) -> int:
    """A season runs from March to the following February."""
    return now.year if now.month >= 3 else now.year - 1


def key(*parts: object) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:20]


def athlete_id(athlete: dict) -> str | None:
    """The injuries feed has no id field for the player, only links that hold it."""
    if athlete.get("id"):
        return str(athlete["id"])
    for link in athlete.get("links", []):
        tail = link.get("href", "").partition("/id/")[2].split("/")[0]
        if tail.isdigit():
            return tail
    return None


def news() -> list[dict]:
    teams = get("teams", {"limit": 40})["sports"][0]["leagues"][0]["teams"]
    ids = [t["team"]["id"] for t in teams]
    if len(ids) != 32:
        raise RuntimeError(f"expected 32 teams, got {len(ids)}")
    out = {}
    for team in [None, *ids]:
        params = {"limit": 50} | ({"team": team} if team else {})
        for a in get("news", params).get("articles", []):
            cats = a.get("categories", [])
            k = key(a["id"], a.get("lastModified"))
            out[k] = {
                "key": k,
                "id": a["id"],
                "type": a.get("type"),
                "headline": a.get("headline"),
                "description": a.get("description"),
                "published": a.get("published"),
                "lastModified": a.get("lastModified"),
                "athletes": sorted({c["athleteId"] for c in cats if c.get("athleteId")}),
                "teams": sorted({c["teamId"] for c in cats if c.get("teamId")}),
            }
        time.sleep(0.3)
    return list(out.values())


def injuries() -> list[dict]:
    out = []
    for t in get("injuries").get("injuries", []):
        for i in t.get("injuries", []):
            out.append(
                {
                    "key": key(i["id"], i.get("date"), i.get("status"), i.get("shortComment")),
                    "id": i["id"],
                    "team_id": t["id"],
                    "athlete_id": athlete_id(i.get("athlete", {})),
                    "athlete": i.get("athlete", {}).get("displayName"),
                    "status": i.get("status"),
                    "date": i.get("date"),
                    "short": i.get("shortComment"),
                    "long": i.get("longComment"),
                    "details": i.get("details"),
                }
            )
    return out


def transactions() -> list[dict]:
    out = []
    for page in range(1, TX_PAGES + 1):
        d = get("transactions", {"limit": 100, "page": page})
        for x in d.get("transactions", []):
            team = x.get("team", {})
            out.append(
                {
                    "key": key(x.get("date"), team.get("id"), x.get("description")),
                    "date": x.get("date"),
                    "team_id": team.get("id"),
                    "team": team.get("abbreviation"),
                    "description": x.get("description"),
                }
            )
        if page >= (d.get("pageCount") or 1):
            break
    return out


def seen(feed: str) -> set[str]:
    """Keys already saved, in any season, so a new season doesn't save old items again."""
    keys = set()
    for f in RAW_DIR.glob(f"season=*/{feed}__*.jsonl.gz"):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            keys.update(json.loads(line)["key"] for line in fh)
    return keys


def main() -> int:
    now = datetime.now(UTC).replace(microsecond=0)
    out_dir = RAW_DIR / f"season={nfl_season(now)}"
    failed = 0
    for feed, fetch in (("news", news), ("injuries", injuries), ("transactions", transactions)):
        try:
            rows = {r["key"]: r for r in fetch()}
        except Exception as err:  # one feed breaking must not lose the others
            print(f"ESPN {feed}: FAILED ({type(err).__name__})", flush=True)
            failed += 1
            continue
        old = seen(feed)
        new = [r | {"first_seen_utc": now.isoformat()} for k, r in rows.items() if k not in old]
        if new:
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{feed}__{now.strftime('%Y%m%dT%H%M%SZ')}.jsonl.gz"
            with gzip.open(path, "wt", encoding="utf-8") as fh:
                fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in new)
        print(f"ESPN {feed}: {len(rows)} read, {len(new)} new", flush=True)
        if not rows:
            print(f"ESPN {feed}: EMPTY feed", flush=True)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
