# ruff: noqa: E501
"""Group 2b: H323 (how a long hold ends), I1120 (avoiding against handling pressure), I1121 (going off script).

Rules fixed before any number: a long hold = a time to throw (or scramble) of 3 seconds or more.
Sacks almost never have a time, so each counts as a long hold with the weight of the share of timed
sacks that took 3 seconds or more (found on the first run: scrambles have no time either, so they
are weighted the same way from the timed scrambles). H323's throwaway price: points on a long-hold throwaway against
the mean of other long holds in the same down, distance and pressure. Receivers: NGS separation of
the team's targeted receivers in the next three games. I1120: PFR's charted pressures and sacks,
2018-2024, QB-seasons of 150+ dropbacks. I1121: off script = scramble drill, checkdown, throwaway
or scramble, 2022-2024; QB-seasons of 150+. Shares are compared within a season.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say


def level(t, cols):
    return t.with_columns([(c(x) - c(x).mean().over("season")).alias(x) for x in cols])


def pairs(t):
    return t.join(t.with_columns((c("season") - 1).alias("season")), on=["season", "qb"], suffix="_n")


def repeat(p, col, rng, copies=19):
    a, b = p[col].to_numpy(), p[col + "_n"].to_numpy()
    r = K.corr(a, b)
    boot = [K.corr(a[i], b[i]) for i in (rng.integers(0, len(a), len(a)) for _ in range(1000))]
    null = [K.corr(a, rng.permutation(b)) for _ in range(copies)]
    return r, np.nanpercentile(boot, 5), np.nanpercentile(boot, 95), np.nanmax(null)


def table(p, cols, rng, label):
    for lab, sub in (("stayed", p.filter(c("team") == c("team_n"))), ("moved", p.filter(c("team") != c("team_n")))):
        for col, name in cols:
            r, lo, hi, top = repeat(sub, col, rng)
            say(f"    {label}{lab:<7}{name:<34}{sub.height:>4} pairs: {r:+.2f} [{lo:+.2f}, {hi:+.2f}], copies up to {top:+.2f}")


def h323(d):
    say("== H323: how a long hold ends ==")
    s = d.filter(c("season") >= 2022)
    timed = d.filter(c("sack") == 1, c("time_to_throw").is_not_null())
    w = float((timed["time_to_throw"] >= 3).mean())
    say(f"  sacks with a time: {timed.height} of {d.filter(c('sack') == 1).height:,} (2016-2024); {100 * w:.0f}% of them took 3 s or more, the weight each sack gets")
    scr = d.filter(c("qb_scramble") == 1, c("time_to_throw").is_not_null())
    ws = float((scr["time_to_throw"] >= 3).mean())
    say(f"  scrambles with a time: {scr.height} of {d.filter(c('qb_scramble') == 1).height:,}; {100 * ws:.0f}% took 3 s or more, the weight each scramble gets")
    s = s.with_columns(pl.when(c("sack") == 1).then(w).when(c("qb_scramble") == 1).then(ws).when(c("time_to_throw") >= 3).then(1.0).otherwise(0.0).alias("long"))
    long = s.filter(c("long") > 0, c("pressure").is_not_null())
    long = long.with_columns(c("is_throw_away").fill_null(False).alias("away"))
    long = long.with_columns(c("ydstogo").clip(0, 20).cut([3, 6, 10]).cast(pl.String).alias("dist"))
    cell = K.codes(long.select(pl.concat_str(["down", "dist", "pressure"], separator="|")).to_series())
    away = long["away"].to_numpy()
    wt = np.where(away, 0.0, long["long"].to_numpy())
    game = long["game_id"].to_numpy()
    say(f"  (a) long holds {long.height:,}: {int(away.sum()):,} throwaways; cells are down, distance and pressure")
    for col, name in (("epa", "points"), ("sack", "sack chance"), ("interception", "interception chance")):
        v = long[col].to_numpy().astype(float)

        def stat(r, v=v):
            n = cell.max() + 1
            den = np.bincount(cell[r], wt[r], n)
            mean = np.bincount(cell[r], wt[r] * v[r], n) / np.maximum(den, 1e-9)
            a = away[r] & (den[cell[r]] > 0)
            return v[r][a].mean() - mean[cell[r]][a].mean()

        lo, hi = K.boot_stat(stat, game, 500)
        hold = v[~away]
        say(f"      {name:<20} throwaway minus holding on {stat(np.arange(len(v))):+.3f} [{lo:+.3f}, {hi:+.3f}] (other long holds average {np.average(hold, weights=wt[~away]):+.3f})")
    say("      planted check: the throwaway flag shuffled among throws in the same cell (19 copies), then 0.3 points added to the flagged plays")
    v = long["epa"].to_numpy()
    thr = np.flatnonzero((long["sack"].to_numpy() == 0) & (long["qb_scramble"].to_numpy() == 0))
    rng = np.random.default_rng(323)
    n = cell.max() + 1
    for add in (0.0, 0.3):
        sh = []
        for _ in range(19):
            f = np.zeros(len(v), bool)
            order = thr[np.lexsort((rng.random(len(thr)), cell[thr]))]
            f[thr[np.argsort(cell[thr], kind="stable")]] = away[order]
            vv = v + add * f
            base = np.where(f, 0.0, long["long"].to_numpy())
            base[np.setdiff1d(np.arange(len(v)), thr)] = 0.0  # compare with other throws only, or nothing planted is not zero
            mean = np.bincount(cell, base * vv, n) / np.maximum(np.bincount(cell, base, n), 1e-9)
            sh.append(vv[f].mean() - mean[cell][f].mean())
        say(f"      {add:+.1f} planted: {np.mean(sh):+.3f} on average ({min(sh):+.3f} to {max(sh):+.3f})")

    say("\n  (b) is the way a long hold ends the QB's own? shares of his long holds, season to next, 2022-2024, 60+ long holds")
    rng = np.random.default_rng(324)

    def mix(x):
        t = x.group_by("season", "qb").agg(
            c("long").sum().alias("n"), ((c("away")) * c("long")).sum().alias("a"), ((c("qb_scramble") == 1) * c("long")).sum().alias("sc"),
            ((c("sack") == 1) * c("long")).sum().alias("sk"), c("posteam").mode().first().alias("team")).filter(c("n") >= 60)
        t = t.with_columns((c("a") / c("n")).alias("away"), (c("sc") / c("n")).alias("scramble"), (c("sk") / c("n")).alias("sack"))
        return level(t, ["away", "scramble", "sack"])

    cols = [("away", "throwaway share"), ("scramble", "scramble share"), ("sack", "sack share")]
    table(pairs(mix(long)), cols, rng, "")
    say("    planted check: a QB's own throwaway habit added (spread between QBs of the size shown, in shares of long holds)")
    qb = K.codes(long["qb"])
    for sd in (0.0, 0.03, 0.06):
        e = (np.random.default_rng(4).standard_normal(qb.max() + 1) * sd)[qb]
        u = np.random.default_rng(5).random(long.height)
        f = long["away"].to_numpy().copy()
        f[(e > 0) & ~f & (u < e)] = True
        f[(e < 0) & f & (u < -e / away.mean())] = False
        p = pairs(mix(long.with_columns(pl.Series("away", f))))
        say(f"      spread {100 * sd:.0f} points: stayers {K.corr(p.filter(c('team') == c('team_n'))['away'], p.filter(c('team') == c('team_n'))['away_n']):+.2f}, movers {K.corr(p.filter(c('team') != c('team_n'))['away'], p.filter(c('team') != c('team_n'))['away_n']):+.2f}")


def h323c(d):
    say("\n  (c) do held-ball interceptions say something about the receivers? 2016-2024, team-games, separation in the next three games")
    ngs = pl.read_parquet(K.DATA / "raw" / "nflverse" / "ngs_receiving" / "ngs_receiving.parquet").filter(c("season") <= K.LAST, c("week") > 0, c("season_type") == "REG")
    ngs = ngs.with_columns(c("team_abbr").replace(K.FRANCHISE))
    sep = ngs.group_by("season", c("team_abbr").alias("posteam"), "week").agg(((c("avg_separation") * c("targets")).sum() / c("targets").sum()).alias("sep"))
    sep = sep.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
    x = d.with_columns(((c("interception") == 1) & (c("time_to_throw") >= 3)).fill_null(False).alias("held"),
                       ((c("interception") == 1) & (c("time_to_throw") < 3)).fill_null(False).alias("quick"))
    g = x.group_by("season", "posteam", "week").agg(c("held").sum(), c("quick").sum()).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
    g = g.join(sep, on=["season", "posteam", "week"], how="left").sort("season", "posteam", "week")
    rows = []
    for (s, t), h in g.group_by(["season", "posteam"], maintain_order=True):
        v = h["sep"].to_numpy()
        for i in range(2, len(v) - 1):
            later, before = v[i + 1:i + 4], v[:i]
            if np.isfinite(later).sum() and np.isfinite(before).sum() >= 2:
                rows.append((s, t, np.nanmean(later) - np.nanmean(before), np.nanmean(before), int(h["held"][i]), int(h["quick"][i]), v[i] if np.isfinite(v[i]) else np.nan))
    r = pl.DataFrame(rows, schema=["season", "team", "later", "before", "held", "quick", "now"], orient="row")
    say(f"    team-games {r.height}; with a held-ball interception {(r['held'] > 0).sum()}, with a quick one only {((r['quick'] > 0) & (r['held'] == 0)).sum()}")
    r = r.filter((c("held") > 0) | (c("quick") > 0))
    y = r["later"].to_numpy()
    held = (r["held"] > 0).to_numpy().astype(float)
    x0 = np.column_stack([np.ones(r.height), r["before"].to_numpy(), held])
    grp = K.codes(r.select(pl.concat_str(["season", "team"], separator="|")).to_series())
    season = r["season"].to_numpy()

    def stat(rows, x=x0, y=y):
        return np.linalg.lstsq(x[rows], y[rows], rcond=None)[0][2]

    now = stat(np.arange(len(y)))
    lo, hi = K.boot_stat(stat, grp, 500)
    rng = np.random.default_rng(325)

    def shuffled():
        xs = x0.copy()
        for s in np.unique(season):
            i = np.flatnonzero(season == s)
            xs[i, 2] = held[rng.permutation(i)]
        return xs

    null = [stat(np.arange(len(y)), shuffled()) for _ in range(19)]
    say(f"    among games with an interception: later separation after a held-ball one against after quick ones only {now:+.3f} yards [{lo:+.3f}, {hi:+.3f}]; copies {min(null):+.3f} to {max(null):+.3f}")
    say(f"    (separation spread between team-games about {np.nanstd(r['now']):.2f} yards)")
    for size in (0.0, -0.05, -0.10):
        xs = shuffled()
        yy = y + size * xs[:, 2]
        lo, hi = K.boot_stat(lambda rows: stat(rows, xs, yy), grp, 300)
        say(f"    planted check: {size:+.2f} yards after a shuffled held flag -> {stat(np.arange(len(y)), xs, yy):+.3f} [{lo:+.3f}, {hi:+.3f}]")


def i1120():
    say("\n== I1120: avoiding pressure against handling it, PFR's charting 2018-2024 ==")
    p = K.raw("pfr_week_pass", range(2018, K.LAST + 1)).filter(c("game_type") == "REG")
    p = p.group_by("season", "pfr_player_id").agg(c("times_pressured").sum().alias("pr"), c("times_sacked").sum().alias("sk"), c("team").mode().first().alias("team"))
    ids = pl.read_parquet(K.DATA / "raw" / "nflverse" / "players" / "players.parquet") if (K.DATA / "raw" / "nflverse" / "players" / "players.parquet").exists() else K.raw("players", [K.LAST])
    ids = ids.select(c("pfr_id").alias("pfr_player_id"), c("gsis_id").alias("qb")).drop_nulls().unique("pfr_player_id")
    db = K.dropbacks(range(2018, K.LAST + 1)).group_by("season", "qb").agg(pl.len().alias("n"), c("sack").sum().alias("sacks"))
    t = p.with_columns(c("season").cast(pl.Int32)).join(ids, on="pfr_player_id").join(db, on=["season", "qb"]).filter(c("n") >= 150, c("pr") > 0)
    t = t.with_columns((c("pr") / c("n")).alias("avoid"), (c("sk") / c("pr")).alias("handle"), (c("sk") / c("n")).alias("sacks_db"))
    say(f"  QB-seasons {t.height}; PFR's sacks add to {int(t['sk'].sum()):,} against play-by-play's {int(t['sacks'].sum()):,}")
    t = level(t, ["avoid", "handle", "sacks_db"])
    p = pairs(t)
    rng = np.random.default_rng(1120)
    for tag, sub in (("all 2018-2024", p), ("both seasons 2018-2022", p.filter(c("season") <= 2021)), ("both seasons 2023-2024", p.filter(c("season") >= 2023))):
        st, mv = sub.filter(c("team") == c("team_n")), sub.filter(c("team") != c("team_n"))
        say(f"  {tag}: {st.height} stayer pairs, {mv.height} mover pairs")
        kept = {}
        for col, name in (("avoid", "pressures a dropback"), ("handle", "sacks a pressure"), ("sacks_db", "sacks a dropback")):
            a, b = K.corr(st[col], st[col + "_n"]), K.corr(mv[col], mv[col + "_n"]) if mv.height >= 8 else np.nan
            null = [K.corr(mv[col], rng.permutation(mv[col + "_n"].to_numpy())) for _ in range(19)] if mv.height >= 8 else [np.nan]
            kept[col] = b / a
            say(f"      {name:<22} stayers {a:+.2f}, movers {b:+.2f} (copies up to {np.nanmax(null):+.2f}), kept {100 * b / a:.0f}%")
        if mv.height >= 8:
            boot = []
            for _ in range(2000):
                i, j = rng.integers(0, st.height, st.height), rng.integers(0, mv.height, mv.height)
                v = {col: K.corr(mv[col].to_numpy()[j], mv[col + "_n"].to_numpy()[j]) / K.corr(st[col].to_numpy()[i], st[col + "_n"].to_numpy()[i]) for col in ("avoid", "handle")}
                boot.append(v["avoid"] - v["handle"])
            diff_abs = []
            for _ in range(2000):
                j = rng.integers(0, mv.height, mv.height)
                diff_abs.append(K.corr(mv["avoid"].to_numpy()[j], mv["avoid_n"].to_numpy()[j]) - K.corr(mv["handle"].to_numpy()[j], mv["handle_n"].to_numpy()[j]))
            say(f"      avoiding kept minus handling kept: {100 * (kept['avoid'] - kept['handle']):+.0f} points [{100 * np.nanpercentile(boot, 5):+.0f}, {100 * np.nanpercentile(boot, 95):+.0f}]; movers' repeat, avoiding minus handling [{np.nanpercentile(diff_abs, 5):+.2f}, {np.nanpercentile(diff_abs, 95):+.2f}]")
    mv = p.filter(c("team") != c("team_n"))
    say(f"  planted check: the movers' next-season values replaced by a copy of this season's plus noise (true repeat 0.0, 0.3, 0.6; {mv.height} pairs, 500 draws)")
    for r in (0.0, 0.3, 0.6):
        x = [K.corr(a, r * a + np.sqrt(1 - r * r) * b) for a, b in (np.random.default_rng(i).standard_normal((2, mv.height)) for i in range(500))]
        say(f"      true {r:.1f}: found {np.mean(x):+.2f}, middle 90% {np.percentile(x, 5):+.2f} to {np.percentile(x, 95):+.2f}")


def i1121(d):
    say("\n== I1121: does a QB's rate of going off script travel, and do his results there? 2022-2024 ==")
    s = d.filter(c("season") >= 2022)
    s = s.with_columns((c("read_thrown").is_in(["SD", "CHK"]).fill_null(False) | c("is_throw_away").fill_null(False) | (c("qb_scramble") == 1)).alias("off"))
    t = s.group_by("season", "qb").agg(pl.len().alias("n"), c("off").mean().alias("share"), c("epa").filter(c("off")).mean().alias("points"),
                                       c("off").sum().alias("n_off"), c("posteam").mode().first().alias("team"), c("passer_player_name").drop_nulls().mode().first().alias("name"))
    t = t.filter(c("n") >= 150)
    named = t.with_columns((c("share") - c("share").mean().over("season")).alias("share_vs"), (c("points") - c("points").mean().over("season")).alias("points_vs"))
    t = level(t, ["share", "points"])
    say(f"  QB-seasons {t.height}; off-script dropbacks {int(t['n_off'].sum()):,}; league share {100 * s['off'].mean():.1f}%")
    p = pairs(t)
    rng = np.random.default_rng(1121)
    table(p, [("share", "off-script share"), ("points", "points a dropback there")], rng, "")
    a, ap, b, bp = (p[x].to_numpy() for x in ("share", "share_n", "points", "points_n"))
    boot = [K.corr(a[i], ap[i]) - K.corr(b[i], bp[i]) for i in (rng.integers(0, p.height, p.height) for _ in range(2000))]
    say(f"  all {p.height} pairs: share repeats {K.corr(a, ap):+.2f}, points {K.corr(b, bp):+.2f}; difference {K.corr(a, ap) - K.corr(b, bp):+.2f} [{np.percentile(boot, 5):+.2f}, {np.percentile(boot, 95):+.2f}]")
    say("  planted check: a QB's own points there (spread between QBs shown) added to each off-script dropback")
    qb = K.codes(s["qb"])
    for sd in (0.0, 0.10, 0.25):
        e = (np.random.default_rng(6).standard_normal(qb.max() + 1) * sd)[qb]
        u = s.with_columns(pl.Series("e", e)).group_by("season", "qb").agg(pl.len().alias("n"), (c("epa") + c("e")).filter(c("off")).mean().alias("points"), c("posteam").mode().first().alias("team")).filter(c("n") >= 150)
        q = pairs(level(u, ["points"]))
        say(f"      spread {sd:.2f} points: repeat {K.corr(q['points'], q['points_n']):+.2f} ({q.height} pairs)")
    say("\n  The CEO's two names, read once after the measure was fixed (against that season's QB average):")
    for r in named.filter(c("name").is_in(["L.Jackson", "J.Allen"])).sort("name", "season").iter_rows(named=True):
        rank_s = (named.filter(c("season") == r["season"])["share"] > r["share"]).sum() + 1
        rank_p = (named.filter(c("season") == r["season"])["points"] > r["points"]).sum() + 1
        total = named.filter(c("season") == r["season"]).height
        say(f"      {r['name']:<10}{r['season']}: off script {100 * r['share']:.1f}% ({100 * r['share_vs']:+.1f}; {rank_s} of {total}), points there {r['points']:+.2f} ({r['points_vs']:+.2f}; {rank_p} of {total})")


def main():
    d = K.dropbacks(range(2016, 2025))
    h323(d)
    h323c(d)
    i1120()
    i1121(d)


if __name__ == "__main__":
    main()
