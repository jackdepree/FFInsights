"""D8, I582: next game's pressure made from the rushers' job sum plus the DC's blitz rate (D8_bets.md).

Run from pcf/:  python projects/retro/batches/d8_i582.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402

c = pl.col
K_RATE, COPIES = 200.0, 19
out = C.Out("d8_i582")


def blitz(dropbacks: pl.DataFrame) -> pl.DataFrame:
    """team, season: the share of dropbacks with five or more rushers (participation)."""
    raw = get_config().zone("raw") / "nflverse" / "participation"
    cols = {"game_id": c("nflverse_game_id"), "play_id": c("play_id").cast(pl.Int64), "rushers": c("number_of_pass_rushers").cast(pl.Float64)}
    pt = pl.concat([pl.scan_parquet(raw / f"season={s}" / "*.parquet").select(**cols).collect() for s in C.SEASONS])
    j = dropbacks.join(pt, on=["game_id", "play_id"]).filter(c("rushers") > 0)
    return j.group_by(team=c("defteam"), season=c("season")).agg(blitz=(c("rushers") >= 5).mean(), n=pl.len())


def dc_blitz(k: pl.DataFrame, bz: pl.DataFrame) -> pl.DataFrame:
    """team, season: the opening DC's blitz rate over his last three completed DC seasons."""
    hist = k.drop_nulls("dc").join(bz, on=["team", "season"]).select("dc", "season", "blitz")
    league = bz.group_by("season").agg(lg=(c("blitz") * c("n")).sum() / c("n").sum()).with_columns(c("season") + 1)
    rows = []
    for r in k.filter(c("season") >= 2017).iter_rows(named=True):
        h = hist.filter((c("dc") == r["dc"]) & (c("season") < r["season"])).sort("season", descending=True).head(3) if r["dc"] else hist.head(0)
        w = np.array([1.0, 0.5, 0.25][: h.height])
        rows.append({"team": r["team"], "season": r["season"], "dc_blitz": float((h["blitz"].to_numpy() * w).sum() / w.sum()) if h.height else None, "dc_seen": h.height})
    t = pl.DataFrame(rows, infer_schema_length=None).with_columns(c("season").cast(pl.Int32))
    return t.join(league, on="season").with_columns(dc_blitz=c("dc_blitz").fill_null(c("lg"))).drop("lg")


def rush_sum(sched: pl.DataFrame, sn: pl.DataFrame, val: pl.DataFrame) -> pl.DataFrame:
    """game_id, team: sum of (share of the defense's snaps in earlier games) x last season's value."""
    x = sn.filter(c("defense_snaps") > 0).select("gsis_id", "team", "season", "week", n=c("defense_snaps").cast(pl.Float64))
    games = sched.filter(c("season") >= 2017)
    earlier = games.join(x.rename({"week": "w0"}), on=["team", "season"]).filter(c("w0") < c("week")).select("game_id", "team", "season", "gsis_id", "n")
    # before a first game: last season's snaps (any team) of the players on this game's roster
    last = x.group_by("gsis_id", "season").agg(n=c("n").sum()).with_columns(c("season") + 1)
    roster = C.part("player_game", "roster").select("gsis_id", "game_id", "team", "season")
    first = games.join(earlier.select("game_id", "team").unique(), on=["game_id", "team"], how="anti").join(roster.drop("season"), on=["game_id", "team"]).join(last, on=["gsis_id", "season"]).select("game_id", "team", "season", "gsis_id", "n")
    s = pl.concat([earlier, first]).group_by("game_id", "team", "season", "gsis_id").agg(n=c("n").sum())
    s = s.with_columns(share=c("n") / (c("n").sum().over("game_id", "team") / 11.0))
    v = val.select("gsis_id", season=c("season") + 1, v="v")
    s = s.join(v, on=["gsis_id", "season"], how="left")
    return s.group_by("game_id", "team").agg(rush=(c("share") * c("v").fill_null(0.0)).sum())


def to_date(tg: pl.DataFrame, team: str, name: str) -> pl.DataFrame:
    """game_id, team: the rate so far this season, pulled toward last season's."""
    g = tg.group_by("game_id", team=c(team), season=c("season"), week=c("week")).agg(h=c("y").sum(), n=pl.len().cast(pl.Float64)).sort("team", "season", "week")
    league = g.group_by("season").agg(lg=c("h").sum() / c("n").sum())
    prior = g.group_by("team", "season").agg(p=c("h").sum() / c("n").sum()).with_columns(c("season") + 1)
    g = g.join(prior, on=["team", "season"], how="left").join(league.with_columns(c("season") + 1), on="season", how="left").with_columns(p=c("p").fill_null(c("lg"))).sort("team", "season", "week")
    g = g.with_columns(ch=c("h").cum_sum().over("team", "season") - c("h"), cn=c("n").cum_sum().over("team", "season") - c("n"))
    return g.select("game_id", "team", "season", "week", c("lg").alias(f"{name}_lg"), ((c("ch") + K_RATE * c("p")) / (c("cn") + K_RATE)).alias(name), y="h", n="n")


