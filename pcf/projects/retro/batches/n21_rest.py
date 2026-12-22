# ruff: noqa: E501
"""N21: I419 (a coach's efficiency in his second season), I420 (a roster's aging as a team shift),
I848 (the market's backup-QB move against our matched absence). Odds and pass rules in N21_bets.md
(commit ad2e39d), written before this ran.

Run from pcf/:  python projects/retro/batches/n21_rest.py > projects/retro/batches/n21_rest.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

from pcf.core.seal import seal

seal()

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n21_common as M  # noqa: E402

c = pl.col
DRAWS, SEED = 2000, 20261217
ROWS: list[dict] = []
MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}


def boot(groups: np.ndarray, stat, seed: int = SEED) -> tuple[float, float]:
    """90% interval of stat(row indices) with whole groups resampled."""
    u = np.unique(groups)
    where = [np.where(groups == g)[0] for g in u]
    rng = np.random.default_rng(seed)
    v = [stat(np.concatenate([where[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(DRAWS)]
    return float(np.quantile(v, 0.05)), float(np.quantile(v, 0.95))


def schedule(first: int) -> pl.DataFrame:
    """One row per team and regular-season game, teams under today's codes."""
    src = M.source(first)
    s = M.part(src, "team_game", "schedule").filter(c("game_type") == "REG").select("game_id", "team", "season", "week", "home", "opponent")
    p = M.part(src, "team_game", "pregame").select("game_id", "team", "qb_id", "coach")
    return s.join(p, on=["game_id", "team"], how="left")


# ------------------------------------------------------------------ I419
def i419() -> None:
    print("\n=== I419: a head coach's efficiency arrives in his second season ===")
    src = M.source(2001)
    e = M.part(src, "team_game", "efficiency").select("game_id", "team", "eff_plays", "eff_epa")
    s = schedule(2001).join(e, on=["game_id", "team"], how="left")
    opp = e.rename({"team": "opponent", "eff_plays": "d_plays", "eff_epa": "d_epa"})
    s = s.join(opp, on=["game_id", "opponent"], how="left").with_columns(team=c("team").replace(MOVE))
    t = s.group_by("team", "season").agg(off=c("eff_epa").sum() / c("eff_plays").sum(), dfn=c("d_epa").sum() / c("d_plays").sum(),
                                         first=c("coach").sort_by("week").first(), last=c("coach").sort_by("week").last())
    t = t.with_columns(net=c("off") - c("dfn"))
    t = t.with_columns((c(k) - c(k).mean().over("season")).alias(k) for k in ("off", "dfn", "net"))
    key = {(r["team"], r["season"]): r for r in t.to_dicts()}
    rows = []
    for (team, y), r in sorted(key.items()):
        before, after = key.get((team, y - 1)), key.get((team, y + 1))
        if not (2002 <= y <= 2023) or before is None or after is None:
            continue
        coach = r["first"]
        if after["first"] != coach:
            continue
        if before["last"] != coach:
            group = True
        elif before["first"] == coach and r["last"] == coach:
            group = False
        else:
            continue
        rows.append({"team": team, "season": y, "coach": coach, "new": group, **{f"{k}1": r[k] for k in ("off", "dfn", "net")}, **{f"{k}2": after[k] for k in ("off", "dfn", "net")}})
    d = pl.DataFrame(rows)
    new, season, team = d["new"].to_numpy(), d["season"].to_numpy(), d["team"].to_numpy()
    print(f"team-seasons: {new.sum()} new head coaches who coach week 1 of year 2, {(~new).sum()} stayers (2002-2023)")

    def slope(x, y):
        return float((x * y).sum() / (x * x).sum())

    def diff(x, y, lab, i):
        return slope(x[i][lab[i]], y[i][lab[i]]) - slope(x[i][~lab[i]], y[i][~lab[i]])

    every = np.arange(d.height)

    def shuffled(seed):
        rng, lab = np.random.default_rng(seed), new.copy()
        for y in np.unique(season):
            i = np.where(season == y)[0]
            lab[i] = new[rng.permutation(i)]
        return lab

    for k, name in (("net", "net (primary)"), ("off", "offense"), ("dfn", "defense (EPA allowed)")):
        x, y = d[f"{k}1"].to_numpy(), d[f"{k}2"].to_numpy()
        v = diff(x, y, new, every)
        lo, hi = boot(team, lambda i: diff(x, y, new, i))
        copies = [diff(x, y, shuffled(100 + j), every) for j in range(M.COPIES)]
        print(f"  {name}: carry new {slope(x[new], y[new]):+.3f}, stayers {slope(x[~new], y[~new]):+.3f}; new less stayer {v:+.3f} (90% {lo:+.3f} to {hi:+.3f}); copies' best {max(copies):+.3f}; passes {lo > 0 and v > max(copies)}")
    x, y = d["net1"].to_numpy(), d["net2"].to_numpy()
    y2 = y + 0.3 * x * new
    v2 = diff(x, y2, new, every)
    lo, hi = boot(team, lambda i: diff(x, y2, new, i))
    null = np.mean([diff(x, y2, shuffled(200 + j), every) - diff(x, y, shuffled(200 + j), every) for j in range(M.COPIES)])
    print(f"  planted +0.30 x year 1 on new rows' year 2: difference {v2:+.3f} (90% {lo:+.3f} to {hi:+.3f}), moved {v2 - diff(x, y, new, every):+.3f}; labels shuffled move {null:+.3f}")
    # movers: an earlier head-coach job elsewhere
    pairs = []
    for r in d.filter(c("new")).to_dicts():
        old = [(yy, tm) for (tm, yy), v in key.items() if v["last"] == r["coach"] and tm != r["team"] and yy < r["season"]]
        if old:
            yy, tm = max(old)
            pairs.append((key[(tm, yy)]["net"], r["net2"]))
    a = np.array(pairs)
    a = a[np.isfinite(a).all(1)]
    print(f"  movers (reading only): {len(a)}; correlation of the old team's final net with the new team's year-2 net {np.corrcoef(a[:, 0], a[:, 1])[0, 1]:+.2f}")


