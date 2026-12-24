"""Round three's last rung: a team's players add up to the team (I1090, decision 0113).

The shipped next-game forecast (rung 2's Saturday form) sizes each player alone. Two columns beside
it share the team's forecast out:

- `c_pie`, the carry pie: the team's forecast carries, split by each player's shipped carries over
  the team-game's sum of shipped carries x chance of a snap (those likely to play);
- `t_pos`, the position-mix pie: the team's forecast targets, split first by how much the team threw
  to each position over its last 8 weeks, then within the position by shipped targets x chance.

The rung is, per position and target, a least-squares line on the rung-1 product (`raw`), `nohist`
and one column, fit on games played from 2017 (the columns are built from the shipped forecast,
which doesn't exist in 2016) to the season before. The first season, 2017, has nothing before it:
its forecasts are fit on itself and only tell the ranges how far off the rung is.

Both the saved history (`run.save_history`) and the live adapter make their rows with
`next_rows`, so the two agree.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import ranges as N

c = pl.col
ALL = ("team", "game_id")
ROOM = ("team", "game_id", "pos")
TRAIN_FROM = 2017  # the first season the shipped forecast (and so the pies) exists
PULL_FROM = 2016  # the shipped forecast's own first season: the raw product is as it was
CHANCE = 0.5  # participation's chance of a snap where it has none (the pilot's)
MIX_WEEKS = 8

SHIPPED = {"targets": ("t_pos",), "carries": ("c_pie",)}
PLAIN = {"targets": ("t_pie",), "carries": ("c_pie",)}  # I1079: the simpler side in a tie
RANK = {"targets": ("t_top", "t_sec"), "carries": ("c_top", "c_sec")}  # I1091
NONE: dict[str, tuple[str, ...]] = {"targets": (), "carries": ()}


def beside(*sets: Mapping[str, Sequence[str]]) -> dict[str, tuple[str, ...]]:
    """Several column sets as one."""
    return {y: tuple(x for s in sets for x in s[y]) for y in ("targets", "carries")}


FINAL = beside(SHIPPED, RANK)  # what ships: both passed their tests (decision 0113)


def position_mix(past: pl.DataFrame, weeks: Sequence[int]) -> pl.DataFrame:
    """Per week index `gw` and team: the share of its targets that went to each position in the
    `MIX_WEEKS` weeks before. `past`: player-games (team, pos, gw, played, targets)."""
    played = past.filter(c("played")).select("team", "pos", "gw", "targets")
    out = []
    for w in weeks:
        recent = played.filter((c("gw") >= w - MIX_WEEKS) & (c("gw") < w))
        team = recent.group_by("team").agg(total=c("targets").sum())
        part = recent.group_by("team", "pos").agg(tp=c("targets").sum()).join(team, on="team")
        out.append(part.select("team", "pos", mix=c("tp") / c("total").clip(1), gw=pl.lit(w)))
    return pl.concat(out).with_columns(c("gw").cast(pl.Int64))


def columns(past: pl.DataFrame, rows: pl.DataFrame) -> pl.DataFrame:
    """Every column of the three sets for `rows`, keyed gsis_id, game_id.

    `rows`, one per rostered player-game, every teammate of a team-game present: gsis_id, game_id,
    team, pos, gw, p_snap, p_active, t_sh_r8, c_sh_r8, `shipped_targets`, `shipped_carries` (given
    he plays) and `team_targets_fc`, `team_carries_fc` (the team's Saturday forecast). `past` as in
    `position_mix`: only weeks before a row's own are read for it."""
    mix = position_mix(past, rows["gw"].unique().sort().to_list())
    p = c("p_snap").fill_null(CHANCE)
    active = c("p_active").fill_null(1.0)
    rb = (c("pos") == "RB").cast(pl.Float64)
    r = (
        rows.sort("gw", "game_id", "gsis_id")  # ordinal ranks break ties by row order
        .join(mix, on=["gw", "team", "pos"], how="left", maintain_order="left")
        .with_columns(mix=c("mix").fill_null(0.0), sh_t=c("shipped_targets") * p)
        .with_columns(
            pos_all=c("sh_t").sum().over(ROOM),
            t_all=c("sh_t").sum().over(ALL),
            c_all=(c("shipped_carries") * p).sum().over(ALL),
            rt=(c("t_sh_r8").fill_null(0.0) * active).rank("ordinal", descending=True).over(ROOM),
            rc=(c("c_sh_r8").fill_null(0.0) * rb).rank("ordinal", descending=True).over(ALL),
        )
        .with_columns(w=c("mix") * c("sh_t") / c("pos_all").clip(1e-9))
        .with_columns(w_all=c("w").sum().over(ALL))
    )
    ft, fc = c("team_targets_fc"), c("team_carries_fc")
    return r.select(
        *B.KEYS,
        c_pie=c("shipped_carries") / c("c_all").clip(1) * fc,
        t_pos=c("w") / c("w_all").clip(1e-9) * ft,
        t_pie=c("shipped_targets") / c("t_all").clip(1) * ft,
        t_top=(c("rt") == 1).cast(pl.Float64) * ft,
        t_sec=(c("rt") == 2).cast(pl.Float64) * ft,
        c_top=(c("rc") == 1).cast(pl.Float64) * fc * rb,
        c_sec=(c("rc") == 2).cast(pl.Float64) * fc * rb,
    )


def shipped(d: pl.DataFrame, seasons: Sequence[int]) -> tuple[pl.DataFrame, dict]:
    """The shipped forecast (rung 2's Saturday form, given he plays) of every season in `seasons`,
    and its recency picks, each from the walk's earlier seasons."""
    return B.pick_alpha(d, 1, team="_sat", walk=seasons, test=seasons)


def with_columns(
    d: pl.DataFrame, past: pl.DataFrame, seasons: Sequence[int]
) -> tuple[pl.DataFrame, pl.DataFrame, dict]:
    """`d` (the build's rows with `team_*_sat`) from `TRAIN_FROM`, with the columns of the three
    sets; also the shipped forecasts and picks over `seasons`."""
    base, picks = shipped(d, seasons)
    rows = d.filter(c("season").is_in(list(seasons))).join(
        base.select(*B.KEYS, shipped_targets="targets_pred", shipped_carries="carries_pred"),
        on=B.KEYS,
        how="left",
    )
    rows = rows.with_columns(team_targets_fc="team_targets_sat", team_carries_fc="team_carries_sat")
    cols = columns(past, rows)
    return d.join(cols, on=B.KEYS, how="left", maintain_order="left"), base, picks


def check_inputs(train: pl.DataFrame, feats: Sequence[str]) -> None:
    """Refuses a training set with an empty input: a line fit on it would read a hole as a value."""
    for f in feats:
        x = train[f].cast(pl.Float64)
        bad = int((x.is_null() | x.is_nan()).sum())
        if bad:
            seasons = sorted(
                train.filter(c(f).is_null() | c(f).cast(pl.Float64).is_nan())["season"].unique()
            )
            raise ValueError(f"{bad} training rows have no {f} (seasons {seasons})")


def walk(
    d: pl.DataFrame,
    picks: Mapping[int, Mapping[str, float]],
    cols: Mapping[str, Sequence[str]],
    test: Sequence[int],
) -> pl.DataFrame:
    """The rung's forecasts given he plays (`targets_pred`, `carries_pred`, `opps_pred`) of every
    row of the `test` seasons, each fit on games played from `TRAIN_FROM` to the season before
    (`TRAIN_FROM` itself: on its own games, for the ranges only). `cols` are each target's extra
    columns (`SHIPPED`, `PLAIN`, ...)."""
    out = None
    for y in ("targets", "carries"):
        parts = []
        feats = ["raw", "nohist", *cols[y]]
        for s in test:
            prep = B.prep_pull(picks[s][y])
            part = prep(d.filter(c("season").is_between(PULL_FROM, s)), s)
            part = part.with_columns(raw=B.rung_raw(1, "_sat")[y])
            train = part.filter(
                c("played") & (c("season") >= TRAIN_FROM) & (c("season") < max(s, TRAIN_FROM + 1))
            )
            now = part.filter(c("season") == s)
            check_inputs(train, feats)
            for pos in ("RB", "WR", "TE"):
                tr, te = train.filter(c("pos") == pos), now.filter(c("pos") == pos)
                if te.is_empty():
                    continue
                if tr.is_empty():
                    raise ValueError(f"no {pos} games to fit {s}'s {y} on")
                b = M.ols(tr.select(feats).to_numpy().astype(float), tr[y].to_numpy().astype(float))
                x = te.select(feats).to_numpy().astype(float)
                pred = np.clip(M.predict(b, x), 0.0, None)
                parts.append(te.select(*B.KEYS).with_columns(pl.Series(f"{y}_pred", pred)))
        got = pl.concat(parts)
        out = got if out is None else out.join(got, on=B.KEYS)
    return out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def known_rows(d: pl.DataFrame, who: pl.DataFrame) -> pl.DataFrame:
    """What the ranges read of each row: outcomes (training seasons), the chance he plays and his
    draft number."""
    return d.select(
        *B.KEYS,
        "season",
        "pos",
        "played",
        "years_exp",
        "targets",
        "carries",
        "opps",
        p_use=c("p_snap").fill_null(c("p_si")),
    ).join(who, on="gsis_id", how="left")


def next_rows(
    d: pl.DataFrame,
    preds: pl.DataFrame,
    who: pl.DataFrame,
    test: Sequence[int],
    due: pl.DataFrame | None = None,
) -> dict[str, pl.DataFrame]:
    """Per target, the rows of the `test` seasons (or of the `due` games only) with `mean`,
    `q10`-`q90`, `mean_if`, ... (`ranges.forecast`): the ranges of each season learn the rung's
    misses in the seasons before. `preds`: `walk` over every season from `TRAIN_FROM`."""
    known = known_rows(d, who)
    j = preds.join(known, on=B.KEYS)
    out = {}
    for target in ("targets", "carries", "opps"):
        parts = []
        for s in test:
            now = j.filter(c("season") == s)
            if due is not None:
                now = now.join(due.select("game_id"), on="game_id", how="semi")
            parts.append(N.forecast(target, j.filter(c("season") < s), now))
        out[target] = pl.concat(parts)
    return out


def next_forecast(
    d: pl.DataFrame,
    past: pl.DataFrame,
    who: pl.DataFrame,
    seasons: Sequence[int],
    test: Sequence[int],
    due: pl.DataFrame | None = None,
) -> dict[str, pl.DataFrame]:
    """The shipped next-game forecast from the build's rows: the columns, the rung and its ranges.
    `seasons`: every season walked, from `TRAIN_FROM`, the `test` seasons among them."""
    with_pies, _, picks = with_columns(d, past, seasons)
    preds = walk(with_pies, picks, FINAL, seasons)
    return next_rows(d, preds, who, test, due=due)


__all__ = [
    "FINAL", "NONE", "PLAIN", "RANK", "SHIPPED", "TRAIN_FROM", "beside", "check_inputs", "columns",
    "known_rows", "next_forecast", "next_rows", "position_mix", "shipped", "walk", "with_columns",
]  # fmt: skip
