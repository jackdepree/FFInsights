"""College Football Data (tier 3, free key; approved by the CEO 2026-12-18, retro 13). One-time
research pulls (I940; I1591 and I1592): player season stats by category and team season stats, saved
raw as JSON under `<out>/<kind>_<year>.json`. The key comes from `get_secret("CFBD_API_KEY")` and is
never logged. College stats are known once the college season ends, before the April draft."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from pcf.config import get_secret
from pcf.core.log import get_logger

log = get_logger(__name__)
HOST = "https://api.collegefootballdata.com"
CATEGORIES = ("receiving", "rushing", "passing", "defensive", "interceptions")


def _get(path: str, params: dict, key: str):
    url = f"{HOST}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (fixed https host)
        return json.load(r)


def pull(out: Path, years: range, env_path: Path | None = None) -> int:
    """Save the raw JSON for each year; skips files that exist. Returns the number of calls made."""
    key = get_secret("CFBD_API_KEY", env_path) if env_path else get_secret("CFBD_API_KEY")
    if not key:
        raise RuntimeError("CFBD_API_KEY is not set")
    out.mkdir(parents=True, exist_ok=True)
    calls = 0
    for y in years:
        jobs = [
            (f"player_{cat}_{y}", "/stats/player/season", {"year": y, "category": cat})
            for cat in CATEGORIES
        ]
        jobs.append((f"team_{y}", "/stats/season", {"year": y}))
        for name, path, params in jobs:
            f = out / f"{name}.json"
            if f.exists():
                continue
            f.write_text(json.dumps(_get(path, params, key)), encoding="utf-8")
            calls += 1
            log.info("cfbd %s saved", name)
            time.sleep(0.5)
    return calls