def frame(tg: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    made = to_date(tg, "defteam", "made").with_columns(y=c("y") / c("n"))
    allowed = to_date(tg, "posteam", "allowed").select("game_id", opponent="team", allowed="allowed")
    f = made.join(sched.select("game_id", "team", "opponent"), on=["game_id", "team"]).join(allowed, on=["game_id", "opponent"])
    return f.filter(c("season") >= 2017)


def main() -> None:
    sched, sn = C.schedule(), C.snaps()
    p, on_field = C.voe_plays()
    on = V.on_with_plays(p, on_field)
    info = V.player_info(on)
    val = V.value(V.rate_xn(on, info, V.credit(p, D.RUSH_IDS, D.RUSH_W), "pass", True), V.K["rush"]).select("gsis_id", "season", "v")
    lp = pl.scan_parquet(get_config().zone("interim") / "line-play" / "dropbacks.parquet").filter(c("season") <= C.LAST).collect().with_columns(c("play_id").cast(pl.Int64))
    db = lp.join(p.select("game_id", "play_id", "qb_hit"), on=["game_id", "play_id"], how="left")
    db = db.join(sched.select("game_id").unique(), on="game_id")  # regular season
    live = db.with_columns(y=pl.max_horizontal(c("sack").cast(pl.Float64).fill_null(0), c("qb_hit").fill_null(0)))
    bz = blitz(db)
    rs = rush_sum(sched, sn, val)
    k = C.coords()
    caller = dc_blitz(k, bz)
    own = bz.select("team", (c("season") + 1).alias("season"), own_blitz="blitz")

    def build(tg: pl.DataFrame) -> pl.DataFrame:
        f = frame(tg, sched).join(rs, on=["game_id", "team"]).join(caller, on=["team", "season"]).join(own, on=["team", "season"])
        return f.sort("season", "week", "game_id", "team")

    def offset(f: pl.DataFrame) -> pl.DataFrame:
        # added after the first run (see D8.md): the league's rate as an offset, not a column to weigh
        return f.with_columns(made=c("made") - c("made_lg"), allowed=c("allowed") - c("made_lg"), y=c("y") - c("made_lg"))

    def report(f: pl.DataFrame, tag: str, base=("made", "allowed", "made_lg")) -> None:
        base = list(base)
        out(f"\n== {tag}: next game's rate made, weighted by dropbacks; base = {base}")
        out(f"  both parts: {C.txt(C.gain(f, base, base + ['rush', 'dc_blitz'], 'y', 'n'))}")
        for name, cols in (("rushers alone", ["rush"]), ("caller alone", ["dc_blitz"])):
            g = C.gain(f, base, base + cols, "y", "n")
            out(f"  {name}: {C.txt(g)}")
        ok = []
        for name, without in (("rushers", ["dc_blitz"]), ("caller", ["rush"])):
            g = C.gain(f, base + without, base + ["rush", "dc_blitz"], "y", "n")
            ok.append(g["lo"] > 0)
            out(f"  {name} beside the other (the drop-one): {C.txt(g)}")
            out(f"    by season (%): {C.seasons_txt(g['by'])}")
            out.season(f"I582 {tag} {name}", g["by"])
        out(f"  pass rule (both drop-ones above 0): {'PASS' if all(ok) else 'fail'}")
        g = C.gain(f, base, base + ["rush", "dc_blitz"], "y", "n")
        out.season(f"I582 {tag} both", g["by"])
        out(f"  obvious input: the team's own blitz rate last season alone {C.txt(C.gain(f, base, base + ['own_blitz'], 'y', 'n'))}")
        out(f"    the DC's rate beside it {C.txt(C.gain(f, base + ['own_blitz'], base + ['own_blitz', 'dc_blitz'], 'y', 'n'))}")

    f = build(live)
    out(f"team-games 2017-2024: {f.height:,}; opening DCs with no earlier DC season: {f.filter(c('dc_seen') == 0).height:,} rows")
    out(f"sacks and hits a dropback: {np.average(f['y'], weights=f['n']):.3f}")
    report(f, "sacks and hits, as written")
    report(offset(f), "sacks and hits, league as an offset", ("made", "allowed"))
    rng = np.random.default_rng(2026)
    null = []
    base = ["made", "allowed", "made_lg"]
    for _ in range(COPIES):
        sh = f.with_columns([pl.Series(x, f[x].to_numpy()[np.lexsort((rng.random(f.height), (f["season"] * 100 + f["week"]).to_numpy()))]) for x in ("rush", "dc_blitz")])
        null.append(C.gain(sh, base, base + ["rush", "dc_blitz"], "y", "n", draws=1)["gain"])
    out(f"  copies (both parts shuffled within the week), best of {COPIES}: {100 * max(null):+.2f}%")
    for x, lab in (("rush", "the rush sum"), ("dc_blitz", "the DC's blitz rate")):
        out(f"  r of {lab} with the defense's rate so far: {np.corrcoef(f[x], f['made'])[0, 1]:+.3f}; with the target: {np.corrcoef(f[x], f['y'])[0, 1]:+.3f}")

    report(offset(build(db.with_columns(y=c("pres").cast(pl.Float64)))), "participation's pressure flag, offset form (side reading; its base isn't live)", ("made", "allowed"))

    # second outcome: next game's margin beside Elo
    m = C.margins().filter(c("season") >= 2017).join(C.elo(), on="game_id")
    x = rs.join(sched.select("game_id", "team", "season"), on=["game_id", "team"]).join(caller, on=["team", "season"])
    for pre, team in (("h", "home_team"), ("a", "away_team")):
        m = m.join(x.select("game_id", c("team").alias(team), c("rush").alias(f"{pre}_rush"), c("dc_blitz").alias(f"{pre}_blitz")), on=["game_id", team])
    m = m.with_columns(d_rush=c("h_rush") - c("a_rush"), d_blitz=c("h_blitz") - c("a_blitz")).sort("season", "week", "game_id")
    g = C.gain(m, ["elo"], ["elo", "d_rush", "d_blitz"], "result")
    out(f"\n== second outcome: next game's margin beside Elo, both differences: {C.txt(g)}")
    out(f"  by season (%): {C.seasons_txt(g['by'])}")
    out.season("I582 margin", g["by"])
    out.save()


main()
