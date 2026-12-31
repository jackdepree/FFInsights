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


# Season pages whose infobox names the wrong person: (team, season) -> the columns to correct.
# MIA 2022 names Vic Fangio, hired in 2023; the same page's final staff box names Josh Boyer (the
# CEO's word, 2026-12-31).
CORRECTIONS: dict[tuple[str, int], dict[str, str]] = {
    ("MIA", 2022): {"dc_open": "Josh Boyer", "dc": "Josh Boyer"},
}


def correct(row: dict) -> dict:
    """The parsed row with its hand corrections, if it has any."""
    return row | CORRECTIONS.get((row["team"], row["season"]), {})


def table() -> pl.DataFrame:
    """Every fetched team-season, parsed, with the hand corrections."""
    rows = [correct(parse(p)) for p in sorted(raw_dir().glob("*.html"))]
    return pl.DataFrame(rows).sort("team", "season")


# ---- the fill: each coach's own page (the CEO, 2026-12-01: "yes fill in the missing pieces from
# Wikipedia"). A coach's infobox lists his career as "<Team> (<years>)<br>Role" lines. Every coach
# linked from a season page's head coach or coordinator row (or its staff box) is read, and his
# NFL coordinator stints fill the team-seasons whose own page names none.

TEAMS = sorted([*_FIXED, "LA", "LAC", "LV", "WAS"])
_SKIP_LINK = re.compile(r":|_season$|NFL|football$|_draft$", re.I)
_DC = re.compile(r"(?<!assistant )(?<!associate )(?<!assistant-)defensive coordinator", re.I)
_OC = re.compile(r"(?<!assistant )(?<!associate )(?<!assistant-)offensive coordinator", re.I)


def coach_dir() -> Path:
    d = raw_dir() / "coaches"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _links(fragment: str) -> set[str]:
    out = set()
    for m in re.finditer(r'href="(?:https://en\.wikipedia\.org/wiki/|\./)([^"#?]+)"', fragment):
        t = urllib.parse.unquote(m.group(1))
        if not _SKIP_LINK.search(t) and t.replace("_", " ") not in _ALL_NAMES:
            out.add(t)
    return out


_ALL_NAMES = {team_name(t, s): t for t in TEAMS for s in range(FIRST, LAST + 1)}


def coach_links() -> list[str]:
    """Every person linked from a season page's head coach or coordinator rows and staff lines."""
    names: set[str] = set()
    for p in raw_dir().glob("*.html"):
        s = p.read_text(encoding="utf-8")
        for m in re.finditer(r"<tr>(.*?)</tr>", s, re.S):
            th = re.search(r"<th[^>]*>(.*?)</th>", m.group(1), re.S)
            td = re.search(r"<td[^>]*>(.*?)</td>", m.group(1), re.S)
            if th and td and re.search(r"head coach|coordinator", _text(th.group(1)), re.I):
                names |= _links(td.group(1))
        for m in re.finditer(r"<li>\s*([^<–]*?)\s*–\s*(.*?)</li>", s, re.S):
            if re.search(r"head coach|coordinator", _text(m.group(1)), re.I):
                names |= _links(m.group(2))
    return sorted(names)


def _coach_file(name: str) -> Path:
    return coach_dir() / (urllib.parse.quote(name, safe="") + ".html")


def fetch_coaches(names: Iterable[str], refresh: bool = False) -> list[tuple[str, str]]:
    """Saves each coach page's infobox; returns the ones that failed (name, reason)."""
    failed = []
    for name in names:
        dest = _coach_file(name)
        if dest.exists() and not refresh:
            continue
        url = BASE + urllib.parse.quote(name)
        try:
            page = _get(url)
            m = re.search(r'<table class="infobox.*?</table>', page, re.S)
            dest.write_text(f"<!-- {url} -->\n" + (m.group(0) if m else ""), encoding="utf-8")
        except Exception as e:  # noqa: BLE001 (a missing page is reported, not fatal)
            failed.append((name, str(e)[:80]))
            log.warning("wikipedia_staff: coach %s failed: %s", name, e)
        time.sleep(PAUSE)
    return failed


def _years(s: str) -> list[int]:
    out: list[int] = []
    for part in s.split(","):
        m = re.match(r"\s*(\d{4})\s*(?:[–-]\s*(\d{4}|present))?", part)
        if m:
            a = int(m.group(1))
            b = a if m.group(2) is None else (LAST if m.group(2) == "present" else int(m.group(2)))
            out.extend(range(a, b + 1))
    return out


