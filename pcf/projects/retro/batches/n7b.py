# ruff: noqa: E501
"""Night batch N7b, coaches and calls, second night: the CEO's H163, H164, H165, and I266, I265, I262,
I385, I400's repeat parts. Odds, forms and pass rules in N7b.md (commit ada0978), written before this ran.
Discovery only; every read stops at 2024.

The measure (H163-H165, I266): a call's risk is the league's sd of EPA for that call in its situation
(call x down x distance band x field zone), fit on the other seasons (leave one season out). Calls: a
designed run, a kneel, a pass by air yards (behind the line, 0-9, 10-19, 20+), a dropback with no air
yards (sack, scramble); each x shotgun. nflverse's EPA is in-sample before 2020; it is used only as
the outcome whose spread is measured. Win chance expected is refit leave one season out.

Run from pcf/:  python projects/retro/batches/n7b.py > projects/retro/batches/n7b.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import TableSource

sys.path.insert(0, str(Path(__file__).parent))
import n7  # noqa: E402
import n7_coord as NC  # noqa: E402

c = pl.col
R = n7.R
RNG = np.random.default_rng(n7.N.SEED)
DRAWS = 1000
SEASONS = list(range(2006, 2025))
ROWS: list[dict] = []
COLS = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "home_team", "away_team", "down", "ydstogo",
        "yardline_100", "score_differential", "qtr", "game_seconds_remaining", "pass", "rush", "play_type", "pass_oe", "shotgun",
        "no_huddle", "epa", "air_yards", "pass_attempt", "sack", "qb_kneel", "qb_spike", "qb_scramble", "total_home_score", "total_away_score"]  # fmt: skip


# ---------------------------------------------------------------- data
def plays() -> pl.DataFrame:
    out = []
    for s in SEASONS:
        p = TableSource(seasons=[s]).part("play", "pbp")
        p = p.select([x for x in COLS if x in p.columns]).filter(c("season_type") == "REG", c("posteam").is_not_null(), c("down").is_not_null(), c("epa").is_not_null())
        out.append(p.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32)))
    d = pl.concat(out, how="diagonal_relaxed").filter(c("qb_spike").fill_null(0) != 1)
    ay = c("air_yards")
    call = (pl.when(c("qb_kneel").fill_null(0) == 1).then(pl.lit("kneel"))
            .when((c("rush") == 1) & (c("qb_scramble").fill_null(0) != 1)).then(pl.lit("run"))
            .when((c("pass_attempt") == 1) & ay.is_not_null()).then(pl.when(ay < 0).then(pl.lit("p_behind")).when(ay < 10).then(pl.lit("p_short")).when(ay < 20).then(pl.lit("p_mid")).otherwise(pl.lit("p_deep")))
            .when((c("pass") == 1) | (c("qb_scramble").fill_null(0) == 1)).then(pl.lit("dropback_noair"))
            .otherwise(None))  # fmt: skip
    d = d.with_columns(call=call).filter(c("call").is_not_null())
    d = d.with_columns(
        callx=pl.when(c("call") == "kneel").then(c("call")).otherwise(pl.concat_str([c("call"), c("shotgun").fill_null(0).cast(pl.String)], separator="_")),
        db=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2),
        fz=pl.when(c("yardline_100") > 80).then(0).when(c("yardline_100") <= 20).then(2).otherwise(1),
        half=pl.when(c("qtr") <= 2).then(1).otherwise(2),
        sbin=pl.when(c("score_differential") >= 9).then(2).when(c("score_differential") >= 1).then(1).when(c("score_differential") == 0).then(0).when(c("score_differential") >= -8).then(-1).otherwise(-2),
    ).with_columns(cell=pl.concat_str([c("down").cast(pl.Int32).cast(pl.String), c("db").cast(pl.String), c("fz").cast(pl.String)], separator="_"))
    # risk: the sd of EPA for the call in its cell, from the other seasons (min 30 plays, else the call's own sd)
    agg = d.group_by("callx", "cell", "season").agg(n=pl.len(), s1=c("epa").sum(), s2=(c("epa") ** 2).sum())
    tot = agg.group_by("callx", "cell").agg(N=c("n").sum(), S1=c("s1").sum(), S2=c("s2").sum())
    a = agg.join(tot, on=["callx", "cell"]).with_columns(m=c("N") - c("n"), a1=c("S1") - c("s1"), a2=c("S2") - c("s2"))
    a = a.with_columns(risk=pl.when(c("m") >= 30).then(((c("a2") - c("a1") ** 2 / c("m")) / (c("m") - 1)).sqrt()))
    agg2 = d.group_by("callx", "season").agg(n=pl.len(), s1=c("epa").sum(), s2=(c("epa") ** 2).sum())
    t2 = agg2.group_by("callx").agg(N=c("n").sum(), S1=c("s1").sum(), S2=c("s2").sum())
    b = agg2.join(t2, on="callx").with_columns(m=c("N") - c("n")).with_columns(risk0=(((c("S2") - c("s2")) - (c("S1") - c("s1")) ** 2 / c("m")) / (c("m") - 1)).sqrt())
    d = d.join(a.select("callx", "cell", "season", "risk"), on=["callx", "cell", "season"], how="left").join(b.select("callx", "season", "risk0"), on=["callx", "season"], how="left")
    d = d.with_columns(risk=c("risk").fill_null(c("risk0")))
    # the cell's average risk (over every call made there, same season out): risk over the cell is the call choice
    d = d.with_columns(risk_cell=c("risk").mean().over("cell", "season")).with_columns(risk_oc=c("risk") - c("risk_cell"))
    return d


def games() -> pl.DataFrame:
    g = TableSource(seasons=SEASONS).part("game", "schedule").select("game_id", "season", "week", "game_type", "home_team", "away_team")
    p = TableSource(seasons=SEASONS).part("game", "pregame").select("game_id", "spread_line", "total_line", "home_coach", "away_coach")
    r = TableSource(seasons=SEASONS).part("game", "result").select("game_id", "home_score", "away_score")
    return g.join(p, on="game_id").join(r, on="game_id").filter(c("game_type") == "REG", c("home_score").is_not_null()).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def team_games(g: pl.DataFrame) -> pl.DataFrame:
    h = g.select("game_id", "season", "week", team=c("home_team"), opp=c("away_team"), pf=c("home_score"), pa=c("away_score"), exp=c("spread_line").cast(pl.Float64), coach=c("home_coach"))
    a = g.select("game_id", "season", "week", team=c("away_team"), opp=c("home_team"), pf=c("away_score"), pa=c("home_score"), exp=-c("spread_line").cast(pl.Float64), coach=c("away_coach"))
    t = pl.concat([h, a])
    return t.with_columns(win=pl.when(c("pf") > c("pa")).then(1.0).when(c("pf") == c("pa")).then(0.5).otherwise(0.0))


def loso_logit(X: np.ndarray, y: np.ndarray, season: np.ndarray) -> np.ndarray:
    """Win chance from a logistic fit on the other seasons (Newton steps; y may be 0, 0.5 or 1)."""
    X = np.column_stack([np.ones(len(y)), X])
    p = np.full(len(y), np.nan)
    for t in np.unique(season):
        tr = season != t
        b = np.zeros(X.shape[1])
        for _ in range(25):
            q = 1 / (1 + np.exp(-(X[tr] @ b)))
            w = q * (1 - q) + 1e-9
            b = b + np.linalg.solve((X[tr] * w[:, None]).T @ X[tr] + 1e-6 * np.eye(X.shape[1]), X[tr].T @ (y[tr] - q))
        p[season == t] = 1 / (1 + np.exp(-(X[season == t] @ b)))
    return p


def boot_mean_diff(v: np.ndarray, grp: np.ndarray, a, b, cluster: np.ndarray) -> tuple[float, float, float]:
    """mean(v | grp==a) - mean(v | grp==b), clusters resampled (multinomial weights on per-cluster sums)."""
    _, inv = np.unique(cluster, return_inverse=True)
    ia, ib = grp == a, grp == b
    sa, na = np.bincount(inv, v * ia), np.bincount(inv, ia.astype(float))
    sb, nb = np.bincount(inv, v * ib), np.bincount(inv, ib.astype(float))
    w = RNG.multinomial(len(sa), np.full(len(sa), 1 / len(sa)), size=DRAWS)
    bs = (w @ sa) / (w @ na) - (w @ sb) / (w @ nb)
    return float(sa.sum() / na.sum() - sb.sum() / nb.sum()), float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))


def fmt(x) -> str:
    return f"{x[0]:+.3f} (90% {x[1]:+.3f} to {x[2]:+.3f})"


# ---------------------------------------------------------------- H163
def h163(d: pl.DataFrame) -> None:
    R("\n== H163 (the CEO 90%): a call's risk by the score. Teams leading by 9+ against trailing by 9+, the mean risk of their calls (sd of EPA, points)")
    for half in (2, 1):
        q = d.filter(c("half") == half, c("sbin").abs() == 2)
        for col, lab in (("risk", "the calls' risk"), ("risk_oc", "risk over the cell (the call choice, situation mix out)")):
            v, grp, gid = q[col].to_numpy(), q["sbin"].to_numpy(), q["game_id"].to_numpy()
            lead, trail = v[grp == 2].mean(), v[grp == -2].mean()
            dm = boot_mean_diff(v, grp, -2, 2, gid)
            extra = f"; less spread when leading {100 * (1 - lead / trail):.1f}% (90% {100 * dm[1] / trail:.1f}% to {100 * dm[2] / trail:.1f}%)" if col == "risk" else ""
            R(f"   {'second' if half == 2 else 'first'} half, {lab}: leading {lead:.3f}, trailing {trail:.3f}; trailing less leading {fmt(dm)}{extra}; plays {int((grp == 2).sum()):,} and {int((grp == -2).sum()):,}")
            ROWS.append({"test": "H163", "form": f"half{half}_{col}", "season": 0, "value": dm[0], "lo": dm[1], "hi": dm[2]})
        if half == 2:
            nk = q.filter(c("call") != "kneel")
            v, grp, gid = nk["risk"].to_numpy(), nk["sbin"].to_numpy(), nk["game_id"].to_numpy()
            dm = boot_mean_diff(v, grp, -2, 2, gid)
            trail = v[grp == -2].mean()
            R(f"   second half, kneels out: trailing less leading {fmt(dm)}; {100 * dm[0] / trail:.1f}% less spread when leading")
            mix = q.group_by("sbin", "call").agg(n=pl.len()).with_columns(share=c("n") / c("n").sum().over("sbin")).sort("sbin", "call")
            R("   the call mix, second half (leading 9+ | trailing 9+): " + "; ".join(f"{k}: {mix.filter(c('sbin') == 2, c('call') == k)['share'].sum():.1%} | {mix.filter(c('sbin') == -2, c('call') == k)['share'].sum():.1%}" for k in ("run", "kneel", "p_behind", "p_short", "p_mid", "p_deep", "dropback_noair")))
            for s in range(2006, 2025):
                z = q.filter(c("season") == s)
                lv, tv = z.filter(c("sbin") == 2)["risk"].mean(), z.filter(c("sbin") == -2)["risk"].mean()
                ROWS.append({"test": "H163", "form": "half2_pct_less", "season": s, "value": 100 * (1 - lv / tv), "lo": None, "hi": None})
    gs = pl.DataFrame([r for r in ROWS if r["form"] == "half2_pct_less"])
    R(f"   by season (second half, % less spread when leading): min {gs['value'].min():.1f}%, max {gs['value'].max():.1f}%, every season above 0: {bool((gs['value'] > 0).all())}")


# ---------------------------------------------------------------- H164 and I266
def team_state(d: pl.DataFrame, tg: pl.DataFrame) -> pl.DataFrame:
    """Per team-game: the halftime margin (team's view), its second-half risk over the league's while leading and while trailing,
    and its whole-game risk over the league's in the same score bin and half."""
    d = d.with_columns(rel=c("risk") - c("risk").mean().over("season", "sbin", "half"))
    ht = d.filter(c("qtr") >= 3).sort("game_id", "play_id").group_by("game_id", maintain_order=True).agg(hh=c("total_home_score").first(), ha=c("total_away_score").first(), home=c("home_team").first())
    s2 = d.filter(c("half") == 2)
    lead = s2.filter(c("score_differential") > 0).group_by("game_id", "posteam").agg(r_lead=c("rel").mean(), n_lead=pl.len())
    trail = s2.filter(c("score_differential") < 0).group_by("game_id", "posteam").agg(r_trail=c("rel").mean(), n_trail=pl.len())
    whole = d.group_by("game_id", "posteam").agg(r_all=c("rel").mean(), n_all=pl.len())
    t = tg.join(ht, on="game_id").with_columns(hmar=pl.when(c("team") == c("home")).then(c("hh") - c("ha")).otherwise(c("ha") - c("hh")).cast(pl.Float64))
    for x in (lead, trail, whole):
        t = t.join(x.rename({"posteam": "team"}), on=["game_id", "team"], how="left")
    return t


def thirds(t: pl.DataFrame, col: str, exp: str, label: str, test: str, safe_minus_risky: bool) -> None:
    t = t.with_columns(third=((c(col).rank("ordinal").over("season") - 1) * 3 // c(col).count().over("season")).cast(pl.Int32))
    v = (t["win"] - t[exp]).to_numpy()
    grp, gid = t["third"].to_numpy(), t["game_id"].to_numpy()
    a, b = (0, 2) if safe_minus_risky else (2, 0)
    dm = boot_mean_diff(v, grp, a, b, gid)
    means = [float(v[grp == k].mean()) for k in range(3)]
    R(f"   {label}: {t.height:,} team-games; win less expected by third (safest, middle, riskiest): " + ", ".join(f"{100 * m:+.1f}" for m in means) + f" points of win chance; {'safest less riskiest' if safe_minus_risky else 'riskiest less safest'} {100 * dm[0]:+.2f} (90% {100 * dm[1]:+.2f} to {100 * dm[2]:+.2f})")
    ROWS.append({"test": test, "form": label, "season": 0, "value": 100 * dm[0], "lo": 100 * dm[1], "hi": 100 * dm[2]})
    for s in sorted(t["season"].unique().to_list()):
        m = t["season"].to_numpy() == s
        ROWS.append({"test": test, "form": label, "season": s, "value": 100 * (v[m & (grp == a)].mean() - v[m & (grp == b)].mean()), "lo": None, "hi": None})


def h164_i266(d: pl.DataFrame, tg: pl.DataFrame) -> pl.DataFrame:
    t = team_state(d, tg)
    s = t["season"].to_numpy()
    X = np.column_stack([t["hmar"].to_numpy(), t["exp"].to_numpy(), t["hmar"].to_numpy() * t["exp"].to_numpy() / 10])
    t = t.with_columns(p_half=pl.Series(loso_logit(X, t["win"].to_numpy(), s)), p_pre=pl.Series(loso_logit(t["exp"].to_numpy()[:, None], t["win"].to_numpy(), s)))
    R("\n== H164 (the CEO 60%): playing safe when leading wins more. Team-games leading at the half; their second-half risk over the league's while leading (8+ plays); win less the expected win chance at the half (refit, halftime margin and spread)")
    thirds(t.filter(c("hmar") > 0, c("n_lead") >= 8), "r_lead", "p_half", "leading at the half", "H164", True)
    thirds(t.filter(c("hmar") >= 9, c("n_lead") >= 8), "r_lead", "p_half", "leading by 9+ at the half", "H164", True)
    R("   the inverse: trailing at the half; second-half risk over the league's while trailing (8+ plays); riskiest less safest")
    thirds(t.filter(c("hmar") < 0, c("n_trail") >= 8), "r_trail", "p_half", "trailing at the half", "H164inv", False)
    R("\n== I266 (H164's plain twin): every team-game, its whole-game risk over the league's in the same score bin and half; win less the pregame expected win chance (the spread, refit)")
    thirds(t.filter(c("n_all") >= 30), "r_all", "p_pre", "every team-game", "I266", True)
    R("   the same with the halftime state taken out (win less expected at the half), as a check on the game flow:")
    thirds(t.filter(c("n_all") >= 30), "r_all", "p_half", "every team-game, against the half", "I266", True)
    return t


# ---------------------------------------------------------------- H165
def h165(d: pl.DataFrame, ts: pl.DataFrame) -> None:
    R("\n== H165 (the CEO 80%): the tilt follows the head coach or the coordinators. Tilt: a team-season's second-half risk over the league's when leading by 9+ less when trailing by 9+ (20+ plays each)")
    q = d.filter(c("half") == 2, c("sbin").abs() == 2).with_columns(rel=c("risk") - c("risk").mean().over("season", "sbin"))
    a = q.group_by("posteam", "season", "sbin").agg(v=c("rel").mean(), n=pl.len()).filter(c("n") >= 20)
    tl = a.filter(c("sbin") == 2).join(a.filter(c("sbin") == -2), on=["posteam", "season"], suffix="_t").select(team=c("posteam"), season="season", tilt=c("v") - c("v_t"))
    tl = tl.with_columns(c("tilt") - c("tilt").mean().over("season"))
    R(f"   team-seasons with a tilt: {tl.height}; the tilt's sd {tl['tilt'].std():.3f} points (the league's leading-less-trailing gap in mean risk: {q.filter(c('sbin') == 2)['risk'].mean() - q.filter(c('sbin') == -2)['risk'].mean():+.3f})")
    k = NC.coord().with_columns(
        oc_last_n=pl.struct("oc_final", "oc").map_elements(lambda r: NC.norm(NC.last_name(r["oc_final"]) or NC.last_name(r["oc"])), return_dtype=pl.String),
        oc_open_n=c("oc_open").map_elements(NC.norm, return_dtype=pl.String))  # fmt: skip
    nxt = tl.select("team", (c("season") - 1).alias("season"), tilt_n=c("tilt"))
    p = tl.join(nxt, on=["team", "season"]).join(ts.select("team", "season", "last_coach"), on=["team", "season"]).join(
        ts.select("team", (c("season") - 1).alias("season"), coach_n=c("open_coach")), on=["team", "season"])  # fmt: skip
    p = p.join(k.select("team", "season", oc_t=c("oc_last_n")), on=["team", "season"], how="left").join(k.select("team", (c("season") - 1).alias("season"), oc_n=c("oc_open_n")), on=["team", "season"], how="left")
    p = p.with_columns(hc_stay=c("last_coach") == c("coach_n"), oc_stay=c("oc_t") == c("oc_n"))
    groups = {"all pairs": pl.lit(True), "head coach kept": c("hc_stay"), "head coach changed": ~c("hc_stay"),
              "OC kept (named both seasons)": c("oc_stay").fill_null(False), "OC changed (named both seasons)": (~c("oc_stay")).fill_null(False),
              "head coach kept, OC changed": c("hc_stay") & (~c("oc_stay")).fill_null(False), "head coach changed, OC kept": ~c("hc_stay") & c("oc_stay").fill_null(False)}  # fmt: skip
    for name, f in groups.items():
        z = p.filter(f)
        if z.height < 12:
            R(f"   {name}: {z.height} pairs, too few")
            continue
        r = n7.boot_r(z, "tilt", "tilt_n")
        R(f"   {name}: r {r[0]:+.2f} (90% {r[1]:+.2f} to {r[2]:+.2f}), {z.height} pairs")
        ROWS.append({"test": "H165", "form": name, "season": 0, "value": r[0], "lo": r[1], "hi": r[2]})
    g = n7.boot_gap(p, "tilt", "tilt_n", "hc_stay")
    R(f"   gap, head coach kept less changed: {fmt(g)}")
    po = p.filter(c("oc_stay").is_not_null())
    g2 = n7.boot_gap(po, "tilt", "tilt_n", "oc_stay")
    R(f"   gap, OC kept less changed: {fmt(g2)}")
    # movers: the same person on a new team the next season
    for role, lt, nn in (("head coach", "last_coach", "open_coach"), ("OC", "oc_last_n", "oc_open_n")):
        if role == "head coach":
            a_ = tl.join(ts.select("team", "season", who=c(lt)), on=["team", "season"])
            b_ = tl.join(ts.select("team", "season", who=c(nn)), on=["team", "season"]).select(team_n="team", season_n="season", who="who", tilt_n="tilt")
        else:
            a_ = tl.join(k.select("team", "season", who=c(lt)), on=["team", "season"])
            b_ = tl.join(k.select("team", "season", who=c(nn)), on=["team", "season"]).select(team_n="team", season_n="season", who="who", tilt_n="tilt")
        m = a_.join(b_, on="who").filter(c("season_n") == c("season") + 1, c("team_n") != c("team"), c("who").is_not_null())
        if m.height >= 8:
            r = n7.boot_r(m.rename({"who": "grp"}).with_columns(team=c("grp")), "tilt", "tilt_n")
            R(f"   {role} movers (a new team the next season): r {r[0]:+.2f} (90% {r[1]:+.2f} to {r[2]:+.2f}), {m.height} movers")
            ROWS.append({"test": "H165", "form": f"{role} movers", "season": 0, "value": r[0], "lo": r[1], "hi": r[2]})
        else:
            R(f"   {role} movers: {m.height}, too few")
    sp = tl.join(d.filter(c("half") == 2, c("sbin").abs() == 2).with_columns(odd=c("week") % 2 == 1).group_by("posteam", "season", "odd", "sbin").agg(v=c("risk").mean(), n=pl.len()).rename({"posteam": "team"}), on=["team", "season"])
    w = sp.filter(c("n") >= 10).pivot(on="sbin", index=["team", "season", "odd"], values="v")
    if "2" in w.columns and "-2" in w.columns:
        w = w.with_columns(t=c("2") - c("-2")).drop_nulls("t")
        j = w.filter(c("odd")).join(w.filter(~c("odd")), on=["team", "season"], suffix="_e")
        r = n7.boot_r(j, "t", "t_e")
        R(f"   consistency within a season (odd against even weeks, 10+ plays a state): r {r[0]:+.2f} (90% {r[1]:+.2f} to {r[2]:+.2f}), {j.height} team-seasons")
        ROWS.append({"test": "H165", "form": "split half", "season": 0, "value": r[0], "lo": r[1], "hi": r[2]})


# ---------------------------------------------------------------- I265
def i265(g: pl.DataFrame) -> None:
    from pcf.experts.game_replay import ladder as GL

    R("\n== I265: both coaches' fourth-down habit (game-replay's walk-forward measure) beside the closing total on next game's total, and beside the closing spread on the absolute margin; walk-forward lines; squared error; weeks resampled")
    sh = GL.coach_shift(bins=False).select("game_id", "team", hab=c("g0"))
    f = g.join(sh.rename({"team": "home_team", "hab": "h_hab"}), on=["game_id", "home_team"]).join(sh.rename({"team": "away_team", "hab": "a_hab"}), on=["game_id", "away_team"])
    f = f.with_columns(total=(c("home_score") + c("away_score")).cast(pl.Float64), absm=(c("home_score") - c("away_score")).abs().cast(pl.Float64),
                       tl=c("total_line").cast(pl.Float64), asp=c("spread_line").abs().cast(pl.Float64), hab=c("h_hab") + c("a_hab")).drop_nulls(["tl", "asp"])  # fmt: skip
    s = f["season"].to_numpy()

    def walk(y, cols):
        X = np.column_stack([np.ones(f.height)] + [f[x].to_numpy() for x in cols])
        p = np.full(f.height, np.nan)
        for t in np.unique(s):
            tr = s < t
            if tr.sum() < 400:
                continue
            b, *_ = np.linalg.lstsq(X[tr], y[tr], rcond=None)
            p[s == t] = X[s == t] @ b
        return (y - p) ** 2

    blk = (f["season"] * 100 + f["week"]).to_numpy()
    for tgt, base in (("total", "tl"), ("absm", "asp")):
        y = f[tgt].to_numpy()
        e0, e1 = walk(y, [base]), walk(y, [base, "hab"])
        for wn, W in (("2016-2024", s >= 2016), ("2010-2015", (s >= 2010) & (s <= 2015))):
            ok = W & np.isfinite(e0) & np.isfinite(e1)
            gg = [100 * x for x in n7.N.gain(e1[ok], e0[ok], blk[ok])]
            R(f"   {'total' if tgt == 'total' else 'absolute margin'} ({wn}): {gg[0]:+.3f}% (90% {gg[1]:+.3f}% to {gg[2]:+.3f}%)")
            ROWS.append({"test": "I265", "form": f"{tgt} {wn}", "season": 0, "value": gg[0], "lo": gg[1], "hi": gg[2]})
        for t in range(2010, 2025):
            m = (s == t) & np.isfinite(e0) & np.isfinite(e1)
            ROWS.append({"test": "I265", "form": tgt, "season": t, "value": 100 * (1 - e1[m].sum() / e0[m].sum()), "lo": None, "hi": None})
    r = float(np.corrcoef(f["hab"].to_numpy(), (f["total"] - f["tl"]).to_numpy())[0, 1])
    R(f"   r of the two coaches' habit with the total's miss of the closing total: {r:+.3f} ({f.height:,} games)")


# ---------------------------------------------------------------- I262
def i262() -> None:
    R("\n== I262: DCs who moved (2016-2024): the new team's blitz pressure rate (pressure on 5+ rushers, over the league's season rate) against his old team's, beside the new team's previous season")
    out = []
    for s in range(2016, 2025):
        p = TableSource(seasons=[s]).part("play", "participation")
        b = TableSource(seasons=[s]).part("play", "pbp").select("game_id", "play_id", "defteam", "season_type", "qb_dropback")
        x = p.select("game_id", "play_id", "was_pressure", "number_of_pass_rushers").join(b, on=["game_id", "play_id"]).filter(c("season_type") == "REG", c("qb_dropback") == 1, c("number_of_pass_rushers") >= 5, c("was_pressure").is_not_null())
        out.append(x.with_columns(season=pl.lit(s, pl.Int32), pr=c("was_pressure").cast(pl.Float64)))
    x = pl.concat(out)
    t = x.group_by("defteam", "season").agg(bp=c("pr").mean(), n=pl.len()).with_columns(bp=c("bp") - c("bp").mean().over("season")).rename({"defteam": "team"})
    k = NC.coord()
    a = t.join(k.select("team", "season", who=c("dc_last_n")), on=["team", "season"])
    b = t.join(k.select("team", "season", who=c("dc_open_n")), on=["team", "season"]).select(team_n="team", season_n="season", who="who", bp_n="bp")
    m = a.join(b, on="who").filter(c("season_n") == c("season") + 1, c("team_n") != c("team"), c("who").is_not_null())
    m = m.join(t.select(team_n="team", season_n=c("season") + 1, bp_prev="bp"), on=["team_n", "season_n"])
    R(f"   DC movers with both teams' rates: {m.height}; blitz dropbacks a team-season, median {int(t['n'].median())}")
    stay = t.join(t.select("team", season=c("season") - 1, bp_n="bp"), on=["team", "season"])
    rs = n7.boot_r(stay, "bp", "bp_n")
    R(f"   every team, season to season (the team's own carry): r {rs[0]:+.2f} (90% {rs[1]:+.2f} to {rs[2]:+.2f}), {stay.height} pairs")
    if m.height >= 10:
        y, xo, xp = m["bp_n"].to_numpy(), m["bp"].to_numpy(), m["bp_prev"].to_numpy()
        X = np.column_stack([np.ones(len(y)), xo, xp])
        b0 = np.linalg.lstsq(X, y, rcond=None)[0]
        bs = np.array([np.linalg.lstsq(X[ix], y[ix], rcond=None)[0] for ix in (RNG.integers(0, len(y), len(y)) for _ in range(DRAWS))])
        lo, hi = np.quantile(bs, [0.05, 0.95], axis=0)
        dd = bs[:, 1] - bs[:, 2]
        R(f"   one fit, the new team's rate on: his old team's {b0[1]:+.2f} (90% {lo[1]:+.2f} to {hi[1]:+.2f}); the new team's previous season {b0[2]:+.2f} ({lo[2]:+.2f} to {hi[2]:+.2f}); old team's less new team's {b0[1] - b0[2]:+.2f} ({np.quantile(dd, 0.05):+.2f} to {np.quantile(dd, 0.95):+.2f})")
        ROWS.append({"test": "I262", "form": "old team less new team's slope", "season": 0, "value": float(b0[1] - b0[2]), "lo": float(np.quantile(dd, 0.05)), "hi": float(np.quantile(dd, 0.95))})
        ROWS.append({"test": "I262", "form": "old team's slope", "season": 0, "value": float(b0[1]), "lo": float(lo[1]), "hi": float(hi[1])})


# ---------------------------------------------------------------- I385
def i385(d0: pl.DataFrame, ts: pl.DataFrame, games_: pl.DataFrame) -> None:
    R("\n== I385: a new DC resets a defense's faced pass rate. Weeks 1-8 of t+1 from the last 8 of t (the defense's part of the faced pass rate over expected, N7's I251 form): the plain carry against a carry set to 0 when the DC changed; leave-one-season-out lines; squared error, teams resampled")
    p = NC.pairs(d0, ts, games_).filter(c("dc_t").is_not_null(), c("dc_n").is_not_null()).with_columns(ds=c("dc_stay").cast(pl.Float64), sn=c("season") + 1)
    y, x, ds, s = p["pr_e"].to_numpy(), p["pr_l"].to_numpy(), p["ds"].to_numpy(), p["sn"].to_numpy()

    def loso(X):
        X = np.column_stack([np.ones(len(y)), X])
        e = np.full(len(y), np.nan)
        for t in np.unique(s):
            b, *_ = np.linalg.lstsq(X[s != t], y[s != t], rcond=None)
            e[s == t] = (y[s == t] - X[s == t] @ b) ** 2
        return e

    e0, e1 = loso(x[:, None]), loso((x * ds)[:, None])
    tm = p["team"].to_numpy()
    u, inv = np.unique(tm, return_inverse=True)
    idx = [np.flatnonzero(inv == k) for k in range(len(u))]
    g0 = 100 * (1 - e1.sum() / e0.sum())
    bs = [100 * (1 - e1[ix].sum() / e0[ix].sum()) for ix in (np.concatenate([idx[k] for k in RNG.integers(0, len(u), len(u))]) for _ in range(DRAWS))]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    ch = ds == 0
    R(f"   {p.height} pairs ({int(ch.sum())} with a new DC): DC-aware against plain {g0:+.2f}% (90% {lo:+.2f}% to {hi:+.2f}%); on the new-DC rows {100 * (1 - e1[ch].sum() / e0[ch].sum()):+.2f}%, on the kept rows {100 * (1 - e1[~ch].sum() / e0[~ch].sum()):+.2f}%")
    ROWS.append({"test": "I385", "form": "dc-aware vs plain", "season": 0, "value": g0, "lo": lo, "hi": hi})
    for t in np.unique(s):
        m = s == t
        ROWS.append({"test": "I385", "form": "dc-aware vs plain", "season": int(t), "value": 100 * (1 - e1[m].sum() / e0[m].sum()), "lo": None, "hi": None})


# ---------------------------------------------------------------- I400's repeat parts
def i400(d0: pl.DataFrame, ts: pl.DataFrame) -> None:
    R("\n== I400's repeat parts: five tendencies season to season, within down bins (early downs 1-2, third down) against pooled; and the head coach's stayers-changers drop by bin")
    rp = d0.filter((c("pass") == 1) | (c("rush") == 1)).with_columns(bin=pl.when(c("down") <= 2).then(pl.lit("early")).when(c("down") == 3).then(pl.lit("third")).otherwise(None),
                                                                    deep=pl.when(c("pass_attempt") == 1).then((c("air_yards") >= 20).cast(pl.Float64)))  # fmt: skip
    traits = {"proe": c("pass_oe").mean(), "shotgun": c("shotgun").mean(), "nohuddle": c("no_huddle").mean(), "deep": c("deep").mean()}
    pooled = rp.group_by("posteam", "season").agg(**traits)
    binned = rp.filter(c("bin").is_not_null()).group_by("posteam", "season", "bin").agg(**traits)
    f4 = d0.filter(c("fourth"))
    f4 = f4.with_columns(bin=pl.when(c("ydstogo") <= 2).then(pl.lit("early")).otherwise(pl.lit("third")))  # fourth down: short (1-2) and longer, in the same two slots
    pooled = pooled.join(f4.group_by("posteam", "season").agg(go=c("go_oe").mean()), on=["posteam", "season"], how="left")
    binned = binned.join(f4.group_by("posteam", "season", "bin").agg(go=c("go_oe").mean()), on=["posteam", "season", "bin"], how="left")
    names = ("proe", "shotgun", "nohuddle", "deep", "go")
    cent = lambda t, keys: t.with_columns([(c(x) - c(x).mean().over(keys)).alias(x) for x in names])  # noqa: E731
    pooled, binned = cent(pooled, ["season"]), cent(binned, ["season", "bin"])
    coach = ts.select(team="team", season="season", last_coach="last_coach").join(ts.select(team="team", season=c("season") - 1, coach_n="open_coach"), on=["team", "season"])
    wins = 0
    for x in names:
        pp = pooled.rename({"posteam": "team"}).select("team", "season", x)
        pp = pp.join(pp.select("team", c("season") - 1, c(x).alias("n")), on=["team", "season"]).join(coach, on=["team", "season"]).with_columns(stay=c("last_coach") == c("coach_n"))
        rp_ = n7.boot_r(pp, x, "n")
        line = f"   {x:<9} pooled r {rp_[0]:+.2f} ({rp_[1]:+.2f} to {rp_[2]:+.2f})"
        rb = {}
        for bn in ("early", "third"):
            bb = binned.filter(c("bin") == bn).rename({"posteam": "team"}).select("team", "season", x)
            bb = bb.join(bb.select("team", c("season") - 1, c(x).alias("n")), on=["team", "season"]).join(coach, on=["team", "season"]).with_columns(stay=c("last_coach") == c("coach_n"))
            r = n7.boot_r(bb, x, "n")
            gp = n7.boot_gap(bb, x, "n", "stay")
            rb[bn] = (r, gp)
            line += f"; {'early downs' if bn == 'early' else ('third down' if x != 'go' else 'longer')} r {r[0]:+.2f} ({r[1]:+.2f} to {r[2]:+.2f}), stayers less changers {gp[0]:+.2f}"
            ROWS.append({"test": "I400", "form": f"{x} {bn}", "season": 0, "value": r[0], "lo": r[1], "hi": r[2]})
        ROWS.append({"test": "I400", "form": f"{x} pooled", "season": 0, "value": rp_[0], "lo": rp_[1], "hi": rp_[2]})
        if max(rb["early"][0][0], rb["third"][0][0]) >= rp_[0]:
            wins += 1
        R(line)
    R(f"   tendencies where a down bin repeats at least as well as pooled: {wins} of 5")


# ---------------------------------------------------------------- H164 and I266, the habit form (run last, so the draws above don't move)
def h164_habit(t: pl.DataFrame) -> None:
    R("\n== H164 and I266, the habit form: the game's course drives the in-game risk (both directions favour safe), so each team-game takes the team's risk over the league's from its previous 16 games (plays weighted, games before this one only)")
    t = t.sort("team", "season", "week")
    for col, n in (("r_lead", "n_lead"), ("r_trail", "n_trail"), ("r_all", "n_all")):
        t = t.with_columns(_s=(c(col) * c(n)).fill_null(0).cum_sum().over("team"), _w=c(n).fill_null(0).cum_sum().over("team"))
        t = t.with_columns(_ps=(c("_s").shift(1) - c("_s").shift(17).fill_null(0)).over("team"), _pw=(c("_w").shift(1) - c("_w").shift(17).fill_null(0)).over("team"))
        t = t.with_columns((c("_ps") / c("_pw")).alias(f"h_{col}"), c("_pw").alias(f"hw_{col}")).drop("_s", "_w", "_ps", "_pw")
    thirds(t.filter(c("hmar") > 0, c("hw_r_lead") >= 60), "h_r_lead", "p_half", "leading at the half, habit", "H164", True)
    thirds(t.filter(c("hmar") >= 9, c("hw_r_lead") >= 60), "h_r_lead", "p_half", "leading by 9+ at the half, habit", "H164", True)
    thirds(t.filter(c("hmar") < 0, c("hw_r_trail") >= 60), "h_r_trail", "p_half", "trailing at the half, habit", "H164inv", False)
    thirds(t.filter(c("hw_r_all") >= 300), "h_r_all", "p_pre", "every team-game, habit", "I266", True)
    z = t.filter(c("hw_r_lead") >= 60, c("n_lead") >= 8)
    R(f"   does the habit carry into the game? r of the previous-16 habit with this game's second-half risk while leading: {float(np.corrcoef(z['h_r_lead'].to_numpy(), z['r_lead'].to_numpy())[0, 1]):+.2f} ({z.height:,} team-games)")


def main() -> None:
    d = plays()
    R(f"# N7b: {d.height:,} plays (runs, passes, kneels, sacks and scrambles; spikes out), regular seasons 2006-2024")
    rk = d.group_by("call").agg(risk=c("risk").mean(), n=pl.len()).sort("risk")
    R("   the calls' risk (league sd of EPA, points; the plays): " + "; ".join(f"{a} {b:.2f} ({n:,})" for a, b, n in rk.iter_rows()))
    g = games()
    tg = team_games(g)
    h163(d)
    t = h164_i266(d, tg)
    ts, games_ = n7.coaches()
    h165(d, ts)
    i265(g)
    i262()
    d0 = n7.plays()
    i385(d0, ts, games_)
    i400(d0, ts)
    h164_habit(t)
    pl.DataFrame(ROWS, infer_schema_length=None).write_csv(Path(__file__).parent / "n7b_seasons.csv")


if __name__ == "__main__":
    main()
