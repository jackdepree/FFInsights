# ruff: noqa: E501, I001, B905
"""D13 Sonnet part B, I947: is an offense worse the second time a division rival's defense sees it? (rules: D13_sonnet_b_bets.md)."""

from __future__ import annotations

import glob

import numpy as np
import polars as pl

from d11_common import table
from n17_common import Out, c
from pcf.config import get_config

SEED, COPIES, DRAWS = 20261218, 19, 2000
SHRINK, MINPRIOR = 8, 1
out = Out("d13_sonnet_b_i947")


def team_games() -> pl.DataFrame:
    parts = []
    for s in range(2006, 2025):
        p = table("play", [s], {"play": ("pbp",)})
        p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null())
        parts.append(
            p.group_by("game_id", "season", "week", "posteam", "defteam").agg(
                epa=c("epa").mean(), n=pl.len(), div=c("div_game").max(), home=c("home_team").first(), result=c("result").first()
            )
        )
    t = pl.concat(parts).with_columns(is_home=(c("posteam") == c("home")).cast(pl.Int8))
    # the team's margin: result is home minus away
    return t.with_columns(margin=pl.when(c("is_home") == 1).then(c("result")).otherwise(-c("result")))


def expectations(t: pl.DataFrame) -> pl.DataFrame:
    """Offense's and the opponent defense's pre-game EPA rate: this season's earlier games, shrunk 8 games toward half of last season's mean."""
    t = t.sort("season", "week")
    # offense side
    off = t.select("season", "week", team="posteam", v="epa").with_columns(side=pl.lit("o"))
    dfn = t.select("season", "week", team="defteam", v="epa").with_columns(side=pl.lit("d"))
    both = pl.concat([off, dfn]).sort("side", "team", "season", "week")
    both = both.with_columns(
        cs=c("v").cum_sum().over("side", "team", "season") - c("v"),
        cn=pl.int_range(pl.len()).over("side", "team", "season"),
    )
    tot = both.group_by("side", "team", "season").agg(m=c("v").mean()).with_columns(season=c("season") + 1).rename({"m": "prev"})
    both = both.join(tot, on=["side", "team", "season"], how="left").with_columns(prior=0.5 * c("prev").fill_null(0.0))
    both = both.with_columns(hat=(c("cs") + SHRINK * c("prior")) / (c("cn") + SHRINK), cn=c("cn"))
    o = both.filter(c("side") == "o").select("season", "week", posteam="team", off_hat="hat", n_prior="cn")
    d = both.filter(c("side") == "d").select("season", "week", defteam="team", def_hat="hat")
    return t.join(o, on=["season", "week", "posteam"]).join(d, on=["season", "week", "defteam"])


def contrasts(t: pl.DataFrame, plant: float = 0.0):
    """Per team-season: miss in the second division game minus the first; and the matched non-division placebo."""
    if plant:
        # plant the effect into the second meetings' per-game EPA, before expectations are built
        t = add_order(t)
        t = t.with_columns(epa=pl.when(c("second") == 1).then(c("epa") + plant).otherwise(c("epa")))
    e = expectations(t.select("game_id", "season", "week", "posteam", "defteam", "epa", "n", "div", "is_home", "margin"))
    e = e.with_columns(exp=c("off_hat") + c("def_hat")).with_columns(miss=c("epa") - c("exp"))
    e = e.with_columns(miss=c("miss") - c("miss").mean().over("is_home"))
    e = e.filter(c("n_prior") >= MINPRIOR)
    e = add_order(e)
    div = e.filter(c("div") == 1)
    a = div.filter(c("second") == 0).select("season", "posteam", "defteam", w1="week", m1="miss", mar1="margin", g1="game_id")
    b = div.filter(c("second") == 1).select("season", "posteam", "defteam", w2="week", m2="miss", g2="game_id")
    pr = a.join(b, on=["season", "posteam", "defteam"]).with_columns(d=c("m2") - c("m1"))
    nd = e.filter(c("div") == 0).select("season", "posteam", "week", "miss")
    # placebo: the non-division game nearest to week w2 (and w1), same team-season
    pr = pr.with_row_index("rid")
    j = pr.join(nd, on=["season", "posteam"])
    def nearest(w):
        return (
            j.with_columns(gap=(c("week") - c(w)).abs()).sort("gap").group_by("rid", maintain_order=True).first().select("rid", pm=c("miss"))
        )
    n2, n1 = nearest("w2").rename({"pm": "pm2"}), nearest("w1").rename({"pm": "pm1"})
    pr = pr.join(n2, on="rid").join(n1, on="rid").with_columns(pd=c("pm2") - c("pm1"))
    pr = pr.with_columns(
        pair=pl.concat_str(c("season").cast(pl.String), pl.when(c("posteam") < c("defteam")).then(c("posteam") + c("defteam")).otherwise(c("defteam") + c("posteam")))
    )
    return pr