def career(path: Path) -> list[dict]:
    """A coach's NFL coordinator stints: team, season, role ('oc' or 'dc'), stint's first season."""
    s = path.read_text(encoding="utf-8")
    cap = re.search(r'<th[^>]*class="infobox-above[^"]*"[^>]*>(.*?)</th>', s, re.S)
    name = _text(cap.group(1)) if cap else urllib.parse.unquote(path.stem).replace("_", " ")
    rows = []
    for m in re.finditer(r"<li>(.*?)</li>", s, re.S):
        x = re.match(r"^(.*?)\s*\(([^()]*\d{4}[^()]*)\)\s*;?\s*(.*)$", _text(m.group(1)))
        if not x or x.group(1) not in _ALL_NAMES:
            continue
        team, yrs, role = _ALL_NAMES[x.group(1)], _years(x.group(2)), x.group(3)
        for r, pat in (("oc", _OC), ("dc", _DC)):
            if pat.search(role):
                rows += [
                    {"team": team, "season": y, "role": r, "name": name, "start": min(yrs)}
                    for y in yrs
                ]
    name = re.sub(r"\s*\([^()]*\)$", "", name)  # "George Edwards (American football)"
    return [{**r, "name": name} for r in rows if FIRST <= r["season"] <= LAST]


def coach_stints() -> pl.DataFrame:
    rows = [r for p in sorted(coach_dir().glob("*.html")) for r in career(p)]
    schema = {
        "team": pl.String,
        "season": pl.Int64,
        "role": pl.String,
        "name": pl.String,
        "start": pl.Int64,
    }
    return pl.DataFrame(rows, schema=schema).unique()


def fill(t: pl.DataFrame, stints: pl.DataFrame) -> pl.DataFrame:
    """Fills a missing OC or DC from the coaches' pages. `oc_src`/`dc_src` say where each came
    from ("season page", "coach pages" or null); two stints in one season list both, in the
    order they started, and count as a change."""
    out = t
    for r in ("oc", "dc"):
        c = stints.filter(pl.col("role") == r).sort("start", "name")
        c = c.group_by("team", "season", maintain_order=True).agg(
            pl.col("name").unique(maintain_order=True).alias("_names")
        )
        out = out.join(c, on=["team", "season"], how="left")
        miss = pl.col(f"{r}_open").is_null() & pl.col("_names").is_not_null()
        out = out.with_columns(
            pl.when(pl.col(f"{r}_open").is_not_null())
            .then(pl.lit("season page"))
            .when(miss)
            .then(pl.lit("coach pages"))
            .otherwise(None)
            .alias(f"{r}_src"),
            pl.when(miss).then(pl.col("_names").list.join("; ")).otherwise(pl.col(r)).alias(r),
            pl.when(miss)
            .then(pl.col("_names").list.first())
            .otherwise(pl.col(f"{r}_open"))
            .alias(f"{r}_open"),
            pl.when(miss)
            .then(pl.col("_names").list.len() > 1)
            .otherwise(pl.col(f"{r}_changed"))
            .alias(f"{r}_changed"),
        ).drop("_names")
    return out


def build(teams: Iterable[str], seasons: Iterable[int] = range(FIRST, LAST + 1)) -> pl.DataFrame:
    """Fetches what is missing (season pages, then coaches' pages), parses it all, fills the
    gaps, saves `interim/coordinators/coordinators.parquet`."""
    failed = fetch([(t, s) for s in seasons for t in teams])
    failed += [(n, 0, r) for n, r in fetch_coaches(coach_links())]
    t = fill(table(), coach_stints())
    out = get_config().zone("interim") / "coordinators"
    out.mkdir(parents=True, exist_ok=True)
    t.write_parquet(out / "coordinators.parquet")
    if failed:
        pl.DataFrame(failed, schema=["team", "season", "reason"], orient="row").write_csv(
            out / "failed.csv"
        )
    return t


__all__ = [
    "build",
    "career",
    "coach_links",
    "coach_stints",
    "correct",
    "fetch",
    "fetch_coaches",
    "fill",
    "parse",
    "table",
    "team_name",
    "title",
]
