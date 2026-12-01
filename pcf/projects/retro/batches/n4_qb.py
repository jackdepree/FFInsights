# ruff: noqa: E501
"""Night batch N4, the QB rows: I247, H141 (the CEO's; parts 1-4, a proposed verdict only), I245,
I240, on qb-talent's v2 (run cfa68589, seasons 2006-2024: the vault stays closed). Odds and pass
rules in N4.md (commit 81d5e9e), written before this ran. Discovery only.

- I247: v2's next-game forecast on backup starts plus a walk-forward offset by the dropbacks seen
  before the game (bins under 100, 100-250, 250-400, 400+), fit on earlier seasons' backup starts
  (from 2007), against v2 (which already carries one flat offset). Gains as qb-talent's: dropback
  weighted, QBs resampled.
- H141: (1) the share of a QB's earlier dropbacks in garbage time (his side's win chance under 10%
  or over 90%), backups before a backup start against usual starters, and EPA over the situation
  there against elsewhere; (2) the opponent's defense (qb-talent's rating, known at kickoff) on
  forced starts against planned starts and usual starters' games; (3) the usual starter's last
  game before a forced start: hits and sacks a dropback and score margin against his other games
  that season; (4) the pay test: v2 plus a walk-forward slope on the backup's earlier garbage share
  (a stand-in for down-weighting those dropbacks), on backup starts.
- I245: next season, QBs with 100-300 dropbacks: the season-end rating (rung 5) against rung 1,
  2010-2024; rung 5 as qb-talent fit it (all pairs) and fit on thin pairs only.
- I240: next season, movers only: rung 2's context fit on earlier movers only, against rung 1,
  2010-2024 pooled, at the 200 and 100 floors.

Run from pcf/:  python projects/retro/batches/n4_qb.py > projects/retro/batches/n4_qb.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import nextseason as NS
from pcf.experts.qb_talent import report as RP
from pcf.experts.qb_talent import spotcheck as S

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
QBT = "cfa68589a8f64f238f565524d81c34f5"
ROWS: list[dict] = []
BINS = (("under 100", -1, 100), ("100-250", 100, 250), ("250-400", 250, 400), ("400+", 400, 1e9))


def R(s=""):
    print(s, flush=True)


def gline(label, gd, ps=None, idea="", form=""):
    tag = "CLEAR" if K.clear(gd) else ("worse" if gd["hi"] < 0 else "tie")
    R(f"  {label}: {K.fmt(gd)} {tag}")
    if ps:
        R(f"      by season: {K.per_season_txt(ps)}")
        for s, v in ps.items():
            ROWS.append({"idea": idea, "form": form or label, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * gd["gain"], "lo_pct": 100 * gd["lo"], "hi_pct": 100 * gd["hi"]})


def walk_bins(d: pl.DataFrame, seasons) -> pl.DataFrame:
    """adj = v2 + the earlier seasons' (2007 on) mean miss on backup starts in his dropbacks-seen bin."""
    out = []
    for T in seasons:
        e = d.filter(c("bstart"), c("season") < T, c("season") >= 2007)
        x = d.filter(c("season") == T).with_columns(adj=c("mean"))
        for _, lo, hi in BINS:
            eb = e.filter(c("st_seen") > lo, c("st_seen") <= hi)
            off = float(eb["miss"].mean()) if eb.height >= 20 else 0.0
            x = x.with_columns(adj=pl.when(c("bstart") & (c("st_seen") > lo) & (c("st_seen") <= hi)).then(c("mean") + off).otherwise(c("adj")))
        out.append(x)
    return pl.concat(out)


