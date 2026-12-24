# ruff: noqa: E501
"""Group 2a: H320 (time to throw and pressure), H317 and H322 (fast pressures), I1122 (blitz and QB changes).

Rules fixed before any number: a sack counts as a pressure; fast = pressure with a time to throw
under 1.5 seconds (sacks almost never have a time, so fast sacks are mostly invisible). H320:
2017-2024, QB-season halves (odd and even games): rates on one half, his time and depth from his
throws in the other half; line = the team's pressure (or sack) rate the season before, opponent =
what those defenses got against everyone else. "Heavily" = time explains a quarter or more of what
the others leave. H317: five rushers or fewer. H322: six or more. Both on 2016-2024, with
2022-2024 beside. I1122: 2022-2024, the same team before and after a QB change (within a season,
or next season with head coach and coordinator kept); blitz (charted) against four-man rushes.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say
from g1_read import person


def r2(x, y):
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    res = y - x @ beta
    return 1 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum(), res


def partial(base, t, y, noise=0.0):
    """Share of what the base inputs leave that the time explains (raw, and with sampling noise taken out)."""
    rb, eb = r2(base, y)
    rf, ef = r2(np.column_stack([base, t]), y)
    vb, vf = (eb ** 2).mean(), (ef ** 2).mean()
    return (vb - vf) / vb, (vb - vf) / max(vb - noise, 1e-12)


def h320(d):
    say("== H320: time to throw and pressure or sacks, 2017-2024 ==")
    d = d.with_columns((c("week") % 2).alias("half"), (c("thrown") & c("time_to_throw").is_not_null()).alias("timed"))
    g = d.group_by("season", "posteam", "defteam", "game_id").agg(c("pressure").sum().alias("p"), c("sack").sum().alias("s"), pl.len().alias("n"))
    team = g.group_by("season", "posteam").agg((c("p").sum() / c("n").sum()).alias("line_p"), (c("s").sum() / c("n").sum()).alias("line_s"))
    team = team.with_columns((c("season") + 1).alias("season"))
    dfn = g.group_by("season", "defteam").agg(c("p").sum().alias("P"), c("s").sum().alias("S"), c("n").sum().alias("N"))
    opp = g.join(dfn, on=["season", "defteam"]).with_columns(((c("P") - c("p")) / (c("N") - c("n"))).alias("opp_p"), ((c("S") - c("s")) / (c("N") - c("n"))).alias("opp_s"))
    d = d.join(opp.select("game_id", "posteam", "opp_p", "opp_s"), on=["game_id", "posteam"], how="left")
    half = d.group_by("season", "qb", "half").agg(
        pl.len().alias("n"), c("pressure").mean().alias("press"), c("sack").mean().alias("sackr"),
        c("time_to_throw").filter(c("timed")).mean().alias("ttt"), c("time_to_throw").filter(c("timed") & (c("pressure") == 0)).mean().alias("clean_ttt"),
        c("air_yards").filter(c("thrown")).mean().alias("depth"), c("posteam").mode().first().alias("posteam"),
        c("opp_p").mean(), c("opp_s").mean())
    other = half.select("season", "qb", (1 - c("half")).alias("half"), c("ttt").alias("x_ttt"), c("clean_ttt").alias("x_clean"), c("depth").alias("x_depth"), c("n").alias("x_n"))
    t = half.join(other, on=["season", "qb", "half"]).join(team, on=["season", "posteam"]).filter(c("n") >= 75, c("x_n") >= 75, c("season") >= 2017)
    t = t.drop_nulls(["x_ttt", "x_clean", "x_depth"])
    season = t["season"].to_numpy()
    qb = t["qb"].to_numpy()
    say(f"QB-season halves with 75+ dropbacks in both halves: {t.height} ({len(set(zip(qb, season)))} QB-seasons)")

    def level(v):
        means = {s: v[season == s].mean() for s in np.unique(season)}
        return v - np.array([means[s] for s in season])

    rng = np.random.default_rng(320)
    for outcome, line, ov, label in (("press", "line_p", "opp_p", "pressure rate"), ("sackr", "line_s", "opp_s", "sack rate")):
        y = level(t[outcome].to_numpy())
        base = np.column_stack([np.ones(t.height), level(t[line].to_numpy()), level(t[ov].to_numpy()), level(t["x_depth"].to_numpy())])
        noise = float((t[outcome].to_numpy() * (1 - t[outcome].to_numpy()) / t["n"].to_numpy()).mean())
        for tcol, tlabel in (("x_ttt", "time on his other throws"), ("x_clean", "time on his other unpressured throws")):
            x = level(t[tcol].to_numpy())
            raw, clean = partial(base, x, y, noise)
            ci = K.boot_stat(lambda r, x=x: partial(base[r], x[r], y[r], noise)[0], qb, 500)
            ci2 = K.boot_stat(lambda r, x=x: partial(base[r], x[r], y[r], noise)[1], qb, 500)
            null = []
            for _ in range(19):
                xs = x.copy()
                for s in np.unique(season):
                    idx = np.flatnonzero(season == s)
                    xs[idx] = x[rng.permutation(idx)]
                null.append(partial(base, xs, y, noise)[0])
            beta = np.linalg.lstsq(np.column_stack([base, x]), y, rcond=None)[0][-1]
            say(f"  {label:<14} {tlabel:<38} explains {100 * raw:.1f}% of what the rest leaves [{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]; with sampling noise removed {100 * clean:.1f}% [{100 * ci2[0]:.1f}, {100 * ci2[1]:.1f}]; copies up to {100 * max(null):.1f}%")
            say(f"      +0.1 s of usual time goes with {100 * 0.1 * beta:+.2f} points of {label}; sampling noise is {100 * noise / (r2(base, y)[1] ** 2).mean():.0f}% of the leftover spread")
        # planted: a fake time effect worth a set share of the leftover
        x = level(t["x_ttt"].to_numpy())
        xs = x.copy()
        for s in np.unique(season):
            idx = np.flatnonzero(season == s)
            xs[idx] = x[np.random.default_rng(1).permutation(idx)]
        _, res = r2(base, y)
        for share in (0.0, 0.05, 0.25):
            k = np.sqrt(share / (1 - share) * (res ** 2).mean()) / xs.std() if share else 0.0
            yy = y + k * xs
            say(f"      planted check ({label}): a shuffled time worth {100 * share:.0f}% added -> found {100 * partial(base, xs, yy)[0]:.1f}%")

    say("\n  QBs who changed team (QB-season, 200+ dropbacks):")
    q = d.group_by("season", "qb").agg(pl.len().alias("n"), c("pressure").mean().alias("press"), c("sack").mean().alias("sackr"),
                                       c("time_to_throw").filter(c("timed")).mean().alias("ttt"), c("posteam").mode().first().alias("team")).filter(c("n") >= 200)
    for col in ("press", "sackr", "ttt"):
        q = q.with_columns((c(col) - c(col).mean().over("season")).alias(col))
    p = q.join(q.with_columns((c("season") - 1).alias("season")), on=["season", "qb"], suffix="_n")
    for lab, sub in (("stayed", p.filter(c("team") == c("team_n"))), ("moved", p.filter(c("team") != c("team_n")))):
        v = {k: K.corr(sub[k], sub[k + "_n"]) for k in ("ttt", "press", "sackr")}
        change = K.corr(sub["ttt_n"] - sub["ttt"], sub["press_n"] - sub["press"])
        boot = [K.corr((sub["ttt_n"] - sub["ttt"]).to_numpy()[i], (sub["press_n"] - sub["press"]).to_numpy()[i]) for i in (rng.integers(0, sub.height, sub.height) for _ in range(1000))]
        say(f"    {lab:<7}{sub.height:>4} pairs: repeat of time {v['ttt']:+.2f}, pressure {v['press']:+.2f}, sacks {v['sackr']:+.2f}; change in time against change in pressure {change:+.2f} [{np.percentile(boot, 5):+.2f}, {np.percentile(boot, 95):+.2f}]")


def centers(d):
    """The center on the field, by roster position."""
    r = K.raw("weekly_rosters", range(2016, K.LAST + 1)).select("season", c("gsis_id").alias("center"), "depth_chart_position")
    r = r.filter(c("depth_chart_position") == "C").select(c("season").cast(pl.Int32), "center").unique()
    long = d.select("game_id", "play_id", "season", c("offense_players").str.split(";").alias("center")).explode("center")
    long = long.join(r, on=["season", "center"], how="inner")
    one = long.group_by("game_id", "play_id").agg(c("center").first(), pl.len().alias("k")).filter(c("k") == 1).drop("k")
    return d.join(one, on=["game_id", "play_id"], how="left")


def season_table(d, key, col, min_n):
    t = d.group_by("season", key).agg(pl.len().alias("n"), c(col).mean().alias("v"), c("posteam").mode().first().alias("team"),
                                      c("qb").mode().first().alias("qb1")).filter(c("n") >= min_n, c(key).is_not_null())
    return t.with_columns((c("v") - c("v").mean().over("season")).alias("v"))


def nxt(t, key):
    return t.join(t.with_columns((c("season") - 1).alias("season")), on=["season", key], suffix="_n")


def pair_line(label, p, rng):
    r = K.corr(p["v"], p["v_n"])
    if p.height < 8 or not np.isfinite(r):
        say(f"    {label:<44}{p.height:>4} pairs: too few")
        return r
    a, b = p["v"].to_numpy(), p["v_n"].to_numpy()
    boot = [K.corr(a[i], b[i]) for i in (rng.integers(0, p.height, p.height) for _ in range(1000))]
    null = [K.corr(a, rng.permutation(b)) for _ in range(19)]
    say(f"    {label:<44}{p.height:>4} pairs: {r:+.2f} [{np.nanpercentile(boot, 5):+.2f}, {np.nanpercentile(boot, 95):+.2f}], copies up to {max(null):+.2f}")
    return r


def fast_tables(d):
    d = d.filter(c("rushers").is_not_null(), c("offense_players").is_not_null() | (c("season") >= 2016))
    d = d.with_columns(((c("pressure") == 1) & (c("time_to_throw") < 1.5)).fill_null(False).cast(pl.Float64).alias("fast"),
                       ((c("pressure") == 1) & (c("time_to_throw") >= 1.5)).fill_null(False).alias("slow"))
    say("\n== The shared table: how much is visible ==")
    for lab, sub in (("five rushers or fewer", d.filter(c("rushers") <= 5)), ("six or more", d.filter(c("rushers") >= 6))):
        pr = sub.filter(c("pressure") == 1)
        say(f"  {lab}: {sub.height:,} dropbacks, {pr.height:,} pressures, {int(sub['fast'].sum()):,} under 1.5 s ({100 * sub['fast'].mean():.2f}% of dropbacks), "
            f"{int(pr['time_to_throw'].is_null().sum()):,} pressures with no time ({int((pr['sack'] == 1).sum()):,} sacks)")
    f = d.filter(c("season") >= 2022, c("n_blitzers").is_not_null(), c("pressure") == 1, c("time_to_throw").is_not_null())
    fastb = (f["time_to_throw"] < 1.5).to_numpy()
    blitz = (f["n_blitzers"] > 0).to_numpy().astype(float)
    game = f["game_id"].to_numpy()
    diff = blitz[fastb].mean() - blitz[~fastb].mean()
    lo, hi = K.boot_stat(lambda r: blitz[r][fastb[r]].mean() - blitz[r][~fastb[r]].mean(), game, 500)
    say(f"  2022-2024: a blitz on {100 * blitz[fastb].mean():.0f}% of {int(fastb.sum())} fast pressures against {100 * blitz[~fastb].mean():.0f}% of slower ones: {100 * diff:+.1f} points [{100 * lo:+.1f}, {100 * hi:+.1f}]")
    return d


def h317(d):
    say("\n== H317: fast pressures when the rushers don't outnumber (five or fewer): the QB's or the center's habit? ==")
    d = centers(d.filter(c("rushers") <= 5))
    say(f"  center identified on {100 * d['center'].is_not_null().mean():.0f}% of these dropbacks")
    rng = np.random.default_rng(317)
    for years, tag in ((range(2016, 2025), "2016-2024"), (range(2022, 2025), "2022-2024")):
        s = d.filter(c("season").is_in(list(years)))
        say(f"  {tag}: {int(s['fast'].sum())} fast pressures")
        for key, lab in (("qb", "QB"), ("center", "center")):
            t = season_table(s, key, "fast", 200)
            p = nxt(t, key)
            pair_line(f"{lab}: same team next season", p.filter(c("team") == c("team_n")), rng)
            pair_line(f"{lab}: new team", p.filter(c("team") != c("team_n")), rng)
            if key == "center":
                pair_line("center: same team, new main QB", p.filter(c("team") == c("team_n"), c("qb1") != c("qb1_n")), rng)
    say("\n  Planted check (2016-2024, QB kept on his team): a fake QB habit of the size shown added to the fast-pressure chance")
    s = d.select("season", "qb", "posteam", "fast")
    qbs = K.codes(s["qb"])
    for sd in (0.0, 0.003, 0.006, 0.012):
        eff = np.random.default_rng(2).standard_normal(qbs.max() + 1) * sd
        p_ = s["fast"].to_numpy().copy()
        u = np.random.default_rng(3).random(len(p_))
        e = eff[qbs]
        p_[(e > 0) & (p_ == 0) & (u < e)] = 1
        p_[(e < 0) & (p_ == 1) & (u < -e / 0.012)] = 0
        t = season_table(s.with_columns(pl.Series("fast", p_), c("qb").alias("qb0")), "qb", "fast", 200) if False else None
        x = s.with_columns(pl.Series("fast", p_)).group_by("season", "qb").agg(pl.len().alias("n"), c("fast").mean().alias("v"), c("posteam").mode().first().alias("team")).filter(c("n") >= 200)
        x = x.with_columns((c("v") - c("v").mean().over("season")).alias("v"))
        pp = nxt(x, "qb").filter(c("team") == c("team_n"))
        say(f"    a spread between QBs of {100 * sd:.1f} points a dropback: repeat {K.corr(pp['v'], pp['v_n']):+.2f} ({pp.height} pairs)")


def h322(d):
    say("\n== H322: six or more rushers (outnumbered): does the rate belong to the offense's play caller? ==")
    st = K.staff().filter(c("season") >= 2016)
    st = st.with_columns(c("hc_open").map_elements(person, return_dtype=pl.String).alias("hc"), c("oc_open").map_elements(person, return_dtype=pl.String).alias("oc"),
                         c("dc_open").map_elements(person, return_dtype=pl.String).alias("dc")).with_columns(c("oc").fill_null(c("hc")))
    st = st.select(c("team").alias("team"), c("season").cast(pl.Int32), "hc", "oc", "dc", (c("hc_changed") | c("oc_changed")).alias("off_mid"), c("dc_changed").alias("def_mid"))
    rng = np.random.default_rng(322)
    for col, what in (("pressure", "pressure rate"), ("fast", "fast-pressure rate")):
        for years, tag in ((range(2016, 2025), "2016-2024"), (range(2022, 2025), "2022-2024")):
            s = d.filter(c("rushers") >= 6, c("season").is_in(list(years)))
            say(f"  {what}, {tag}: {s.height:,} dropbacks, about {s.height // s.select('season', 'posteam').n_unique()} a team-season")
            t = season_table(s, "posteam", col, 20).with_columns(c("posteam").alias("team")).join(st, on=["team", "season"]).filter(~c("off_mid"))
            p = nxt(t, "posteam")
            same = (c("hc") == c("hc_n")) & (c("oc") == c("oc_n"))
            a = pair_line("offense: caller kept, new main QB", p.filter(same, c("qb1") != c("qb1_n")), rng)
            tq = season_table(s, "qb", col, 20).join(st, on=["team", "season"]).filter(~c("off_mid"))
            q = nxt(tq, "qb")
            b = pair_line("offense: QB kept, caller changed", q.filter((c("team") != c("team_n")) | ~same), rng)
            pair_line("offense: both kept", p.filter(same, c("qb1") == c("qb1_n")), rng)
            td = season_table(s.with_columns(c("posteam").alias("off"), c("defteam").alias("posteam")), "posteam", col, 20).with_columns(c("posteam").alias("team")).join(st, on=["team", "season"]).filter(~c("def_mid"))
            pd_ = nxt(td, "posteam")
            pair_line("defense: coordinator kept", pd_.filter(c("dc") == c("dc_n")), rng)
            pair_line("defense: coordinator changed", pd_.filter(c("dc") != c("dc_n")), rng)
    say("  Planted check (2016-2024): a fake habit of the offense's caller added to pressure on six-plus rushes; repeat on 'caller kept, new main QB'")
    s = d.filter(c("rushers") >= 6, c("pressure").is_not_null()).with_columns(c("posteam").alias("team")).join(st, on=["team", "season"], how="left")
    key = K.codes(s.select(pl.concat_str(["posteam", "hc", "oc"], separator="|", ignore_nulls=True)).to_series())
    for sd in (0.0, 0.05, 0.10, 0.15):
        out = []
        for k in range(20):
            r = np.random.default_rng(k)
            e = (r.standard_normal(key.max() + 1) * sd)[key]
            y = s["pressure"].to_numpy().copy()
            u = r.random(len(y))
            y[(e > 0) & (y == 0) & (u < e / (1 - y.mean()))] = 1
            y[(e < 0) & (y == 1) & (u < -e / y.mean())] = 0
            t = season_table(s.with_columns(pl.Series("v0", y)), "posteam", "v0", 20).with_columns(c("posteam").alias("team")).join(st, on=["team", "season"]).filter(~c("off_mid"))
            pr = nxt(t, "posteam").filter(c("hc") == c("hc_n"), c("oc") == c("oc_n"), c("qb1") != c("qb1_n"))
            out.append(K.corr(pr["v"], pr["v_n"]))
        say(f"    a spread between callers of {100 * sd:.0f} points: repeat averages {np.mean(out):+.2f}")

    six = d.filter(c("pressure").is_not_null()).with_columns((c("rushers") >= 6).alias("six"))
    for col, what in (("pressure", "pressure"), ("fast", "fast pressure")):
        y, f, g = six[col].to_numpy().astype(float), six["six"].to_numpy(), six["game_id"].to_numpy()
        lo, hi = K.boot_stat(lambda r: y[r][f[r]].mean() - y[r][~f[r]].mean(), g, 300)
        say(f"  six or more against five or fewer, {what}: {100 * y[f].mean():.1f}% against {100 * y[~f].mean():.1f}% ({100 * (y[f].mean() - y[~f].mean()):+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}])")


def qb_change_pairs(d):
    """Same team, two main QBs: within a season (60+ dropbacks each), or next season with the staff kept."""
    st = K.staff().filter(c("season") >= 2022).with_columns(c("oc_open").fill_null(c("hc_open")).alias("oc"))
    st = st.select(c("team").alias("posteam"), c("season").cast(pl.Int32), c("hc_open").alias("hc"), "oc")
    q = d.group_by("season", "posteam", "qb").agg(pl.len().alias("n")).filter(c("n") >= 60).sort("season", "posteam", "n", descending=[False, False, True])
    pairs = []
    for (s, t), g in q.group_by(["season", "posteam"], maintain_order=True):
        qbs = g["qb"].to_list()
        if len(qbs) >= 2:
            pairs.append(((s, t, qbs[0]), (s, t, qbs[1]), "within"))
    main = q.unique(["season", "posteam"], keep="first", maintain_order=True)
    j = main.join(main.with_columns((c("season") - 1).alias("season")), on=["season", "posteam"], suffix="_n").join(st, on=["season", "posteam"]).join(
        st.with_columns((c("season") - 1).alias("season")), on=["season", "posteam"], suffix="_n")
    for r in j.filter(c("qb") != c("qb_n"), c("hc") == c("hc_n"), c("oc") == c("oc_n")).iter_rows(named=True):
        pairs.append(((r["season"], r["posteam"], r["qb"]), (r["season"] + 1, r["posteam"], r["qb_n"]), "next season"))
    return pairs


def i1122(d):
    say("\n== I1122: when the QB changes, does pressure move more on blitzes than on four-man rushes? ==")
    d = d.filter(c("season") >= 2022, c("n_blitzers").is_not_null(), c("rushers").is_not_null(), c("pressure").is_not_null())
    d = d.with_columns(pl.when(c("n_blitzers") > 0).then(1).when((c("n_blitzers") == 0) & (c("rushers") == 4)).then(0).otherwise(None).alias("blitz"))
    d = d.filter(c("blitz").is_not_null())
    pairs = qb_change_pairs(d)
    by = {}
    for (s, t, q, gid), g in d.group_by(["season", "posteam", "qb", "game_id"]):
        x = g.select("blitz", "pressure").to_numpy()
        by.setdefault((s, t, q), []).append((int((x[:, 0] == 1).sum()), x[x[:, 0] == 1, 1].sum(), int((x[:, 0] == 0).sum()), x[x[:, 0] == 0, 1].sum()))
    arrs = [(np.array(by[a], float), np.array(by[b], float), kind) for a, b, kind in pairs if a in by and b in by]
    arrs = [(a, b, k) for a, b, k in arrs if min(a[:, 0].sum(), b[:, 0].sum()) >= 15]
    say(f"  pairs of QBs: {len(arrs)} ({sum(k == 'within' for *_, k in arrs)} within a season)")

    def parts(a, b):
        out = []
        for i_n, i_p in ((0, 1), (2, 3)):
            na, nb = a[:, i_n].sum(), b[:, i_n].sum()
            pa, pb = a[:, i_p].sum() / na, b[:, i_p].sum() / nb
            pool = (a[:, i_p].sum() + b[:, i_p].sum()) / (na + nb)
            out.append((pa - pb) ** 2 - pool * (1 - pool) * (1 / na + 1 / nb) * (na + nb) / (na + nb - 1))
        return out

    def stat(rows):
        v = np.array(rows).mean(0)
        sd = np.sign(v) * np.sqrt(np.abs(v))
        return 100 * (sd[0] - sd[1]), 100 * sd[0], 100 * sd[1]

    real = [parts(a, b) for a, b, _ in arrs]
    gap, blitz_sd, four_sd = stat(real)
    rng = np.random.default_rng(1122)
    boot = [stat([real[i] for i in rng.integers(0, len(real), len(real))])[0] for _ in range(2000)]
    say(f"  spread of the QB-to-QB change beyond chance: blitzes {blitz_sd:+.1f} points of pressure rate, four-man {four_sd:+.1f}; gap {gap:+.1f} [{np.percentile(boot, 5):+.1f}, {np.percentile(boot, 95):+.1f}]")

    def shuffled(seed, add=0.0):
        r = np.random.default_rng(seed)
        out = []
        for a, b, _ in arrs:
            both = np.vstack([a, b])
            i = r.permutation(len(both))
            x, y = both[i[:len(a)]].copy(), both[i[len(a):]].copy()
            if add:
                e = r.standard_normal() * add
                x[:, 1] = np.clip(x[:, 1] + e * x[:, 0], 0, x[:, 0])
            if min(x[:, 0].sum(), y[:, 0].sum(), x[:, 2].sum(), y[:, 2].sum()) > 1:
                out.append(parts(x, y))
        return stat(out)[0]

    null = [shuffled(i) for i in range(19)]
    say(f"  19 copies (games dealt to the two QBs at random): {min(null):+.1f} to {max(null):+.1f}")
    for size in (0.0, 0.05, 0.10):
        v = [shuffled(100 + i, size) for i in range(40)]
        say(f"  planted check: a blitz-only QB effect with spread {100 * size:.0f} points -> gap averages {np.mean(v):+.1f}, above the copies' top in {100 * np.mean(np.array(v) > max(null)):.0f}% of 40 draws")


def main():
    d = K.dropbacks(range(2016, 2025))
    h320(d)
    f = fast_tables(d)
    h317(f)
    h322(f)
    i1122(d)


if __name__ == "__main__":
    main()
