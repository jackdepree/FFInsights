# ruff: noqa: E501
"""Night batch N21's shared pieces (N21_bets.md, commit ad2e39d): the walks rebuilt from 2009, the
change flags per team-game, walk-forward gains with weeks resampled. Import after seal()."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import find
from pcf.data.gateway import TableSource
from pcf.experts.coaching_choices.data import person
from pcf.validation import backtest as B

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
FIRST, LAST = 2009, 2024
TEST, EARLIER = range(2016, 2025), range(2011, 2016)
COPIES = 19
CACHE = get_config().zone("outputs") / "n21_cache"  # rebuilt walks, outside git
OL = ["T", "G", "C", "OL", "OT", "OG"]


def walk(project: str, variant: str) -> pl.DataFrame:
    """A walk rebuilt from 2009: keys, mean, q10-q90, y, miss, season, week (cached)."""
    f = CACHE / f"{project}_{variant}.parquet"
    if not f.exists():
        h = B.run(find(project, variant)(), seasons=range(FIRST, LAST + 1), bulk=True).history
        CACHE.mkdir(parents=True, exist_ok=True)
        h.write_parquet(f)
    h = pl.read_parquet(f)
    return h.with_columns(miss=c("y") - c("mean"), season=c("game_id").str.slice(0, 4).cast(pl.Int32),
                          week=c("game_id").str.slice(5, 2).cast(pl.Int32)).filter(c("season") <= LAST)


def source(first: int = 2006) -> TableSource:
    return TableSource(seasons=list(range(first, LAST + 1)))


def part(src, table: str, name: str) -> pl.DataFrame:
    x = src.part(table, name)
    return x.collect() if isinstance(x, pl.LazyFrame) else x


def staff_flags() -> pl.DataFrame:
    """team, season: oc_new / dc_new, the opening coordinator against last season's final one (2007
    on; off where the role changed mid-season or a name is missing)."""
    d = pl.read_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").filter(c("season") <= LAST)
    rows = d.to_dicts()
    last = {(r["team"], r["season"]): r for r in rows}
    out = []
    for r in rows:
        p = last.get((r["team"], r["season"] - 1))
        new = {}
        for k in ("oc", "dc"):
            a, b = person(r[f"{k}_open"]), person((p[f"{k}_final"] or p[k]) if p else None)
            new[k] = bool(a and b and a != b and not r[f"{k}_changed"])
        out.append({"team": r["team"], "season": r["season"], "oc_new": new["oc"], "dc_new": new["dc"]})
    return pl.DataFrame(out)


def missing(src, ev: pl.DataFrame) -> pl.DataFrame:
    """game_id, team: ol_miss (a 50%+ lineman of the last 4 games is Out, Doubtful or off the
    roster; 2013 on) and wr_miss (the last 4 games' most-targeted WR or TE is)."""
    ro = part(src, "player_game", "roster").select("gsis_id", "game_id", "team", "position", "on_roster").drop_nulls("gsis_id")
    sn = part(src, "player_game", "snaps").select("gsis_id", "game_id", "offense_pct")
    st = part(src, "player_game", "stats").select("gsis_id", "game_id", "targets")
    hurt = part(src, "player_game", "injury").filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").unique()
    here = set(ro.filter(c("on_roster")).select("game_id", "team", "gsis_id").iter_rows())
    hurt = set(hurt.iter_rows())
    x = ro.join(sn, on=["gsis_id", "game_id"], how="left").join(st, on=["gsis_id", "game_id"], how="left")
    by: dict = {}
    for gid, team, pid, pos, pct, tg in x.select("game_id", "team", "gsis_id", "position", "offense_pct", "targets").iter_rows():
        by.setdefault((gid, team), []).append((pid, pos, pct or 0.0, tg or 0))
    out = []
    for (team, season), g in ev.sort("week").group_by(["team", "season"], maintain_order=True):
        ids = g["game_id"].to_list()
        for i, gid in enumerate(ids):
            prev = [by.get((p, team), []) for p in ids[max(0, i - 4) : i]]
            pct, tgt = {}, {}
            for game in prev:
                for pid, pos, s, t in game:
                    if pos in OL:
                        pct[pid] = pct.get(pid, 0.0) + s
                    elif pos in ("WR", "TE"):
                        tgt[pid] = tgt.get(pid, 0) + t
            gone = lambda p: (p, gid) in hurt or (gid, team, p) not in here  # noqa: E731, B023
            ol = bool(prev) and season >= 2013 and any(gone(p) for p, v in pct.items() if v / len(prev) >= 0.5)
            wr = bool(tgt) and max(tgt.values()) > 0 and gone(max(sorted(tgt), key=tgt.get))
            out.append({"game_id": gid, "team": team, "ol_miss": ol, "wr_miss": wr})
    return pl.DataFrame(out)


def flags(src=None) -> pl.DataFrame:
    """One row per team-game from 2009: N4's events plus games since each kind of change (null where
    none), `forced` (the replaced starter was Out, Doubtful or off the roster when benched)."""
    src = src or source()
    ev = N.events(src).filter(c("season") >= FIRST).sort("team", "season", "week")
    ev = ev.join(staff_flags(), on=["team", "season"], how="left").join(missing(src, ev), on=["game_id", "team"], how="left")
    ro = part(src, "player_game", "roster").filter(c("on_roster")).select("game_id", "team", "gsis_id")
    here = set(ro.iter_rows())
    hurt = set(part(src, "player_game", "injury").filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").iter_rows())
    out = []
    for _, g in ev.group_by(["team", "season"], maintain_order=True):
        hc_from, ol_run, wr_run, forced = None, 0, 0, False
        for i, r in enumerate(g.to_dicts()):
            if i > 0 and r["coach"] != r["prev_coach"] and r["coach"] and r["prev_coach"]:
                hc_from = r["game_no"]
            since_hc = r["game_no"] - hc_from + 1 if hc_from else (r["game_no"] if r["new_coach"] else None)
            ol_run = ol_run + 1 if r["ol_miss"] else 0
            wr_run = wr_run + 1 if r["wr_miss"] else 0
            if r["since_qb"] == 1:
                old = r["old_qb"]
                forced = (old, r["game_id"]) in hurt or (r["game_id"], r["team"], old) not in here
            out.append({**r, "n_qb": r["since_qb"], "n_hc": since_hc, "n_oc": r["game_no"] if r["oc_new"] else None,
                        "n_dc": r["game_no"] if r["dc_new"] else None, "n_ol": ol_run or None, "n_wr": wr_run or None,
                        "forced": forced if r["since_qb"] else None})
    keep = ["game_id", "team", "season", "week", "game_no", "home", "qb_id", "since_qb", "old_qb", "coach", "new_coach",
            "coach_new_1_4", "qb_change_1_4", "forced", "n_qb", "n_hc", "n_oc", "n_dc", "n_ol", "n_wr"]
    return pl.DataFrame(out, infer_schema_length=None).select(keep)


def gain(a: np.ndarray, b: np.ndarray, y: np.ndarray, key: np.ndarray) -> tuple[float, float, float]:
    """Share of b's squared error that a removes, 90% interval resampling weeks."""
    return N.gain((a - y) ** 2, (b - y) ** 2, key)


def fmt(g: tuple) -> str:
    return f"{100 * g[0]:+.2f}% ({100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


def season_rows(idea: str, label: str, season: np.ndarray, a: np.ndarray, b: np.ndarray, y: np.ndarray, pooled: tuple) -> list[dict]:
    out = []
    for s in np.unique(season):
        m = season == s
        out.append({"idea": idea, "form": label, "season": int(s), "rows": int(m.sum()),
                    "gain_pct": float(100 * (1 - ((a[m] - y[m]) ** 2).sum() / max(((b[m] - y[m]) ** 2).sum(), 1e-12))),
                    "pooled_pct": 100 * pooled[0], "lo_pct": 100 * pooled[1], "hi_pct": 100 * pooled[2]})
    return out
