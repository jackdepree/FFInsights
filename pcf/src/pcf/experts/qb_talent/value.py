"""His value in points against a replacement QB, and the market check (I199; decision 0061,
calls 18-23). Writes `value.txt`.

- **His rate before each game** is the shipped in-season rung's QB part (rung 2: its walk-forward
  weight on his pooled rate times the pooled rate; the opponent's part is left out, since it isn't
  his), computed for any QB at any kickoff from his games before it.
- **A backup start** is a team-game whose starting QB (`team_game.qb_id`, known before kickoff)
  isn't the usual starter: the most dropbacks in the team's earlier games that season; in its
  first game, last season's main QB if he's on its first-game roster, else the starter.
- **Replacement level** for season T (v2, the CEO's spot-check, 2026-11-30; decision 0061, call 43)
  is the backup starters' actual EPA a dropback in backup starts of seasons before T (2007 on,
  games with 15+ dropbacks, dropback-weighted): one generalized number a season, never the
  individual backup (the CEO: "we should not use the actual individual's backup as the value").
  v1's level, their mean pre-game rate, ran 0.07 too kind and is kept as `repl_v1`.
- **The backup-start offset** (v2, call 44): in a backup start, the starter's rate adds the mean
  miss of the shipped next-game forecast on backup starts of seasons before T (2007 on, 15+
  dropbacks), walk-forward.
- **Value (passing)** = (his rate - replacement) x his team's expected dropbacks a game (last
  season's a game, then this season's so far, shrunk with 4 games of last season's weight).
  **Running** = (his designed runs a game - a replacement's) x the QB-run premium (QB seasons with
  20+ designed runs, seasons before T). A season = 17 games.
- **The market check:** each game's closing home spread (as the home side's expected margin) on
  home field and team-season ratings (+1 home, -1 away), plus beta x (the home side's starter-less-
  usual value difference minus the away side's). The ratings take out each team-season, so beta is
  read from starter changes within a season. **beta = 1 means our points are the market's.** The
  same fit on the actual margin is the second reading. The interval resamples home team-seasons.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import inseason as I
from pcf.experts.qb_talent import report as Rp
from pcf.experts.qb_talent import runs as Ru
from pcf.validation import stabilize as st

c = pl.col
SEASON_GAMES = 17
SHRINK_GAMES = 4.0
SEEN = 100  # dropbacks seen: under it a backup's offset is its own (F382)
RUNS_PRIOR_GAMES = 2.0


def coefs_r2(o: dict, fr: pl.DataFrame) -> dict[int, tuple[float, float, float]]:
    """Per season T: rung 2's chosen delta and its fitted weights (on the pool, on the opponent)."""
    x = o["next"]
    y, w, s = x["y"], x["w"], x["season"]
    yf = np.where(x["scored"], y, np.nan)
    out = {}
    for T, (dl, kd) in x["r2_pick"].items():
        X = np.column_stack([x["pools"][dl], x["opp"][kd]])
        ok = (s < T) & np.isfinite(yf) & np.isfinite(X).all(1)
        b = st.wls(X[ok], yf[ok], w[ok])
        out[int(T)] = (float(dl), float(b[0]), float(kd))
    return out


def qb_clock(g: pl.DataFrame, s: pl.DataFrame) -> pl.DataFrame:
    """Per QB game: his cumulative sums after it (to look up 'before a kickoff' by as-of join)."""
    g = g.filter((c("db") > 0) | (c("run_n") > 0)).sort("kickoff", "game_id", "id")
    return g.with_columns(
        cum_db=c("db").cum_sum().over("season", "id"), cum_e=c("epa_x").cum_sum().over("season", "id"),
        cum_runs=c("run_n").cum_sum().over("season", "id"), cum_g=pl.int_range(1, pl.len() + 1).over("season", "id"),
    ).select("season", "id", "kickoff", "cum_db", "cum_e", "cum_runs", "cum_g")


