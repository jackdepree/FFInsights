# ruff: noqa: E501
"""dline-run, the fourth look (2026-12-03): the second round. H175 (bins beyond down) and I436-I439. Pass rules:
BRIEF.md, "The second round" (committed 8b30349 before this ran). Discovery only, designed runs 2016-2024; the 2025
vault untouched.

The base per run (second look's expected run, plus the fronts): situation, run cell, the box, both sides' plain
yards a carry to date, dline-play's run rating. Leave-one-season-out ridge; 90% intervals from resampled season-weeks.
H175: for each cut and measure (yards, yards less to go, success, 20-yard rate), the defense's rate to date in the
  run's own bin, shrunk to the league's rate in that bin (60 runs; 150 for the 20-yard rate). Repeat = the run-weighted
  mean, over the cut's bins, of each bin's split-half repeat (stepped up). Strong = repeat 0.5 or more, a clear add per
  run, and a gain above zero in both halves (2016-2019, 2020-2024). Pays: the cut's bin rates at the game.
I436: per cut, the front's success over expected (the run's success less the expected run's) to date, plus a bin
  deviation shrunk by k runs; k tuned on 2016-2019 over {25, 100, 400, 1600, none}, scored on 2020-2024.
I437: the severity half (20-yard rate and spread to date, all downs) in team-strength's bottom-up margin, 2021-2024.
I438: the shape (five bins' shares to date) at the game. I439: EPA over expected to date, weighted by snap-leverage's
  leverage, against unweighted.
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/fourth_look.py > projects/dline-run/explore/fourth_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/dline-run/explore")
from common import OUTS, _ts, bin_shape, c, fmt, gain, lazy, loso_fit, runs, split_half, src, to_date  # noqa: E402

MV = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
r = runs()
pbx = lazy(src.part("play", "pbp")).select("game_id", "play_id", "wp", "shotgun")
part = lazy(src.part("play", "participation")).select("game_id", "play_id", box=c("defenders_in_box"), pers=c("offense_personnel"))
lev = lazy(src.part("play", "leverage")).select("game_id", "play_id", "leverage")
r = r.join(pbx, on=["game_id", "play_id"], how="left").join(part, on=["game_id", "play_id"], how="left").join(lev, on=["game_id", "play_id"], how="left")
r = r.with_columns(box_na=c("box").is_null().cast(pl.Float64), box=c("box").fill_null(7).cast(pl.Float64))
r = r.with_columns(b5=(c("box") <= 5).cast(pl.Float64), b7=(c("box") == 7).cast(pl.Float64), b8=(c("box") >= 8).cast(pl.Float64),
                   dn2=(c("down") == 2).cast(pl.Float64), dn3=(c("down") >= 3).cast(pl.Float64), q4=(c("qtr") >= 4).cast(pl.Float64),
                   *[(c("cell") == k).cast(pl.Float64).alias(f"cl_{k}") for k in ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]])
CUTS = {
    "yards to go": pl.when(c("ydstogo") <= 2).then(pl.lit("1-2")).when(c("ydstogo") <= 6).then(pl.lit("3-6")).otherwise(pl.lit("7+")),
    "field position": pl.when(c("yardline_100") >= 80).then(pl.lit("backed up")).when(c("yardline_100") >= 41).then(pl.lit("open field")).when(c("yardline_100") >= 21).then(pl.lit("opp 21-40")).when(c("yardline_100") >= 6).then(pl.lit("red zone")).otherwise(pl.lit("goal line")),
    "win probability": pl.when(c("wp") < 0.25).then(pl.lit("<25%")).when(c("wp") <= 0.75).then(pl.lit("25-75%")).when(c("wp") > 0.75).then(pl.lit(">75%")).otherwise(pl.lit("25-75%")),
    "the box": pl.when(c("box") <= 6).then(pl.lit("6 or fewer")).when(c("box") == 7).then(pl.lit("7")).otherwise(pl.lit("8+")),
    "formation": pl.when(c("shotgun") == 1).then(pl.lit("shotgun")).otherwise(pl.lit("under center")),
    "personnel": pl.when(c("pers").is_null()).then(pl.lit("other")).when(c("pers").str.contains("1 RB, 1 TE")).then(pl.lit("11")).when(c("pers").str.contains(r"[2-9] TE")).then(pl.lit("2+ TE")).otherwise(pl.lit("other")),
    "run direction": pl.when(c("cell").is_in(["mid", "left_guard", "right_guard"])).then(pl.lit("inside")).otherwise(pl.lit("outside")),
}
r = r.with_columns(*[e.alias(f"cut{i}") for i, e in enumerate(CUTS.values())])
SIT = ["dn2", "dn3", "ydstogo", "yardline_100", "score_differential", "q4"]
CELL = [f"cl_{k}" for k in ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]]
E = SIT + CELL + ["b5", "b7", "b8", "box_na"]
for y in ["succ", "epa"]:
    r = r.with_columns(pl.Series(f"x_{y}", loso_fit(r, E, y)))
r = r.with_columns(soe=c("succ") - c("x_succ"), eoe=c("epa") - c("x_epa"))
dA = to_date(r, "defteam", "dA_", by_down=False)
oA = to_date(r, "posteam", "oA_", by_down=False)
dl = pl.read_parquet(OUTS / "dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet").filter(c("quantity") == "front_run_next_game").select("game_id", defteam=c("defteam").replace(MV), fru=c("mean")).unique(["game_id", "defteam"])
r = r.join(dA, on=["defteam", "season", "game_id"]).join(oA, on=["posteam", "season", "game_id"]).join(dl, on=["game_id", "defteam"], how="left").with_columns(c("fru").fill_nan(None)).drop_nulls(["fru"]).sort("game_id", "play_id")
BASE = E + ["dA_ypc", "oA_ypc", "fru"]
print(f"Runs with every input: {r.height:,}")
MEAS = {"yards": ("y", 60.0), "yards less to go": ("gap", 60.0), "success": ("succ", 60.0), "20-yard rate": ("r20", 150.0)}


def in_bin_rate(df, key, val, k):
    """The defense's rate to date in each bin of `key`, shrunk to the league's rate in that bin to date (across seasons)."""
    g = df.group_by("defteam", "season", key, "game_id", "week").agg(n=pl.len(), s=c(val).sum()).sort("defteam", "season", key, "week")
    g = g.with_columns(cn=c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season", key), cs=c("s").cum_sum().shift(1, fill_value=0).over("defteam", "season", key))
    lg = df.group_by("season", "week", key).agg(n=pl.len(), s=c(val).sum()).sort("season", "week").with_columns(L=(c("s").cum_sum().shift(1).over(key) / c("n").cum_sum().shift(1).over(key)))
    g = g.join(lg.select("season", "week", key, "L"), on=["season", "week", key], how="left")
    g = g.with_columns(c("L").fill_null(c("L").mean().over(key)))
    return g.select("defteam", "season", key, "game_id", rate=(c("cs") + k * c("L")) / (c("cn") + k))


def halves(a, b, df):
    out = []
    for s0, s1 in [(2016, 2019), (2020, 2024)]:
        m = df["season"].is_between(s0, s1).to_numpy()
        out.append(gain(a[m], b[m], df["sw"].to_numpy()[m]))
    return out


print("\n== H175: each cut's in-bin front rates")
gm_rows = r.group_by("game_id", "defteam", "season", "sw").agg(epa_run=c("epa").mean(), dA_ypc=c("dA_ypc").first(), fru=c("fru").first()).sort("game_id", "defteam")
g0 = gm_rows["epa_run"].to_numpy()
pg0 = (g0 - loso_fit(gm_rows, ["dA_ypc", "fru"], "epa_run")) ** 2
results = []
for i, cut in enumerate(CUTS):
    key = f"cut{i}"
    sizes = r.group_by(key).len().sort(key)
    print(f"\n  {cut}: " + ", ".join(f"{b} {n / r.height:.0%}" for b, n in sizes.iter_rows()))
    for mname, (val, k) in MEAS.items():
        # repeat: per bin, split halves of the defense's per-game rate in that bin; run-weighted over bins
        reps, wts = [], []
        for b, n in sizes.iter_rows():
            pg = r.filter(c(key) == b).group_by("defteam", "season", "week", "game_id").agg(n=pl.len(), v=c(val).mean())
            reps.append(split_half(pg, "defteam", "v"))
            wts.append(n)
        rep = float(np.average(reps, weights=wts))
        rt = in_bin_rate(r, key, val, k)
        f = r.join(rt, on=["defteam", "season", key, "game_id"], how="left").with_columns(c("rate").fill_null(c("rate").mean())).sort("game_id", "play_id")
        line = []
        clear_both = True
        for y in ["y", "succ"]:
            yv = f[y].to_numpy()
            a = (yv - loso_fit(f, BASE, y)) ** 2
            bb = (yv - loso_fit(f, BASE + ["rate"], y)) ** 2
            gg = gain(a, bb, f["sw"].to_numpy())
            h = halves(a, bb, f)
            line.append(f"{'yards' if y == 'y' else 'success'} {fmt(gg)} [halves {h[0][0]:+.3f}%, {h[1][0]:+.3f}%]")
            results.append((cut, mname, y, rep, gg[0], gg[1], h[0][0] > 0 and h[1][0] > 0))
        # pays at the game: the cut's bin rates (one column per bin), beside plain yards a carry and dline-play
        wide = rt.pivot(on=key, index=["defteam", "season", "game_id"], values="rate", aggregate_function="first")
        bcols = [x for x in wide.columns if x not in ("defteam", "season", "game_id")]
        gm = gm_rows.join(wide, on=["defteam", "season", "game_id"], how="left")
        gm = gm.with_columns(*[c(x).fill_null(c(x).mean()) for x in bcols])
        pg1 = (g0 - loso_fit(gm, ["dA_ypc", "fru", *bcols], "epa_run")) ** 2
        print(f"    {mname:17}: repeats {rep:.2f} (bins " + ", ".join(f"{x:.2f}" for x in reps) + "); per run: " + "; ".join(line) + f"; at the game {fmt(gain(pg0, pg1, gm_rows['sw'].to_numpy()))}")

strong = [x for x in results if x[3] >= 0.5 and x[5] > 0 and x[6]]
print("\n  strong by the rule (repeats 0.5+, a clear add per run, above zero in both halves): " + (", ".join(f"{a} / {b} / {'yards' if y == 'y' else 'success'}" for a, b, y, *_ in strong) if strong else "none"))
clear = [x for x in results if x[5] > 0]
print(f"  clear adds per run, whatever the repeat: {len(clear)} of {len(results)}: " + ", ".join(f"{a} / {b} / {'yards' if y == 'y' else 'success'} (repeats {rp:.2f})" for a, b, y, rp, *_ in clear))

print("\n== I436: pooled bin adjustments (success over expected; k tuned on 2016-2019, scored on 2020-2024)")
ov = r.group_by("defteam", "season", "game_id", "week").agg(n=pl.len(), s=c("soe").sum()).sort("defteam", "season", "week")
ov = ov.with_columns(o_soe=c("s").cum_sum().shift(1, fill_value=0).over("defteam", "season") / (c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season") + 60))
rb = r.join(ov.select("defteam", "season", "game_id", "o_soe"), on=["defteam", "season", "game_id"])
early = rb["season"].to_numpy() <= 2019
for i, cut in enumerate(CUTS):
    key = f"cut{i}"
    g = rb.group_by("defteam", "season", key, "game_id", "week").agg(n=pl.len(), s=c("soe").sum()).sort("defteam", "season", key, "week")
    g = g.with_columns(cn=c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season", key), cs=c("s").cum_sum().shift(1, fill_value=0).over("defteam", "season", key))
    fb = rb.join(g.select("defteam", "season", key, "game_id", "cn", "cs"), on=["defteam", "season", key, "game_id"], how="left").with_columns(c("cn").fill_null(0), c("cs").fill_null(0.0)).sort("game_id", "play_id")
    yv = fb["succ"].to_numpy()
    base_p = loso_fit(fb, BASE + ["o_soe"], "succ")
    best = None
    for k in [25.0, 100.0, 400.0, 1600.0]:
        fk = fb.with_columns(dev=(c("cs") - c("cn") * c("o_soe")) / (c("cn") + k))
        p = loso_fit(fk, BASE + ["o_soe", "dev"], "succ")
        v = np.mean((yv[early] - p[early]) ** 2) - np.mean((yv[early] - base_p[early]) ** 2)
        if best is None or v < best[0]:
            best = (v, k, p)
    late = ~early
    if best[0] < 0:
        gg = gain((yv - base_p)[late] ** 2, (yv - best[2])[late] ** 2, fb["sw"].to_numpy()[late])
        devs = fb.with_columns(dev=(c("cs") - c("cn") * c("o_soe")) / (c("cn") + best[1]))
        pg = r.join(ov.select("defteam", "season", "game_id", "o_soe"), on=["defteam", "season", "game_id"]).group_by("defteam", "season", "week", "game_id", key).agg(n=pl.len(), v=c("soe").mean())
        rep = float(np.mean([split_half(pg.filter(c(key) == b), "defteam", "v") for b in pg[key].unique().to_list()]))
        print(f"  {cut:15}: k {best[1]:.0f} kept on 2016-2019; on 2020-2024 {fmt(gg)}; the bins' success over expected repeats {rep:.2f} (mean over bins)")
    else:
        print(f"  {cut:15}: no k helps on 2016-2019 (the deviations are shrunk away)")

print("\n== I437: a severity half in team-strength's bottom-up margin (2021-2024)")
gs = _ts.games(2016, 2024)
td, tdf = _ts.top_down_features(gs)
bu, buf = _ts.bottom_up_features(td)
sev = dA.select("game_id", team=c("defteam"), r20=c("dA_r20"), var=c("dA_var"))
inv = {v: k for k, v in MV.items()}
bu = bu.join(sev.rename({"team": "home_team", "r20": "h_r20", "var": "h_var"}), on=["game_id", "home_team"], how="left").join(sev.rename({"team": "away_team", "r20": "a_r20", "var": "a_var"}), on=["game_id", "away_team"], how="left")
bu = bu.filter(c("season") >= 2021).drop_nulls([*buf, "h_r20", "a_r20"]).sort("game_id")
y, sw = bu["margin"].to_numpy(), bu["sw"].to_numpy()
full = (y - _ts.loso(bu, buf)) ** 2
no_run = (y - _ts.loso(bu, [x for x in buf if not x.endswith("_fru")])) ** 2
withsev = (y - _ts.loso(bu, buf + ["h_r20", "a_r20", "h_var", "a_var"])) ** 2
sev_only = (y - _ts.loso(bu, [x for x in buf if not x.endswith("_fru")] + ["h_r20", "a_r20", "h_var", "a_var"])) ** 2
print(f"  games {bu.height}; against bottom-up without a run part: with dline-play's run rating {fmt(gain(no_run, full, sw))}; with it plus the severity half {fmt(gain(no_run, withsev, sw))}; the severity half alone {fmt(gain(no_run, sev_only, sw))}")
gm = gm_rows.join(dA.select("game_id", "defteam", "dA_r20", "dA_var"), on=["game_id", "defteam"])
late = gm.filter(c("season") >= 2021)
a = (late["epa_run"].to_numpy() - loso_fit(late, ["dA_ypc", "fru"], "epa_run")) ** 2
b = (late["epa_run"].to_numpy() - loso_fit(late, ["dA_ypc", "fru", "dA_r20", "dA_var"], "epa_run")) ** 2
print(f"  at the game, 2021-2024 alone ({late.height} team-games): the severity half beside plain yards a carry and dline-play {fmt(gain(a, b, late['sw'].to_numpy()))}")

print("\n== I438: the shape at the game (the front's run EPA allowed)")
dS = bin_shape(r, "defteam", "dS_")
gm = gm_rows.join(dS, on=["defteam", "season", "game_id"]).sort("game_id", "defteam")
yv = gm["epa_run"].to_numpy()
a = (yv - loso_fit(gm, ["dA_ypc", "fru"], "epa_run")) ** 2
b = (yv - loso_fit(gm, ["dA_ypc", "fru", "dS_b0", "dS_b1", "dS_b3", "dS_b4"], "epa_run")) ** 2
print(f"  {gm.height:,} team-games: the shape beside plain yards a carry and dline-play {fmt(gain(a, b, gm['sw'].to_numpy()))}")

print("\n== I439: EPA over expected, weighted by leverage")
w = r.with_columns(lv=c("leverage").fill_null(c("leverage").median()))
pg = w.group_by("defteam", "season", "week", "game_id").agg(n=pl.len(), u=c("eoe").mean(), wl=c("lv").sum(), we=(c("eoe") * c("lv")).sum())
pg = pg.with_columns(wv=c("we") / c("wl"))
print(f"  repeats within a season: unweighted {split_half(pg, 'defteam', 'u'):.2f}; leverage-weighted {split_half(pg.with_columns(n=c('wl')), 'defteam', 'wv'):.2f}")
pg = pg.sort("defteam", "season", "week").with_columns(
    u_td=(c("u") * c("n")).cum_sum().shift(1, fill_value=0).over("defteam", "season") / (c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season") + 60),
    w_td=c("we").cum_sum().shift(1, fill_value=0).over("defteam", "season") / (c("wl").cum_sum().shift(1, fill_value=0).over("defteam", "season") + 60 * w["lv"].mean()))
gm = gm_rows.join(pg.select("defteam", "season", "game_id", "u_td", "w_td"), on=["defteam", "season", "game_id"]).sort("game_id", "defteam")
yv, sw = gm["epa_run"].to_numpy(), gm["sw"].to_numpy()
a = (yv - loso_fit(gm, ["dA_ypc", "fru"], "epa_run")) ** 2
bu_ = (yv - loso_fit(gm, ["dA_ypc", "fru", "u_td"], "epa_run")) ** 2
bw = (yv - loso_fit(gm, ["dA_ypc", "fru", "w_td"], "epa_run")) ** 2
print(f"  at the game: unweighted {fmt(gain(a, bu_, sw))}; weighted {fmt(gain(a, bw, sw))}; weighted against unweighted {fmt(gain(bu_, bw, sw))}")
