# ruff: noqa: E501, I001, B026
"""D9, I604: depth as safety stock: on team-games with a starter out, the margin against Elo on the
group's depth (D9_bets.md).

Run from pcf/:  python projects/retro/batches/d9_i604.py > projects/retro/batches/d9_i604.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import COPIES, SEED, TESTS, Saver, elo_margin, f3, lineup, shuffled, slope, team_games, voe_values, wf, with_ratings  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
# group: positions, starters, jobs
GROUPS = {"qb": (["QB"], 1, ["qb"]), "back": (["RB"], 1, ["back"]), "receiver": (["WR", "TE"], 4, ["receiver"]), "front": (["DL", "LB"], 7, ["rush", "run_d"])}

v = voe_values()
x = lineup()
parts = []
for name, (pos, n, jobs) in GROUPS.items():
    side = "w_def" if name == "front" else "w_off"
    val = v.filter(c("job").is_in(jobs)).group_by("gsis_id", "use_in").agg(value=c("value").sum())
    p = x.filter(c("position").is_in(pos)).join(val, left_on=["gsis_id", "season"], right_on=["gsis_id", "use_in"], how="left").with_columns(c("value").fill_null(0.0))
    p = p.sort(["game_id", "team", side, "gsis_id"], descending=[False, False, True, False]).with_columns(rank=pl.int_range(pl.len()).over("game_id", "team"))
    out_ = p.group_by("game_id", "team").agg(out=(c("out") & (c("rank") < n) & (c(side) > 0)).any())
    behind = p.filter((c("rank") >= n) & ~c("out")).group_by("game_id", "team", maintain_order=True).head(2).group_by("game_id", "team").agg(depth=c("value").mean())
    literal = p.filter(c("rank").is_in([1, 2])).group_by("game_id", "team").agg(literal=c("value").mean())
    parts.append(out_.join(behind, on=["game_id", "team"], how="left").join(literal, on=["game_id", "team"], how="left").with_columns(group=pl.lit(name)))
d = pl.concat(parts).with_columns(c("depth", "literal").fill_null(0.0))

tg = team_games(2017)
elo = elo_margin().select("game_id", "elo")
t = tg.join(elo, on="game_id").with_columns(res=c("margin") - pl.when(c("home")).then(c("elo")).otherwise(-c("elo")))
d = d.join(t.select("game_id", "team", "season", "sw", "res"), on=["game_id", "team"])

# the unit's EPA a play against a walk-forward fit on the two ratings (offense; and prevented, for the front)
u = with_ratings(tg).drop_nulls("off_epa").sort("game_id", "team")
pred = wf(u, ["off_rating", "opp_def_rating"], y="off_epa", first_train=2017)
u = u.with_columns(u_off=c("off_epa") - pl.Series(pred).fill_nan(None))
d = d.join(u.select("game_id", "team", off_res="u_off"), on=["game_id", "team"], how="left")
d = d.join(u.select("game_id", team="opponent", def_res=-c("u_off")), on=["game_id", "team"], how="left")
d = d.with_columns(unit=pl.when(c("group") == "front").then(c("def_res")).otherwise(c("off_res")))

# depth in sd units of earlier seasons, by group
z = []
for (g, s), part in d.partition_by(["group", "season"], as_dict=True).items():
    if s not in TESTS:
        continue
    past = d.filter((c("group") == g) & (c("season") < s))
    z.append(part.with_columns(
        z=(c("depth") - past["depth"].mean()) / past["depth"].std(),
        zl=(c("literal") - past["literal"].mean()) / past["literal"].std()))
d = pl.concat(z).sort("game_id", "team", "group")


def centred(df: pl.DataFrame, y: str, x_: str) -> pl.DataFrame:
    df = df.drop_nulls([y, x_])
    return df.with_columns(yc=c(y) - c(y).mean().over("group"), xc=c(x_) - c(x_).mean().over("group"))


def run(df: pl.DataFrame, y: str, x_: str) -> tuple[float, float, float]:
    df = centred(df, y, x_)
    return slope(df["yc"].to_numpy(), df["xc"].to_numpy(), df["sw"].to_numpy())


save = Saver("d9_i604")
out, full = d.filter(c("out")), d.filter(~c("out"))
print(f"team-game-groups 2019-2024: {d.height}; with a starter out {out.height} ({dict(out.group_by('group').len().sort('group').iter_rows())})")
print(f"mean margin against Elo with a starter out {out['res'].mean():+.2f}, all in {full['res'].mean():+.2f} points")
for y, name, dec in (("res", "PASS RULE: margin against Elo, points per sd of depth", 2), ("unit", "SECOND: unit EPA a play against the ratings, per sd of depth", 4)):
    real = run(out, y, "z")
    print(f"\n== {name}")
    print(f"  starter out: {f3(real, dec)}")
    o = centred(out, y, "z")
    save.add(name, {int(s): float((p["xc"] * p["yc"]).sum() / (p["xc"] ** 2).sum()) for (s,), p in sorted(o.partition_by("season", as_dict=True).items())}, "slope_per_sd")
    cps = [run(shuffled(out, ["z"], ["sw", "group"], SEED + k), y, "z")[0] for k in range(COPIES)]
    print(f"  copies' best {max(cps):+.{dec}f}; beats {sum(real[0] > v for v in cps)} of {COPIES}")
    print(f"  every starter in (no buffer needed): {f3(run(full, y, 'z'), dec)}")
    # the difference, both slopes resampled on the same season-weeks
    both = [centred(out, y, "z"), centred(full, y, "z")]
    weeks = np.unique(d["sw"].to_numpy())
    sums = []
    for b in both:
        idx = np.searchsorted(weeks, b["sw"].to_numpy())
        sums.append((np.bincount(idx, (b["xc"] * b["yc"]).to_numpy(), len(weeks)), np.bincount(idx, (b["xc"] ** 2).to_numpy(), len(weeks))))
    w = np.random.default_rng(SEED).multinomial(len(weeks), np.full(len(weeks), 1 / len(weeks)), size=2000)
    diff = (w @ sums[0][0]) / (w @ sums[0][1]) - (w @ sums[1][0]) / (w @ sums[1][1])
    est = sums[0][0].sum() / sums[0][1].sum() - sums[1][0].sum() / sums[1][1].sum()
    print(f"  starter out less all in: {f3((est, np.quantile(diff, 0.05), np.quantile(diff, 0.95)), dec)}")
    print(f"  the literal 'second and third players', starter out: {f3(run(out, y, 'zl'), dec)}")
    for g in GROUPS:
        p = out.filter(c("group") == g)
        print(f"    {g:9s} ({p.height}): {f3(run(p, y, 'z'), dec)}")
save.write()