# ------------------------------------------------------------------ I420
def aging_shift() -> pl.DataFrame:
    """team, season (2016-2024): the sum over week-1 roster players with 50%+ of last season's
    snaps of (aging's expected share if he plays, less last season's) x last season's; and their
    snap-weighted age."""
    hist = get_config().zone("outputs") / "aging" / "next_share" / "d3363d7fe0da41428b6534e61cb8fbc9" / "history.parquet"
    h = pl.scan_parquet(hist).filter((c("season") <= M.LAST) & (c("quantity") == "snap_share_next_season")).select("gsis_id", "season", "if_nonzero_mean").collect()
    last = pl.scan_parquet(get_config().zone("interim") / "aging_build" / "seasons.parquet").filter(c("season") <= M.LAST - 1)
    last = last.select("gsis_id", season=(c("season") + 1).cast(pl.Int32), share=c("s_num") / c("s_den"), age=c("age") + 1).filter(c("share") >= 0.5).collect()
    src = M.source(2016)
    ro = M.part(src, "player_game", "roster").filter((c("week") == 1) & c("on_roster")).select("gsis_id", "season", "team").unique(["gsis_id", "season"])
    x = ro.join(last, on=["gsis_id", "season"], how="inner").join(h.with_columns(c("season").cast(pl.Int32)), on=["gsis_id", "season"], how="left")
    x = x.with_columns(d=((c("if_nonzero_mean") - c("share")) * c("share")).fill_null(0.0), team=c("team").replace(MOVE))
    return x.group_by("team", "season").agg(shift=c("d").sum(), age=(c("age") * c("share")).sum() / c("share").filter(c("age").is_not_null()).sum(),
                                            players=pl.len(), forecast=c("if_nonzero_mean").is_not_null().sum()).sort("team", "season")


