"""Wikipedia's NFL team-season pages: each team's head coach and coordinators by season (the CEO's
sign-off, 2026-12-01: "if we can get the data for the coordinators each year, then we should get
it. If it's free and if you can get it"). Free (CC BY-SA), no key.

**How it's fetched.** One article page a team-season (`https://en.wikipedia.org/wiki/<Season>_<Team>_season`),
the plain `/wiki/` path that Wikipedia's robots.txt allows (its `/w/` and `/api/` paths are
disallowed for automated clients, so the API isn't used). Requests go one at a time with a pause,
gzip-encoded, under a generic client name (no personal details). Only the two parts read are
kept, under `raw/wikipedia_staff/<season>_<team>.html`:
- the season **infobox** (its "Head coach", "Offensive coordinator" and "Defensive coordinator"
  rows; a row can name several, with the weeks each held the job, when it changed mid-season);
- the **final staff box** (`{{NFL final staff}}`: "Offensive coordinator – Name", the staff at
  the season's end).

**What it gives** (`table()`): one row per team and season, 2006 on: `hc_open`, `oc_open`,
`dc_open` (the first name listed: the season's opening holder), `hc_changed`, `oc_changed`,
`dc_changed` (two names, or a note such as "fired" or "interim": a change in the season), the
raw `head_coach`, `oc`, `dc` (the infobox's, else the staff box's), `oc_final`, `dc_final` (the
staff box's) and the page title.

**Known at:** the pages are written after the fact. A season's opening coordinators are hired
in the offseason (known by week 1), but a mid-season change is known only from its date, which
the infobox gives in prose at best. So the table is retrospective: in-season models read last
season's row, or the opening coordinator with that caveat (DATA_SOURCES.md).
"""

from __future__ import annotations

import gzip
import html
import re
import time
import urllib.parse
import urllib.request
from collections.abc import Iterable
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.core.log import get_logger

log = get_logger(__name__)
AGENT = "PCF-research-client/0.1 (non-commercial research; polite, serial requests)"
PAUSE = 1.5  # seconds between requests
BASE = "https://en.wikipedia.org/wiki/"
FIRST, LAST = 2006, 2024

_FIXED = {
    "ARI": "Arizona Cardinals",
    "ATL": "Atlanta Falcons",
    "BAL": "Baltimore Ravens",
    "BUF": "Buffalo Bills",
    "CAR": "Carolina Panthers",
    "CHI": "Chicago Bears",
    "CIN": "Cincinnati Bengals",
    "CLE": "Cleveland Browns",
    "DAL": "Dallas Cowboys",
    "DEN": "Denver Broncos",
    "DET": "Detroit Lions",
    "GB": "Green Bay Packers",
    "HOU": "Houston Texans",
    "IND": "Indianapolis Colts",
    "JAX": "Jacksonville Jaguars",
    "KC": "Kansas City Chiefs",
    "MIA": "Miami Dolphins",
    "MIN": "Minnesota Vikings",
    "NE": "New England Patriots",
    "NO": "New Orleans Saints",
    "NYG": "New York Giants",
    "NYJ": "New York Jets",
    "PHI": "Philadelphia Eagles",
    "PIT": "Pittsburgh Steelers",
    "SEA": "Seattle Seahawks",
    "SF": "San Francisco 49ers",
    "TB": "Tampa Bay Buccaneers",
    "TEN": "Tennessee Titans",
}


def team_name(team: str, season: int) -> str:
    """The franchise's name that season (nflverse's current abbreviations)."""
    if team in _FIXED:
        return _FIXED[team]
    if team == "LA":
        return "St. Louis Rams" if season <= 2015 else "Los Angeles Rams"
    if team == "LAC":
        return "San Diego Chargers" if season <= 2016 else "Los Angeles Chargers"
    if team == "LV":
        return "Oakland Raiders" if season <= 2019 else "Las Vegas Raiders"
    if team == "WAS":
        return (
            "Washington Redskins"
            if season <= 2019
            else ("Washington Football Team" if season <= 2021 else "Washington Commanders")
        )
    raise KeyError(team)


def title(team: str, season: int) -> str:
    return f"{season} {team_name(team, season)} season"


def raw_dir() -> Path:
    d = get_config().zone("raw") / "wikipedia_staff"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
    return body.decode("utf-8", errors="replace")


def _parts(page: str) -> str:
    """The infobox table and the final staff box, the only parts kept."""
    keep = []
    m = re.search(r'<table class="infobox.*?</table>', page, re.S)
    if m:
        keep.append(m.group(0))
    for m in re.finditer(r"<li>[^<]*(?:Head coach|[Cc]oordinator)[^<]*–.*?</li>", page, re.S):
        keep.append(m.group(0))
    return "\n".join(keep)


