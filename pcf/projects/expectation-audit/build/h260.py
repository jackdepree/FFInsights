"""Step 4: H260 (which predictability band pays) and I873 (does a given-the-event expectation add),
on the yardstick. Pass rules and every choice: BUILD_BETS.md and its addendum.

    python h260.py expect     # walk-forward expectations and R² (build/r2.csv)
    python h260.py score      # H260's measures on the boards (build/h260.csv)
    python h260.py i873       # the given-the-event cases (build/i873.csv)
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.data.tables.store import read_part  # noqa: E402
from pcf.experts.context_live import plays as P  # noqa: E402

c = pl.col
HERE = Path(__file__).resolve().parent
WORK = get_config().data_dir / "interim" / "expectation_audit"
SEED = get_config().seed
SEASONS = list(range(2006, 2025))
TEST = range(2009, 2025)
GAMES, PRIOR_PLAYS, PRIOR_GAMES = 16, 50.0, 4.0
SITUATION = [*P.SITUATION, "shotgun", "no_huddle"]
KEY = ["game_id", "play_id"]
ID = {"rushing": "rusher_player_id", "passing": "id", "receiving": "receiver_player_id",
      "team": "posteam"}  # fmt: skip
# name, board, the plays it is scored on, outcome column, chance?
OUTCOMES = [
    *[(n, "rushing", "is_run", y, p) for n, y, p in (
        ("rush_yards", "yards", False), ("run_stuffed", "stuffed", True),
        ("run_explosive", "explosive_run", True), ("run_success", "success_y", True),
        ("run_first_down", "first_down_y", True), ("run_td", "td", True))],
    *[(n, "passing", "is_dropback", y, p) for n, y, p in (
        ("pressure", "pressure", True), ("sack", "sack_y", True), ("dropback_yards", "yards", False),
        ("pass_explosive", "explosive_pass", True), ("dropback_success", "success_y", True),
        ("dropback_first_down", "first_down_y", True), ("dropback_td", "td", True))],
    ("air_yards", "receiving", "is_attempt", "air_yards_y", False),
    ("completion", "receiving", "is_attempt", "complete_y", True),
    ("yac", "receiving", "is_catch", "yac", False),
    ("penalty", "team", "is_snap", "penalty_y", True),
    ("pass_or_run", "team", "is_scrimmage", "dropback", True),
]  # fmt: skip
# I873: name, board, plays, outcome, chance?, the before-the-snap measure, the extra inputs
GIVEN = [
    ("rush_yards_given_gap", "rushing", "is_run", "yards", False, "rush_yards", ["side", "gap"]),
    ("run_success_given_gap", "rushing", "is_run", "success_y", True, "run_success", ["side", "gap"]),
    ("completion_given_throw", "receiving", "is_attempt", "complete_y", True, "completion",
     ["air_yards", "throw_side"]),
]  # fmt: skip
SIDES = {"left": 0.0, "middle": 1.0, "right": 2.0}
GAPS = {"guard": 0.0, "tackle": 1.0, "end": 2.0}


def load_plays() -> pl.DataFrame:
    extra = ["id", "rusher_player_id", "receiver_player_id", "qb_hit", "run_location", "run_gap",
             "pass_location", "yards_after_catch"]  # fmt: skip
    cols = list(dict.fromkeys([*P.PBP_COLUMNS, *extra]))
    raw = read_part("play", "pbp", SEASONS).select(cols).collect()
    d = P.frame(raw)
    more = raw.select(
        "game_id",
        c("play_id").cast(pl.Int64),
        *ID_COLUMNS,
        "air_yards",
        "yards_after_catch",
        "qb_hit",
        side=c("run_location").replace_strict(SIDES, default=None),
        gap=c("run_gap").replace_strict(GAPS, default=None),
        throw_side=c("pass_location").replace_strict(SIDES, default=None),
    )
    xyac = read_part("play", "xyac", SEASONS).select(*KEY, "pcf_xyac").collect()
    d = d.join(more, on=KEY, how="left").join(xyac, on=KEY, how="left")
    scrimmage = c("is_run") | c("is_dropback")
    return d.with_columns(
        pressure=((c("qb_hit") == 1) | (c("sack_y") == 1)).cast(pl.Float64),
        is_catch=c("is_attempt") & (c("complete_y") == 1) & c("yards_after_catch").is_not_null(),
        is_snap=pl.lit(True),
        is_scrimmage=scrimmage,
        dropback=c("is_dropback").cast(pl.Float64),
        yac=c("yards_after_catch").cast(pl.Float64),
    )


ID_COLUMNS = ["id", "rusher_player_id", "receiver_player_id"]


def walk(d: pl.DataFrame, rows: str, y: str, chance: bool, inputs: list[str]) -> pl.DataFrame:
    """Each test season's expectation from trees fit on up to 10 earlier seasons."""
    d = d.filter(c(rows) & c(y).is_not_null())
    x = d.select(c(v).cast(pl.Float64) for v in inputs).to_numpy()
    target = d[y].to_numpy().astype(float)
    season = d["season"].to_numpy()
    out = np.full(d.height, np.nan)
    kw = {"max_iter": 200, "learning_rate": 0.08, "random_state": 0}
    for s in TEST:
        train = (season >= s - 10) & (season < s)
        test = season == s
        if chance:
            m = HistGradientBoostingClassifier(**kw).fit(x[train], target[train].astype(int))
            out[test] = m.predict_proba(x[test])[:, 1]
        else:
            m = HistGradientBoostingRegressor(**kw).fit(x[train], target[train])
            out[test] = m.predict(x[test])
    return d.select(*KEY, "season", "known_at", "posteam", *ID_COLUMNS).with_columns(
        y=pl.Series(target), exp=pl.Series(out)
    ).filter(c("exp").is_not_nan())


