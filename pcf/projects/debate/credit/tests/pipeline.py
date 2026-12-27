# ruff: noqa: E501
"""WAR version 5's pipeline with the offense touches counted differently (TESTS_RULES.md). Builds
every variant's weekly units and player values into the scratch folder, and checks that the v5 copy
reproduces the saved run. Run from pcf/:  python projects/debate/credit/tests/pipeline.py OUT"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import priors as PR
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war import run as X
from pcf.experts.war import seat as SEAT
from pcf.experts.war import sizing as S

c = pl.col
SHIPPED = "d846b05cdf274a33af1d2236ceb404b1"
FEATS = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", "qb"]
SKILL = ("RB", "WR", "TE")
# name: (a back's target weight or None, the passer's weight on a back's target, on a WR/TE target, on a receiver's target weight, WR/TE runs counted)
VARIANTS = {
    "v5": dict(rb=None, qb_rb=1.0, qb_rec=1.0, rec=1.0, rec_runs=False),
    "A": dict(rb=0.5, qb_rb=0.5, qb_rec=1.0, rec=1.0, rec_runs=False),
    "B": dict(rb=0.5, qb_rb=0.5, qb_rec=0.5, rec=0.5, rec_runs=False),
    "Awhole": dict(rb=1.0, qb_rb=1.0, qb_rec=1.0, rec=1.0, rec_runs=False),
    "Aruns": dict(rb=0.5, qb_rb=0.5, qb_rec=1.0, rec=1.0, rec_runs=True),
}
KEYS = ["season", "week", "game_id", "play_id", "epa"]


def involvements(plays: pl.DataFrame, m: pl.DataFrame, v: dict) -> pl.DataFrame:
    """(grp, pid, season, week, game_id, play_id, epa, w): the variant's counted touches."""
    groups = m.filter(c("side") == "o").select("pid", "season", "grp")
    db = c("qb_dropback").fill_null(0) == 1
    d = plays.filter(db).join(
        groups.rename({"pid": "receiver_player_id", "grp": "rgrp"}),
        on=["receiver_player_id", "season"],
        how="left",
        maintain_order="left",
    )
    qbw = pl.when(c("rgrp") == "RB").then(v["qb_rb"]).when(c("rgrp").is_in(["WR", "TE"])).then(v["qb_rec"]).otherwise(1.0)
    parts = [d.select(*KEYS, pid="passer_player_id", w=qbw.cast(pl.Float64), grp=pl.lit("QB"))]
    runs = plays.filter(~db)
    parts.append(runs.select(*KEYS, pid="rusher_player_id", w=pl.lit(1.0), grp=pl.lit("RB")))
    for g in ("WR", "TE"):
        parts.append(d.select(*KEYS, pid="receiver_player_id", w=pl.lit(float(v["rec"])), grp=pl.lit(g)))
    if v["rb"] is not None:
        parts.append(d.filter(c("rgrp") == "RB").select(*KEYS, pid="receiver_player_id", w=pl.lit(float(v["rb"])), grp=pl.lit("RB")))
    if v["rec_runs"]:
        for g in ("WR", "TE"):
            parts.append(runs.select(*KEYS, pid="rusher_player_id", w=pl.lit(1.0), grp=pl.lit(g)))
    return pl.concat([p.drop_nulls("pid") for p in parts])


def by_player(inv: pl.DataFrame, extra: tuple[str, ...] = ()) -> pl.DataFrame:
    return inv.group_by("pid", "season", "grp", *extra).agg(
        k=pl.len(), kw=c("w").sum(), e=(c("epa") * c("w")).sum() / c("w").sum()
    )


def touch(inv: pl.DataFrame, m: pl.DataFrame) -> pl.DataFrame:
    """war's `ratings.touch` with weights: replacement and mean weighted, the floor on raw touches."""
    x = by_player(inv).join(m.filter(c("side") == "o"), on=["pid", "season", "grp"])
    repl = x.filter(c("k") >= R.FLOOR).group_by("season", "grp").agg(repl=c("e").quantile(R.REPL_Q))
    x = x.join(repl, on=["season", "grp"]).with_columns(rate=(c("e") - c("repl")) * c("kw") / c("n"))
    return x.select(*R.KEYS, "rate")