def rate_at(q: pl.DataFrame, clock: pl.DataFrame, s: pl.DataFrame, co: dict, pull: K.Pull) -> pl.DataFrame:
    """For rows (season, id = a QB, kickoff): his pre-game rate (rung 2's QB part), its posterior
    sd, and his designed runs a game, from games strictly before the kickoff."""
    qq = q.with_row_index("_r").sort("kickoff")
    j = qq.join_asof(clock.sort("kickoff"), on="kickoff", by=["season", "id"], strategy="backward", allow_exact_matches=False)
    j = j.sort("_r")
    for h in (1, 2):
        j = j.join(s.select(c("season") + h, "id", *[c(x).alias(f"h{h}_{x}") for x in ("db", "epa_x", "run_n", "n_games")]),
                   on=["season", "id"], how="left", maintain_order="left")  # fmt: skip
    j = j.with_columns([c(x).fill_null(0.0) for x in j.columns if x.startswith(("cum_", "h1_", "h2_"))])
    sea = j["season"].to_numpy()
    dl = np.array([co.get(int(t), (0.5, np.nan, 0))[0] for t in sea])
    b = np.array([co.get(int(t), (0.5, np.nan, 0))[1] for t in sea])
    k = np.array([pull.k(int(t) - 1) for t in sea])
    s2 = np.array([pull.sigma2(int(t) - 1) for t in sea])
    num = j["cum_e"].to_numpy() + dl * j["h1_epa_x"].to_numpy() + dl**2 * j["h2_epa_x"].to_numpy()
    den = j["cum_db"].to_numpy() + dl * j["h1_db"].to_numpy() + dl**2 * j["h2_db"].to_numpy()
    pool = num / (den + k)
    gm = j["cum_g"].to_numpy() + j["h1_n_games"].to_numpy()
    runs_g = (j["cum_runs"].to_numpy() + j["h1_run_n"].to_numpy()) / np.maximum(gm, 1e-9)
    return j.select("_r").with_columns(rate=b * pool, rate_sd=np.abs(b) * np.sqrt(s2 / (den + k)), runs_g=runs_g,
                                       runs_games=gm, seen=den)  # fmt: skip


def team_frame(g: pl.DataFrame) -> pl.DataFrame:
    """Per team-game: the starter, the usual starter, the team's expected dropbacks a game, the
    spread and the margin."""
    tg = D.load("team_games").filter(c("season") >= D.FIRST).sort("kickoff", "game_id", "team")
    ro = D.roster()
    tdb = g.group_by("game_id", c("posteam").alias("team")).agg(t_db=c("db").sum())
    tg = tg.join(tdb, on=["game_id", "team"], how="left").with_columns(c("t_db").fill_null(0.0))
    # the usual starter: most dropbacks in the team's earlier games this season
    qg = g.filter(c("db") > 0).select("season", "game_id", c("posteam").alias("team"), "id", "db", "kickoff")
    last_main = (
        g.group_by("season", c("posteam").alias("team"), "id").agg(n=c("db").sum())
        .sort(["n", "id"], descending=[True, False]).group_by("season", "team").agg(main=c("id").first())
    )  # fmt: skip
    first = tg.group_by("season", "team").agg(wk=c("week").min())
    on1 = ro.join(first, on=["season", "team"]).filter(c("week") == c("wk")).select("season", "team", c("gsis_id").alias("main"), on1=pl.lit(True))
    qg_sorted = qg.sort("kickoff")
    # fill the dict in time order: a second pass that records dropbacks after each game
    usual, cum = [], {}
    byg = {}
    for gid, team, qid, n in qg_sorted.select("game_id", "team", "id", "db").iter_rows():
        byg.setdefault((gid, team), []).append((qid, n))
    for season, gid, team in tg.select("season", "game_id", "team").iter_rows():
        d = cum.setdefault((season, team), {})
        usual.append(max(d.items(), key=lambda kv: (kv[1], kv[0]))[0] if d else None)
        for qid, n in byg.get((gid, team), []):
            d[qid] = d.get(qid, 0.0) + n
    tg = tg.with_columns(usual=pl.Series(usual, dtype=pl.Utf8))
    lm = last_main.with_columns(c("season") + 1).join(on1, on=["season", "team", "main"], how="inner").select("season", "team", last_main_qb="main")
    tg = tg.join(lm, on=["season", "team"], how="left").with_columns(
        usual=pl.coalesce("usual", "last_main_qb", "qb_id")
    )
    # expected dropbacks a game
    tg = tg.with_columns(g_before=pl.int_range(pl.len()).over("season", "team"),
                         db_before=c("t_db").cum_sum().over("season", "team") - c("t_db"))  # fmt: skip
    last = tg.group_by("season", "team").agg(last_dbg=c("t_db").mean()).with_columns(c("season") + 1)
    tg = tg.join(last, on=["season", "team"], how="left")
    lg = tg.group_by("season").agg(lg=c("t_db").mean()).with_columns(c("season") + 1)
    tg = tg.join(lg, on="season", how="left").with_columns(last_dbg=pl.coalesce("last_dbg", "lg", pl.lit(35.0)))
    tg = tg.with_columns(exp_db=(c("db_before") + SHRINK_GAMES * c("last_dbg")) / (c("g_before") + SHRINK_GAMES))
    return tg.with_columns(backup=(c("qb_id") != c("usual")))


