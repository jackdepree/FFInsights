"""market kickoff (2026-12-08): the data menu's facts. Which lines we have, for which seasons, with
which timing; how many line moves; what news arrives with a time. Seasons <= 2024 (the vault stays sealed).

Run from pcf/:  python projects/market/explore/data_menu.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import gzip  # noqa: E402
import json  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
RAWZ = get_config().zone("raw")
RAW = RAWZ / "nflverse"
LINES = []


def out(s=""):
    print(s)
    LINES.append(s)


s = pl.scan_parquet(sorted((RAW / "schedules").rglob("*.parquet"))[0]).filter(c("season") <= 2024).collect()
out("== schedules: closing lines by season (share of regular-season and playoff games filled)")
cols = ["spread_line", "total_line", "home_moneyline", "home_spread_odds", "over_odds"]
g = s.group_by("season").agg(n=pl.len(), *[c(x).is_not_null().mean().alias(x) for x in cols]).sort("season")
first = {x: g.filter(c(x) > 0.9)["season"].min() for x in cols}
out(f"games 1999-2024: {s.height:,}; first season over 90% filled: " + ", ".join(f"{k} {v}" for k, v in first.items()))
out(f"spread: mean {s['spread_line'].mean():+.2f} (home favoured), sd {s['spread_line'].std():.2f}; total: mean {s['total_line'].mean():.1f}, sd {s['total_line'].std():.1f}")
r = s.filter(c("result").is_not_null() & c("spread_line").is_not_null())
out(f"result minus spread: sd {(r['result'] - r['spread_line']).std():.2f} points; total minus line: sd {(r['total'] - r['total_line']).std():.2f}")

out("\n== ESPN odds (collected by odds-collection): one file per game, open / close / current, with prices")
prov = Counter()
rows = []
for y in (2022, 2023, 2024):
    for f in sorted((RAWZ / "espn_odds" / f"season={y}").glob("*.json.gz")):
        d = json.load(gzip.open(f))
        ev = d["event"]
        for it in d["odds"].get("items", []):
            pn = it.get("provider", {}).get("name", "?")
            prov[pn] += 1
            o, cl = it.get("open") or {}, it.get("close") or {}
            def num(x, k):
                v = (x.get(k) or {})
                v = v.get("line", v.get("american")) if isinstance(v, dict) else v
                try:
                    return float(str(v).replace("o", "").replace("u", ""))
                except Exception:
                    return None
            rows.append({"season": y, "week": ev.get("week"), "stype": ev.get("seasontype"), "provider": pn,
                         "spread_close": it.get("spread"), "total_close": it.get("overUnder"),
                         "has_open": bool(o), "has_close": bool(cl), "open_keys": ",".join(sorted(o.keys()))[:120]})
e = pl.DataFrame(rows)
out("providers (game rows): " + ", ".join(f"{k} {v}" for k, v in prov.most_common()))
out(e.group_by("season", "provider").agg(games=pl.len(), with_open=c("has_open").mean(), with_close=c("has_close").mean()).sort("season", "provider").__repr__())
out("open block keys (first provider rows): " + str(e["open_keys"].value_counts().sort("count", descending=True).head(3).rows()))

out("\n== injuries: report rows with a time (date_modified), 2009-2024")
fs = [str(f) for y in range(2009, 2025) for f in sorted((RAW / "injuries" / f"season={y}").glob("*.parquet"))]
inj = pl.concat([pl.scan_parquet(f) for f in fs], how="diagonal_relaxed").filter(c("season") <= 2024).collect()
gi = inj.group_by("season").agg(rows=pl.len(), timed=c("date_modified").is_not_null().mean(), out_=(c("report_status") == "Out").sum()).sort("season")
out("season | rows | share with date_modified | ruled Out")
for row in gi.iter_rows():
    out(" | ".join(str(round(v, 2)) if isinstance(v, float) else str(v) for v in row))

out("\n== Open-Meteo: archived forecasts and observed weather")
for k in ("archive", "forecast"):
    fs = list((RAWZ / "open_meteo" / k).rglob("*"))
    out(f"{k}: {len([f for f in fs if f.is_file()])} files; seasons {sorted({p.name for p in (RAWZ / 'open_meteo' / k).iterdir() if p.is_dir()})[:12]}")
(HERE / "data_menu.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