def i420() -> None:
    print("\n=== I420: a roster's aging as a team shift ===")
    a = aging_shift()
    print(f"team-seasons {a.height}; players a team {a['players'].mean():.1f} ({a['forecast'].mean():.1f} with a forecast); shift mean {a['shift'].mean():+.3f}, sd {a['shift'].std():.3f}")
    s = schedule(2016).with_columns(team=c("team").replace(MOVE))
    home = s.filter(c("home")).select("game_id", "season", "week", home_team="team", away_team="opponent")
    elo = M.walk("elo", "margin").select("game_id", "mean", "y", "home_rating", "away_rating")
    g = home.join(elo, on="game_id").join(a.rename({"team": "home_team", "shift": "h", "age": "h_age"}).drop("players", "forecast"), on=["home_team", "season"])
    g = g.join(a.rename({"team": "away_team", "shift": "a", "age": "a_age"}).drop("players", "forecast"), on=["away_team", "season"]).sort("game_id")
    e = g.filter(c("week") <= 4)
    season, mean, y = e["season"].to_numpy(), e["mean"].to_numpy(), e["y"].to_numpy()
    test = np.isin(season, np.arange(2018, 2025))

    def walk(x, y_):
        out, b = mean.copy(), 0.0
        for T in range(2018, 2025):
            p, now = season < T, season == T
            b = float((x[p] * (y_[p] - mean[p])).sum() / (x[p] ** 2).sum())
            out[now] = mean[now] + b * x[now]
        return out, b

    def shuffled(seed):
        rng = np.random.default_rng(seed)
        parts = []
        for _, q in a.group_by("season", maintain_order=True):
            parts.append(q.with_columns(shift=q["shift"].gather(rng.permutation(q.height))))
        z = pl.concat(parts)
        zz = e.join(z.select(home_team="team", season="season", hz="shift"), on=["home_team", "season"], how="left", maintain_order="left")
        zz = zz.join(z.select(away_team="team", season="season", az="shift"), on=["away_team", "season"], how="left", maintain_order="left")
        return zz["hz"].to_numpy() - zz["az"].to_numpy()

    def share(a_, b_, y_, sel, seasons):
        ea, eb = (a_[sel] - y_[sel]) ** 2, (b_[sel] - y_[sel]) ** 2
        v = 1 - ea.sum() / eb.sum()
        lo, hi = boot(seasons[sel], lambda i: 1 - ea[i].sum() / eb[i].sum())
        return v, lo, hi

    def one(label, x):
        new, b = walk(x, y)
        v = share(new, mean, y, test, season)
        print(f"  {label}: margin weeks 1-4, {test.sum()} games: {M.fmt(v)}; last slope {b:+.2f}")
        return v, new

    d = (e["h"] - e["a"]).to_numpy()
    v, new = one("aging shift", d)
    copies = []
    for j in range(M.COPIES):
        z, _ = walk(shuffled(300 + j), y)
        copies.append(1 - ((z[test] - y[test]) ** 2).sum() / ((mean[test] - y[test]) ** 2).sum())
    print(f"      copies' best {100 * max(copies):+.2f}%; passes {v[1] > 0 and v[0] > max(copies)}")
    ROWS.extend(M.season_rows("I420", "margin weeks 1-4", season[test], new[test], mean[test], y[test], v))
    one("obvious input: snap-weighted age", (e["h_age"] - e["a_age"]).to_numpy())
    add = 2.0 * d / d.std()
    b1, b0 = walk(d, y + add)[1], walk(d, y)[1]
    null = np.mean([walk(shuffled(400 + j), y + add)[1] - walk(shuffled(400 + j), y)[1] for j in range(M.COPIES)])
    print(f"  planted 2 points per sd: the slope moves {(b1 - b0) * d.std():+.2f} points per sd; shuffled {null * d.std():+.2f}")

    # season wins
    res = s.join(M.walk("elo", "margin").select("game_id", "y"), on="game_id").with_columns(m=pl.when(c("home")).then(c("y")).otherwise(-c("y")))
    wins = res.group_by("team", "season").agg(wins=((c("m") > 0).cast(pl.Float64) + 0.5 * (c("m") == 0)).sum())
    first = g.filter(c("week") == 1)
    rating = pl.concat([first.select("season", team="home_team", rating="home_rating"), first.select("season", team="away_team", rating="away_rating")])
    w = wins.join(rating, on=["team", "season"]).join(a.select("team", "season", "shift"), on=["team", "season"]).sort("team", "season")
    ws, wy = w["season"].to_numpy(), w["wins"].to_numpy()
    out = {}
    for name, cols in (("base", ["rating"]), ("with", ["rating", "shift"])):
        X = np.column_stack([np.ones(w.height), w.select(cols).to_numpy()])
        p = np.full(w.height, np.nan)
        for T in range(2018, 2025):
            tr, te = ws < T, ws == T
            p[te] = X[te] @ np.linalg.lstsq(X[tr], wy[tr], rcond=None)[0]
        out[name] = p
    t = np.isin(ws, np.arange(2018, 2025))
    print(f"  season wins (second outcome), {t.sum()} team-seasons: {M.fmt(share(out['with'], out['base'], wy, t, ws))}")

    # weeks 1-4 team EPA
    for variant, name in (("off_next3_ridge", "offense EPA"), ("def_next3_ridge", "defense EPA allowed")):
        h = M.walk("team-efficiency", variant).filter(c("week") <= 4).select("game_id", "team", "season", "mean", "y")
        h = h.with_columns(t=c("team").replace(MOVE)).join(a.select(t="team", season="season", shift="shift"), on=["t", "season"]).sort("game_id", "team")
        hs, hm, hy, x = (h[k].to_numpy() for k in ("season", "mean", "y", "shift"))
        p = hm.copy()
        for T in range(2018, 2025):
            tr, te = (hs < T) & (hs >= 2016), hs == T
            p[te] = hm[te] + float((x[tr] * (hy[tr] - hm[tr])).sum() / (x[tr] ** 2).sum()) * x[te]
        t = np.isin(hs, np.arange(2018, 2025))
        print(f"  weeks 1-4 {name} (second outcome), {t.sum()} team-games: {M.fmt(share(p, hm, hy, t, hs))}")