def values(o: dict | None = None) -> dict:
    g = D.qb_games()
    s = D.qb_seasons(g)
    o = I.run_all(g) if o is None else o
    co = coefs_r2(o, o["frame"])
    pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    clock = qb_clock(g, s)
    tg = team_frame(g)
    st_ = rate_at(tg.select("season", c("qb_id").alias("id"), "kickoff"), clock, s, co, pull)
    us_ = rate_at(tg.select("season", c("usual").alias("id"), "kickoff"), clock, s, co, pull)
    tg = tg.with_columns(st_rate=st_["rate"], st_sd=st_["rate_sd"], st_runs=st_["runs_g"], st_seen=st_["seen"],
                         us_rate=us_["rate"], us_runs=us_["runs_g"])  # fmt: skip
    seasons = sorted(tg["season"].unique().to_list())
    sb = starter_games(o, tg, g)
    seen = tg.select("game_id", c("team").alias("posteam"), "st_seen")
    sb = sb.join(seen, on=["game_id", "posteam"], how="left")
    off = backup_offsets(sb, seasons)
    bins = {few: backup_offsets(sb, seasons, few=few, fallback=off) for few in (True, False)}
    little = c("st_seen").fill_null(0.0) <= SEEN
    tg = tg.with_columns(bk_off=pl.when(c("backup") & little).then(c("season").replace_strict(bins[True], default=0.0))
                         .when(c("backup")).then(c("season").replace_strict(bins[False], default=0.0))
                         .otherwise(0.0).fill_null(0.0))  # fmt: skip
    tg = tg.with_columns(st_rate=c("st_rate") + c("bk_off"))
    # replacement level and premium, from earlier seasons only
    bk = tg.filter(c("backup"), c("st_rate").is_finite())
    repl, repl_v1, repl_runs, prem = averaged_replacement(sb, seasons), {}, {}, {}
    pr = Ru.premium()
    for T in seasons:
        e = bk.filter(c("season") < T)
        repl_v1[T] = float((e["st_rate"] - e["bk_off"]).mean()) if e.height >= 20 else np.nan
        repl_runs[T] = float(e["st_runs"].mean()) if e.height >= 20 else np.nan
        ps = [v for t, v in pr.items() if t < T]
        prem[T] = float(np.mean(ps)) if ps else np.nan
    tg = tg.with_columns(
        repl=c("season").replace_strict(repl, default=None).cast(pl.Float64),
        repl_v1=c("season").replace_strict(repl_v1, default=None).cast(pl.Float64),
        repl_runs=c("season").replace_strict(repl_runs, default=None).cast(pl.Float64),
        premium=c("season").replace_strict(prem, default=None).cast(pl.Float64),
    )
    tg = tg.with_columns(
        pass_value=(c("st_rate") - c("repl")) * c("exp_db"),
        run_value=(c("st_runs") - c("repl_runs")) * c("premium"),
        us_value=(c("us_rate") - c("repl")) * c("exp_db") + (c("us_runs") - c("repl_runs")) * c("premium"),
    ).with_columns(
        value=c("pass_value") + c("run_value"),
        value_q10=(c("st_rate") - K.Z80 * c("st_sd") - c("repl")) * c("exp_db") + c("run_value"),
        value_q90=(c("st_rate") + K.Z80 * c("st_sd") - c("repl")) * c("exp_db") + c("run_value"),
    ).with_columns(delta=c("value") - c("us_value"))
    return {"team_games": tg, "repl": repl, "repl_v1": repl_v1, "repl_runs": repl_runs, "premium": prem,
            "offsets": off, "coefs": co, "o": o}  # fmt: skip


