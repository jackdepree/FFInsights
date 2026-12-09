# ruff: noqa: E501, I001, B026
"""D10, I674: F633 attacked: other starters missing riding along with a QB's absence (D10_bets.md).

I603's matched design (d9_i603) plus the count of the other offensive starters missing in the game and in each match.
Run from pcf/ with PYTHONPATH=src.
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import DRAWS, LAST, MOVE, SEED, Saver, boot, f3, job_sums, lazy, src, team_games, weights  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
CALIPER, MOST = 0.04, 8

tg = team_games(2015).with_columns(t=c("team").replace(MOVE)).sort("t", "season", "week")
tg = tg.with_columns(
    form=c("eff_epa").shift(1).rolling_sum(8, min_samples=8).over("t") / c("eff_plays").shift(1).rolling_sum(8, min_samples=8).over("t"),
    k=pl.int_range(pl.len()).over("t", "season"),
)
st = lazy(src.part("player_game", "stats")).filter(c("game_id").str.slice(0, 4).cast(pl.Int32).is_between(2015, LAST)).select("gsis_id", "game_id", "attempts", "sacks_suffered")
ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(2015, LAST)).select("gsis_id", "game_id", "team", "position", "on_roster").unique(["gsis_id", "game_id"])
sn = lazy(src.part("player_game", "snaps")).filter(c("season").is_between(2015, LAST)).select("gsis_id", "game_id", "offense_snaps")
st = st.join(ro.select("gsis_id", "game_id", "team", "position"), on=["gsis_id", "game_id"]).with_columns(db=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0))
order = tg.select("game_id", "team", "season", "k")
st = st.join(order, on=["game_id", "team"])
played = sn.filter(c("offense_snaps") > 0).select("gsis_id", "game_id").with_columns(played=pl.lit(True))
hurt = lazy(src.part("player_game", "injury")).filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").unique().with_columns(hurt=pl.lit(True))


def absences() -> pl.DataFrame:
    p = st.filter(c("position") == "QB")
    w = pl.concat([p.with_columns(k=c("k") + j) for j in (1, 2, 3)]).group_by("team", "season", "k", "gsis_id").agg(s=c("db").sum())
    w = w.filter(c("s") > 0).sort(["team", "season", "k", "s", "gsis_id"], descending=[False, False, False, True, False]).group_by("team", "season", "k", maintain_order=True).first()
    w = w.join(order, on=["team", "season", "k"]).filter(c("k") >= 3)
    w = w.join(played, on=["gsis_id", "game_id"], how="left")
    return w.select("game_id", "team", absent=c("played").is_null(), main="gsis_id")


# other starters missing: offense starters (usual snap share 50%+ going into the game, on the roster), not the team's main QB
wt = weights().filter(c("w_off") >= 0.5).join(ro.select("gsis_id", "game_id", "position"), on=["gsis_id", "game_id"], how="left").filter(c("position") != "QB")
wt = wt.join(played, on=["gsis_id", "game_id"], how="left").with_columns(miss=(c("out") | c("played").is_null()).cast(pl.Float64))
oth = wt.group_by("game_id", "team").agg(oth=c("miss").sum(), starters=pl.len())
js = job_sums().select("game_id", "team", voe_miss=c("miss_back") + c("miss_receiver"))
tg = tg.join(oth, on=["game_id", "team"], how="left").join(js, on=["game_id", "team"], how="left").with_columns(c("oth").fill_null(0.0), c("voe_miss").fill_null(0.0))


def build(d: pl.DataFrame, same_oth: bool) -> pl.DataFrame:
    a, n = d.filter(c("absent")), d.filter(~c("absent"))
    pool = {k[0]: v for k, v in n.partition_by("t", as_dict=True).items()}
    rows = []
    for row in a.iter_rows(named=True):
        p = pool[row["t"]]
        near = p.filter(((c("season") - row["season"]).abs() <= 1) & ((c("form") - row["form"]).abs() <= CALIPER))
        if same_oth:
            near = near.filter((c("oth") - row["oth"]).abs() <= 1)
        near = near.with_columns(gap=(c("form") - row["form"]).abs()).sort("gap", "game_id").head(MOST)
        if near.height == 0:
            continue
        rows.append({"season": row["season"], "cl": f"{row['t']}_{row['season']}", "epa": row["off_epa"] - near["off_epa"].mean(), "margin": row["margin"] - near["margin"].mean(),
                     "oth_g": row["oth"], "d_oth": row["oth"] - near["oth"].mean(), "d_voe": row["voe_miss"] - near["voe_miss"].mean()})
    return pl.DataFrame(rows)


def intercept(m: pl.DataFrame, y: str, x: str | None, seed: int = SEED) -> tuple[float, float, float]:
    """The intercept of y on x (x centred at 0 means 'equal others missing'), 90% interval from resampled team-seasons."""
    cl = m["cl"].to_numpy()
    u, inv = np.unique(cl, return_inverse=True)
    yy = m[y].to_numpy()
    X = np.column_stack([np.ones(len(m))] + ([m[x].to_numpy()] if x else []))
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)

    def fit(wt: np.ndarray) -> float:
        sw = np.sqrt(wt[inv])
        return float(np.linalg.lstsq(X * sw[:, None], yy * sw, rcond=None)[0][0])

    d = [fit(wi) for wi in w]
    return fit(np.ones(len(u))), float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))


save = Saver("d10_i674")
d = tg.join(absences(), on=["game_id", "team"]).filter(c("season") >= 2016).drop_nulls(["form", "off_epa"])
a = d.filter(c("absent"))
print(f"QB absence games 2016-2024: {a.height}; with 1+ other starter missing: {a.filter(c('oth') >= 1).height} ({100 * a.filter(c('oth') >= 1).height / a.height:.0f}%); mean others missing {a['oth'].mean():.2f} (non-absence games {d.filter(~c('absent'))['oth'].mean():.2f})")
print(f"  VOE value of backs and receivers missing, absence games {a['voe_miss'].mean():+.3f} (other games {d.filter(~c('absent'))['voe_miss'].mean():+.3f})")
m = build(d, False)
one = np.ones(m.height)
print(f"\n== matched on form as in D9: {m.height} of {a.height} matched")
print(f"  D9's form, reproduced: EPA a play {f3(boot(m['epa'].to_numpy(), one, m['cl'].to_numpy()))}; margin {f3(boot(m['margin'].to_numpy(), one, m['cl'].to_numpy()), 2)}")
print(f"  others missing: absence games {m['oth_g'].mean():.2f}; difference to matches {m['d_oth'].mean():+.2f}; VOE missing difference {m['d_voe'].mean():+.3f}")
print("== form (a): the cost at equal others missing (intercept of the difference on others-missing difference)")
ea, ma = intercept(m, "epa", "d_oth"), intercept(m, "margin", "d_oth")
print(f"  PASS RULE EPA a play: {f3(ea)}; slope check, margin: {f3(ma, 2)}")
print(f"  with the VOE value missing as the control instead: EPA {f3(intercept(m, 'epa', 'd_voe'))}; margin {f3(intercept(m, 'margin', 'd_voe'), 2)}")
save.add("(a) cost at equal others: EPA a play", {int(s): float(v) for s, v in m.group_by("season").agg(c("epa").mean()).sort("season").iter_rows()}, "epa_per_play")
# per-season intercepts for the adjusted form
save.add("(a) adjusted: EPA a play", {int(s): intercept(m.filter(c("season") == s), "epa", "d_oth")[0] for s in sorted(m["season"].unique().to_list())}, "epa_per_play")
print("== form (b): matches also within 1 of the absence game's others missing")
mb = build(d, True)
ob = np.ones(mb.height)
print(f"  {mb.height} matched: EPA a play {f3(boot(mb['epa'].to_numpy(), ob, mb['cl'].to_numpy()))}; margin {f3(boot(mb['margin'].to_numpy(), ob, mb['cl'].to_numpy()), 2)}")
print("== form (c): only absences with no other starter missing")
mc = m.filter(c("oth_g") == 0)
oc = np.ones(mc.height)
print(f"  {mc.height} absences: EPA a play {f3(boot(mc['epa'].to_numpy(), oc, mc['cl'].to_numpy()))}; margin {f3(boot(mc['margin'].to_numpy(), oc, mc['cl'].to_numpy()), 2)}")
brk_e = ea[0] > -0.03 and ea[2] >= 0
brk_m = ma[0] > -1.5 and ma[2] >= 0
print(f"\nBREAK RULE: EPA {'BREAKS' if brk_e else 'holds'} (adjusted cost {ea[0]:+.3f}, bet: breaks above -0.03 with the interval including 0); margin {'BREAKS' if brk_m else 'holds'} ({ma[0]:+.2f}, bet: breaks above -1.5)")
save.write()
