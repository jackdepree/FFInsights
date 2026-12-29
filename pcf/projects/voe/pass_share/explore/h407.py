# ruff: noqa: E501
"""H407 (RULES additions, point 5): does the playbook shrink for a backup? Run only after I1625 is
read. `counts` (what read_thrown holds), `plant [draws]`, `open <passing parts>`.
"""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace

import common as C
import numpy as np
import polars as pl
import stage1 as S1
import stage3 as S3

c = pl.col
# the planted size of each part, signed the CEO's way
PARTS = {"air": -0.3, "screen": 0.015, "first_read": 0.03}
FIRST = ["1"]  # read_thrown's first read (set from `counts`, before any plant)


def ftn_table() -> pl.DataFrame:
    return C.read("play/ftn", 2022).select("game_id", c("play_id").cast(pl.Int64), "is_screen_pass", "read_thrown").unique(["game_id", "play_id"])


def counts() -> None:
    q = C.plays().filter(c("q").is_not_null(), c("air").is_not_null(), c("sack") == 0, c("season") >= 2022)
    f = q.select("game_id", c("play_id").cast(pl.Int64), "season").join(ftn_table(), on=["game_id", "play_id"], how="left")
    out = f.group_by("season", c("read_thrown").cast(pl.String).fill_null("(blank)")).len().sort("season", "read_thrown")
    with pl.Config(tbl_rows=100):
        print(out)


def throws() -> pl.DataFrame:
    """Every charted-depth throw with each part over its situation (season by season)."""
    q = C.plays().filter(c("q").is_not_null(), c("air").is_not_null(), c("sack") == 0)
    p = C.read("play/pbp").select("game_id", c("play_id").cast(pl.Int64), "score_differential", "qtr", "half_seconds_remaining")
    q = q.with_columns(c("play_id").cast(pl.Int64)).join(p, on=["game_id", "play_id"], how="left")
    q = q.join(ftn_table(), on=["game_id", "play_id"], how="left")
    q = q.with_columns(air=c("air").cast(pl.Float64), screen=c("is_screen_pass").cast(pl.Float64))
    if FIRST is None:
        q = q.with_columns(first_read=pl.lit(None, pl.Float64))
    else:
        text = c("read_thrown").cast(pl.String)
        q = q.with_columns(first_read=pl.when(text.is_not_null()).then(text.is_in(FIRST).cast(pl.Float64)))
    keys = [c("down").fill_null(0).cast(pl.String), c("ydstogo").cut([2, 4, 6, 9, 14]).cast(pl.String),
            c("yardline").cut([5, 10, 20, 40, 60, 80]).cast(pl.String),
            c("score_differential").fill_null(0).cut([-15, -9, -4, -1, 0, 3, 8, 14]).cast(pl.String),
            c("qtr").fill_null(0).cast(pl.String), (c("half_seconds_remaining").fill_null(900) <= 120).cast(pl.String)]  # fmt: skip
    q = q.with_columns(*[k.alias(f"k{i}") for i, k in enumerate(keys)]).sort("season", "game_id", "play_id")
    res = {part: np.full(q.height, np.nan) for part in PARTS}
    season = q["season"].to_numpy()
    X = q.select([f"k{i}" for i in range(len(keys))]).to_dummies().to_numpy().astype(float)
    for part in PARTS:
        y = q[part].to_numpy().astype(float)
        for s in np.unique(season):
            m = (season == s) & ~np.isnan(y)
            if m.sum() < 1000:
                continue
            A = np.column_stack([np.ones(m.sum()), X[m]])
            res[part][m] = y[m] - A @ np.linalg.lstsq(A, y[m], rcond=None)[0]
    return q.with_columns(*[pl.Series(f"r_{k}", v) for k, v in res.items()]).with_row_index("i")