def starter_games(o: dict, tg: pl.DataFrame, g: pl.DataFrame) -> pl.DataFrame:
    """Every QB game the rung 2 forecast scored (15+ dropbacks), with whether he started a backup
    start: season, y (his EPA a dropback), r2 (the forecast), db, epa_x, bstart."""
    x = o["next"]
    fr = o["frame"].select("game_id", "id", "posteam", "season").with_columns(
        y=pl.Series(x["y"]), r2=pl.Series(x["r2"]), sc=pl.Series(x["scored"]))
    fr = fr.filter(c("sc"), c("y").is_finite(), c("r2").is_finite())
    fr = fr.join(g.select("game_id", "id", "db", "epa_x"), on=["game_id", "id"], how="left").filter(c("db") >= K.GAME_FLOOR)
    t = tg.select("game_id", c("team").alias("posteam"), "qb_id", "backup")
    fr = fr.join(t, on=["game_id", "posteam"], how="left")
    return fr.with_columns(bstart=((c("id") == c("qb_id")) & c("backup")).fill_null(False))


def backup_offsets(
    sb: pl.DataFrame, seasons, first: int = D.FIRST + 1, few: bool | None = None,
    fallback: dict[int, float] | None = None,
) -> dict[int, float]:  # fmt: skip
    """Per season T: the mean miss (y - r2) of backup starters in seasons first..T-1. `few` keeps
    one bin: under `SEEN` dropbacks seen (True) or more (False) (night batch N28, F382). Under 20
    starts: `fallback`'s value for the season, else 0."""
    if few is not None:
        seen = c("st_seen").fill_null(0.0)
        sb = sb.filter((seen <= SEEN) if few else (seen > SEEN))
    out = {}
    for T in seasons:
        e = sb.filter(c("bstart"), c("season") < T, c("season") >= first)
        small = (fallback or {}).get(int(T), 0.0)
        out[int(T)] = float((e["y"] - e["r2"]).mean()) if e.height >= 20 else small
    return out


def averaged_replacement(sb: pl.DataFrame, seasons, first: int = D.FIRST + 1) -> dict[int, float]:
    """Per season T: backup starters' actual EPA a dropback in seasons first..T-1, dropback-weighted."""
    out = {}
    for T in seasons:
        e = sb.filter(c("bstart"), c("season") < T, c("season") >= first)
        out[int(T)] = float(e["epa_x"].sum() / e["db"].sum()) if e.height >= 20 else np.nan
    return out


def market(tg: pl.DataFrame, y_col: str, seasons, draws: int = 1000) -> dict:
    """beta of the home side's expected (or actual) margin on the starters' value differences,
    beside home field and team-season ratings."""
    h = tg.filter(c("home"), c("season").is_in(list(seasons)))
    a = tg.filter(~c("home")).select("game_id", a_team="team", a_delta="delta")
    m = h.join(a, on="game_id").filter(c("delta").is_finite(), c("a_delta").is_finite(), c("spread").is_not_null(), c("margin").is_not_null())
    if y_col == "spread":
        y = -m["spread"].to_numpy().astype(float)
    elif y_col == "ats":
        y = (m["margin"] + m["spread"]).to_numpy().astype(float)
    else:
        y = m["margin"].to_numpy().astype(float)
    x = (m["delta"] - m["a_delta"]).to_numpy()
    hk = (m["team"] + "_" + m["season"].cast(pl.Utf8)).to_list()
    ak = (m["a_team"] + "_" + m["season"].cast(pl.Utf8)).to_list()
    u = sorted(set(hk) | set(ak))
    ix = {k: i for i, k in enumerate(u)}
    n = len(y)
    rows = np.r_[np.arange(n), np.arange(n), np.arange(n)]
    cols = np.r_[[ix[k] for k in hk], [ix[k] for k in ak], np.full(n, len(u))]
    vals = np.r_[np.ones(n), -np.ones(n), np.ones(n)]
    F = sp.csr_matrix((vals, (rows, cols)), shape=(n, len(u) + 1))
    rx = x - F @ lsqr(F, x, atol=1e-10, btol=1e-10)[0]
    ry = y - F @ lsqr(F, y, atol=1e-10, btol=1e-10)[0]
    beta = float(rx @ ry / (rx @ rx))
    cl, inv = np.unique(np.array(hk), return_inverse=True)
    sxy, sxx = np.bincount(inv, rx * ry), np.bincount(inv, rx * rx)
    idx = K.rng(7).integers(0, len(cl), (draws, len(cl)))
    bs = sxy[idx].sum(1) / sxx[idx].sum(1)
    lo, hi = np.percentile(bs, [5, 95])
    return {"beta": beta, "lo": float(lo), "hi": float(hi), "games": n, "changes": int((np.abs(x) > 1e-9).sum())}