def r2(y: np.ndarray, p: np.ndarray) -> float:
    return float(1 - np.mean((y - p) ** 2) / np.var(y))


def both_r2(e: pl.DataFrame, board: str) -> tuple[float, float]:
    g = e.filter(c(ID[board]).is_not_null()).group_by(ID[board], "game_id").agg(
        c("y").sum(), c("exp").sum()
    )
    return r2(e["y"].to_numpy(), e["exp"].to_numpy()), r2(g["y"].to_numpy(), g["exp"].to_numpy())


def expect() -> None:
    d = load_plays()
    WORK.mkdir(parents=True, exist_ok=True)
    out = []
    jobs = [(n, b, rows, y, p, SITUATION) for n, b, rows, y, p in OUTCOMES]
    jobs += [(n, b, rows, y, p, [*SITUATION, *extra]) for n, b, rows, y, p, _, extra in GIVEN]
    for name, board, rows, y, chance, inputs in jobs:
        t = time.time()
        e = walk(d, rows, y, chance, inputs)
        e.write_parquet(WORK / f"exp_{name}.parquet")
        play, game = both_r2(e, board)
        out.append({"outcome": name, "board": board, "n": e.height, "r2_play": play, "r2_game": game})
        print(f"{name}: R² play {play:.3f}, game {game:.3f} ({time.time() - t:.0f} s)", flush=True)
    # the catch point's expectation is the table's own walk-forward pcf_xyac
    e = d.filter(c("is_catch") & c("pcf_xyac").is_not_null() & c("season").is_in(list(TEST)))
    e = e.select(*KEY, "season", "known_at", "posteam", *ID_COLUMNS, y="yac", exp="pcf_xyac")
    e.write_parquet(WORK / "exp_yac_given_catch.parquet")
    play, game = both_r2(e, "receiving")
    out.append({"outcome": "yac_given_catch", "board": "receiving", "n": e.height,
                "r2_play": play, "r2_game": game})  # fmt: skip
    print(f"yac_given_catch: R² play {play:.3f}, game {game:.3f}")
    pl.DataFrame(out).write_csv(HERE / "r2.csv")


