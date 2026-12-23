"""The finished stack: the chain on yards, with defense out, with pooled earning, and yards over the role"""

import polars as pl

c = pl.col
USE_STAGES = True

# ---- r4d_earn_pooled
K_EARN, K_CATCH, K_YAC, K_QB = 100.0, 150.0, 100.0, 200.0  # snaps, targets, targets, throws
POOL = {0: 1.0, 1: 0.6, 2: 0.4}  # hands and yards after: this season and two before


def outcome_d(t):
    """Adds `o`, this version of a play's result, and `ab`, the depth of the throw."""
    t = t.with_columns(ab=(c("air_yards").fill_null(5) // 5).clip(-1, 5))
    cell = ["season", "down", (c("ydstogo") // 4).clip(0, 4), (c("yardline_100") // 20)]
    return t.with_columns(o=(c("yards") - c("yards").mean().over(cell) + c("yards").mean().over("season")) / 10.0)


def plays_d(data):
    """Each target's catch over our completion chance and result over the usual catch at that depth,
    both in the outcome's units; every league number is that season's own."""
    t = outcome_d(data["targets"])
    g = ["season", "ab"]
    made = c("o").filter(c("complete") == 1).mean().over(g)
    miss = c("o").filter(c("complete") == 0).mean().over(g)
    # the price of a yard after the catch: the slope of the result on yards after, that season's catches
    d_o, d_y = c("o") - c("o").mean(), c("yac") - c("yac").mean()
    caught = (c("complete") == 1) & c("yac").is_not_null()
    price = t.filter(caught).group_by("season").agg(price=(d_o * d_y).sum() / (d_y * d_y).sum())
    t = t.join(price, on="season", how="left", maintain_order="left").with_columns(made=made, miss=miss)
    return t.with_columns(
        catch=(c("complete") - c("pcf_cp").fill_null(c("complete").mean().over(g))) * (c("made") - c("miss")),
        yac=pl.when(c("complete") == 1).then((c("yac") - c("pcf_xyac")) * c("price")).otherwise(0.0).fill_null(0.0),
    )


def credit_d(data):
    t = plays_d(data)
    s_max = t["season"].max()
    pos = t.group_by("receiver_id", "season").agg(pos=c("rec_position").first())
    league = t.group_by("season").agg(cm=c("o").mean())
    sn = data["snaps"].filter(c("position") != "QB").group_by("gsis_id", "season").agg(snaps=pl.len(), tg=c("targeted").sum(), pos=c("position").mode().sort().first())
    rate = sn.group_by("season", "pos").agg(share=c("tg").sum() / c("snaps").sum())
    old = pl.concat([
        sn.with_columns(season=c("season") + lag, snaps=c("snaps") * w, tg=c("tg") * w).select("gsis_id", "season", "snaps", "tg")
        for lag, w in POOL.items()
    ]).group_by("gsis_id", "season").agg(c("snaps", "tg").sum())
    sn = sn.drop("snaps", "tg").join(old, on=["gsis_id", "season"], how="left")
    sn = sn.join(rate, on=["season", "pos"]).with_columns(share_s=(c("tg") + K_EARN * c("share")) / (c("snaps") + K_EARN))
    base = t.group_by("receiver_id", "season").agg(catch=c("catch").sum(), yac=c("yac").sum(), n=pl.len(), nc=c("complete").sum())
    base = base.join(pos, on=["receiver_id", "season"])
    pooled = pl.concat([
        base.with_columns(season=c("season") + lag).with_columns([(c(x) * w).alias(x) for x in ("catch", "yac", "n", "nc")])
        for lag, w in POOL.items()
    ]).filter(c("season") <= s_max)
    pooled = pooled.group_by("receiver_id", "season").agg(c("catch", "yac", "n", "nc").sum())
    pm = base.group_by("season", "pos").agg(m_catch=c("catch").sum() / c("n").sum(), m_yac=c("yac").sum() / c("n").sum())
    rec = sn.join(pooled.rename({"receiver_id": "gsis_id"}), on=["gsis_id", "season"], how="left").with_columns(c("catch", "yac", "n", "nc").fill_null(0))
    rec = rec.join(pm, on=["season", "pos"], how="left").join(league, on="season")
    rec = rec.with_columns(
        catch_s=(c("catch") + K_CATCH * c("m_catch").fill_null(0)) / (c("n") + K_CATCH),
        yac_s=(c("yac") + K_YAC * c("m_yac").fill_null(0)) / (c("n") + K_YAC),
    )
    rec = rec.with_columns(
        stage_earn=(c("share_s") - c("share")) * c("cm"),
        stage_catch=c("share_s") * c("catch_s"),
        stage_yac=c("share_s") * c("yac_s"),
    ).with_columns(value=c("share_s") * (c("cm") + c("catch_s") + c("yac_s")))
    qb = t.group_by(gsis_id=c("passer_id"), season=c("season")).agg(x=c("catch").sum(), n=pl.len())
    qb = qb.with_columns(value=c("x") / (c("n") + K_QB), sd=1.2 / (c("n") + K_QB).sqrt(),
                         stage_earn=pl.lit(None, pl.Float64), stage_catch=c("x") / (c("n") + K_QB), stage_yac=pl.lit(None, pl.Float64))
    rec = rec.with_columns(sd=1.2 / (c("n") + K_CATCH).sqrt())
    cols = ["gsis_id", "season", "value", "sd", "stage_earn", "stage_catch", "stage_yac"]
    qb_ids = qb.filter(c("n") >= 30).select("gsis_id", "season")
    rec = rec.join(qb_ids, on=["gsis_id", "season"], how="anti")
    q = qb.join(rec.select("gsis_id", "season"), on=["gsis_id", "season"], how="anti")
    return pl.concat([rec.select(cols), q.select(cols)], how="vertical_relaxed").sort("gsis_id", "season")


def split_d(data):
    """The receiver's share of a catch or a miss in the chain: each side's pull sets its share."""
    r, q = 1 / K_CATCH, 1 / K_QB
    return {"contested": r / (r + q), "clean": r / (r + q), "uncatchable": r / (r + q)}


# ---- r1e_yards
K_EARN, K_CATCH, K_YAC, K_QB = 100.0, 150.0, 100.0, 200.0  # snaps, targets, targets, throws
POOL = {0: 1.0, 1: 0.6, 2: 0.4}  # hands and yards after: this season and two before


def outcome_a(t):
    """Adds `o`, this version of a play's result, and `ab`, the depth of the throw."""
    t = t.with_columns(ab=(c("air_yards").fill_null(5) // 5).clip(-1, 5))
    cell = ["season", "down", (c("ydstogo") // 4).clip(0, 4), (c("yardline_100") // 20)]
    return t.with_columns(o=(c("yards") - c("yards").mean().over(cell) + c("yards").mean().over("season")) / 10.0)


def plays_a(data):
    """Each target's catch over our completion chance and result over the usual catch at that depth,
    both in the outcome's units; every league number is that season's own."""
    t = outcome_a(data["targets"])
    g = ["season", "ab"]
    made = c("o").filter(c("complete") == 1).mean().over(g)
    miss = c("o").filter(c("complete") == 0).mean().over(g)
    # the price of a yard after the catch: the slope of the result on yards after, that season's catches
    d_o, d_y = c("o") - c("o").mean(), c("yac") - c("yac").mean()
    caught = (c("complete") == 1) & c("yac").is_not_null()
    price = t.filter(caught).group_by("season").agg(price=(d_o * d_y).sum() / (d_y * d_y).sum())
    t = t.join(price, on="season", how="left", maintain_order="left").with_columns(made=made, miss=miss)
    return t.with_columns(
        catch=(c("complete") - c("pcf_cp").fill_null(c("complete").mean().over(g))) * (c("made") - c("miss")),
        yac=pl.when(c("complete") == 1).then((c("yac") - c("pcf_xyac")) * c("price")).otherwise(0.0).fill_null(0.0),
    )


def credit_a(data):
    t = plays_a(data)
    s_max = t["season"].max()
    pos = t.group_by("receiver_id", "season").agg(pos=c("rec_position").first())
    league = t.group_by("season").agg(cm=c("o").mean())
    sn = data["snaps"].filter(c("position") != "QB").group_by("gsis_id", "season").agg(snaps=pl.len(), tg=c("targeted").sum(), pos=c("position").mode().sort().first())
    rate = sn.group_by("season", "pos").agg(share=c("tg").sum() / c("snaps").sum())
    sn = sn.join(rate, on=["season", "pos"]).with_columns(share_s=(c("tg") + K_EARN * c("share")) / (c("snaps") + K_EARN))
    base = t.group_by("receiver_id", "season").agg(catch=c("catch").sum(), yac=c("yac").sum(), n=pl.len(), nc=c("complete").sum())
    base = base.join(pos, on=["receiver_id", "season"])
    pooled = pl.concat([
        base.with_columns(season=c("season") + lag).with_columns([(c(x) * w).alias(x) for x in ("catch", "yac", "n", "nc")])
        for lag, w in POOL.items()
    ]).filter(c("season") <= s_max)
    pooled = pooled.group_by("receiver_id", "season").agg(c("catch", "yac", "n", "nc").sum())
    pm = base.group_by("season", "pos").agg(m_catch=c("catch").sum() / c("n").sum(), m_yac=c("yac").sum() / c("n").sum())
    rec = sn.join(pooled.rename({"receiver_id": "gsis_id"}), on=["gsis_id", "season"], how="left").with_columns(c("catch", "yac", "n", "nc").fill_null(0))
    rec = rec.join(pm, on=["season", "pos"], how="left").join(league, on="season")
    rec = rec.with_columns(
        catch_s=(c("catch") + K_CATCH * c("m_catch").fill_null(0)) / (c("n") + K_CATCH),
        yac_s=(c("yac") + K_YAC * c("m_yac").fill_null(0)) / (c("n") + K_YAC),
    )
    rec = rec.with_columns(
        stage_earn=(c("share_s") - c("share")) * c("cm"),
        stage_catch=c("share_s") * c("catch_s"),
        stage_yac=c("share_s") * c("yac_s"),
    ).with_columns(value=c("share_s") * (c("cm") + c("catch_s") + c("yac_s")))
    qb = t.group_by(gsis_id=c("passer_id"), season=c("season")).agg(x=c("catch").sum(), n=pl.len())
    qb = qb.with_columns(value=c("x") / (c("n") + K_QB), sd=1.2 / (c("n") + K_QB).sqrt(),
                         stage_earn=pl.lit(None, pl.Float64), stage_catch=c("x") / (c("n") + K_QB), stage_yac=pl.lit(None, pl.Float64))
    rec = rec.with_columns(sd=1.2 / (c("n") + K_CATCH).sqrt())
    cols = ["gsis_id", "season", "value", "sd", "stage_earn", "stage_catch", "stage_yac"]
    qb_ids = qb.filter(c("n") >= 30).select("gsis_id", "season")
    rec = rec.join(qb_ids, on=["gsis_id", "season"], how="anti")
    q = qb.join(rec.select("gsis_id", "season"), on=["gsis_id", "season"], how="anti")
    return pl.concat([rec.select(cols), q.select(cols)], how="vertical_relaxed").sort("gsis_id", "season")


def split_a(data):
    """The receiver's share of a catch or a miss in the chain: each side's pull sets its share."""
    r, q = 1 / K_CATCH, 1 / K_QB
    return {"contested": r / (r + q), "clean": r / (r + q), "uncatchable": r / (r + q)}


# ---- r3f_over_role
def receivers_f(data):
    """One row a receiver and season on the field (or, before 2016, in the games he played)."""
    s = data["snaps"].filter(c("position") != "QB")
    r = s.group_by("gsis_id", "season").agg(snaps=pl.len(), tg=c("targeted").sum(), pos=c("position").mode().sort().first())
    seen = s.group_by("gsis_id").agg(first=c("season").min())
    return r.join(seen, on="gsis_id").with_columns(
        year=c("season") - c("first") + 1, known=c("first") > data["snaps"]["season"].min())


def body_f(r, data):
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


def within_f(r, value, group):
    """`value` less its season's mean inside `group`, and 0 outside it, so belonging says nothing."""
    r = r.with_columns(v=value, g=group.fill_null(False))
    return r.with_columns(v=pl.when(c("g")).then(c("v").fill_null(0.0) - c("v").fill_null(0.0).filter(c("g")).mean().over("season")).otherwise(0.0))


def out_f(r, value, n=None):
    """The frame the scorer wants; passers get no row."""
    return r.select("gsis_id", "season", value=value.cast(pl.Float64), sd=1.0 / (c("snaps") + 100.0).sqrt()).sort("gsis_id", "season")


def credit_f(data):
    t = data["targets"].group_by(gsis_id=c("receiver_id"), season=c("season")).agg(
        yds=c("yards").sum(), air=c("air_yards").sum(), na=c("air_yards").count())
    r = receivers_f(data).join(t, on=["gsis_id", "season"], how="left").with_columns(c("yds", "air", "na").fill_null(0))
    r = r.with_columns(depth=pl.when(c("na") >= 10).then(c("air") / c("na")))
    q = r.group_by("season").agg(lo=c("depth").quantile(1 / 3), hi=c("depth").quantile(2 / 3))
    r = r.join(q, on="season", how="left")
    r = r.with_columns(role=pl.when(c("depth").is_null()).then(None).when(c("depth") >= c("hi")).then(2).when(c("depth") <= c("lo")).then(0).otherwise(1))
    m = r.filter(c("role").is_not_null()).group_by("season", "role").agg(mu=c("yds").sum() / c("snaps").sum())
    r = r.join(m, on=["season", "role"], how="left")
    return out_f(r, ((c("yds") - c("mu") * c("snaps")) / (c("snaps") + 150.0)).fill_null(0.0))


# ---- r4b_defense_out
K_EARN, K_CATCH, K_YAC, K_QB = 100.0, 150.0, 100.0, 200.0  # snaps, targets, targets, throws
POOL = {0: 1.0, 1: 0.6, 2: 0.4}  # hands and yards after: this season and two before


def outcome_b(t):
    """Adds `o`, this version of a play's result, and `ab`, the depth of the throw."""
    t = t.with_columns(ab=(c("air_yards").fill_null(5) // 5).clip(-1, 5))
    cell = ["season", "down", (c("ydstogo") // 4).clip(0, 4), (c("yardline_100") // 20)]
    return t.with_columns(o=(c("yards") - c("yards").mean().over(cell) + c("yards").mean().over("season")) / 10.0)


def plays_b(data):
    """Each target's catch over our completion chance and result over the usual catch at that depth,
    both in the outcome's units; every league number is that season's own."""
    t = outcome_b(data["targets"])
    g = ["season", "ab"]
    made = c("o").filter(c("complete") == 1).mean().over(g)
    miss = c("o").filter(c("complete") == 0).mean().over(g)
    # the price of a yard after the catch: the slope of the result on yards after, that season's catches
    d_o, d_y = c("o") - c("o").mean(), c("yac") - c("yac").mean()
    caught = (c("complete") == 1) & c("yac").is_not_null()
    price = t.filter(caught).group_by("season").agg(price=(d_o * d_y).sum() / (d_y * d_y).sum())
    t = t.join(price, on="season", how="left", maintain_order="left").with_columns(made=made, miss=miss)
    return t.with_columns(
        catch=(c("complete") - c("pcf_cp").fill_null(c("complete").mean().over(g))) * (c("made") - c("miss")),
        yac=pl.when(c("complete") == 1).then((c("yac") - c("pcf_xyac")) * c("price")).otherwise(0.0).fill_null(0.0),
    )


def credit_b(data):
    t = plays_b(data).with_columns(own_catch=c("catch"), x=c("catch") + c("yac"))
    all_ = t.group_by("opponent", "season").agg(sx=c("x").sum(), sn=pl.len())
    his = t.group_by("opponent", "season", "receiver_id").agg(hx=c("x").sum(), hn=pl.len())
    his = his.join(all_, on=["opponent", "season"]).with_columns(others=(c("sx") - c("hx")) / (c("sn") - c("hn") + K_QB))
    t = t.join(his.select("opponent", "season", "receiver_id", "others"), on=["opponent", "season", "receiver_id"], how="left", maintain_order="left")
    t = t.with_columns(catch=c("catch") - c("others"))
    s_max = t["season"].max()
    pos = t.group_by("receiver_id", "season").agg(pos=c("rec_position").first())
    league = t.group_by("season").agg(cm=c("o").mean())
    sn = data["snaps"].filter(c("position") != "QB").group_by("gsis_id", "season").agg(snaps=pl.len(), tg=c("targeted").sum(), pos=c("position").mode().sort().first())
    rate = sn.group_by("season", "pos").agg(share=c("tg").sum() / c("snaps").sum())
    sn = sn.join(rate, on=["season", "pos"]).with_columns(share_s=(c("tg") + K_EARN * c("share")) / (c("snaps") + K_EARN))
    base = t.group_by("receiver_id", "season").agg(catch=c("catch").sum(), yac=c("yac").sum(), n=pl.len(), nc=c("complete").sum())
    base = base.join(pos, on=["receiver_id", "season"])
    pooled = pl.concat([
        base.with_columns(season=c("season") + lag).with_columns([(c(x) * w).alias(x) for x in ("catch", "yac", "n", "nc")])
        for lag, w in POOL.items()
    ]).filter(c("season") <= s_max)
    pooled = pooled.group_by("receiver_id", "season").agg(c("catch", "yac", "n", "nc").sum())
    pm = base.group_by("season", "pos").agg(m_catch=c("catch").sum() / c("n").sum(), m_yac=c("yac").sum() / c("n").sum())
    rec = sn.join(pooled.rename({"receiver_id": "gsis_id"}), on=["gsis_id", "season"], how="left").with_columns(c("catch", "yac", "n", "nc").fill_null(0))
    rec = rec.join(pm, on=["season", "pos"], how="left").join(league, on="season")
    rec = rec.with_columns(
        catch_s=(c("catch") + K_CATCH * c("m_catch").fill_null(0)) / (c("n") + K_CATCH),
        yac_s=(c("yac") + K_YAC * c("m_yac").fill_null(0)) / (c("n") + K_YAC),
    )
    rec = rec.with_columns(
        stage_earn=(c("share_s") - c("share")) * c("cm"),
        stage_catch=c("share_s") * c("catch_s"),
        stage_yac=c("share_s") * c("yac_s"),
    ).with_columns(value=c("share_s") * (c("cm") + c("catch_s") + c("yac_s")))
    qb = t.group_by(gsis_id=c("passer_id"), season=c("season")).agg(x=c("own_catch").sum(), n=pl.len())
    qb = qb.with_columns(value=c("x") / (c("n") + K_QB), sd=1.2 / (c("n") + K_QB).sqrt(),
                         stage_earn=pl.lit(None, pl.Float64), stage_catch=c("x") / (c("n") + K_QB), stage_yac=pl.lit(None, pl.Float64))
    rec = rec.with_columns(sd=1.2 / (c("n") + K_CATCH).sqrt())
    cols = ["gsis_id", "season", "value", "sd", "stage_earn", "stage_catch", "stage_yac"]
    qb_ids = qb.filter(c("n") >= 30).select("gsis_id", "season")
    rec = rec.join(qb_ids, on=["gsis_id", "season"], how="anti")
    q = qb.join(rec.select("gsis_id", "season"), on=["gsis_id", "season"], how="anti")
    return pl.concat([rec.select(cols), q.select(cols)], how="vertical_relaxed").sort("gsis_id", "season")


def split_b(data):
    """The receiver's share of a catch or a miss in the chain: each side's pull sets its share."""
    r, q = 1 / K_CATCH, 1 / K_QB
    return {"contested": r / (r + q), "clean": r / (r + q), "uncatchable": r / (r + q)}


def credit(data):
    keys = ["gsis_id", "season"]
    r = credit_d(data).select(*keys, "value", "sd")
    for k, piece in enumerate((credit_a, credit_f, credit_b), start=1):
        r = r.join(piece(data).select(*keys, c("value").alias(f"stage_{k}")), on=keys, how="left", maintain_order="left")
    return r


def split(data):
    return split_d(data)
