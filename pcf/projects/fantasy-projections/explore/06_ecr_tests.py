"""The hunches and ideas about ECR's misses and about ranges: H269-H271, I992-I996, and a few
comparisons between rungs.

    uv run python projects/fantasy-projections/explore/06_ecr_tests.py
"""

from __future__ import annotations

import warnings

import numpy as np
import polars as pl

from common import KEYS, POSITIONS, TEST, compare, fmt, load, season_gains, with_loss
from engine import on_rows, ranges, walk
from pcf.validation.compare import block_interval

warnings.filterwarnings("ignore")
c = pl.col


def shift(b: pl.DataFrame, by: pl.Expr) -> pl.DataFrame:
    """The bar's three quantiles moved by a correction, rescored."""
    x = b.with_columns(_s=by.fill_null(0))
    x = x.with_columns(q10=c("q10") + c("_s"), q50=c("q50") + c("_s"), q90=c("q90") + c("_s"))
    return with_loss(x.drop("_s"))


def report(name, a, b):
    print(f"{name}: {fmt(compare(a, b))}  cover {a['cover'].mean():.3f}  by season "
          f"{season_gains(a, b)}  by position "
          f"{ {p: round(compare(a.filter(c('position') == p), b)['gain'], 2) for p in POSITIONS} }",
          flush=True)


def week_boot(df, stat, n=2000):
    """90% interval of stat(rows) resampling whole weeks."""
    weeks = df["week_id"].unique().sort().to_list()
    parts = df.partition_by("week_id", maintain_order=False, as_dict=True)
    parts = [parts[(w,)] for w in weeks]
    rng = np.random.default_rng(0)
    vals = [stat(pl.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))]))
            for _ in range(n)]
    return np.percentile(vals, [5, 95])