def i247(d: pl.DataFrame) -> None:
    R("== I247: an offset by how much we'd seen of him, on backup starts (v2's next-game forecast, EPA a dropback over the situation)")
    t = d.filter(c("season").is_in(list(K.TEST)))
    b = t.filter(c("bstart"))
    R("  v2's misses on backup starts 2016-2024 by dropbacks seen (v2 already carries the flat offset):")
    for lab, lo, hi in BINS:
        x = b.filter(c("st_seen") > lo, c("st_seen") <= hi)
        m = N.mean_ci(x["miss"].to_numpy(), N.wkey(x))
        R(f"    {lab}: {x.height} games, mean miss {m[0]:+.3f} ({m[1]:+.3f} to {m[2]:+.3f})")
    for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2010-2015", K.EARLIER)):
        a = walk_bins(d, yrs)
        bb = a.filter(c("bstart"))
        g_b = K.gain(bb["y"], bb["db"], bb["mean"], bb["adj"], bb["gsis_id"])
        g_a = K.gain(a["y"], a["db"], a["mean"], a["adj"], a["gsis_id"])
        R(f"  {lab}:")
        gline("backup starts", g_b, K.per_season(bb["y"], bb["db"], bb["mean"], bb["adj"], bb["season"]), "I247", f"backup starts, {lab}")
        gline("every QB game", g_a, None)