def episodes(q: pl.DataFrame) -> tuple[list, list]:
    """(health absences, benchings): team-season, the usual passer's throws, the others' throws in the
    games he missed."""
    st = S3.starters(SimpleNamespace(all=C.plays()))
    hurt = S3.health()
    threw = set(st["p"].select("game_id", "q").iter_rows())
    games: dict = {}
    for t, s, g in st["top"].select("team", "season", "game_id").iter_rows():
        games.setdefault((t, s), []).append(g)
    rows: dict = {}
    for i, t, g, who in q.select("i", "team", "game_id", "q").iter_rows():
        rows.setdefault((t, g), []).append((i, who))
    out, bench = [], []
    for (t, s), gl in sorted(games.items()):
        star = st["usual"].get((t, s))
        if star is None:
            continue
        his = [i for g in gl for i, who in rows.get((t, g), []) if who == star]
        missed = [g for g in gl if (g, star) not in threw]
        for where, keep in ((out, [g for g in missed if (star, g) in hurt]), (bench, [g for g in missed if (star, g) not in hurt])):
            other = [i for g in keep for i, who in rows.get((t, g), []) if who != star]
            if his and other:
                where.append({"team": t, "season": s, "usual": his, "other": other})
    return out, bench


def estimate(eps: list, y: np.ndarray, boot: int = 2000, seed: int = 0) -> dict:
    """Mean over episodes of (the others' mean - the usual's), weighted by the throws; teams resampled."""
    team, d, w = [], [], []
    for e in eps:
        a, b = y[e["other"]], y[e["usual"]]
        a, b = a[~np.isnan(a)], b[~np.isnan(b)]
        if len(a) and len(b):
            team.append(e["team"])
            d.append(a.mean() - b.mean())
            w.append(len(a) * len(b) / (len(a) + len(b)))
    t = np.unique(team, return_inverse=True)[1]
    d, w = np.array(d), np.array(w)
    num, den = np.bincount(t, w * d), np.bincount(t, w)
    pick = np.random.default_rng(seed).integers(0, len(den), (boot, len(den)))
    bs = num[pick].sum(1) / den[pick].sum(1)
    return {"diff": float(num.sum() / den.sum()), "lo": float(np.quantile(bs, 0.05)), "hi": float(np.quantile(bs, 0.95)), "episodes": len(d)}


def plant(draws: int = 200) -> None:
    q = throws()
    eps, _ = episodes(q)
    out: dict = {}
    for part, size in PARTS.items():
        have = q.filter(c(f"r_{part}").is_not_nan())
        if not have.height:
            continue
        noise = S1.Noise(have, f"r_{part}")
        at = have["i"].to_numpy()
        backup = np.zeros(q.height)
        for e in eps:
            backup[e["other"]] = 1
        for label, b in (("planted", size), ("null", 0.0)):
            found, got = 0, []
            for i in range(draws):
                y = np.full(q.height, np.nan)
                y[at] = noise.draw(np.random.default_rng(8000 + i))
                r = estimate(eps, y + b * backup, boot=500, seed=i)
                found += (r["hi"] < 0) if size < 0 else (r["lo"] > 0)
                got.append(r["diff"])
            out[f"{part} {label}"] = {"found": found / draws, "mean": float(np.mean(got)), "sd": float(np.std(got))}
            print(part, label, out[f"{part} {label}"], flush=True)
    (C.OUT / "plant_h407.json").write_text(json.dumps(out, indent=1))


def open_(parts: list) -> None:
    q = throws()
    eps, bench = episodes(q)
    out: dict = {}
    for part in parts:
        y = q[f"r_{part}"].to_numpy().astype(float)
        r = estimate(eps, y)
        size = PARTS[part]
        near, far = (r["lo"], r["hi"]) if size < 0 else (r["hi"], r["lo"])  # the CEO's end, the other
        sign = np.sign(size)
        r["ceos_side"] = bool(sign * far > 0)
        r["wrong_side"] = bool(sign * near < 0)
        r["under_a_third"] = bool(sign * near < abs(size) / 3)
        r["benchings"] = estimate(bench, y)
        out[part] = r
        print(part, json.dumps(r), flush=True)
    (C.OUT / "h407.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "counts":
        counts()
    elif sys.argv[1] == "plant":
        plant(int(sys.argv[2]) if len(sys.argv) > 2 else 200)
    else:
        open_(sys.argv[2:])
