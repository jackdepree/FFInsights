"""The CEO's spot-check (2026-11-30: "spot check the backup-start miss please."): is the shipped
next-game forecast's miss on backup starts real, how did those backups come in, and does it change
what ships? Writes `build/spotcheck_backup.txt`. A diagnosis after the fact: the injury report
here only sorts the rows, it is never a model input.

**The rows:** the saved talent history's `next_game_epa_per_dropback` (rung 2, walk-forward), QB
games with 15+ dropbacks; the miss is his game's EPA a dropback over the situation less the
forecast (negative: the forecast was too kind). **How he came in**, per row:
- *usual starter:* he started and is the usual starter (value.py's rule);
- *relief:* he didn't start (came in mid-game: an injury, a benching or a blowout);
- *backup start, usual starter listed Out or Doubtful:* an injury start;
- *backup start, usual starter off the game's roster:* injured reserve, cut or traded;
- *backup start, usual starter on the roster and not listed Out:* a planned start (a benching, a
  rookie taking over, a rest game).

**The averaged replacement level** (the CEO's answer 3: "we can use a generalized value for
replacement level but we should not use the actual individual's backup as the value"): one number
a season, the backup starters' actual EPA a dropback in backup starts of the seasons before
(dropback-weighted), beside today's (their mean pre-game forecast).
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import TableSource
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D

c = pl.col
DRAWS = 2000
EARLY = tuple(range(2010, 2016))
HOW = ["usual starter", "relief", "backup start: usual Out or Doubtful", "backup start: usual off the roster",
       "backup start: usual on the roster (planned)"]  # fmt: skip


V1_RUN = "8d3aa1042522416892448b6220ec5485"  # the spot-checked forecast: v1's saved history


def rows(run_id: str | None = None) -> pl.DataFrame:
    """Every QB game with 15+ dropbacks and a saved next-game forecast, with how he came in."""
    run_id = run_id or V1_RUN
    h = pl.read_parquet(get_config().zone("outputs") / D.ID / "talent" / run_id / "history.parquet")
    h = h.filter(c("quantity") == "next_game_epa_per_dropback").select("game_id", "gsis_id", "season", "mean")
    g = D.qb_games().select("game_id", c("id").alias("gsis_id"), c("posteam").alias("team"), "week", "db", "epa_x")
    v = pl.read_parquet(D.cache_dir() / "values.parquet").select("game_id", "team", "qb_id", "usual", "backup", "st_seen", "kickoff")
    d = h.join(g, on=["game_id", "gsis_id"]).filter(c("db") >= K.GAME_FLOOR).join(v, on=["game_id", "team"], how="left")
    seasons = sorted(d["season"].unique().to_list())
    src = TableSource(seasons=seasons)
    inj = src.part("player_game", "injury").filter(c("report_status").is_in(["Out", "Doubtful"]))
    inj = inj.select("game_id", c("gsis_id").alias("usual"), usual_out=pl.lit(True)).unique()
    ro = src.part("player_game", "roster").select("game_id", "team", c("gsis_id").alias("usual"), usual_on=pl.lit(True)).unique()
    d = d.join(inj, on=["game_id", "usual"], how="left").join(ro, on=["game_id", "team", "usual"], how="left")
    started = c("gsis_id") == c("qb_id")
    how = (
        pl.when(~started).then(pl.lit(HOW[1]))
        .when(~c("backup")).then(pl.lit(HOW[0]))
        .when(c("usual_out").fill_null(False)).then(pl.lit(HOW[2]))
        .when(~c("usual_on").fill_null(False)).then(pl.lit(HOW[3]))
        .otherwise(pl.lit(HOW[4]))
    )  # fmt: skip
    d = d.with_columns(y=c("epa_x") / c("db"), how=how, bstart=started & c("backup").fill_null(False))
    # games into the backup's run of starts (1 = the first backup start since the usual starter's last)
    d = d.sort("kickoff").with_columns(run_no=c("bstart").cast(pl.Int32).cum_sum().over("season", "team", "gsis_id"))
    return d.with_columns(miss=c("y") - c("mean"))


def _mean_ci(x: np.ndarray, week_key: np.ndarray, seed: int = 0) -> tuple[float, float, float]:
    """Mean with a 90% interval resampling weeks (the miss lenses' way)."""
    u, inv = np.unique(week_key, return_inverse=True)
    s, n = np.bincount(inv, x), np.bincount(inv)
    idx = K.rng(seed).integers(0, len(u), (DRAWS, len(u)))
    bs = s[idx].sum(1) / n[idx].sum(1)
    lo, hi = np.percentile(bs, [5, 95])
    return float(x.mean()), float(lo), float(hi)


def _line(d: pl.DataFrame, label: str) -> str:
    if d.height == 0:
        return f"  {label}: no rows"
    m, lo, hi = _mean_ci(d["miss"].to_numpy(), (d["season"] * 100 + d["week"]).to_numpy())
    w = float((d["miss"] * d["db"]).sum() / d["db"].sum())
    return f"  {label}: {d.height:,} games, average miss {m:+.3f} ({lo:+.3f} to {hi:+.3f}); dropback-weighted {w:+.3f}"


def shuffled(d: pl.DataFrame, flag: str, copies: int = DRAWS, seed: int = 0) -> tuple[float, float, float]:
    """The flag's average miss, and the share of copies (the flag shuffled within season) at or below it."""
    x, f, s = d["miss"].to_numpy(), d[flag].to_numpy().astype(bool), d["season"].to_numpy()
    obs = float(x[f].mean())
    r = K.rng(seed)
    out = np.empty(copies)
    groups = [np.flatnonzero(s == t) for t in np.unique(s)]
    for i in range(copies):
        ff = f.copy()
        for ix in groups:
            ff[ix] = f[ix][r.permutation(len(ix))]
        out[i] = x[ff].mean()
    return obs, float((out <= obs).mean()), float(np.percentile(out, 1))


def replacement(d: pl.DataFrame) -> dict[int, tuple[float, float, int]]:
    """Per season T: v1's level (backup starters' mean forecast), the averaged one (their
    actual EPA a dropback, dropback-weighted), from backup starts of seasons before T."""
    v = pl.read_parquet(D.cache_dir() / "values.parquet")
    col = "repl_v1" if "repl_v1" in v.columns else "repl"
    b = d.filter(c("bstart"))
    out = {}
    for T in sorted(v["season"].unique().to_list()):
        e = b.filter(c("season") < T)
        if e.height < 20:
            continue
        cur = v.filter(c("season") == T)[col].drop_nulls()
        out[T] = (float(cur[0]) if cur.len() else np.nan, float(e["epa_x"].sum() / e["db"].sum()), e.height)
    return out


def offset_test(d: pl.DataFrame, seasons) -> tuple[dict, dict, dict]:
    """The shipped forecast against it plus a walk-forward backup-start offset (the earlier
    seasons' mean miss on backup starts), on every QB game and on backup starts alone."""
    d = d.sort("season")
    off = {}
    for T in seasons:
        e = d.filter(c("bstart"), c("season") < T, c("season") >= 2007)
        off[T] = float(e["miss"].mean()) if e.height >= 20 else 0.0
    t = d.filter(c("season").is_in(list(seasons))).with_columns(
        adj=c("mean") + pl.when(c("bstart")).then(c("season").replace_strict(off, default=0.0)).otherwise(0.0))
    allg = K.gain(t["y"], t["db"], t["mean"], t["adj"], t["gsis_id"])
    b = t.filter(c("bstart"))
    bk = K.gain(b["y"], b["db"], b["mean"], b["adj"], b["gsis_id"])
    per = K.per_season(t["y"], t["db"], t["mean"], t["adj"], t["season"])
    return allg, bk, {"offsets": off, "per_season": per}


def report(run_id: str | None = None) -> dict:
    out = K.Report("spotcheck_backup")
    out("# The CEO's spot-check: the backup-start miss (2026-11-30)", "",
        "The CEO: \"spot check the backup-start miss please.\" Odds in `ODDS.md`, written before the run.", "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")
    d = rows(run_id)
    test = d.filter(c("season").is_in(list(K.TEST)))
    early = d.filter(c("season").is_in(list(EARLY)))
    res: dict = {}

    out("## 1. Is it real? (shipped next-game forecast, QB games with 15+ dropbacks)")
    out(_line(test, "every QB game 2016-2024"))
    out(_line(test.filter(c("bstart")), "backup starts, the backup's own rows 2016-2024"))
    out(_line(early, "every QB game 2010-2015"))
    out(_line(early.filter(c("bstart")), "backup starts 2010-2015 (the earlier seasons)"))
    obs, share, p1 = shuffled(test, "bstart")
    out(f"  shuffled copies ({DRAWS:,}, the flag shuffled within season): {share:.2%} reach {obs:+.3f}; the copies' 1st percentile {p1:+.3f}")
    res["real"] = {"miss": obs, "share_copies": share}
    out("", "  by season (backup starts; average miss, 90% resampling weeks; games):")
    neg = 0
    for t in K.TEST:
        x = test.filter(c("bstart"), c("season") == t)
        m, lo, hi = _mean_ci(x["miss"].to_numpy(), x["week"].to_numpy())
        neg += m < 0
        out(f"    {t}: {m:+.3f} ({lo:+.3f} to {hi:+.3f}), {x.height}")
    out(f"  below zero in {neg} of 9 test seasons")
    res["seasons_below"] = int(neg)

    out("", "## 2. How the backup came in (2016-2024)")
    for hw in HOW:
        out(_line(test.filter(c("how") == hw), hw))
    for hw in HOW[2:]:
        out(_line(early.filter(c("how") == hw), f"{hw}, 2010-2015"))
    out("", "  backup starts by how much of him we'd seen (the pool's dropbacks before the game):")
    for lab, lo_, hi_ in (("under 100", -1, 100), ("100 to 400", 100, 400), ("400 or more", 400, 1e9)):
        out(_line(test.filter(c("bstart"), c("st_seen") > lo_, c("st_seen") <= hi_), lab))
    out("", "  backup starts by start in his run (1 = his first backup start of the season for this team):")
    for lab, lo_, hi_ in (("first", 0, 1), ("second to fourth", 1, 4), ("fifth on", 4, 99)):
        out(_line(test.filter(c("bstart"), c("run_no") > lo_, c("run_no") <= hi_), lab))

    out("", "## 3. Replacement level (EPA a dropback over the situation, seasons before T)")
    rp = replacement(d)
    out("  season: v1's (backup starters' mean forecast) | averaged (their actual EPA a dropback) | backup starts behind it")
    for T, (cur, avg, n) in rp.items():
        if T >= 2010:
            out(f"    {T}: {cur:+.3f} | {avg:+.3f} | {n:,}")
    res["replacement"] = {int(T): {"today": a, "averaged": b, "n": n} for T, (a, b, n) in rp.items()}
    us = test.filter(c("how") == HOW[0])
    out(f"  usual starters' own average miss 2016-2024 (the forecast's general level): {float(us['miss'].mean()):+.3f}; dropback-weighted {float((us['miss'] * us['db']).sum() / us['db'].sum()):+.3f}")

    out("", "## 4. Does a walk-forward backup-start offset help the shipped forecast?")
    for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2010-2015", EARLY)):
        a, b, x = offset_test(d, yrs)
        out(f"  {lab}: every QB game {K.fmt(a)}; backup starts {K.fmt(b)}")
        out("    offsets used: " + "; ".join(f"{t} {v:+.3f}" for t, v in x["offsets"].items()))
        out("    gain by season: " + K.per_season_txt(x["per_season"]))
        res[f"offset_{lab.split()[0]}"] = {"all": a, "backup": b, "per_season": x["per_season"]}
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    return res
