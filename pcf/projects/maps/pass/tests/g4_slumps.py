# ruff: noqa: E501
"""I1118 then H315: what explains a good offense's worst four games? 2012-2024 (snap counts start 2012).

Good offense: its expected points a play in the games OUTSIDE the stretch ranks in the season's top ten.
Slump: the team's worst four games in a row. Lost = rest-of-season points a play minus the stretch's.
Parts (each = what the stretch had less the rest of that season):
  opponents   the defences' strength in their other games
  injuries    a different quarterback; regulars (half the snaps over their last four games) who played none
  turnovers   wide: giveaway points beyond the team's other games, after opponents and injuries;
              narrow: only the bounce of its own fumbles
  scheme      last, 2022-24: the offense's weakness against man, blitz, two-high and heavy boxes in OTHER
              seasons, times how much of each this opponent shows in its other games
Weights for opponents and injuries are fit on all team-games of the other seasons, team-season held.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say

SEASONS = range(2012, K.LAST + 1)
INPUTS = ["opp", "qb_out", "skill_out", "line_out"]
rng = np.random.default_rng(18)


def plays():
    d = K.pbp(SEASONS).filter(c("play_type").is_in(["pass", "run"]), c("epa").is_not_null(), c("two_point_attempt").fill_null(0) == 0,
                             c("qb_kneel").fill_null(0) == 0, c("qb_spike").fill_null(0) == 0)
    lost = (c("fumble_lost") == 1).fill_null(False)
    give = lost | (c("interception") == 1).fill_null(False)
    return d.with_columns(give.alias("give"), lost.alias("lostf"), (c("fumble") == 1).fill_null(False).alias("fum"))


def games():
    d = plays()
    fum = d.filter(c("fum"))
    p_lost = float(fum["lostf"].mean())
    swing = float(fum.filter(~c("lostf"))["epa"].mean() - fum.filter(c("lostf"))["epa"].mean())
    g = d.group_by("season", "week", "game_id", c("posteam").alias("team"), c("defteam").alias("opp_team")).agg(
        pl.len().alias("plays"), c("epa").sum().alias("epa_sum"), c("epa").filter(c("give")).sum().alias("give_sum"),
        c("fum").sum().alias("fums"), c("lostf").sum().alias("flost"))
    g = g.with_columns((c("epa_sum") / c("plays")).alias("y"), (c("give_sum") / c("plays")).alias("give"),
                       (-(c("flost") - p_lost * c("fums")) * swing / c("plays")).alias("bounce"))
    # opponent strength: what that defence allowed a play in its other games
    tot = g.group_by("season", "opp_team").agg(c("epa_sum").sum().alias("ds"), c("plays").sum().alias("dp"))
    g = g.join(tot, on=["season", "opp_team"]).with_columns(((c("ds") - c("epa_sum")) / (c("dp") - c("plays"))).alias("opp"))
    # quarterback: not the season's usual one
    qb = d.filter(c("qb_dropback") == 1, c("passer_player_id").is_not_null()).group_by("season", c("posteam").alias("team"), "game_id", "passer_player_id").len()
    qb = qb.sort("len", "passer_player_id", descending=True).unique(["season", "team", "game_id"], keep="first", maintain_order=True)
    usual = qb.group_by("season", "team", "passer_player_id").len(name="starts").sort("starts", "passer_player_id", descending=True).unique(["season", "team"], keep="first", maintain_order=True)
    qb = qb.join(usual.rename({"passer_player_id": "usual"}), on=["season", "team"]).select("game_id", "team", (c("passer_player_id") != c("usual")).cast(pl.Float64).alias("qb_out"))
    g = g.join(qb, on=["game_id", "team"], how="left")
    # regulars missing
    s = K.raw("snap_counts", SEASONS).filter(c("game_type") == "REG").with_columns(c("team").replace(K.FRANCHISE))
    s = s.filter(c("position").is_in(["WR", "TE", "RB", "FB", "T", "G", "C", "OL", "OT", "OG"]))
    out = []
    for (season, team), t in s.group_by(["season", "team"]):
        weeks = sorted(t["week"].unique())
        played = {w: dict(zip(x["pfr_player_id"], x["offense_pct"], strict=True)) for w in weeks for x in [t.filter(c("week") == w)]}
        pos = dict(zip(t["pfr_player_id"], t["position"], strict=True))
        for i, w in enumerate(weeks):
            prev = weeks[max(0, i - 4): i]
            skill = line = 0.0
            for p in {q for v in prev for q in played[v]}:
                share = np.mean([played[v].get(p, 0.0) for v in prev])
                if share >= 0.5 and not played[w].get(p, 0.0):
                    if pos[p] in ("WR", "TE", "RB", "FB"):
                        skill += share
                    else:
                        line += share
            out.append((season, w, team, skill, line))
    inj = pl.DataFrame(out, schema=["season", "week", "team", "skill_out", "line_out"], orient="row")
    g = g.join(inj.with_columns(c("season").cast(g["season"].dtype), c("week").cast(g["week"].dtype)), on=["season", "week", "team"], how="left")
    say(f"Team-games {g.height}; snap counts matched {g['skill_out'].is_not_null().mean():.1%}. Fumbles lost {p_lost:.0%}, a lost one costs {swing:.2f} points more than a kept one.")
    return g.with_columns(c("qb_out", "skill_out", "line_out").fill_null(0.0)).sort("season", "team", "week")


def weights(g, y):
    """Leave-that-season-out weights, team-season held."""
    z = g.select("season", "team", *INPUTS).with_columns(pl.Series("y", y))
    z = z.with_columns([(c(x) - c(x).mean().over("season", "team")).alias(x) for x in [*INPUTS, "y"]])
    out = {}
    for s in SEASONS:
        t = z.filter(c("season") != s)
        out[s] = np.linalg.lstsq(t.select(INPUTS).to_numpy(), t["y"].to_numpy(), rcond=None)[0]
    return out


def windows(g, y, give, extra):
    """Every four-in-a-row stretch of every team-season, with the rest of that season beside it."""
    cut = {}
    for s in SEASONS:
        t = g.filter(c("season") == s).group_by("team").agg((c("epa_sum").sum() / c("plays").sum()).alias("y")).sort("y", descending=True)
        cut[s] = float(t["y"][9])
    rows = []
    cols = {k: g[k].to_numpy().astype(float) for k in [*INPUTS, "plays", "bounce", *extra]}
    season, team = g["season"].to_numpy(), g["team"].to_numpy().astype(str)
    key = K.codes([f"{a}|{b}" for a, b in zip(season, team, strict=True)])
    for k in range(key.max() + 1):
        i = np.flatnonzero(key == k)
        for a in range(len(i) - 3):
            w, rest = i[a: a + 4], np.r_[i[:a], i[a + 4:]]
            wm = lambda v, idx: float(np.average(v[idx], weights=cols["plays"][idx]))  # noqa: E731
            rec = {"season": int(season[i[0]]), "team": team[i[0]], "good": wm(y, rest) >= cut[int(season[i[0]])], "start": a,
                   "lost": wm(y, rest) - wm(y, w), "give": wm(give, rest) - wm(give, w), "bounce": wm(cols["bounce"], rest) - wm(cols["bounce"], w)}
            for v in [*INPUTS, *extra]:
                rec[v] = wm(cols[v], w) - wm(cols[v], rest)
            rows.append(rec)
    return pl.DataFrame(rows)


def parts(t, wy, wg):
    """Lost points a play explained by each part (positive = explains some of the loss)."""
    b = np.array([wy[s] for s in t["season"]])
    bg = np.array([wg[s] for s in t["season"]])
    x = t.select(INPUTS).to_numpy()
    opp = -(b[:, 0] * x[:, 0])
    inj = -(b[:, 1:] * x[:, 1:]).sum(1)
    # giveaway points less the piece opponents and injuries already account for
    wide = t["give"].to_numpy() + (bg * x).sum(1)
    return {"opponents": opp, "injuries": inj, "turnovers (wide)": wide, "fumble bounce (narrow)": t["bounce"].to_numpy()}


def worst(w):
    return w.filter(c("good")).sort("lost", descending=True).unique(["season", "team"], keep="first", maintain_order=True).sort("season", "team")


def share(p, lost, teams):
    lo, hi = K.boot_ratio(p, lost, teams)
    return f"{100 * p.sum() / lost.sum():+.0f}% [{100 * lo:+.0f}, {100 * hi:+.0f}]"


def scheme(g):
    """2022-24: the fit value of each team-game, points a play."""
    d = K.dropbacks((2022, 2023, 2024))
    d = d.with_columns((c("defense_man_zone_type") == "MAN_COVERAGE").alias("man"), (c("n_blitzers") > 0).alias("blitz"),
                       c("defense_coverage_type").is_in(["COVER_2", "COVER_4", "COVER_6", "2_MAN", "COVER_9"]).alias("two"), (c("n_defense_box") >= 7).alias("box"))
    d = d.with_columns(pl.when(c("defense_coverage_type").is_null()).then(None).otherwise(c("two")).alias("two"))
    traits = ["man", "blitz", "two", "box"]
    fit = {}
    for s in (2022, 2023, 2024):
        other = d.filter(c("season") != s)
        for tr in traits:
            # coverage labels in 2022 exist only on throws, which would leak the outcome
            o = other.filter(c("season") >= 2023) if tr in ("man", "two") else other
            o = o.filter(c(tr).is_not_null())
            t = o.group_by("posteam").agg((c("epa").filter(c(tr)).mean() - c("epa").filter(~c(tr)).mean()).alias("diff"), c(tr).sum().alias("n"))
            league = float(o.filter(c(tr))["epa"].mean() - o.filter(~c(tr))["epa"].mean())
            t = t.with_columns(((c("diff") - league) * c("n") / (c("n") + 200)).alias("v")).select(c("posteam").alias("team"), "v")
            now = d.filter(c("season") == s, c(tr).is_not_null())
            by = now.group_by("defteam", "game_id").agg(c(tr).sum().alias("k"), pl.len().alias("m"))
            tot = by.group_by("defteam").agg(c("k").sum().alias("K"), c("m").sum().alias("M"))
            rate = float(by["k"].sum() / by["m"].sum())
            opp = by.join(tot, on="defteam").select("game_id", c("defteam").alias("opp_team"), ((c("K") - c("k")) / (c("M") - c("m")) - rate).alias("dev"))
            x = g.filter(c("season") == s).select("game_id", "team", "opp_team").join(t, on="team", how="left").join(opp, on=["game_id", "opp_team"], how="left")
            share_db = float(now.height / g.filter(c("season") == s)["plays"].sum())
            fit.setdefault(s, []).append(x.select("game_id", "team", (c("v").fill_null(0) * c("dev").fill_null(0) * share_db).alias(tr)))
    out = []
    for s, frames in fit.items():
        f = frames[0]
        for h in frames[1:]:
            f = f.join(h, on=["game_id", "team"])
        out.append(f.with_columns(pl.sum_horizontal(traits).alias("fit")).select("game_id", "team", "fit"))
    return pl.concat(out)


def main():
    g = games()
    y, give = g["y"].to_numpy(), g["give"].to_numpy()
    wy, wg = weights(g, y), weights(g, give)
    say("Weights (points a play, average over left-out seasons): " + ", ".join(f"{n} {np.mean([wy[s][i] for s in SEASONS]):+.3f}" for i, n in enumerate(INPUTS)))
    w = windows(g, y, give, [])
    sl = worst(w)
    teams = K.codes(sl["team"])
    lost = sl["lost"].to_numpy()
    say(f"\nGood offenses with a slump: {sl.height} team-seasons. Lost in the stretch: {lost.mean():.3f} points a play (about {lost.mean() * 63:.1f} points a game).")
    # what four in a row would lose if the season's games came in any order
    null = []
    keys = K.codes([f"{a}|{b}" for a, b in zip(g["season"], g["team"], strict=True)])
    for _ in range(19):
        order = np.lexsort((rng.random(g.height), keys))
        sg = pl.concat([g.select("season", "team", "week"), g[order].drop("season", "team", "week")], how="horizontal")
        null.append(worst(windows(sg, sg["y"].to_numpy(), sg["give"].to_numpy(), []))["lost"].mean())
    say(f"  Worst stretch when each team's games are put in random order: {np.mean(null):.3f} (19 copies {min(null):.3f} to {max(null):.3f}).")

    p = parts(sl, wy, wg)
    good = w.filter(c("good"))
    rand = good.with_columns(pl.Series("r", rng.random(good.height))).sort("r")
    draws = []
    for _ in range(19):
        pick = rand.with_columns(pl.Series("r", rng.random(rand.height))).sort("r").unique(["season", "team"], keep="first", maintain_order=True)
        draws.append({**{k: v.mean() for k, v in parts(pick, wy, wg).items()}, "lost": pick["lost"].mean()})
    say(f"  Random stretches of the same offenses lose {np.mean([d['lost'] for d in draws]):+.3f} a play on average.")
    say("\nShare of the lost points each part explains (90% interval resampling franchises):")
    for k, v in p.items():
        say(f"  {k}: {share(v, lost, teams)}; {v.mean():+.4f} a play, random stretches {min(d[k] for d in draws):+.4f} to {max(d[k] for d in draws):+.4f}")
    wide = p["opponents"] + p["injuries"] + p["turnovers (wide)"]
    narrow = p["opponents"] + p["injuries"] + p["fumble bounce (narrow)"]
    say(f"  all three, wide turnovers: {share(wide, lost, teams)}")
    say(f"  all three, fumble bounce only: {share(narrow, lost, teams)}")
    say(f"  opponents and injuries alone: {share(p['opponents'] + p['injuries'], lost, teams)}")

    say("\nRead against random stretches: (part in the slump less part in a random stretch) over (slump loss less random-stretch loss):")
    base = {k: float(np.mean([d[k] for d in draws])) for k in draws[0]}
    ex = lost - base["lost"]
    for k, v in p.items():
        say(f"  {k}: {share(v - base[k], ex, teams)}")
    say(f"  all three, wide turnovers: {share(wide - base['opponents'] - base['injuries'] - base['turnovers (wide)'], ex, teams)}")
    say(f"  all three, fumble bounce only: {share(narrow - base['opponents'] - base['injuries'] - base['fumble bounce (narrow)'], ex, teams)}")

    say("\nPlanted checks (a known loss put into the games, the whole thing re-run):")
    for name, col, size in (("opponents", "opp", 1.0), ("injuries: backup quarterback", "qb_out", 0.10)):
        x = g[col].to_numpy()
        x = x - x.mean() if col == "opp" else x
        for k in (0.0, 1.0):
            yy = y + (1 if col == "opp" else -1) * k * size * x
            wy2 = weights(g, yy)
            moved = np.mean([wy2[s][INPUTS.index(col)] - wy[s][INPUTS.index(col)] for s in SEASONS])
            s2 = worst(windows(g, yy, give, []))
            pp = parts(s2, wy2, wg)["opponents" if col == "opp" else "injuries"]
            say(f"  {name}, {k * size:.2f} extra weight planted: weight moves {moved:+.3f}; part now {100 * pp.sum() / s2['lost'].sum():+.0f}% of the loss")

    say("\nScheme fit, last (2022-24):")
    f = scheme(g)
    h = g.filter(c("season") >= 2022).join(f, on=["game_id", "team"], how="left").with_columns(c("fit").fill_null(0)).sort("season", "team", "week")
    hw = h.with_columns((c("fit") - c("fit").mean().over("season", "team")).alias("d"), (c("y") - c("y").mean().over("season", "team")).alias("yd"),
                        *[(c(v) - c(v).mean().over("season", "team")).alias(v + "_d") for v in INPUTS])
    xm = hw.select("d", *[v + "_d" for v in INPUTS]).to_numpy()
    slope = np.linalg.lstsq(xm, hw["yd"].to_numpy(), rcond=None)[0][0]
    gid = K.codes(hw["game_id"])
    lo, hi = K.boot_stat(lambda i: np.linalg.lstsq(xm[i], hw["yd"].to_numpy()[i], rcond=None)[0][0], gid, 500)
    sd = float(h["fit"].std())
    say(f"  The fit value's spread is {sd:.4f} points a play a game; all team-games, points scored per point of predicted fit: {slope:+.2f} [{lo:+.2f}, {hi:+.2f}] (1 = as predicted)")
    sub = sl.filter(c("season") >= 2022)
    chosen = {(r["season"], r["team"]): r["start"] for r in sub.iter_rows(named=True)}

    def fit_part(frame):
        vals = []
        for (s, t), a in chosen.items():
            v = frame.filter(c("season") == s, c("team") == t)
            fv, n = v["fit"].to_numpy(), v["plays"].to_numpy()
            win = np.zeros(len(fv), bool)
            win[a: a + 4] = True
            vals.append(np.average(fv[~win], weights=n[~win]) - np.average(fv[win], weights=n[win]))
        return np.array(vals)

    fp = fit_part(h)
    l2, t2 = sub["lost"].to_numpy(), K.codes(sub["team"])
    say(f"  {len(fp)} slumps, lost {l2.mean():.3f} a play. Scheme fit as predicted from other seasons explains {share(fp, l2, t2)}")
    say(f"  scaled by the measured slope: {100 * slope * fp.sum() / l2.sum():+.0f}% (slope interval gives {100 * lo * fp.sum() / l2.sum():+.0f}% to {100 * hi * fp.sum() / l2.sum():+.0f}%)")
    for size in (0.25, 0.5):
        planted = h.with_columns(pl.Series("fit", h["fit"].to_numpy()))
        hw2 = hw["yd"].to_numpy() + size * sd / max(sd, 1e-9) * hw["d"].to_numpy() * 10
        got = np.linalg.lstsq(xm, hw2, rcond=None)[0][0]
        say(f"  planted: fit counting {size * 10:.1f} times as predicted -> slope moves {got - slope:+.2f}")
        del planted


if __name__ == "__main__":
    main()
