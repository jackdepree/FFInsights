"""H305 (fast, slender receivers do best against zone) and H306 (slender receivers fail against
man), WRs, 2018-2022, each receiver-season's man and zone compared within the season.

Slender = weight below what his height predicts (fit on all WRs); fast = forty below the median.
H306's main measure is targets a passing snap (the quarterback looks elsewhere)."""

from common import boot, c, fmt, man_flags, np, pl, table

SEASONS = list(range(2018, 2023))
t = table("targets").filter(c("season").is_in(SEASONS))
sn = table("snaps").filter(c("season").is_in(SEASONS) & (c("position") == "WR"))
who = table("players").filter((c("position") == "WR") & c("height").is_not_null() & c("weight").is_not_null())
wrs = sn["gsis_id"].unique()
body = who.filter(c("gsis_id").is_in(wrs.implode()))
slope, icpt = np.polyfit(body["height"].to_numpy().astype(float), body["weight"].to_numpy().astype(float), 1)
body = body.with_columns(heavy=c("weight") - (icpt + slope * c("height")))
med_h = float(body["heavy"].median())
med_f = float(body["forty"].drop_nulls().median())
body = body.select("gsis_id", "heavy", "forty", slender=(c("heavy") < med_h), fast=(c("forty") < med_f))
print(f"WRs with size: {body.height}; slender = under {med_h:+.1f} lb of height's prediction; fast = forty under {med_f:.2f}")

man = man_flags(SEASONS)
yt = (
    t.filter(c("man").is_not_null())
    .group_by("receiver_id", "season", "man")
    .agg(n=pl.len(), yds=c("yards").sum())
    .with_columns(yt=c("yds") / c("n"))
)
yt = yt.filter(c("man") == 1).join(yt.filter(c("man") == 0), on=["receiver_id", "season"], suffix="_z")
yt = yt.filter((c("n") >= 10) & (c("n_z") >= 20)).select(
    "season", gsis_id="receiver_id", zone="yt_z", man_="yt", d=c("yt_z") - c("yt"), w=1 / (1 / c("n") + 1 / c("n_z")))
j = sn.join(man, on=["game_id", "play_id"])
tr = j.group_by("gsis_id", "season", "man").agg(n=pl.len(), tg=c("targeted").sum()).with_columns(r=c("tg") / c("n"))
tr = tr.filter(c("man") == 1).join(tr.filter(c("man") == 0), on=["gsis_id", "season"], suffix="_z")
tr = tr.filter((c("n") >= 50) & (c("n_z") >= 100)).select(
    "gsis_id", "season", zone=c("r_z"), man_=c("r"), d=c("r") - c("r_z"), w=1 / (1 / c("n") + 1 / c("n_z")))


def prep(f: pl.DataFrame) -> pl.DataFrame:
    f = f.with_columns(
        d=c("d") - (c("d") * c("w")).sum().over("season") / c("w").sum().over("season"),
        zone=c("zone") - c("zone").mean().over("season"),
        man_=c("man_") - c("man_").mean().over("season"),
    )
    return f.join(body, on="gsis_id").sort("gsis_id", "season")


def gap(y, group, w, wt):
    a, b = wt * w * group, wt * w * ~group
    return float((a * y).sum() / a.sum() - (b * y).sum() / b.sum())


def report(name: str, f: pl.DataFrame, cols: dict[str, str], group_of, planted: float, rng):
    ids, w = f["gsis_id"].to_numpy(), f["w"].to_numpy()
    g = group_of(f)
    print(f"\n{name}: {f.height} receiver-seasons, {len(np.unique(ids.astype(str)))} receivers, {int(g.sum())} rows in the group")
    uid, inv = np.unique(ids.astype(str), return_inverse=True)
    first = np.array([np.flatnonzero(inv == k)[0] for k in range(len(uid))])
    perms = [g[first][rng.permutation(len(uid))][inv] for _ in range(999)]
    for label, col in cols.items():
        y = f[col].to_numpy()
        real = gap(y, g, w, np.ones(len(y)))
        cop = [gap(y, p, w, np.ones(len(y))) for p in perms]
        print(f"  {label}: group less rest {fmt(boot(ids, lambda wt, y=y: gap(y, g, w, wt)))}; shuffled bodies 95% "
              f"{np.quantile(cop, .025):+.3f} to {np.quantile(cop, .975):+.3f}, share of shuffles at least as far: {np.mean(np.abs(cop) >= abs(real)):.2f}")
    y = f[next(iter(cols.values()))].to_numpy()
    p = perms[0]
    print(f"  planted {planted:+.3f} on a shuffled group: found {fmt(boot(ids, lambda wt: gap(y + planted * p, p, w, wt)))}")


rng = np.random.default_rng(1)
f = prep(yt).filter(c("forty").is_not_null())
report("H305 yards a target, fast AND slender against other WRs", f, {"zone minus man": "d", "against zone alone": "zone", "against man alone": "man_"},
       lambda f: (f["slender"] & f["fast"]).to_numpy(), 1.0, rng)
report("H305 plain twin of the body part: slender against the rest", prep(yt), {"zone minus man": "d", "against zone alone": "zone"}, lambda f: f["slender"].to_numpy(), 1.0, rng)
r = prep(tr)
report("H306 targets a passing snap, slender against heavier", r, {"man minus zone": "d", "against man alone": "man_", "against zone alone": "zone"},
       lambda f: f["slender"].to_numpy(), -0.02, rng)
ym = prep(yt).with_columns(d=-c("d"))
report("H306 second measure, yards a target, slender against heavier", ym, {"man minus zone": "d", "against man alone": "man_"}, lambda f: f["slender"].to_numpy(), -1.0, rng)

print("\nslenderness and speed as sizes (WLS on zone minus man, yards a target; per 10 lb heavy, per 0.1 s slower)")
ids, w, y = f["gsis_id"].to_numpy(), f["w"].to_numpy(), f["d"].to_numpy()
X = np.column_stack([f["heavy"].to_numpy() / 10, (f["forty"].to_numpy() - med_f) * 10])
X = np.column_stack([X, X[:, 0] * X[:, 1]])
from common import wls  # noqa: E402

for k, label in enumerate(("heavy", "slow", "heavy x slow"), 1):
    print(f"  {label}: {fmt(boot(ids, lambda wt, k=k: wls(X, y, w * wt)[k]))}")