def add_order(t: pl.DataFrame) -> pl.DataFrame:
    """second = the later of a division pair's two games (each team has three pairs a season)."""
    if "second" in t.columns:
        return t
    t = t.with_columns(
        pk=pl.concat_str(c("season").cast(pl.String), pl.min_horizontal(c("posteam"), c("defteam")), pl.max_horizontal(c("posteam"), c("defteam")))
    )
    return t.with_columns(second=((c("div") == 1) & (c("week") == c("week").max().over("pk")) & (c("week") != c("week").min().over("pk"))).cast(pl.Int32))


def boot(pr: pl.DataFrame, col: str, seed=SEED):
    pairs = pr["pair"].to_numpy()
    _, inv = np.unique(pairs, return_inverse=True)
    x = pr[col].to_numpy()
    sx, sn = np.bincount(inv, x), np.bincount(inv)
    n = len(sx)
    w = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=DRAWS)
    m = (w @ sx) / (w @ sn)
    return float(x.mean()), np.quantile(m, [0.05, 0.95])


t = team_games()
t = add_order(t)
out(f"# I947: {t.height} team-games, 2006-2024; division games {int(t['div'].sum())}; second meetings {int(t['second'].sum())}")
pr = contrasts(t)
out(f"team-pair-seasons with both meetings (and a prior game): {pr.height}")
res = {}
for nm, lo, hi in (("2006-2015", 2006, 2015), ("2016-2024", 2016, 2024), ("all", 2006, 2024)):
    s = pr.filter((c("season") >= lo) & (c("season") <= hi))
    m, ci = boot(s, "d")
    pm, pci = boot(s, "pd")
    s = s.with_columns(net=c("d") - c("pd"))
    nm_, nci = boot(s, "net")
    res[nm] = (m, ci, pm, pci, nm_, nci)
    out(f"{nm} ({s.height} rows): second minus first meeting offense EPA miss {m:+.4f} (90% {ci[0]:+.4f} to {ci[1]:+.4f}); placebo (non-division games near those weeks) {pm:+.4f} ({pci[0]:+.4f} to {pci[1]:+.4f}); NET {nm_:+.4f} ({nci[0]:+.4f} to {nci[1]:+.4f})")
# copies: random label swap within a team-season = a random sign on d
d = pr["d"].to_numpy()
cp = []
for k in range(COPIES):
    sg = np.random.default_rng(SEED + k).choice([-1, 1], len(d))
    cp.append(float((d * sg).mean()))
out(f"19 copies (first/second label swapped): mean {np.mean(cp):+.4f}, min {min(cp):+.4f}, max {max(cp):+.4f}")
# the dream's stand-in: control for the first game's margin
X = np.c_[np.ones(len(pr)), (pr["mar1"].to_numpy() - pr["mar1"].mean()) / pr["mar1"].std()]
b = np.linalg.lstsq(X, d, rcond=None)[0]
out(f"controlling for the first game's margin (sd units): effect at the average margin {b[0]:+.4f}, slope per sd of the first margin {b[1]:+.4f}")
# planted
pl_ = contrasts(t, plant=-0.05)
out(f"W37 planted -0.05 on second meetings' offense: recovered {pl_['d'].mean() - pr['d'].mean():+.4f} (target -0.03 to -0.07); nothing planted: placebo net {pr['d'].mean()-pr['pd'].mean():+.4f} for the real data")
# yards board clause: the crude forecaster's team yards residual on second meetings (report only)
try:
    f = glob.glob(str(get_config().zone("outputs") / "crude-forecaster" / "team_next_lasso" / "*" / "history.parquet"))[0]
    h = pl.scan_parquet(f).filter((c("quantity") == "team_yards_gained") & (c("game_id").str.slice(0, 4).cast(pl.Int32) <= 2024)).collect()
    o = pl.scan_parquet(get_config().zone("outputs") / "crude-forecaster" / "boards" / "team_next" / "outcomes.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= 2024).collect()
    y = h.join(o, on=["game_id", "team"]).join(t.select("game_id", posteam="posteam", second="second", div="div").rename({"posteam": "team"}), on=["game_id", "team"])
    y = y.with_columns(r=c("y") - c("q50"))
    s2, s1 = y.filter(c("second") == 1)["r"], y.filter((c("div") == 1) & (c("second") == 0))["r"]
    out(f"yards board (2019-2024): residual yards at second meeting {s2.mean():+.1f} (n {len(s2)}) vs first meeting {s1.mean():+.1f} (n {len(s1)}); the board can't read under ~0.7% of its error, so this is reported only")
except Exception as ex:  # pragma: no cover
    out("yards board clause not run:", ex)
ok = all(res[k][0] <= -0.02 and res[k][1][1] < 0 for k in ("2006-2015", "2016-2024")) and res["all"][0] < min(cp)
out(f"PASS RULE: second meeting >=0.02 worse with interval below zero in both eras, beyond copies -> {'PASS' if ok else 'FAIL'}")
out.save()
