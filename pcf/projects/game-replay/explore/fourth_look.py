# ruff: noqa: E501
"""game-replay, the fourth look (2026-12-01): H162, coaches' decision quality on fourth downs. Regular seasons
2006-2024. Pass rules: BRIEF.md.

The value of each choice (go, field goal, punt) at a fourth down is the league's mean EPA of that choice in the same
cell (yards to go: 1, 2-3, 4-6, 7-10, 11+; field position in 10-yard bins), fit on the other seasons (leave one
season out), with a cell counted as an option only if it holds 20+ plays of that choice. Neutral situations only:
the score within 16 and more than 5 minutes left (late, desperate calls are a different decision).
  - A decision's value given up = the best option's value - the chosen option's value (expected points).
  - Real: a head coach's mean value given up a decision repeats season to season (r above zero).
  - Measurable: the best choice agrees when the table is fit on odd seasons and on even seasons, on 80%+ of decisions.
  - Pays: a team's value given up over its last 8 games, beside Elo, on next game's margin.
  - Context: the coach's go rate over the cell's expected go rate (aggressiveness, the known trait) and its repeat.
Assumptions: EPA (nflverse's expected points, in-sample before 2020) values each result; the teams that go for it are
selected (they go when they expect to convert), so the go values lean optimistic where going is rare. Win chance:
near a tied game one point of margin is worth about 3 points of win chance (a rule of thumb, used only to convert).

Two versions of the go value are run: A (the cell's mean EPA of tries: selected) and B (third-down conversion rates
x the tries' value when they convert and when they fail).

Run from pcf/:  python projects/game-replay/explore/fourth_look.py > projects/game-replay/explore/fourth_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2006, 2024
B = 2000
MINN = 20
CFG = get_config()
SEED = CFG.seed
OUT = CFG.zone("interim") / "game-replay"
src = Gateway().source

pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(FIRST, LAST))
d4 = pb.filter((c("down") == 4) & c("play_type").is_in(["run", "pass", "punt", "field_goal"]) & c("epa").is_not_null()
               & c("score_differential").is_between(-16, 16) & (c("game_seconds_remaining") > 300) & (c("qb_kneel").fill_null(0) == 0)).with_columns(
    tb=pl.when(c("ydstogo") <= 1).then(0).when(c("ydstogo") <= 3).then(1).when(c("ydstogo") <= 6).then(2).when(c("ydstogo") <= 10).then(3).otherwise(4),
    yb=((c("yardline_100") - 1) // 10).clip(0, 9).cast(pl.Int32),
    ch=pl.when(c("play_type") == "punt").then(2).when(c("play_type") == "field_goal").then(1).otherwise(0),
    coach=pl.when(c("posteam") == c("home_team")).then(c("home_coach")).otherwise(c("away_coach"))).select(
    "game_id", "play_id", "season", "week", "posteam", "coach", "tb", "yb", "ch", "epa", "home_team").sort("game_id", "play_id")
print(f"fourth downs, neutral situations, {FIRST}-{LAST}: {d4.height:,} (go {d4['ch'].eq(0).mean():.1%}, field goal {d4['ch'].eq(1).mean():.1%}, punt {d4['ch'].eq(2).mean():.1%})")

cell = d4.group_by("season", "tb", "yb", "ch").agg(s=c("epa").sum(), n=pl.len())
tot = cell.group_by("tb", "yb", "ch").agg(S=c("s").sum(), N=c("n").sum())
# leave one season out: the cell's value without the decision's own season
lo = d4.select("season", "tb", "yb").unique().join(tot, on=["tb", "yb"]).join(cell, on=["season", "tb", "yb", "ch"], how="left").with_columns(
    c("s").fill_null(0.0), c("n").fill_null(0)).with_columns(v=(c("S") - c("s")) / (c("N") - c("n")), nn=c("N") - c("n"))
lo = lo.with_columns(v=pl.when(c("nn") >= MINN).then(c("v")).otherwise(None))
V = lo.pivot(on="ch", index=["season", "tb", "yb"], values="v").rename({"0": "v_go", "1": "v_fg", "2": "v_punt"})
NN = lo.pivot(on="ch", index=["season", "tb", "yb"], values="nn").rename({"0": "n_go", "1": "n_fg", "2": "n_punt"})
for k in ("v_go", "v_fg", "v_punt"):
    if k not in V.columns:
        V = V.with_columns(pl.lit(None, pl.Float64).alias(k))


def table_a(mask):
    """The best-choice table from the seasons in mask, version A (each choice's mean EPA in the cell)."""
    t = d4.filter(mask).group_by("tb", "yb", "ch").agg(v=c("epa").mean(), n=pl.len()).filter(c("n") >= MINN)
    return t.pivot(on="ch", index=["tb", "yb"], values="v")


def table_b(mask):
    """Version B: the go value from third-down conversion rates x the tries' value when they convert and when they fail."""
    t = d4.filter(mask & (c("ch") > 0)).group_by("tb", "yb", "ch").agg(v=c("epa").mean(), n=pl.len()).filter(c("n") >= MINN)
    t = t.pivot(on="ch", index=["tb", "yb"], values="v")
    pp = t3.filter(mask).group_by("tb", "yb").agg(p3=c("cv").mean())
    ev = gt.filter(mask).group_by("yb", "ok").agg(v=c("epa").mean(), n=pl.len()).filter(c("n") >= MINN).pivot(on="ok", index="yb", values="v").rename({"true": "e_ok", "false": "e_no"})
    g0 = pp.join(ev, on="yb").with_columns(v0=c("p3") * c("e_ok") + (1 - c("p3")) * c("e_no")).select("tb", "yb", c("v0").alias("0"))
    return g0.join(t, on=["tb", "yb"], how="full", coalesce=True)


def analyze(d4, V, label, table):
    print()
    print(f"######## {label} ########")
    d4 = d4.join(V, on=["season", "tb", "yb"], how="left").join(NN, on=["season", "tb", "yb"], how="left")
    d4 = d4.with_columns(best=pl.max_horizontal("v_go", "v_fg", "v_punt"),
                         chosen=pl.when(c("ch") == 0).then(c("v_go")).when(c("ch") == 1).then(c("v_fg")).otherwise(c("v_punt")),
                         nopt=pl.sum_horizontal(c("v_go").is_not_null().cast(pl.Int32), c("v_fg").is_not_null().cast(pl.Int32), c("v_punt").is_not_null().cast(pl.Int32)))
    dd = d4.filter((c("nopt") >= 2) & c("chosen").is_not_null()).with_columns(gu=c("best") - c("chosen"))
    dd = dd.with_columns(bch=pl.when(c("v_go") == c("best")).then(0).when(c("v_fg") == c("best")).then(1).otherwise(2))
    print(f"decisions with two or more options valued and the chosen one valued: {dd.height:,} ({dd.height / d4.height:.0%})")
    print(f"   the best choice was taken {dd['ch'].eq(dd['bch']).mean():.1%} of the time; value given up a decision: mean {dd['gu'].mean():.3f} points (median {dd['gu'].median():.3f})")
    print("   where the model says go but the coach didn't: " + f"{dd.filter((c('bch') == 0) & (c('ch') != 0)).height:,} decisions, mean given up {dd.filter((c('bch') == 0) & (c('ch') != 0))['gu'].mean():.3f}")
    pt = dd.group_by("tb").agg(go=c("ch").eq(0).mean(), model_go=c("bch").eq(0).mean(), n=pl.len()).sort("tb")
    print("   by yards to go (1, 2-3, 4-6, 7-10, 11+): the coaches' go rate against the model's: " + "; ".join(f"{r_['go']:.0%} vs {r_['model_go']:.0%}" for r_ in pt.iter_rows(named=True)))

    # ---------------------------------------------------------------- measurable: odd against even seasons
    def bestof(t):
        for k in ("0", "1", "2"):
            if k not in t.columns:
                t = t.with_columns(pl.lit(None, pl.Float64).alias(k))
        t = t.with_columns(nv=pl.sum_horizontal([c(k).is_not_null().cast(pl.Int32) for k in ("0", "1", "2")]))
        return t.filter(c("nv") >= 2).with_columns(b=pl.concat_list([c(k).fill_null(-99.0) for k in ("0", "1", "2")]).list.arg_max()).select("tb", "yb", "b")


    to, te = bestof(table(c("season") % 2 == 1)), bestof(table(c("season") % 2 == 0))
    ag = dd.select("tb", "yb").join(to, on=["tb", "yb"]).join(te, on=["tb", "yb"], suffix="_e")
    print(f"\n== H162 measurable: the best choice from odd seasons against even seasons agrees on {ag['b'].eq(ag['b_e']).mean():.1%} of {ag.height:,} decisions (the rule: 80%+)")
    cl = dd.with_columns(gap=c("best") - pl.concat_list([c(k) for k in ("v_go", "v_fg", "v_punt")]).list.sort(descending=True, nulls_last=True).list.get(1, null_on_oob=True))
    print(f"   close calls (the best two options within 0.25 points): {cl['gap'].lt(0.25).mean():.1%} of decisions")

    # ---------------------------------------------------------------- real: the coach's value given up repeats
    def r(x, y):
        return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])


    exp_go = dd.group_by("season", "tb", "yb").agg(sg=c("ch").eq(0).sum(), ng=pl.len())
    eg = dd.select("season", "tb", "yb").unique().join(exp_go.group_by("tb", "yb").agg(SG=c("sg").sum(), NG=c("ng").sum()), on=["tb", "yb"]).join(exp_go, on=["season", "tb", "yb"])
    eg = eg.with_columns(xgo=(c("SG") - c("sg")) / (c("NG") - c("ng")).clip(1, None)).select("season", "tb", "yb", "xgo")
    dd = dd.join(eg, on=["season", "tb", "yb"], how="left").with_columns(agg_=c("ch").eq(0).cast(pl.Float64) - c("xgo"))
    # the situation mix: a coach whose team faces more fourth-and-shorts has more chances to give up value; gux is the
    # value given up beyond the average coach's in the same cell
    dd = dd.with_columns(gux=c("gu") - c("gu").mean().over("tb", "yb"))
    ngames = pb.select("game_id", "season", "home_team", "away_team", "home_coach", "away_coach").unique("game_id")
    cg = pl.concat([ngames.select("season", coach=c("home_coach")), ngames.select("season", coach=c("away_coach"))]).group_by("coach", "season").agg(g=pl.len())
    cs = dd.group_by("coach", "season").agg(gu=c("gu").mean(), gux=c("gux").mean(), agg_=c("agg_").mean(), n=pl.len(), gsum=c("gu").sum()).join(cg, on=["coach", "season"]).with_columns(gpg=c("gsum") / c("g"))
    cs = cs.filter(c("n") >= 15)
    s2 = cs.join(cs.select("coach", c("season") - 1, gu_n=c("gu"), gux_n=c("gux"), agg_n=c("agg_"), gpg_n=c("gpg")), on=["coach", "season"]).sort("coach", "season")


    def boot(df, a, b_):
        g = np.random.default_rng(SEED)
        x, y = df[a].to_numpy(), df[b_].to_numpy()
        vals = [r(x[k], y[k]) for k in (g.integers(0, len(x), len(x)) for _ in range(B))]
        return np.percentile(vals, [5, 95])


    print(f"\n== H162 real: a head coach's fourth-down value given up, season to season ({s2.height} coach-season pairs, 15+ decisions a season) ==")
    lo_, hi_ = boot(s2, "gu", "gu_n")
    print(f"   value given up a decision: r {r(s2['gu'], s2['gu_n']):+.3f} (90% {lo_:+.3f} to {hi_:+.3f})")
    lo_, hi_ = boot(s2, "gux", "gux_n")
    print(f"   value given up a decision beyond the average coach in the same spot (the situation mix out): r {r(s2['gux'], s2['gux_n']):+.3f} (90% {lo_:+.3f} to {hi_:+.3f})")
    lo_, hi_ = boot(s2, "gpg", "gpg_n")
    print(f"   value given up a game: r {r(s2['gpg'], s2['gpg_n']):+.3f} (90% {lo_:+.3f} to {hi_:+.3f})")
    lo_, hi_ = boot(s2, "agg_", "agg_n")
    print(f"   context, aggressiveness (go rate over the cell's expected): r {r(s2['agg_'], s2['agg_n']):+.3f} (90% {lo_:+.3f} to {hi_:+.3f})")
    print(f"   r of aggressiveness with value given up (coach-seasons): {r(cs['agg_'], cs['gu']):+.3f}")
    od = dd.group_by("coach", "season", odd=c("week") % 2 == 1).agg(v=c("gu").mean(), n=pl.len()).filter(c("n") >= 8)
    jj = od.filter(c("odd")).join(od.filter(~c("odd")), on=["coach", "season"], suffix="_e").sort("coach", "season")
    print(f"   split-half r (odd against even weeks, value given up a decision): {r(jj['v'], jj['v_e']):+.3f} ({jj.height} coach-seasons)")
    sd_g = float(cs["gpg"].std())
    rr = max(r(s2["gpg"], s2["gpg_n"]), 0.0)
    q = cs["gpg"].to_numpy()
    top, bot = np.percentile(q, 25), np.percentile(q, 75)
    print(f"   value given up a game: mean {cs['gpg'].mean():.2f} points, sd across coach-seasons {sd_g:.2f}; best quarter against worst quarter (raw) {q[q >= bot].mean() - q[q <= top].mean():.2f} points a game")
    print(f"   the repeatable part (sd x the square root of the repeat, x 2.54 for the quarters' gap): {2.54 * sd_g * np.sqrt(rr):.2f} points a game, about {3 * 2.54 * sd_g * np.sqrt(rr):.1f} points of win chance a game near a tie")

    # ---------------------------------------------------------------- pays: beside Elo
    tgp = dd.group_by("game_id", team=c("posteam")).agg(gu=c("gu").sum())
    tg = pl.read_parquet(OUT / "team_games.parquet").join(tgp, on=["game_id", "team"], how="left").with_columns(c("gu").fill_null(0.0)).sort("team", "season", "week")
    K = 4.0
    tg = tg.with_columns((c("gu").shift(1).rolling_sum(8, min_samples=1).over("team") / (c("gu").shift(1).is_not_null().cast(pl.Float64).rolling_sum(8, min_samples=1).over("team") + K)).fill_null(0.0).alias("gu8"))
    elo = pl.read_parquet(CFG.zone("outputs") / "elo" / "margin" / "21082e26cec94ea1920081554197d201" / "history.parquet").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
    gm = tg.filter(c("home") == 1).select("game_id", "season", "week", "margin", h=c("gu8")).join(tg.filter(c("home") == 0).select("game_id", a=c("gu8")), on="game_id").join(elo, on="game_id").with_columns(d=c("h") - c("a")).sort("game_id")


    def loso(df, feats):
        s = df["season"].to_numpy()
        X = np.column_stack([np.ones(df.height)] + [df[f].to_numpy().astype(float) for f in feats])
        Y = df["margin"].to_numpy().astype(float)
        p = np.full(df.height, np.nan)
        for t in np.unique(s):
            bb, *_ = np.linalg.lstsq(X[s != t], Y[s != t], rcond=None)
            p[s == t] = X[s == t] @ bb
        return (Y - p) ** 2


    en, eb = loso(gm, ["elo", "d"]), loso(gm, ["elo"])
    kk = gm.select("season", "week").with_columns(i=pl.int_range(pl.len())).group_by("season", "week", maintain_order=True).agg("i")["i"].to_list()
    a_ = np.array([en[i].sum() for i in kk])
    b_ = np.array([eb[i].sum() for i in kk])
    g = np.random.default_rng(SEED)
    bs = [1 - a_[j].sum() / b_[j].sum() for j in (g.integers(0, len(kk), len(kk)) for _ in range(B))]
    lo_, hi_ = np.percentile(bs, [5, 95])
    print(f"\n== H162 pays: a team's fourth-down value given up (last 8) beside Elo on next game's margin (2016-2024, {gm.height:,} games): {100 * (1 - en.sum() / eb.sum()):+.2f}% (90% {100 * lo_:+.2f}% to {100 * hi_:+.2f}%)")