# ------------------------------------------------------------------ I848
def i848() -> None:
    print("\n=== I848: the market's backup-QB move against our matched absence, on the same Out games ===")
    src = M.source(2008)
    games = M.part(src, "game", "schedule")
    pre = M.part(src, "team_game", "pregame").select("game_id", "team", "qb_id")
    eff = M.part(src, "team_game", "efficiency").select("game_id", "team", "eff_plays", "eff_epa")
    lines = None
    for part_name in ("pregame", "schedule"):
        x = M.part(src, "game", part_name)
        if "spread_line" in x.columns:
            lines = x.select("game_id", "spread_line")
    scores = games if "home_score" in games.columns else M.part(src, "game", "result")
    res = scores.select("game_id", margin=c("home_score") - c("away_score"))
    s = M.part(src, "team_game", "schedule").select("game_id", "team", "season", "week", "game_type", "home", "opponent")
    s = s.join(pre, on=["game_id", "team"], how="left").join(eff, on=["game_id", "team"], how="left").join(lines, on="game_id", how="left").join(res, on="game_id", how="left")
    sign = pl.when(c("home")).then(1.0).otherwise(-1.0)
    s = s.with_columns(margin=sign * c("margin"), spread=sign * c("spread_line"), t=c("team").replace(MOVE), o=c("opponent").replace(MOVE))
    s = s.filter(c("game_type") == "REG").sort("t", "season", "week")
    s = s.with_columns(form=c("eff_epa").shift(1).rolling_sum(8, min_samples=8).over("t") / c("eff_plays").shift(1).rolling_sum(8, min_samples=8).over("t"),
                       k=pl.int_range(pl.len()).over("t", "season"))

    # the main QB over the previous 3 games of this season
    st = M.part(src, "player_game", "stats").select("gsis_id", "game_id", "attempts", "sacks_suffered")
    ro = M.part(src, "player_game", "roster").select("gsis_id", "game_id", "team", "position").unique(["gsis_id", "game_id"])
    order = s.select("game_id", "team", "t", "season", "k")
    q = st.join(ro.filter(c("position") == "QB"), on=["gsis_id", "game_id"]).join(order, on=["game_id", "team"])
    q = q.with_columns(db=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0))
    w = pl.concat([q.with_columns(k=c("k") + j) for j in (1, 2, 3)]).group_by("t", "season", "k", "gsis_id").agg(s=c("db").sum()).filter(c("s") > 0)
    w = w.sort(["t", "season", "k", "s", "gsis_id"], descending=[False, False, False, True, False]).group_by("t", "season", "k", maintain_order=True).first()
    s = s.join(w.select("t", "season", "k", main="gsis_id"), on=["t", "season", "k"], how="left")
    sn = M.part(src, "player_game", "snaps").filter(c("offense_snaps") > 0).select(main="gsis_id", game_id="game_id", snapped=pl.lit(True))
    threw = q.filter(c("db") > 0).select(main="gsis_id", game_id="game_id", threw=pl.lit(True))
    out_ = M.part(src, "player_game", "injury").filter(c("report_status") == "Out").select(main="gsis_id", game_id="game_id", out=pl.lit(True)).unique()
    for extra in (sn.unique(["main", "game_id"]), threw.unique(["main", "game_id"]), out_):
        s = s.join(extra, on=["main", "game_id"], how="left")
    # snap counts start in 2012: before that, "no snap" is read as no dropback
    s = s.with_columns(absent=(c("k") >= 3) & c("main").is_not_null() & c("snapped").is_null() & c("threw").is_null(), out=c("out").fill_null(False))

    # the market's move: known-truths' ratings method, one season at a time
    starts = s.group_by("t", "season", "qb_id").agg(n=pl.len()).sort(["t", "season", "n", "qb_id"], descending=[False, False, True, False])
    starts = starts.group_by("t", "season", maintain_order=True).first().select("t", "season", regqb="qb_id")
    s = s.join(starts, on=["t", "season"], how="left").with_columns(backup=c("qb_id") != c("regqb"))
    s = s.join(s.select("game_id", o="t", obackup="backup"), on=["game_id", "o"], how="left")
    fitted = []
    for season, d in s.drop_nulls("spread").group_by("season", maintain_order=True):
        fit = d.filter(~c("backup") & ~c("obackup") & c("home"))
        teams = sorted(set(d["t"]))
        ix = {t: i for i, t in enumerate(teams)}
        X = np.zeros((fit.height + 1, len(teams) + 1))
        X[: fit.height, -1] = 1
        for r, (t, o) in enumerate(zip(fit["t"], fit["o"], strict=True)):
            X[r, ix[t]] += 1
            X[r, ix[o]] -= 1
        X[-1, :-1] = 1
        b = np.linalg.lstsq(X, np.r_[fit["spread"].to_numpy(), 0], rcond=None)[0]
        pred = [b[ix[t]] - b[ix[o]] + (1 if h else -1) * b[-1] for t, o, h in zip(d["t"], d["o"], d["home"], strict=True)]
        fitted.append(d.select("game_id", "team").with_columns(fit=pl.Series(pred)))
    s = s.join(pl.concat(fitted), on=["game_id", "team"], how="left").with_columns(move=c("spread") - c("fit"), miss=c("margin") - c("spread"))

    d = s.filter(c("season") >= 2009).drop_nulls(["form", "margin", "spread"])
    a = d.filter(c("absent") & c("out") & ~c("obackup"))
    pool = {k[0]: v for k, v in s.drop_nulls(["form", "margin", "spread"]).filter(~c("absent")).partition_by("t", as_dict=True).items()}
    out = []
    for row in a.iter_rows(named=True):
        near = pool[row["t"]].filter(((c("season") - row["season"]).abs() <= 1) & ((c("form") - row["form"]).abs() <= 0.04))
        near = near.with_columns(gap=(c("form") - row["form"]).abs()).sort("gap", "game_id").head(8)
        if near.height == 0:
            continue
        out.append({"season": row["season"], "cl": f"{row['t']}_{row['season']}", "move": row["move"], "miss": row["miss"],
                    "matched": row["margin"] - near["margin"].mean(), "matched_spread": row["spread"] - near["spread"].mean(),
                    "matched_miss": row["miss"] - near["miss"].mean()})
    m = pl.DataFrame(out)
    cl = m["cl"].to_numpy()
    print(f"  {a.height} Out games (opponent starting its regular), {m.height} matched, {m['season'].min()}-{m['season'].max()}")

    def line(label, x):
        lo, hi = boot(cl, lambda i: x[i].mean())
        print(f"  {label}: {x.mean():+.2f} points (90% {lo:+.2f} to {hi:+.2f})")
        return float(x.mean())

    mv = line("the market's move (spread less the ratings fit)", m["move"].to_numpy())
    mt = line("the margin's matched cost", m["matched"].to_numpy())
    line("market's move less matched cost", (m["move"] - m["matched"]).to_numpy())
    print(f"  PASS RULE (within 1 point): {abs(mv - mt) <= 1}")
    line("margin less the closing spread (near 0 sides with the market)", m["miss"].to_numpy())
    ms = line("decomposition: matched spread move", m["matched_spread"].to_numpy())
    mm = line("decomposition: matched miss against the spread", m["matched_miss"].to_numpy())
    print(f"  identity check: {ms:+.3f} + {mm:+.3f} = {ms + mm:+.3f} against {mt:+.3f}")
    # added after the result: is the miss against the spread one era's, a few games', or the filter's?
    r = m["miss"].to_numpy()
    print(f"  [added after] covered the closing spread: {int((r > 0).sum())} of {int((r != 0).sum())} decided games ({(r > 0).sum() / (r != 0).sum():.0%}); median miss {np.median(r):+.1f}")
    for lab, keep in (("2009-2016", m["season"] <= 2016), ("2017-2024", m["season"] >= 2017)):
        x, k = m.filter(keep), cl[keep.to_numpy()]
        for name in ("move", "matched", "miss"):
            v = x[name].to_numpy()
            lo, hi = boot(k, lambda i: v[i].mean())
            print(f"  [added after] {lab} ({x.height}) {name}: {v.mean():+.2f} ({lo:+.2f} to {hi:+.2f})")
    every = d.filter(c("absent") & c("out"))
    x = every["miss"].to_numpy()
    lo, hi = boot((every["t"] + "_" + every["season"].cast(pl.String)).to_numpy(), lambda i: x[i].mean())
    print(f"  [added after] margin less spread, every Out game ({every.height}): {x.mean():+.2f} ({lo:+.2f} to {hi:+.2f})")
    for s_, g in m.group_by("season", maintain_order=True):
        ROWS.append({"idea": "I848", "form": "move less matched (points)", "season": int(s_[0]), "rows": g.height, "gain_pct": float((g["move"] - g["matched"]).mean()), "pooled_pct": mv - mt})


def main() -> None:
    i419()
    i420()
    i848()
    pl.DataFrame(ROWS, infer_schema_length=None).write_csv(M.HERE / "n21_rest_seasons.csv")


if __name__ == "__main__":
    main()
