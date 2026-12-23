"""H304: a first-year receiver's catch and yards after over expected add beside his draft slot"""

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
    t = data["targets"]
    k = t.group_by(gsis_id=c("receiver_id"), season=c("season")).agg(
        hands=(c("complete") - c("pcf_cp")).sum(), bal=((c("yac") - c("pcf_xyac")) * c("complete")).sum(),
        n=c("pcf_cp").count(), nc=c("complete").sum())
    # each pulled toward zero (hands by 60 targets, yards after by 40 catches), then put on one scale
    k = k.select("gsis_id", "season", skill=c("hands") / (c("n") + 60.0) / 0.05 + c("bal") / (c("nc") + 40.0) / 1.0)
    r = receivers(data).join(k, on=["gsis_id", "season"], how="left").sort("gsis_id", "season")
    r = within(r, c("skill"), c("known") & (c("year") == 1))
    return out(r, c("v"))