def report() -> dict:
    out = K.Report("value")
    out("# qb-talent build: his value in points against a replacement, and the market check (I199)", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.")
    v = values()
    tg = v["team_games"]
    out("  replacement level by season (v2: backup starters' actual EPA a dropback in backup starts of earlier seasons, over the situation): " + "; ".join(f"{t} {x:+.3f}" for t, x in v["repl"].items() if np.isfinite(x)))
    out("  v1's level (their mean pre-game rate, too kind): " + "; ".join(f"{t} {x:+.3f}" for t, x in v["repl_v1"].items() if np.isfinite(x)))
    out("  the backup-start offset on the starter's rate (earlier seasons' mean miss on backup starts): " + "; ".join(f"{t} {x:+.3f}" for t, x in v["offsets"].items() if x))
    out("  a replacement's designed runs a game: " + "; ".join(f"{t} {x:.2f}" for t, x in v["repl_runs"].items() if np.isfinite(x)))
    out("  the QB-run premium used (20+ run seasons, earlier seasons' mean): " + "; ".join(f"{t} {x:+.3f}" for t, x in v["premium"].items() if np.isfinite(x)))
    bk = tg.filter(c("backup"))
    out(f"  backup starts: {bk.height:,} of {tg.height:,} team-games ({bk.height / tg.height:.1%}); with a value: {bk.filter(c('value').is_finite()).height:,}")
    ok = tg.filter(c("value").is_finite(), c("season").is_in(list(K.TEST)))
    starters = ok.filter(~c("backup"))
    out("", "## Values, test seasons 2016-2024 (points a game)")
    out(f"  usual starters: mean {starters['value'].mean():+.2f} (passing {starters['pass_value'].mean():+.2f}, running {starters['run_value'].mean():+.2f}); 10th to 90th percentile {starters['value'].quantile(0.1):+.2f} to {starters['value'].quantile(0.9):+.2f}")
    out(f"  backup starters: mean {ok.filter(c('backup'))['value'].mean():+.2f}")
    out(f"  the value's 80% range from his talent's range: mean width {(ok['value_q90'] - ok['value_q10']).mean():.2f} points a game")
    per = ok.group_by("season", c("qb_id").alias("id")).agg(v=c("value").mean(), runv=c("run_value").mean(), g=pl.len()).filter(c("g") >= 8)
    nm = D.names()
    per = per.join(nm, on="id", how="left")
    top = per.sort("v", descending=True).group_by("season").head(1).sort("season")
    out("  the most valuable starter each season (8+ starts; points a game, running part): " + "; ".join(f"{r_['season']} {r_['name']} {r_['v']:+.1f} ({r_['runv']:+.1f})" for r_ in top.iter_rows(named=True)))
    out(f"  the best season's value: {per['v'].max():+.2f} points a game ({per['v'].max() * SEASON_GAMES:+.0f} a season)")
    res = {"starter_mean": float(starters["value"].mean()), "best": float(per["v"].max()),
           "repl_2024": v["repl"].get(2024), "repl_v1_2024": v["repl_v1"].get(2024), "offset_2024": v["offsets"].get(2024),
           "premium_2024": v["premium"].get(2024)}  # fmt: skip
    out("", "## The market check (I199): beta = market points per point of our value")
    for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2008-2015", tuple(range(2008, 2016))), ("all 2008-2024", tuple(range(2008, 2025)))):
        for ycol, nm in (("spread", "the closing spread"), ("margin", "the actual margin (second reading)"),
                         ("ats", "(reading after the run) the margin beyond the closing spread")):
            m = market(tg, ycol, yrs)
            out(f"  {lab}, {nm}: beta {m['beta']:.2f} (90% {m['lo']:.2f} to {m['hi']:.2f}); games {m['games']:,}, with a starter change {m['changes']:,}")
            res[f"market_{ycol}_{lab.split()[0]}"] = m
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    Rp.save_verdicts({"value": res})
    tg.write_parquet(D.cache_dir() / "values.parquet")
    return res
