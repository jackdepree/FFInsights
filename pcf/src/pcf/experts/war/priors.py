# ruff: noqa: E501
"""war's priors for what last season's rating can't say: players with no history (I828), contracts
(I823) and this season's live stats (I826). Every one is fit or read from before the game."""

from __future__ import annotations

import polars as pl

from pcf.experts.war import ratings as R
from pcf.experts.war.data import Frames

c = pl.col


def round_bucket(round_: pl.Expr) -> pl.Expr:
    return (
        pl.when(round_.is_null())
        .then(pl.lit("undrafted"))
        .when(round_ <= 3)
        .then(round_.cast(pl.String))
        .otherwise(pl.lit("4-7"))
    )


def rookie_prior(f: Frames, rates: pl.DataFrame, m: pl.DataFrame, seasons) -> pl.DataFrame:
    """(pid, season, side, g): for each rated season s - 1, the rate a player with none should
    get in s: the mean first-season rate of earlier seasons' players in his group and draft round.
    Keyed like a rating of season s - 1 so `project` reads it for s."""
    first = m.group_by("pid").agg(first=c("season").min())
    draft = f.draft.select(pid="gsis_id", draft_season="season", round="round").unique("pid")
    x = (
        m.join(first, on="pid")
        .join(draft, on="pid", how="left")
        .with_columns(bucket=round_bucket(c("round")))
    )
    rookie = (
        (c("season") == c("first"))
        & (c("season") > m["season"].min())
        & (c("draft_season").is_null() | (c("draft_season") == c("season")))
    )
    hist = x.filter(rookie).join(rates, on=R.KEYS).select("season", "grp", "side", "bucket", "g")
    out = []
    for s in seasons:
        past = hist.filter(c("season") < s)
        if past.height == 0:
            continue
        cell = past.group_by("grp", "side", "bucket").agg(prior=c("g").mean())
        # everyone on the season's rosters with no rating for s - 1
        ros = f.roster.filter(c("season") == s).select(pid="gsis_id").unique()
        had = rates.filter(c("season") == s - 1).select("pid", "side")
        pos = f.positions.filter(c("season") == s).select(
            pid="gsis_id", grp=pl.coalesce("grp", "grp_any")
        )
        new = ros.join(pos, on="pid").with_columns(
            side=pl.when(c("grp").is_in(["DL", "LB", "DB"]))
            .then(pl.lit("d"))
            .otherwise(pl.lit("o"))
        )
        new = (
            new.join(had, on=["pid", "side"], how="anti")
            .join(draft, on="pid", how="left")
            .with_columns(bucket=round_bucket(c("round")))
        )
        got = new.join(cell, on=["grp", "side", "bucket"], how="inner")
        out.append(got.select("pid", "side", season=pl.lit(s - 1, pl.Int32), g="prior"))
    return pl.concat(out)


def contract_prior(f: Frames, seasons) -> pl.DataFrame:
    """(pid, season, side, x) keyed to the season before the forecast: the percentile (less 0.5),
    within group and signing year, of the yearly value of his latest contract signed by then."""
    pos = f.positions.select(pid="gsis_id", grp=pl.coalesce("grp", "grp_any")).unique("pid")
    k = (
        f.contracts.rename({"gsis_id": "pid"})
        .join(pos, on="pid")
        .with_columns(c("season").cast(pl.Int32))
    )
    k = k.with_columns(
        pct=(c("apy").rank("average").over("season", "grp") / pl.len().over("season", "grp")) - 0.5
    )
    out = []
    for s in seasons:
        last = (
            k.filter(c("season") <= s - 1)
            .sort("season", "apy")
            .unique("pid", keep="last", maintain_order=True)
        )
        side = pl.when(c("grp").is_in(["DL", "LB", "DB"])).then(pl.lit("d")).otherwise(pl.lit("o"))
        out.append(last.select("pid", side=side, season=pl.lit(s - 1, pl.Int32), x="pct"))
    return pl.concat(out)