def h141(d: pl.DataFrame) -> None:
    R("\n== H141 (the CEO's): a barely-seen backup's numbers come from easy spots, his forced start from hard ones")
    # (1) garbage time in earlier dropbacks
    db = D.load("dropbacks").select("season", "game_id", "play_id", "id", "posteam", "epa_x")
    wp = []
    for s in D.SEASONS:
        p = D.view("in_season", [s]).table("play", seasons=[s]).select("game_id", "play_id", "wp")
        wp.append(p)
    db = db.join(pl.concat(wp), on=["game_id", "play_id"], how="left")
    cover = float(db["wp"].is_not_null().mean())
    db = db.with_columns(garb=((c("wp") < 0.1) | (c("wp") > 0.9)).fill_null(False).cast(pl.Float64))
    pg = db.group_by("game_id", "id").agg(n=pl.len().cast(pl.Float64), ng=c("garb").sum(), eg=(c("epa_x") * c("garb")).sum(), en=(c("epa_x") * (1 - c("garb"))).sum())
    k = D.load("team_games").select("game_id", "kickoff").unique("game_id")
    pg = pg.join(k, on="game_id").sort("kickoff")
    pg = pg.with_columns([c(x).cum_sum().shift(1).over("id").fill_null(0.0).alias(f"p_{x}") for x in ("n", "ng", "eg", "en")])
    x = d.join(pg.select("game_id", c("id").alias("gsis_id"), "p_n", "p_ng", "p_eg", "p_en"), on=["game_id", "gsis_id"], how="left")
    x = x.with_columns(g_share=c("p_ng") / c("p_n"), e_g=c("p_eg") / c("p_ng"), e_n=c("p_en") / (c("p_n") - c("p_ng")))
    t = x.filter(c("season").is_in(list(K.TEST)))
    R(f"  (1) win chance on {100 * cover:.1f}% of dropbacks. Share of a QB's earlier dropbacks (career to kickoff) in garbage time:")
    for lab, f in (("usual starters' games", c("how") == S.HOW[0]), ("backup starts", c("bstart")),
                   ("backup starts seen under 100", c("bstart") & (c("st_seen") <= 100)), ("backup starts seen 400+", c("bstart") & (c("st_seen") > 400))):
        z = t.filter(f).drop_nulls("g_share").filter(c("p_n") > 0)
        m = N.mean_ci(z["g_share"].to_numpy(), N.wkey(z))
        eg, en = float(z["p_eg"].sum() / z["p_ng"].sum()), float(z["p_en"].sum() / (z["p_n"] - z["p_ng"]).sum())
        R(f"    {lab}: {z.height:,} games, garbage share {100 * m[0]:.1f}% ({100 * m[1]:.1f} to {100 * m[2]:.1f}); his earlier EPA over the situation in garbage time {eg:+.3f}, elsewhere {en:+.3f}")
    # (2) the opponent's defense on forced, planned and usual starters' games
    rt = pl.read_parquet(get_config().zone("outputs") / D.ID / "rating" / QBT / "history.parquet").filter(c("quantity") == "rating_opponent_defense")
    x = x.join(rt.select("game_id", "gsis_id", opp_def="mean"), on=["game_id", "gsis_id"], how="left")
    t = x.filter(c("season").is_in(list(K.TEST))).drop_nulls("opp_def")
    rr = K.r(t["opp_def"].to_numpy(), t["y"].to_numpy())
    R(f"  (2) the opponent's defense rating at kickoff (EPA a dropback it's expected to allow over the situation; its r with the game's EPA {rr:+.3f}, so higher = a softer defense):")
    lg = float(t["opp_def"].mean())
    for lab, f in (("usual starters' games", c("how") == S.HOW[0]), ("forced starts (usual Out, Doubtful or off the roster)", c("how").is_in(S.HOW[2:4])),
                   ("planned backup starts", c("how") == S.HOW[4]), ("relief", c("how") == S.HOW[1])):
        z = t.filter(f)
        m = N.mean_ci((z["opp_def"] - lg).to_numpy(), N.wkey(z))
        R(f"    {lab}: {z.height:,} games, opponent {m[0]:+.4f} ({m[1]:+.4f} to {m[2]:+.4f}) against all QB games")
    # (3) the usual starter's last game before a forced start
    qg = D.qb_games().select("game_id", "season", c("id").alias("usual"), c("posteam").alias("team"), "db", "sack", "qb_hit", "kickoff")
    sd = D.load("dropbacks").group_by("game_id", c("id").alias("usual")).agg(margin=c("score_differential").mean())
    qg = qg.join(sd, on=["game_id", "usual"], how="left").filter(c("db") >= K.GAME_FLOOR).with_columns(hit=(c("sack") + c("qb_hit")) / c("db"))
    forced = d.filter(c("how").is_in(S.HOW[2:4]), c("run_no") == 1).select("season", "team", "usual", fk="kickoff").unique()
    last = forced.join(qg, on=["season", "team", "usual"]).filter(c("kickoff") < c("fk")).sort("kickoff").group_by("season", "team", "usual", "fk").last()
    last = last.select("season", "usual", "game_id", hit_l="hit", margin_l="margin", week_key=c("game_id"))
    other = qg.join(last.select("season", "usual", lg="game_id"), on=["season", "usual"]).filter(c("game_id") != c("lg"))
    oth = other.group_by("season", "usual", "lg").agg(hit_o=(c("hit") * c("db")).sum() / c("db").sum(), margin_o=c("margin").mean())
    pr = last.join(oth, left_on=["season", "usual", "game_id"], right_on=["season", "usual", "lg"]).filter(c("season").is_in(list(K.TEST)))
    key = pr["game_id"].str.slice(0, 7).str.replace("_", "").cast(pl.Int64).to_numpy()
    for lab, a, b in (("hits and sacks a dropback", "hit_l", "hit_o"), ("average score margin on his dropbacks", "margin_l", "margin_o")):
        m = N.mean_ci((pr[a] - pr[b]).to_numpy(), key)
        R(f"  (3) usual starter's last game before a forced start against his other games that season ({pr.height} starters, 2016-2024): {lab} {pr[a].mean():+.3f} against {pr[b].mean():+.3f}; difference {m[0]:+.3f} (90% {m[1]:+.3f} to {m[2]:+.3f})")
    # (4) the pay test
    out = []
    for lab, yrs in (("test seasons 2016-2024", K.TEST), ("earlier seasons 2010-2015", K.EARLIER)):
        for T in yrs:
            e = x.filter(c("bstart"), c("season") < T, c("season") >= 2007).drop_nulls("g_share").filter(c("p_n") > 0)
            mu = float(e["g_share"].mean()) if e.height else 0.0
            z = (e["g_share"] - mu).to_numpy()
            b = float((z * e["miss"].to_numpy() * e["db"].to_numpy()).sum() / (z**2 * e["db"].to_numpy()).sum()) if e.height >= 20 else 0.0
            out.append(x.filter(c("season") == T).with_columns(adj=pl.when(c("bstart")).then(c("mean") + b * (c("g_share").fill_null(mu).fill_nan(mu) - mu)).otherwise(c("mean")), slope=pl.lit(b), period=pl.lit(lab)))
    a = pl.concat(out)
    for lab in ("test seasons 2016-2024", "earlier seasons 2010-2015"):
        z = a.filter(c("period") == lab)
        bb = z.filter(c("bstart"))
        R(f"  (4) {lab}: slopes {z['slope'].min():+.3f} to {z['slope'].max():+.3f} (EPA a dropback per unit of garbage share)")
        gline("backup starts", K.gain(bb["y"], bb["db"], bb["mean"], bb["adj"], bb["gsis_id"]), K.per_season(bb["y"], bb["db"], bb["mean"], bb["adj"], bb["season"]), "H141", f"(4) garbage share, {lab}")
        lo = bb.filter(c("st_seen") <= 100)
        gline("backup starts seen under 100", K.gain(lo["y"], lo["db"], lo["mean"], lo["adj"], lo["gsis_id"]))