def fetch(pairs: Iterable[tuple[str, int]], refresh: bool = False) -> list[tuple[str, int, str]]:
    """Saves each team-season's kept parts; returns the ones that failed (team, season, reason)."""
    failed = []
    for team, season in pairs:
        dest = raw_dir() / f"{season}_{team}.html"
        if dest.exists() and not refresh:
            continue
        url = BASE + urllib.parse.quote(title(team, season).replace(" ", "_"))
        try:
            page = _get(url)
            dest.write_text(f"<!-- {url} -->\n" + _parts(page), encoding="utf-8")
        except Exception as e:  # noqa: BLE001 (a missing page is reported, not fatal)
            failed.append((team, season, str(e)[:80]))
            log.warning("wikipedia_staff: %s %s failed: %s", team, season, e)
        time.sleep(PAUSE)
    return failed


def _text(fragment: str) -> str:
    s = re.sub(r"<sup.*?</sup>", "", fragment, flags=re.S)
    s = re.sub(r"<br\s*/?>", "; ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip(" ;")


def _infobox_row(box: str, label: str) -> str | None:
    for m in re.finditer(r"<tr>(.*?)</tr>", box, re.S):
        row = m.group(1)
        th = re.search(r"<th[^>]*>(.*?)</th>", row, re.S)
        td = re.search(r"<td[^>]*>(.*?)</td>", row, re.S)
        if th and td and _text(th.group(1)).lower() == label.lower():
            return _text(td.group(1))
    return None


def _staff(parts: str, label: str) -> str | None:
    """The final staff box's line for an exact job ("Offensive coordinator", with an optional
    "/position" after it), not the passing-game or special-teams coordinators."""
    names = []
    for m in re.finditer(r"<li>\s*([^<–]*?)\s*–\s*(.*?)</li>", parts, re.S):
        job = _text(m.group(1)).lower()
        if job == label.lower() or job.startswith(label.lower() + "/"):
            names.append(_text(m.group(2)))
    return "; ".join(names) if names else None


CHANGE = re.compile(
    r"fired|interim|resign|week|replac|promot|demot|reassign|stripped|took over|relieved", re.I
)


def _count(v: str | None) -> int:
    if not v:
        return 0
    return len(
        [
            x
            for x in re.split(r";|\band\b", re.sub(r"\(.*?\)", "", v))
            if x.strip() and not CHANGE.search(x)
        ]
    )


def _first(v: str | None) -> str | None:
    """The first name listed (the season's opening holder), without notes."""
    if not v:
        return None
    return re.split(r";|\(|\band\b|,", v)[0].strip() or None


def _changed(v: str | None) -> bool:
    return bool(v) and (_count(v) >= 2 or bool(CHANGE.search(v)))


def parse(path: Path) -> dict:
    s = path.read_text(encoding="utf-8")
    box = re.search(r'<table class="infobox.*?</table>', s, re.S)
    box = box.group(0) if box else ""
    season, team = path.stem.split("_", 1)
    oc_i, dc_i = (
        _infobox_row(box, "Offensive coordinator"),
        _infobox_row(box, "Defensive coordinator"),
    )
    oc_f, dc_f = _staff(s, "Offensive coordinator"), _staff(s, "Defensive coordinator")
    hc = _infobox_row(box, "Head coach") or _staff(s, "Head coach")
    oc, dc = oc_i or oc_f, dc_i or dc_f
    return {
        "team": team, "season": int(season),
        "hc_open": _first(hc), "oc_open": _first(oc), "dc_open": _first(dc),
        "hc_changed": _changed(hc), "oc_changed": _changed(oc), "dc_changed": _changed(dc),
        "head_coach": hc, "oc": oc, "dc": dc, "oc_final": oc_f, "dc_final": dc_f,
        "page": title(team, int(season)),
    }  # fmt: skip


def table() -> pl.DataFrame:
    """Every fetched team-season, parsed."""
    rows = [parse(p) for p in sorted(raw_dir().glob("*.html"))]
    return pl.DataFrame(rows).sort("team", "season")


def build(teams: Iterable[str], seasons: Iterable[int] = range(FIRST, LAST + 1)) -> pl.DataFrame:
    """Fetches what is missing, parses it all, saves `interim/coordinators/coordinators.parquet`."""
    failed = fetch([(t, s) for s in seasons for t in teams])
    t = table()
    out = get_config().zone("interim") / "coordinators"
    out.mkdir(parents=True, exist_ok=True)
    t.write_parquet(out / "coordinators.parquet")
    if failed:
        pl.DataFrame(failed, schema=["team", "season", "reason"], orient="row").write_csv(
            out / "failed.csv"
        )
    return t


__all__ = ["build", "fetch", "parse", "table", "team_name", "title"]