def in_season(
    f: Frames,
    on: pl.DataFrame,
    m: pl.DataFrame,
    weights: pl.DataFrame,
    gate: pl.DataFrame,
    hits: pl.DataFrame,
    k: pl.DataFrame,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """I826: each lineup row's rate as his season to date blended with last season's, weighted
    n / (n + K). Only live stats: EPA a touch (QB, RB, WR, TE), hits or sacks (DL, LB; a defensive
    snap counts as a dropback's share of a pass snap). Returns (gate rows, hit rows), keyed
    (pid, game_id, side)."""
    weeks = sorted(f.plays["week"].unique().to_list())
    k = k.select("season", "grp", K="k")
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    rows = weights.join(pos, on=["pid", "season"], how="left")
    # ---- touches to date
    inv = R.involvements(f.plays)
    cum = []
    for w in weeks:
        cum.append(
            inv.filter(c("week") < w)
            .group_by("pid", "season", "grp")
            .agg(k=pl.len(), e=c("epa").mean())
            .with_columns(week=pl.lit(w, pl.Int32))
        )
    cum = pl.concat(cum)
    repl = (
        inv.group_by("pid", "season", "grp")
        .agg(k=pl.len(), e=c("epa").mean())
        .filter(c("k") >= R.FLOOR)
    )
    repl = (
        repl.group_by("season", "grp")
        .agg(repl=c("e").quantile(R.REPL_Q))
        .with_columns(season=c("season") + 1)
    )
    raw_last = R.touch(f.plays, m).join(m, on=R.KEYS)
    mu = (
        raw_last.group_by("season", "grp")
        .agg(mu=c("rate").mean())
        .with_columns(season=c("season") + 1)
    )
    x = rows.filter(c("side") == "o").join(cum, on=["pid", "season", "grp", "week"], how="inner")
    x = x.join(repl, on=["season", "grp"]).join(mu, on=["season", "grp"])
    n = pl.when(c("cumk") > 0).then(c("cumk"))  # his snaps to date
    x = x.with_columns(std=(c("e") - c("repl")) * c("k") / n - c("mu")).join(
        k, on=["season", "grp"], how="left"
    )
    x = x.filter(c("std").is_not_null() & c("K").is_not_null())
    last = gate.select("pid", "side", season=c("season") + 1, g="g")
    x = x.join(last, on=["pid", "season", "side"], how="left").with_columns(c("g").fill_null(0))
    a = c("k") / (c("k") + c("K"))
    upd = x.select("pid", "game_id", "side", u=a * c("std") + (1 - a) * c("g"))
    base = rows.join(last, on=["pid", "season", "side"], how="left").select(
        "pid", "game_id", "side", g=c("g").fill_null(0)
    )
    gate_rows = base.join(upd, on=["pid", "game_id", "side"], how="left").select(
        "pid", "game_id", "side", g=pl.coalesce("u", "g")
    )
    # ---- hits to date
    events = R.hit_events(f.plays).join(
        f.plays.select("game_id", "play_id", "season", "week"), on=["game_id", "play_id"]
    )
    db = (
        f.plays.group_by("season")
        .agg(db=(c("qb_dropback").fill_null(0) == 1).mean())
        .with_columns(season=c("season") + 1)
    )
    hit_cum = []
    for w in weeks:
        hit_cum.append(
            events.filter(c("week") < w)
            .group_by("pid", "season")
            .agg(h=pl.len())
            .with_columns(week=pl.lit(w, pl.Int32))
        )
    hit_cum = pl.concat(hit_cum)
    last_x = hits.select("pid", "side", season=c("season") + 1, x="x")
    mu_h = (
        R.pass_snaps(f.plays, on)
        .group_by("season")
        .agg(mu=c("h").mean())
        .with_columns(season=c("season") + 1)
    )
    y = rows.filter((c("side") == "d") & c("grp").is_in(list(R.RUSHERS))).join(
        hit_cum, on=["pid", "season", "week"], how="left"
    )
    y = y.join(db, on="season").join(mu_h, on="season").filter(c("cumk") > 0)
    y = y.with_columns(n=c("cumk") * c("db")).with_columns(
        std=c("h").fill_null(0) / c("n") - c("mu")
    )
    y = y.join(k.filter(c("grp") == "hits").drop("grp"), on="season", how="left").filter(
        c("K").is_not_null()
    )
    y = y.join(last_x, on=["pid", "season", "side"], how="left").with_columns(c("x").fill_null(0))
    a = c("n") / (c("n") + c("K"))
    upd_h = y.select("pid", "game_id", "side", u=a * c("std") + (1 - a) * c("x"))
    base_h = rows.join(last_x, on=["pid", "season", "side"], how="left").select(
        "pid", "game_id", "side", x=c("x").fill_null(0)
    )
    hit_rows = base_h.join(upd_h, on=["pid", "game_id", "side"], how="left").select(
        "pid", "game_id", "side", x=pl.coalesce("u", "x")
    )
    return gate_rows, hit_rows