def main():
    f = load("model_frame")
    f = f.with_columns(
        band=pl.when(c("ecr_rank") <= 12).then(1).when(c("ecr_rank") <= 24).then(2)
        .when(c("ecr_rank") <= 36).then(3).otherwise(4))
    third = lambda col, by: ((c(col).rank("ordinal").over(by) - 1) * 3  # noqa: E731
                             // pl.len().over(by)).cast(pl.Int32)
    f = f.with_columns(
        sdt=pl.when(c("ecr_sd").is_not_null()).then(third("ecr_sd", ["position", "band"])),
        vt=pl.when(c("std_pts").is_not_null()).then(third("std_pts", ["position"])))

    bars = load("bars")
    meta = f.select(*KEYS, "position", "season", "week_id")
    bar_all = (bars.filter((c("variant") == "ecr_lasso_half") & c("y").is_not_null())
               .join(meta, on=KEYS))
    rung = load("rungs")
    get = lambda n: rung.filter(c("rung") == f"{n}_half")  # noqa: E731
    bar = with_loss(bar_all.join(get("R1").select(KEYS), on=KEYS, how="semi"))
    bar = bar.filter(c("season").is_in(TEST))
    print(f"ECR bar score {bar['loss'].mean():.4f} rows {bar.height}")

    print("\n== rung against rung")
    for a, b in (("R1", "R3"), ("R2", "R1"), ("R2", "R0_tiered"), ("R1", "R0_tiered"),
                 ("R4", "R2")):
        report(f"{a} vs {b}", get(a), get(b))
    for a in ("R1", "R2", "R3", "R4"):
        report(f"{a} vs ECR bar", get(a), bar)
    mae = lambda d: (d["y"] - d["q50"]).abs().mean()  # noqa: E731
    print("median miss (points):", {"bar": round(mae(bar), 3),
                                    **{n: round(mae(get(n)), 3) for n in
                                       ("lasso", "R1", "R2", "R3", "R4") if get(n).height}})
    for n in ("R1", "R2", "R4"):
        j = get(n).join(bar.select(*KEYS, bq="q50", bm="mean"), on=KEYS).with_columns(
            gap=(c("mean") - c("bm")).abs())
        top = j.filter(c("gap") >= c("gap").quantile(0.8))
        wins = ((top["y"] - top["q50"]).abs() < (top["y"] - top["bq"]).abs()).mean()
        print(f"{n}: in the fifth of rows where we differ most from the bar, ours is closer "
              f"{100 * wins:.1f}% of the time; score there {fmt(compare(top, bar))}")

    # ---------------------------------------------------------------- I993, H269
    print("\n== I993: our gain over the ECR bar by ecr_sd third (within position and rank band)")
    sd = f.select(*KEYS, "sdt", "band", "vt", "role")
    for n in ("R2", "R4"):
        j = get(n).join(sd.select(*KEYS, "sdt"), on=KEYS)
        gains = {t: compare(j.filter(c("sdt") == t), bar) for t in (0, 1, 2)}
        print(f"  {n}: " + ", ".join(f"third {t + 1} {fmt(v)}" for t, v in gains.items()))
        per = (j.join(bar.select(*KEYS, other="loss"), on=KEYS)
               .filter(c("sdt").is_in([0, 2])))

        def spread(d):
            g = d.group_by("sdt").agg(r=(c("other") - c("loss")).sum() / c("other").sum()).sort(
                "sdt")["r"]
            return 100 * (g[1] - g[0])

        lo, hi = week_boot(per, spread)
        print(f"    top minus bottom third: {spread(per):+.2f} points ({lo:+.2f} to {hi:+.2f})")

    print("\n== H269 real: size of the bar's miss by ecr_sd third")
    a = f.select(*KEYS, "sdt", "band", "ecr_rank", "ecr_sd", "sd_sum", "sd_mean_past",
                 "a_rec_yds", "a_rush_yds", "a_vol")
    m = bar_all.select(*KEYS, "position", "season", "week_id", "y", "q50").join(a, on=KEYS)
    m = m.filter(c("sdt").is_not_null()).with_columns(
        miss=(c("y") - c("q50")).abs(),
        ypt=(c("a_rec_yds") + c("a_rush_yds")) / c("a_vol").clip(1))
    m = m.with_columns(ypt_miss=pl.when(c("position") != "QB").then(
        (c("ypt") - c("ypt").mean().over("position", "band")).abs()))
    t = m.filter(c("season").is_in(TEST))

    def ratio(col):
        def stat(d):
            g = d.filter(c(col).is_not_null()).group_by("sdt").agg(c(col).mean()).sort("sdt")[col]
            return 100 * (g[2] / g[0] - 1)

        lo, hi = week_boot(t, stat, 1000)
        means = t.group_by("sdt").agg(c(col).mean()).sort("sdt")[col].round(3).to_list()
        print(f"  {col}: thirds {means}; top third {stat(t):+.1f}% bigger than bottom "
              f"({lo:+.1f} to {hi:+.1f})")

    ratio("miss")
    ratio("ypt_miss")
    print("  finer rank control (thirds within position and six-rank steps):")
    fine = m.with_columns(step=((c("ecr_rank") - 1) // 6).cast(pl.Int32))
    fine = fine.with_columns(sdt=third("ecr_sd", ["position", "step", "week_id"]))
    fine = fine.with_columns(ypt_miss=pl.when((c("position") != "QB") & (c("a_vol") >= 5)).then(
        (c("ypt") - c("ypt").filter(c("a_vol") >= 5).mean().over("position", "step")).abs()))
    keep, t = t, fine.filter(c("season").is_in(TEST) & (pl.len().over("position", "step", "week_id") >= 3))
    ratio("miss")
    ratio("ypt_miss")
    t = keep
    for p in POSITIONS:
        g = t.filter(c("position") == p).group_by("sdt").agg(c("miss").mean()).sort("sdt")["miss"]
        print(f"    {p}: top third {100 * (g[2] / g[0] - 1):+.1f}%")
    # does the running sum add beyond this week's spread and rank?
    x = m.with_columns(y=c("miss"), r=c("ecr_rank").log())
    one = walk(x, ["r", "ecr_rank", "ecr_sd"], first=202201)
    two = walk(x, ["r", "ecr_rank", "ecr_sd", "sd_sum", "sd_mean_past"], first=202201)
    base = walk(x, ["r", "ecr_rank"], first=202201)
    err = lambda p: p.join(x.select(*KEYS, "y", "week_id", "season"), on=KEYS).with_columns(  # noqa
        loss=(c("mean") - c("y")).abs())
    print("  forecasting the miss: this week's spread beside rank", fmt(compare(err(one), err(base))),
          "| running sum beyond this week's", fmt(compare(err(two), err(one))))

    print("\n== H269 pays: ranges also grouped by ecr_sd third")
    fr = f.select(*KEYS, "y", "position", "season", "week_id", "sdt", "vt", "role")
    means = {n: load(f"mean_{n}_half") for n in ("R2", "R4")}

    def rr(n, by):
        d = on_rows(ranges(means[n], fr, by=by), fr)
        return d

    for n in ("R4", "R2"):
        report(f"  {n}: position, tier, sd third", rr(n, ("position", "tier", "sdt")),
               rr(n, ("position", "tier")))

    print("\n== H271: ranges by role beside position and tier")
    for n in ("R2", "R4"):
        report(f"  {n}", rr(n, ("position", "tier", "role")), rr(n, ("position", "tier")))
    print("== I996: ranges by role and own past spread instead of tier")
    for n in ("R2", "R4"):
        report(f"  {n}", rr(n, ("position", "role", "vt")), rr(n, ("position", "tier")))

    # ---------------------------------------------------------------- H270, I994
    print("\n== H270 real: the bar's miss against last week's volume and efficiency surprise")
    s = bar_all.select(*KEYS, "position", "season", "week_id", "y", "q50").join(
        f.select(*KEYS, "sur", "sur_vol", "sur_eff"), on=KEYS)
    s = s.with_columns(miss=c("y") - c("q50"))
    s = s.filter(c("season").is_in(TEST) & c("sur_vol").is_not_null() & c("sur_eff").is_not_null())

    def slopes(d):
        x = np.column_stack([np.ones(d.height), d["sur_vol"].to_numpy(), d["sur_eff"].to_numpy()])
        return np.linalg.lstsq(x, d["miss"].to_numpy(), rcond=None)[0][1:]

    weeks = s["week_id"].unique().sort().to_list()
    parts = s.partition_by("week_id", as_dict=True)
    parts = [parts[(w,)] for w in weeks]
    rng = np.random.default_rng(0)
    boot = np.array([slopes(pl.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))]))
                     for _ in range(2000)])
    est = slopes(s)
    for i, name in enumerate(("volume", "efficiency")):
        lo, hi = np.percentile(boot[:, i], [5, 95])
        print(f"  slope on {name} surprise: {est[i]:+.3f} points per point ({lo:+.3f} to {hi:+.3f})")
    lo, hi = np.percentile(boot[:, 1] - boot[:, 0], [5, 95])
    print(f"  efficiency minus volume: {est[1] - est[0]:+.3f} ({lo:+.3f} to {hi:+.3f}); rows {s.height}")
    print(f"  spread of the surprises (sd, points): vol {s['sur_vol'].std():.2f}, "
          f"eff {s['sur_eff'].std():.2f}")

    print("\n== H270 and I994 pay: corrections on the ECR bar and on R4")
    cx = bar_all.select(*KEYS, "position", "season", "week_id", "mean", out="y").join(
        f.select(*KEYS, "sur", "sur_vol", "sur_eff"), on=KEYS)
    cx = cx.with_columns(y=c("out") - c("mean")).drop("mean")
    for label, cols in (("I994 last week's surprise", ["sur"]),
                        ("H270 split into volume and efficiency", ["sur_vol", "sur_eff"])):
        fix = walk(cx, cols, first=202201).rename({"mean": "fix"})
        moved = shift(bar.join(fix, on=KEYS, how="left"), c("fix")).drop("fix")
        report(f"  {label} on the bar", moved, bar)
        r4 = get("R4").join(load("mean_R4_half"), on=KEYS, how="left", suffix="_pt")
        rx = load("mean_R4_half").join(cx.select(*KEYS, "position", "season", "week_id", "out",
                                                 "sur", "sur_vol", "sur_eff"), on=KEYS)
        rx = rx.with_columns(y=c("out") - c("mean"))
        fix = walk(rx, cols, first=202201).rename({"mean": "fix"})
        moved = shift(r4.join(fix, on=KEYS, how="left"), c("fix")).drop("fix")
        report(f"  {label} on R4", moved, get("R4"))

    # ---------------------------------------------------------------- I992
    print("\n== I992: bar + k x (ours - bar), k from earlier weeks by position")
    ours = load("mean_R2_half").rename({"mean": "ours"})
    j = bar_all.join(ours, on=KEYS).sort("week_id", *KEYS)
    grid = np.linspace(0, 1, 21)
    out, ks = [], {}
    for p in POSITIONS:
        g = j.filter(c("position") == p)
        week, y = g["week_id"].to_numpy(), g["y"].to_numpy()
        q = [g[n].to_numpy() for n in ("q10", "q50", "q90")]
        d = (g["ours"] - g["mean"]).to_numpy()
        loss = []
        for k in grid:
            total = sum(np.maximum(lv * (y - v - k * d), (lv - 1) * (y - v - k * d))
                        for v, lv in zip(q, (0.1, 0.5, 0.9), strict=True))
            loss.append(total / 3)
        loss = np.array(loss)
        k_row = np.zeros(g.height)
        for w in np.unique(week):
            past = week < w
            if past.sum() >= 200:
                k_row[week == w] = grid[loss[:, past].sum(axis=1).argmin()]
        ks[p] = (round(float(k_row[week >= 202201].mean()), 2), float(k_row[-1]))
        out.append(g.with_columns(k=pl.Series(k_row)))
    j = pl.concat(out)
    blend = shift(j, c("k") * (c("ours") - c("mean"))).join(bar.select(KEYS), on=KEYS, how="semi")
    print("  mean and last k by position", ks)
    report("  blend vs ECR bar", blend, bar)
    report("  blend vs R4", blend, get("R4"))

    # ---------------------------------------------------------------- I995
    print("\n== I995: R2's gain over the lasso where volume just changed")
    k = ["game_id", "team", "position"]
    ahead = (f.filter(c("p_active") < 0.2).group_by(k).agg(out_snap=c("snap_l2").max()))
    v = f.join(ahead, on=k, how="left").with_columns(
        new_team=(c("prev_team").is_not_null() & (c("prev_team") != c("team"))),
        ahead_out=(c("out_snap") > c("snap_l2").fill_null(0)).fill_null(False),
        role_move=((c("snap_l2") - c("snap_p4")).abs() > 0.15).fill_null(False))
    v = v.with_columns(changed=c("new_team") | c("ahead_out") | c("role_move"))
    flags = v.select(*KEYS, "changed", "new_team", "ahead_out", "role_move")
    for base in ("lasso", "R0_tiered"):
        b = get(base)
        a2 = get("R2").join(b.select(KEYS), on=KEYS, how="semi").join(flags, on=KEYS)
        allg = compare(a2, b)
        line = f"  vs {base}: all rows {fmt(allg)}"
        for col in ("changed", "new_team", "ahead_out", "role_move"):
            part = a2.filter(c(col))
            g = compare(part, b)
            line += f" | {col} ({part.height}) {fmt(g)}, {g['gain'] / allg['gain']:.1f}x"
        g = compare(a2.filter(~c("changed")), b)
        print(line + f" | unchanged {fmt(g)}")

    print("\n== rungs' gains per season over the ECR bar")
    for n in ("R1", "R2", "R3", "R4", "R4_full", "R1_close"):
        print(f"  {n}: {season_gains(get(n), bar)}")
    _ = block_interval, sd


if __name__ == "__main__":
    main()
