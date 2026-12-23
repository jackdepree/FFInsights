"""I1112: how much of each version of a receiver's chain credit survives a move (2018-2022).
The correlation of season s with s+1 for receivers whose team or main passer changed."""

import importlib.util
from pathlib import Path

from common import boot, c, fmt, np, pl, table

HERE = Path(__file__).resolve().parents[1] / "tries"
data = {n: table(n) for n in ("targets", "snaps", "players")}
data["targets"] = data["targets"].filter(c("season") <= 2022)
data["snaps"] = data["snaps"].filter(c("season") <= 2022)

sn = data["snaps"].filter(c("position").is_in(["WR", "TE", "RB"]))
who = sn.group_by("gsis_id", "season").agg(snaps=pl.len(), team=c("team").mode().sort().first())
t = data["targets"]
main = t.group_by("receiver_id", "season", "passer_id").len().sort(["receiver_id", "season", "len", "passer_id"], descending=[False, False, True, False])
main = main.group_by("receiver_id", "season", maintain_order=True).agg(qb=c("passer_id").first()).rename({"receiver_id": "gsis_id"})
who = who.join(main, on=["gsis_id", "season"], how="left")
pair = who.filter(c("snaps") >= 100).join(who.filter(c("snaps") >= 50).with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_n")
pair = pair.filter((c("team") != c("team_n")) | (c("qb") != c("qb_n")) | c("qb").is_null() | c("qb_n").is_null()).filter(c("season") >= 2018)

res = {}
for name in ("r1a_chain", "r1c_capped", "r1e_yards", "r1f_rank"):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cr = mod.credit(data)
    j = pair.join(cr.select("gsis_id", "season", a="value"), on=["gsis_id", "season"]).join(
        cr.select("gsis_id", season=c("season") - 1, b="value"), on=["gsis_id", "season"]).sort("gsis_id", "season")
    res[name] = j


def corr(a, b, w):
    ma, mb = np.average(a, weights=w), np.average(b, weights=w)
    return np.average((a - ma) * (b - mb), weights=w) / np.sqrt(np.average((a - ma) ** 2, weights=w) * np.average((b - mb) ** 2, weights=w))


base = res["r1a_chain"]
a0, b0, ids = base["a"].to_numpy(), base["b"].to_numpy(), base["gsis_id"].to_numpy()
print(f"{base.height} mover season pairs")
for name, j in res.items():
    assert j.select("gsis_id", "season").equals(base.select("gsis_id", "season"))
    a, b = j["a"].to_numpy(), j["b"].to_numpy()
    line = f"{name}: carry r {fmt(boot(ids, lambda w: corr(a, b, w), 1000))}"
    if name != "r1a_chain":
        line += f"; over plain points added {fmt(boot(ids, lambda w: corr(a, b, w) - corr(a0, b0, w), 1000))}"
    print(line)

# the same plain credit model on five versions of a play's result, and next season's points a snap
print("\nplain credit (his mean result a target, pulled to the league by 60 targets), five versions:")
tt = data["targets"].with_columns(ab=(c("air_yards").fill_null(5) // 5).clip(-1, 5))
miss = c("epa").filter((c("complete") == 0) & (c("interception") == 0)).mean().over("season", "ab")
cell = ["season", "down", (c("ydstogo") // 4).clip(0, 4), (c("yardline_100") // 20)]
versions = {
    "points added": c("epa"),
    "capped -2 to +3.5": c("epa").clip(-2.0, 3.5),
    "interception luck out": pl.when(c("interception") == 1).then(miss).otherwise(c("epa")),
    "yards over situation": (c("yards") - c("yards").mean().over(cell)) / 10.0,
    "rank in situation": c("epa").rank().over(cell) / pl.len().over(cell) - 0.5,
}
nxt = t.group_by(gsis_id=c("receiver_id"), season=c("season") - 1).agg(pts=c("epa").sum())
ns = who.select("gsis_id", season=c("season") - 1, nsnaps="snaps")
outcomes, vals = {}, {}
for name, expr in versions.items():
    x = tt.with_columns(o=expr).with_columns(o=c("o") - c("o").mean().over("season"))
    cr = x.group_by(gsis_id=c("receiver_id"), season=c("season")).agg(s=c("o").sum(), n=pl.len()).select("gsis_id", "season", value=c("s") / (c("n") + 60.0))
    j = pair.join(cr.rename({"value": "a"}), on=["gsis_id", "season"], how="left").join(
        cr.select("gsis_id", season=c("season") - 1, b="value"), on=["gsis_id", "season"], how="left").join(
        nxt, on=["gsis_id", "season"], how="left").join(ns, on=["gsis_id", "season"], how="left")
    j = j.filter(c("a").is_not_null() & c("b").is_not_null()).with_columns(y=c("pts").fill_null(0) / c("nsnaps")).sort("gsis_id", "season")
    vals[name] = j
p0 = vals["points added"]
ids0 = p0["gsis_id"].to_numpy()
for name, j in vals.items():
    assert j.select("gsis_id", "season").equals(p0.select("gsis_id", "season"))
    a, b, y, a0, b0 = (z.to_numpy() for z in (j["a"], j["b"], j["y"], p0["a"], p0["b"]))
    line = f"  {name}: carry r {fmt(boot(ids0, lambda w: corr(a, b, w), 1000))}; with next points a snap r {fmt(boot(ids0, lambda w: corr(a, y, w), 1000))}"
    if name != "points added":
        line += (f"; over points added: carry {fmt(boot(ids0, lambda w: corr(a, b, w) - corr(a0, b0, w), 1000))}, "
                 f"next points {fmt(boot(ids0, lambda w: corr(a, y, w) - corr(a0, y, w), 1000))}")
    print(line)