def in_season_gate(f, m, weights, gate, k, inv) -> pl.DataFrame:
    """war's `priors.in_season`, the gate half, on weighted touches."""
    weeks = sorted(f.plays["week"].unique().to_list())
    k = k.select("season", "grp", K="k")
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    rows = weights.join(pos, on=["pid", "season"], how="left")
    cum = pl.concat([by_player(inv.filter(c("week") < w)).with_columns(week=pl.lit(w, pl.Int32)) for w in weeks])
    repl = (
        by_player(inv).filter(c("k") >= R.FLOOR).group_by("season", "grp")
        .agg(repl=c("e").quantile(R.REPL_Q)).with_columns(season=c("season") + 1)
    )
    mu = (
        touch(inv, m).join(m, on=R.KEYS).group_by("season", "grp").agg(mu=c("rate").mean())
        .with_columns(season=c("season") + 1)
    )
    x = rows.filter(c("side") == "o").join(cum, on=["pid", "season", "grp", "week"], how="inner")
    x = x.join(repl, on=["season", "grp"]).join(mu, on=["season", "grp"])
    n = pl.when(c("cumk") > 0).then(c("cumk"))
    x = x.with_columns(std=(c("e") - c("repl")) * c("kw") / n - c("mu")).join(k, on=["season", "grp"], how="left")
    x = x.filter(c("std").is_not_null() & c("K").is_not_null())
    last = gate.select("pid", "side", season=c("season") + 1, g="g")
    x = x.join(last, on=["pid", "season", "side"], how="left").with_columns(c("g").fill_null(0))
    a = c("k") / (c("k") + c("K"))
    upd = x.select("pid", "game_id", "side", u=a * c("std") + (1 - a) * c("g"))
    base = rows.join(last, on=["pid", "season", "side"], how="left").select("pid", "game_id", "side", g=c("g").fill_null(0))
    return base.join(upd, on=["pid", "game_id", "side"], how="left").select("pid", "game_id", "side", g=pl.coalesce("u", "g"))


