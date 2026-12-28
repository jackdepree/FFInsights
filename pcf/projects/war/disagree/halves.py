# ruff: noqa: E501
"""I1594 and I1595: WAR's and VOE's ratings on odd and on even weeks only (for luck), and each
player-season's success rate on his plays (I1595's judge).

    python projects/war/disagree/halves.py <out_dir>

Writes `halves.parquet` (pid, season, side, half, w, v, n) and `judge.parquet` (pid, season, side,
success, k).
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import polars as pl
import switches as S

from pcf.core.seal import seal
from pcf.experts.voe import data as VD
from pcf.experts.voe import values as V
from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
KEY = ["pid", "season", "side"]
DEF_JOBS = ("rush", "cover", "run_d")


def war_defense(plays, on, m, frame_plays) -> pl.DataFrame:
    fits = pl.concat(
        [
            R.season_fits(plays, on, m, S.SEASONS, ["DL"], 1),
            R.season_fits(plays, on, m, S.SEASONS, ["LB", "DB"], 3),
        ]
    )
    md = m.filter((c("side") == "d") & c("grp").is_in(["DL", "LB", "DB"]))
    t = B.replacement(fits.join(md.select(*KEY, "grp", "n"), on=KEY))
    H = R.hits(frame_plays, on, D.SEASONS)
    x = md.join(H.select(*KEY, rate="x"), on=KEY)
    x = B.replacement(x.filter(c("grp").is_in(list(R.RUSHERS))))
    mults = pl.read_parquet(S.get_config().zone("outputs") / "war" / S.WAR_RUN / "multipliers.parquet")
    mh = mults.filter(c("term") == "hits").select(season=c("through").cast(pl.Int32), mh="m")
    hit = x.select("pid", "season", over=c("rate") - c("repl")).join(mh, on="season")
    hit = hit.select("pid", "season", hit=c("over") * c("mh"))
    t = t.join(hit, on=["pid", "season"], how="left")
    return t.select(*KEY, w=c("rate") - c("repl") + c("hit").fill_null(0), n="n")


def voe_defense(p: pl.DataFrame, on_field: pl.DataFrame, ppu: dict, half: int | None) -> pl.DataFrame:
    """VOE's three defensive jobs, recounted from one half's plays: value a play on the field."""
    q = p if half is None else p.filter(c("week") % 2 == half)
    on = V.on_with_plays(q, on_field)
    info = V.player_info(on)
    raw = V.job_tables(q, on, info, near=False, by_group=True)
    parts = []
    for job in DEF_JOBS:
        t = raw[job].join(ppu[job], on="season", how="left")
        parts.append(t.select("gsis_id", "season", tot=-c("pts") * c("x") / (c("n") + V.K[job]) * c("n")))
    x = pl.concat(parts).group_by("gsis_id", "season").agg(c("tot").sum())
    return x.select(pid="gsis_id", season=c("season").cast(pl.Int32), tot="tot")


def success(f: D.Frames, on: pl.DataFrame, m: pl.DataFrame, o: pl.DataFrame) -> pl.DataFrame:
    """Success is a play with EPA above zero. Skill players: their own dropbacks, runs and targets
    (WAR's touches: a quarterback's runs included). Defenders: the offense's failure while on."""
    q = o.with_columns(s=(c("epa") > 0).cast(pl.Float64))
    mine = pl.concat(
        [q.select("game_id", "play_id", "season", "s", pid=who).drop_nulls("pid") for who in ("passer_player_id", "receiver_player_id", "rusher_player_id")]
    ).unique(["game_id", "play_id", "pid"])
    off = mine.group_by("pid", "season").agg(success=c("s").mean(), k=pl.len()).with_columns(side=pl.lit("o"))
    d = on.filter(c("side") == "d").with_columns(c("play_id").cast(pl.Int64))
    d = d.join(q.select("game_id", "play_id", "s"), on=["game_id", "play_id"])
    d = d.group_by("pid", "season").agg(success=1 - c("s").mean(), k=pl.len()).with_columns(side=pl.lit("d"))
    cols = ["pid", "season", "side", "success", "k"]
    return pl.concat([off.select(cols), d.select(cols)])


def main(folder: Path) -> None:
    seal()
    f = D.frames()
    on = R.on_field(f)
    o = S.outcomes()
    cache = VD.load()
    full = cache["plays"].filter(c("season").is_between(2010, 2024))
    # only the defensive jobs are read; the offense columns its other jobs ask for are blanks here
    ppu = V.points_per_unit(full.with_columns(cpoe=pl.lit(0.0), yacoe=pl.lit(0.0)))
    p = full.filter(c("season") >= 2016).join(o.select("game_id", "play_id", "resid", "sresid"), on=["game_id", "play_id"], how="left")
    weeks = f.plays.select("game_id", "week").unique()

    judge = success(f, on, R.meta(on), o)
    judge.write_parquet(folder / "judge.parquet")

    mine = voe_defense(p, cache["on_field"], ppu, None)
    pub = f.voe.filter(c("job").is_in(DEF_JOBS)).group_by(pid=c("gsis_id"), season=c("season").cast(pl.Int32)).agg(pub=(c("points") * c("chances")).sum())
    d = pub.join(mine, on=["pid", "season"])
    print(f"VOE defense recounted on all weeks: {d.height} rows, largest gap {(d['pub'] - d['tot']).abs().max():.2e}, r {d.select(pl.corr('pub', 'tot'))[0, 0]:.6f}", flush=True)

    out = []
    for half in (0, 1):
        games = weeks.filter(c("week") % 2 == half).select("game_id")
        hp = f.plays.join(games, on="game_id", how="semi")
        h_on = on.join(games, on="game_id", how="semi")
        hf = replace(f, plays=hp)
        m = R.meta(h_on)
        ho = o.join(games, on="game_id", how="semi")
        field = R.with_field(hf.plays, h_on)
        plays = field.with_columns(c("play_id").cast(pl.Int64))

        rows = S.credit_rows(ho, m, field.with_columns(c("play_id").cast(pl.Int64)))
        players = m.filter((c("side") == "o") & c("grp").is_in(list(R.TOUCH))).select("pid", "season", "side", "grp", "team", "n")
        off = S.offense(rows, m.with_columns(), players).select(*KEY, w="c000", v="c127", n="n")

        dw = war_defense(plays, h_on, m, hp)
        dv = voe_defense(p, cache["on_field"], ppu, half)
        dfn = dw.join(dv, on=["pid", "season"], how="left").with_columns(v=c("tot").fill_null(0) / c("n"))
        both = pl.concat([off, dfn.select(*KEY, "w", "v", "n")], how="vertical_relaxed")
        out.append(both.with_columns(half=pl.lit(half)))
        print("half", half, both.height, flush=True)
    pl.concat(out).write_parquet(folder / "halves.parquet")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