def history(name: str, board: Y.Board, kind: str, level: str) -> pl.DataFrame:
    """The measure on every board row, from the games known by the row's moment."""
    e = pl.read_parquet(WORK / f"exp_{name}.parquet").filter(c(ID[kind]).is_not_null())
    games = (
        e.group_by(who=c(ID[kind]), game=c("game_id"))
        .agg(res=(c("y") - c("exp")).sum(), n=pl.len().cast(pl.Float64), known=c("known_at").max())
        .sort("who", "known")
        .with_columns(one=pl.lit(1.0))
        .with_columns(
            c(x).rolling_sum(GAMES, min_samples=1).over("who").alias(f"s_{x}")
            for x in ("res", "n", "one")
        )
    )
    value = (
        c("s_res") / (c("s_n") + PRIOR_PLAYS)
        if level == "play"
        else c("s_res") / (c("s_one") + PRIOR_GAMES)
    )
    games = games.select("who", "known", value.alias("x")).sort("known")
    who = "team" if kind == "team" else "gsis_id"
    rows = board.features.select(*dict.fromkeys([*board.keys, who, "as_of"]))
    games = games.with_columns(c("known").cast(rows["as_of"].dtype), c("who").cast(rows[who].dtype))
    j = rows.sort("as_of").join_asof(
        games, left_on="as_of", right_on="known", by_left=who, by_right="who", strategy="backward"
    )
    return j.select(*board.keys, c("x").fill_null(0.0).alias(f"{name}_{level}"))


def boards() -> dict:
    cache: dict = {}

    def get(kind: str) -> Y.Board:
        if kind not in cache:
            cache[kind] = Y.load_board(kind, "next")
        return cache[kind]

    return get


def score() -> None:
    get = boards()
    played = Y.played_rows()
    out = []
    for name, kind, *_ in OUTCOMES:
        for level in ("play", "game"):
            t = time.time()
            board = get(kind)
            frame = history(name, board, kind, level)
            res = Y.score_input(
                board,
                frame,
                f"{name}_{level}",
                beside=("elo",) if kind == "team" else ("participation",),
                copies=19,
                seed=SEED,
                played=None if kind == "team" else played,
            )
            row = {"outcome": name, "board": kind, "level": level} | {
                k: res.get(k) for k in ("alone", "alone_lo", "alone_hi", "copies_max", "counts", "verdict")
            }
            out.append(row)
            print(row, f"({time.time() - t:.0f} s)", flush=True)
            pl.DataFrame(out).write_csv(HERE / "h260.csv")


def shuffled(feats: pl.DataFrame, col: str, seed: int) -> pl.DataFrame:
    return feats.with_columns(c(col).shuffle(seed=seed).over("step"))


def i873() -> None:
    get = boards()
    cases = [(n, b, before) for n, b, _, _, _, before, _ in GIVEN]
    cases.append(("yac_given_catch", "receiving", "yac"))
    out = []
    for name, kind, before in cases:
        for level in ("play", "game"):
            t = time.time()
            board = get(kind)
            a = history(before, board, kind, level)
            b = history(name, board, kind, level)
            col_a, col_b = f"{before}_{level}", f"{name}_{level}"
            feats = board.features.join(a, on=board.keys, how="left").join(b, on=board.keys, how="left")
            added = ("participation",)
            base = board.forecast(added, extra=[col_a], feats=feats)
            new = board.forecast(added, extra=[col_a, col_b], feats=feats)
            g = Y.gain(new, base, board.keys, seed=SEED)
            copies = [
                Y.gain(
                    board.forecast(added, extra=[col_a, col_b], feats=shuffled(feats, col_b, SEED + i)),
                    base,
                    board.keys,
                    seed=SEED,
                ).share
                for i in range(19)
            ]
            row = {"case": name, "level": level, "gain": g.share, "lo": g.lo, "hi": g.hi,
                   "copies_max": max(copies), "counts": bool(g.lo > 0 and g.share > max(copies))}  # fmt: skip
            out.append(row)
            print(row, f"({time.time() - t:.0f} s)", flush=True)
            pl.DataFrame(out).write_csv(HERE / "i873.csv")


if __name__ == "__main__":
    {"expect": expect, "score": score, "i873": i873}[sys.argv[1]]()
