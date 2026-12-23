"""Writes round 3's six files. Every one hands the judges a row for each receiver-season."""
from pathlib import Path

HERE = Path(__file__).resolve().parent

HEAD = '''"""@@IDEA@@"""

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
'''

BODIES = {
    "r3a_slot": ("A young receiver's draft slot (first three seasons seen): an earlier pick, more production", '''
def credit(data):
    r = receivers(data).join(data["players"].select("gsis_id", "draft_slot"), on="gsis_id", how="left")
    r = r.sort("gsis_id", "season")
    r = within(r, pl.lit(260.0).log() - c("draft_slot").fill_null(260).cast(pl.Float64).log(), c("known") & (c("year") <= 3))
    return out(r, c("v"))
'''),
    "r3b_body": ("I1110: weight for speed (speed score within position) adds to what a receiver does next", '''
def credit(data):
    r = receivers(data).sort("gsis_id", "season")
    r = r.join(body(r, data), on=["gsis_id", "season"], how="left")
    return out(r, c("z").fill_null(0.0))
'''),
    "r3c_rookie_skill": ("H304: a first-year receiver's catch and yards after over expected add beside his draft slot", '''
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
'''),
    "r3d_rookie_body": ("I1111: a first-year receiver's speed score adds beside his draft slot", '''
def credit(data):
    r = receivers(data).sort("gsis_id", "season")
    r = r.join(body(r, data), on=["gsis_id", "season"], how="left")
    r = within(r, c("z"), c("known") & (c("year") == 1))
    return out(r, c("v"))
'''),
    "r3e_slender_man": ("H306 as an input: a slender receiver's target rate against man less against zone adds", '''
def credit(data):
    r = receivers(data).sort("gsis_id", "season")
    size = data["players"].filter(c("height").is_not_null() & c("weight").is_not_null()).select("gsis_id", "height", "weight")
    slender = []
    for s in r["season"].unique().sort().to_list():
        ids = r.filter((c("season") <= s) & (c("pos") == "WR")).select("gsis_id").unique(maintain_order=True)
        w = ids.join(size, on="gsis_id")
        d_h = c("height") - c("height").mean()
        slope = w.select((d_h * (c("weight") - c("weight").mean())).sum() / (d_h * d_h).sum()).item()
        w = w.with_columns(heavy=c("weight") - c("weight").mean() - slope * d_h)
        slender.append(w.filter(c("heavy") < c("heavy").median()).select("gsis_id", season=pl.lit(s, pl.Int32), slender=pl.lit(True)))
    slender = pl.concat(slender)
    man = data["targets"].filter(c("man").is_not_null()).select("game_id", "play_id", "man").unique(["game_id", "play_id"])
    j = data["snaps"].filter(c("position") != "QB").join(man, on=["game_id", "play_id"])
    k = j.group_by("gsis_id", "season").agg(
        nm=(c("man") == 1).sum(), tm=c("targeted").filter(c("man") == 1).sum(),
        nz=(c("man") == 0).sum(), tz=c("targeted").filter(c("man") == 0).sum())
    rate = j.group_by("season", "man").agg(q=c("targeted").mean())
    qm, qz = rate.filter(c("man") == 1).select("season", qm="q"), rate.filter(c("man") == 0).select("season", qz="q")
    k = k.join(qm, on="season").join(qz, on="season").select(
        "gsis_id", "season", d=(c("tm") + 100 * c("qm")) / (c("nm") + 100) - c("qm") - ((c("tz") + 100 * c("qz")) / (c("nz") + 100) - c("qz")))
    r = r.join(k, on=["gsis_id", "season"], how="left").join(slender.cast({"season": r["season"].dtype}), on=["gsis_id", "season"], how="left")
    r = within(r.sort("gsis_id", "season"), c("d") * 10.0, c("slender") & (c("pos") == "WR"))
    return out(r, c("v"))
'''),
    "r3f_over_role": ("H307: yards a passing snap over the average of his throw-depth role", '''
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
    return out(r, ((c("yds") - c("mu") * c("snaps")) / (c("snaps") + 150.0)).fill_null(0.0))
'''),
}

for name, (idea, code) in BODIES.items():
    (HERE / f"{name}.py").write_text(HEAD.replace("@@IDEA@@", idea) + "\n" + code, encoding="utf-8", newline="\n")