def walk(units: pl.DataFrame) -> pl.DataFrame:
    """The shipped weekly forecast (`run.ranges`'s mean): both sides, earlier seasons only."""
    out = []
    for s in X.WALK:
        tr, te = units.filter(c("season") < s), units.filter(c("season") == s)
        b = np.linalg.lstsq(T._design(tr, FEATS, True), tr["uvg"].to_numpy(), rcond=None)[0]
        out.append(te.with_columns(mean=pl.Series(T._design(te, FEATS, True) @ b)))
    return pl.concat(out)


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    f = D.frames(note=lambda t: print(t, flush=True))
    on = R.on_field(f)
    m = R.meta(on)
    field_plays = R.with_field(f.plays, on)
    pm = pl.concat(
        [R.season_fits(field_plays, on, m, D.SEASONS, R.ONE_SEASON, 1), R.season_fits(field_plays, on, m, D.SEASONS, R.POOLED, 3)],
        how="vertical_relaxed",
    )
    print("plus-minus done", flush=True)
    V = R.voe(f.voe, m)
    H = R.hits(f.plays, on, D.SEASONS)
    all_units = P.unit_games(f.plays)
    played = P.played_from_snaps(f)
    rows = P.lineup(f, all_units)
    W = P.weigh(rows, played, all_units)
    seats = SEAT.seats(X.ALL[0], X.ALL[-1])
    halves = R.halves(field_plays, on, m, D.SEASONS[:-1])
    halves_other = halves.filter(~c("grp").is_in(list(R.TOUCH)))
    voe_raw = R.voe(f.voe, m, raw=True)
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    # the hits half of the in-season update, unchanged by any variant
    G0 = R.centre(R.gate_raw(f.plays, on, m, D.SEASONS), "rate").select(*R.KEYS, g="rate")
    K0 = R.k_table(halves, D.SEASONS)
    gu_pkg, hu = PR.in_season(f, on, m, W, G0, H, K0)
    plays_small = f.plays.select("game_id", "play_id", "season", "week", "posteam", "epa", "qb_dropback", "passer_player_id", "receiver_player_id", "rusher_player_id")
    plays_small.write_parquet(out / "plays.parquet")
    m.write_parquet(out / "meta.parquet")
    H.write_parquet(out / "hits.parquet")

    for name, v in VARIANTS.items():
        inv = involvements(f.plays, m, v)
        inv_field = inv.join(on.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
        parts = [touch(inv_field, m), pm]
        raw = pl.concat(parts, how="vertical_relaxed").filter(c("season").is_in(list(D.SEASONS))).join(m, on=R.KEYS)
        G = R.centre(raw, "rate").select(*R.KEYS, g="rate")
        h = by_player(inv_field.filter(c("season").is_in(list(D.SEASONS[:-1]))).with_columns(half=(c("week") % 2).cast(pl.Int32)), ("half",))
        h = h.join(m.filter(c("side") == "o").select("pid", "season", "grp"), on=["pid", "season", "grp"], how="semi")
        h = h.select("grp", "pid", "season", "half", n=c("k").cast(pl.Int64), v="e").filter(c("n") >= 30)
        K = R.k_table(pl.concat([h.select(halves_other.columns), halves_other], how="vertical_relaxed"), D.SEASONS)
        gu = in_season_gate(f, m, W, G, K, inv)
        units = all_units
        units = P.add(units, P.project(W, V, "v", "Pv"))
        units = P.add(units, P.project(W, G, "g", "Pg"))
        units = P.add(units, P.project(W, H, "x", "P820"))
        units = units.filter(c("season").is_in(list(X.ALL)) & c("uv0").is_not_null())
        units = P.add(units, P.project(W, gu, "g", "Pgu", by_row=True))
        units = SEAT.add(units, seats)
        units.write_parquet(out / f"train_{name}.parquet")
        walk(units).write_parquet(out / f"units_{name}.parquet")

        # player values (forward value), as war's board sizes them
        old = R.involvements
        R.involvements = lambda _plays, inv=inv: inv
        ratings = B.ratings_table(f, on, m, raw, voe_raw, K)
        R.involvements = old
        su = S.unit_columns(units, W, G, pos)
        sized, mults = X.size_board(X.Report(), su, ratings, H)
        sized.select("pid", "season", "side", "grp", "n", "rate", "repl", "vol", "forward_points").join(
            G, on=R.KEYS, how="left"
        ).write_parquet(out / f"values_{name}.parquet")
        mults.write_parquet(out / f"mults_{name}.parquet")
        print(f"variant {name} built", flush=True)

    reproduce(out)


def reproduce(out: Path) -> None:
    root = get_config().zone("outputs") / "war" / SHIPPED
    u = pl.read_parquet(root / "units.parquet")
    mine = pl.read_parquet(out / "units_v5.parquet")
    j = u.join(mine, on=["game_id", "team", "side"], suffix="_me")
    print(f"\nreproduction: saved unit rows {u.height}, mine {mine.height}, matched {j.height}")
    for col in ("Pv", "Pg", "P820", "Pgu", "qb", "mean"):
        print(f"  {col}: largest difference {float((j[col] - j[f'{col}_me']).abs().max()):.2e}")
    h = pl.read_parquet(root / "history.parquet")
    v = pl.read_parquet(out / "values_v5.parquet")
    j = h.join(v, left_on=["gsis_id", "season", "side"], right_on=["pid", "season", "side"], suffix="_me")
    both = j.drop_nulls(["forward_points", "forward_points_me"])
    print(f"  history rows {h.height}, matched {j.height}; forward_points compared {both.height}: largest difference "
          f"{float((both['forward_points'] - both['forward_points_me']).abs().max()):.2e}; null in one only "
          f"{j.filter(c('forward_points').is_null() != c('forward_points_me').is_null()).height}")
    print(f"  rate: largest difference {float((j['rate'] - j['rate_me']).abs().max()):.2e}")


if __name__ == "__main__":
    seal()
    main(Path(sys.argv[1]))