def i245_i240() -> None:
    rc = RP.ends_cache()
    R("\n== I245: the season-end rating for thin QBs (100-300 dropbacks the season before), next season's EPA a dropback")
    o = NS.ladder(K.FLOOR2, rc["ends"])
    y, w, tgt, ids, p = o["y"], o["w"], o["tgt"], o["ids"], o["pairs"]
    na = p["n_a"].to_numpy()
    thin = (na >= 100) & (na <= 300)
    rating = np.nan_to_num(p["rating"].to_numpy())
    r5_thin = np.full(len(y), np.nan)
    f = K.walk_ols(rating[thin], y[thin], w[thin], tgt[thin])
    r5_thin[thin] = f
    m = thin & np.isin(tgt, range(2010, 2025)) & np.isfinite(r5_thin)
    for lab, yrs in (("2010-2024", range(2010, 2025)), ("2016-2024", K.TEST), ("2010-2015", K.EARLIER)):
        mm = m & np.isin(tgt, yrs)
        R(f"  {lab}, {int(mm.sum())} thin pairs:")
        gline("rung 5 (fit on all pairs) against rung 1", K.gain(y[mm], w[mm], o["r1"][mm], o["r5"][mm], ids[mm]),
              K.per_season(y[mm], w[mm], o["r1"][mm], o["r5"][mm], tgt[mm]) if lab == "2010-2024" else None, "I245", "rung 5 (all pairs), thin QBs")
        gline("rung 5 fit on thin pairs only, against rung 1", K.gain(y[mm], w[mm], o["r1"][mm], r5_thin[mm], ids[mm]),
              K.per_season(y[mm], w[mm], o["r1"][mm], r5_thin[mm], tgt[mm]) if lab == "2010-2024" else None, "I245", "rung 5 (thin fit), thin QBs")
    R("\n== I240: the next-season context for movers only (rung 2 fit on earlier movers, against rung 1)")
    for floor in (K.FLOOR, K.FLOOR2):
        o = NS.ladder(floor, rc["ends"])
        y, w, tgt, ids, mv, p = o["y"], o["w"], o["tgt"], o["ids"], o["mover"], o["pairs"]
        X2 = np.column_stack([p["m1"].to_numpy(), *[p[x].to_numpy() for x in NS.CONTEXT]])
        r2m = np.full(len(y), np.nan)
        r2m[mv] = K.walk_ols(X2[mv], y[mv], w[mv], tgt[mv], min_rows=15)
        R(f"  floor {floor}:")
        for lab, yrs in (("2010-2024 pooled", range(2010, 2025)), ("2016-2024", K.TEST), ("2010-2015", K.EARLIER)):
            mm = mv & np.isin(tgt, yrs) & np.isfinite(r2m) & np.isfinite(o["r1"])
            gline(f"{lab}, {int(mm.sum())} movers: movers-only context against rung 1", K.gain(y[mm], w[mm], o["r1"][mm], r2m[mm], ids[mm]),
                  K.per_season(y[mm], w[mm], o["r1"][mm], r2m[mm], tgt[mm]) if lab.endswith("pooled") else None, "I240", f"floor {floor} movers")
            gline(f"{lab}: shipped rung 2 (fit on all) on the same movers, for reference", K.gain(y[mm], w[mm], o["r1"][mm], o["r2"][mm], ids[mm]))


def main() -> None:
    d = S.rows(QBT)
    i247(d)
    h141(d)
    i245_i240()
    pl.DataFrame(ROWS).write_csv(N.OUT / "n4_qb_seasons.csv")


if __name__ == "__main__":
    main()