t3 = gt = None  # set below for version B
analyze(d4, V, "A. the go value = the mean EPA of the league's fourth-down tries in the cell (selected: teams go when they expect to convert)", table_a)

# B. the go value from third-down conversion rates (all teams try on third down, so the rate isn't selected), with the
# fourth-down tries' mean EPA when they succeed and when they fail
t3 = pb.filter((c("down") == 3) & c("play_type").is_in(["run", "pass"]) & c("score_differential").is_between(-16, 16) & (c("game_seconds_remaining") > 300)).with_columns(
    tb=pl.when(c("ydstogo") <= 1).then(0).when(c("ydstogo") <= 3).then(1).when(c("ydstogo") <= 6).then(2).when(c("ydstogo") <= 10).then(3).otherwise(4),
    yb=((c("yardline_100") - 1) // 10).clip(0, 9).cast(pl.Int32), cv=((c("first_down").fill_null(0) + c("touchdown").fill_null(0)) > 0).cast(pl.Float64))
p3 = t3.group_by("tb", "yb").agg(p3=c("cv").mean())
gt = pb.filter((c("down") == 4) & c("play_type").is_in(["run", "pass"]) & c("fourth_down_converted").is_not_null() & c("epa").is_not_null()
               & c("score_differential").is_between(-16, 16) & (c("game_seconds_remaining") > 300)).with_columns(
    tb=pl.when(c("ydstogo") <= 1).then(0).when(c("ydstogo") <= 3).then(1).when(c("ydstogo") <= 6).then(2).when(c("ydstogo") <= 10).then(3).otherwise(4),
    yb=((c("yardline_100") - 1) // 10).clip(0, 9).cast(pl.Int32), ok=c("fourth_down_converted") == 1)
# success and failure values by field bin only (pooled over yards to go: the value of keeping or losing the ball there), leave one season out
gs = gt.group_by("season", "yb", "ok").agg(s=c("epa").sum(), n=pl.len())
gT = gs.group_by("yb", "ok").agg(S=c("s").sum(), N=c("n").sum())
sv = V.select("season", "yb").unique().join(gT, on="yb").join(gs, on=["season", "yb", "ok"], how="left").with_columns(c("s").fill_null(0.0), c("n").fill_null(0)).with_columns(
    v=(c("S") - c("s")) / (c("N") - c("n")), nn=c("N") - c("n")).filter(c("nn") >= MINN)
sv = sv.pivot(on="ok", index=["season", "yb"], values="v").rename({"true": "e_ok", "false": "e_no"})
V2 = V.join(p3, on=["tb", "yb"], how="left").join(sv, on=["season", "yb"], how="left").with_columns(
    v_go=c("p3") * c("e_ok") + (1 - c("p3")) * c("e_no")).select("season", "tb", "yb", "v_go", "v_fg", "v_punt")
d4b = d4.drop("v_go", "v_fg", "v_punt", "n_go", "n_fg", "n_punt", strict=False)
analyze(d4b, V2, "B. the go value from third-down conversion rates x the fourth-down tries' value when they convert and when they fail (less selected)", table_b)
