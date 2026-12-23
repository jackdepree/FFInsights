"""Tight ends only: yards a snap over the average of his throw-depth role"""

import polars as pl

c = pl.col


def receivers(data):
    """One row a receiver and season on the field (or, before 2016, in the games he played)."""
    s = data["snaps"].filter(c("position") != "QB")
    r = s.group_by("gsis_id", "season").agg(snaps=pl.len(), tg=c("targeted").sum(), pos=c("position").mode().sort().first())
    seen = s.group_by("gsis_id").agg(first=c("season").min())
    return r.join(seen, on="gsis_id").with_columns(
        year=c("season") - c("first") + 1, known=c("first") > data["snaps"]["season"].min())


def body(r, data):
    """Speed score (weight x 200 / forty^4), standardized within position over the players seen by
    that season (so no later class sets an earlier season's norm). Returns gsis_id, season, z."""
    p = data["players"].filter(c("weight").is_not_null() & c("forty").is_not_null())
    p = p.select("gsis_id", ss=c("weight") * 200.0 / c("forty") ** 4)
    out = []
    for s in r["season"].unique().sort().to_list():
        seen = r.filter(c("season") <= s).select("gsis_id", "pos").unique("gsis_id", keep="first", maintain_order=True)
        n = seen.join(p, on="gsis_id").with_columns(z=(c("ss") - c("ss").mean().over("pos")) / c("ss").std().over("pos"))
        out.append(r.filter(c("season") == s).select("gsis_id", "season").join(n.select("gsis_id", "z"), on="gsis_id", how="left"))
    return pl.concat(out)


def within(r, value, group):
    """`value` less its season's mean inside `group`, and 0 outside it, so belonging says nothing."""
    r = r.with_columns(v=value, g=group.fill_null(False))
    return r.with_columns(v=pl.when(c("g")).then(c("v").fill_null(0.0) - c("v").fill_null(0.0).filter(c("g")).mean().over("season")).otherwise(0.0))


def out(r, value, n=None):
    """The frame the scorer wants; passers get no row."""
    return r.select("gsis_id", "season", value=value.cast(pl.Float64), sd=1.0 / (c("snaps") + 100.0).sqrt()).sort("gsis_id", "season")


def credit(data):
    t = data["targets"].group_by(gsis_id=c("receiver_id"), season=c("season")).agg(
        yds=c("yards").sum(), air=c("air_yards").sum(), na=c("air_yards").count())
    r = receivers(data).join(t, on=["gsis_id", "season"], how="left").with_columns(c("yds", "air", "na").fill_null(0))
    r = r.with_columns(depth=pl.when(c("na") >= 10).then(c("air") / c("na")))
    q = r.group_by("season").agg(lo=c("depth").quantile(1 / 3), hi=c("depth").quantile(2 / 3))
    r = r.join(q, on="season", how="left")
    r = r.with_columns(role=pl.when(c("depth").is_null()).then(None).when(c("depth") >= c("hi")).then(2).when(c("depth") <= c("lo")).then(0).otherwise(1))
    m = r.filter(c("role").is_not_null()).group_by("season", "role").agg(mu=c("yds").sum() / c("snaps").sum())
    r = r.join(m, on=["season", "role"], how="left")
    r = within(r, (c("yds") - c("mu") * c("snaps")) / (c("snaps") + 150.0), (c("pos") == "TE") & c("mu").is_not_null())
    return out(r, c("v"))
