"""Writes round 1's six try files from one chain, so they differ only in the lines named."""
from pathlib import Path

HERE = Path(__file__).resolve().parent

TEMPLATE = '''"""@@IDEA@@"""

import polars as pl

c = pl.col
USE_STAGES = @@STAGES@@
K_EARN, K_CATCH, K_YAC, K_QB = 100.0, 150.0, 100.0, 200.0  # snaps, targets, targets, throws
POOL = {0: 1.0, 1: 0.6, 2: 0.4}  # hands and yards after: this season and two before


def outcome(t):
    """Adds `o`, this version of a play's result, and `ab`, the depth of the throw."""
    t = t.with_columns(ab=(c("air_yards").fill_null(5) // 5).clip(-1, 5))
@@OUTCOME@@


def plays(data):
    """Each target's catch over our completion chance and result over the usual catch at that depth,
    both in the outcome's units; every league number is that season's own."""
    t = outcome(data["targets"])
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


def credit(data):
    t = plays(data)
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
@@VALUE@@
    qb = t.group_by(gsis_id=c("passer_id"), season=c("season")).agg(x=c("catch").sum(), n=pl.len())
    qb = qb.with_columns(value=c("x") / (c("n") + K_QB), sd=1.2 / (c("n") + K_QB).sqrt(),
                         stage_earn=pl.lit(None, pl.Float64), stage_catch=c("x") / (c("n") + K_QB), stage_yac=pl.lit(None, pl.Float64))
    rec = rec.with_columns(sd=1.2 / (c("n") + K_CATCH).sqrt())
    cols = ["gsis_id", "season", "value", "sd", "stage_earn", "stage_catch", "stage_yac"]
    qb_ids = qb.filter(c("n") >= 30).select("gsis_id", "season")
    rec = rec.join(qb_ids, on=["gsis_id", "season"], how="anti")
    q = qb.join(rec.select("gsis_id", "season"), on=["gsis_id", "season"], how="anti")
    return pl.concat([rec.select(cols), q.select(cols)], how="vertical_relaxed").sort("gsis_id", "season")


def split(data):
    """The receiver's share of a catch or a miss in the chain: each side's pull sets its share."""
    r, q = 1 / K_CATCH, 1 / K_QB
    return {"contested": r / (r + q), "clean": r / (r + q), "uncatchable": r / (r + q)}
'''

VALUE_FULL = '''    rec = rec.with_columns(
        stage_earn=(c("share_s") - c("share")) * c("cm"),
        stage_catch=c("share_s") * c("catch_s"),
        stage_yac=c("share_s") * c("yac_s"),
    ).with_columns(value=c("share_s") * (c("cm") + c("catch_s") + c("yac_s")))'''

PLAIN = '    return t.with_columns(o=c("epa"))'
OUT = {
    "plain": PLAIN,
    "capped": '    return t.with_columns(o=c("epa").clip(-2.0, 3.5))',
    "yards": '''    cell = ["season", "down", (c("ydstogo") // 4).clip(0, 4), (c("yardline_100") // 20)]
    return t.with_columns(o=(c("yards") - c("yards").mean().over(cell) + c("yards").mean().over("season")) / 10.0)''',
    "rank": '''    cell = ["season", "down", (c("ydstogo") // 4).clip(0, 4)]
    return t.with_columns(o=c("epa").rank().over(cell) / pl.len().over(cell))''',
}

TRIES = {
    "r1a_chain": ("The catch chain (I1108): earning the throw, catch and yards after over expected, each pulled by its own amount", "False", "plain"),
    "r1b_chain_stages": ("The catch chain with its three stages given to the forecast apart, so it learns their weights", "True", "plain"),
    "r1c_capped": ("The chain fed points added with the extremes capped (I1112)", "False", "capped"),
    "r1e_yards": ("The chain fed yards over the situation's average (I1112)", "False", "yards"),
    "r1f_rank": ("The chain fed each play's rank within its down and distance (I1112)", "False", "rank"),
}

for name, (idea, stages, o) in TRIES.items():
    src = TEMPLATE.replace("@@IDEA@@", idea).replace("@@STAGES@@", stages).replace("@@OUTCOME@@", OUT[o]).replace("@@VALUE@@", VALUE_FULL)
    (HERE / f"{name}.py").write_text(src, encoding="utf-8", newline="\n")
