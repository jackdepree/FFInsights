"""N17, coverage from PFR's charting (`pfr_week_def`, through the player_game `pfr` part, 2018 on):
I418 (a secondary is its average, on the receiving board) and I592 (the charted coverage defender as
VOE's cover job). Odds and pass rules: N17_bets.md.

I418. For each defense and game, the backs expected to play: DBs with a defensive snap in the team's
previous 3 games, on this week's active roster, not Out or Doubtful by the Saturday run. Each back's
yards a target allowed (this season and last, only games PFR had published by then), pulled toward
the backs' average; the secondary is their plain mean (snap-weighted is a reading). Beside the
defense's own yards a target allowed this season, pulled the same way.

I592. Each defender-season: targets over his group's rate a pass snap, and yards a target over what
his throw depth gets, each pulled to 0; last season's values summed over this season's roster beside
the shipped defense.

Run from pcf/: <venv python> projects/retro/batches/n17_coverage.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import LAST, Out, by_season_diff, harness, read_to_last, seasons_txt, versus_txt  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.data.gateway import TableSource  # noqa: E402
from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe.run import fmt  # noqa: E402
from pcf.validation import stabilize as st  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
out = Out("n17_coverage")
src = TableSource(seasons=range(2017, LAST + 1))
season_of = c("game_id").str.slice(0, 4).cast(pl.Int32)

pfr = src.part("player_game", "pfr").select(
    "gsis_id", "game_id", season=season_of, known="known_at",
    tgt=c("pfr_def_def_targets").cast(pl.Float64), yds=c("pfr_def_def_yards_allowed").cast(pl.Float64),
    adot=c("pfr_def_def_adot").cast(pl.Float64),
).filter(c("tgt").is_not_null() & (c("season") >= 2018))  # fmt: skip
roster = src.part("player_game", "roster").filter(c("on_roster")).select("gsis_id", "game_id", "team", "position")
out(f"PFR's charting: {pfr.height:,} defender-games, {pfr['season'].min()}-{pfr['season'].max()}")


def pull_k(games: pl.DataFrame, key: list[str]) -> float:
    """k (targets) from season rows and their games (`num`, `den`)."""
    g = games.filter(c("den") > 0)
    g = g.with_columns(rate=(c("num").sum() / c("den").sum()).over(key), n_games=pl.len().over(key))
    s = g.group_by(key).agg(den=c("den").sum(), rate=c("rate").first())
    s = s.with_columns(x=c("rate") - (c("rate") * c("den")).sum() / c("den").sum())
    s2, t2 = st.components(s, g, key=key)
    return st.k_of(s2, t2)


# ================================================================ I418
out("\n== I418: the secondary's average on the receiving board, next game")
board = Y.load_board("receiving", "next")
assert board.features["step_season"].max() <= LAST
sched = src.part("team_game", "schedule").select("game_id", "team", "opponent", "kickoff")
moments = board.features.group_by("game_id").agg(at=c("as_of").min())
games = sched.join(moments, on="game_id", how="left").sort("team", "kickoff")
snaps = src.part("player_game", "snaps").select("gsis_id", "game_id", d=c("defense_snaps").fill_null(0)).filter(c("d") > 0)
injury = src.part("player_game", "injury").filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id", ruled_at="known_at")
dbs = roster.filter(c("position") == "DB")
db_games = pfr.join(dbs.select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"])
team_games_pfr = pfr.join(roster.select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"])
team_games_pfr = team_games_pfr.group_by("team", "game_id", "season").agg(num=c("yds").sum(), den=c("tgt").sum(), known=c("known").max())

# pull sizes from earlier seasons only (2019 uses 2018)
K_P = {t: pull_k(db_games.filter(c("season") < t).select("gsis_id", "season", num="yds", den="tgt"), ["gsis_id", "season"]) for t in range(2019, LAST + 1)}
K_T = {t: pull_k(team_games_pfr.filter(c("season") < t), ["team", "season"]) for t in range(2019, LAST + 1)}
out("  pull (targets), backs: " + ", ".join(f"{t} {v:.0f}" for t, v in K_P.items()) + "; teams: " + ", ".join(f"{t} {v:.0f}" for t, v in K_T.items()))

snaps_team = snaps.join(dbs.select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"])
snap_by = {k[0]: v for k, v in snaps_team.group_by("game_id", "team")}
snap_key = {(g_, t_): v for (g_, t_), v in snaps_team.group_by("game_id", "team")}
roster_by = {(g_, t_): set(v["gsis_id"].to_list()) for (g_, t_), v in dbs.group_by("game_id", "team")}
ruled_by: dict = {}
for pid, gid, at in injury.iter_rows():
    ruled_by[(pid, gid)] = at
rows = []
for (team,), part in games.group_by("team", maintain_order=True):
    history: list = []
    for r in part.sort("kickoff").iter_rows(named=True):
        gid, at, season = r["game_id"], r["at"], int(r["game_id"][:4])
        window, history = history[-3:], [*history, gid]
        if at is None or season < 2019 or not window:
            continue
        recent = [snap_key[(w, team)] for w in window if (w, team) in snap_key]
        if not recent:
            continue
        played = pl.concat(recent).group_by("gsis_id").agg(s=c("d").sum())
        on = roster_by.get((gid, team), set())
        backs = [(p_, s_) for p_, s_ in played.iter_rows() if p_ in on and not (ruled_by.get((p_, gid)) is not None and ruled_by[(p_, gid)] <= at)]
        rows += [(gid, team, season, at, p_, s_) for p_, s_ in backs]
exp = pl.DataFrame(rows, schema=["game_id", "team", "season", "at", "gsis_id", "w"], orient="row").with_columns(c("season").cast(pl.Int32))
known = (
    exp.join(db_games.select("gsis_id", g_season="season", known="known", yds="yds", tgt="tgt"), on="gsis_id", how="left")
    .filter((c("known") <= c("at")) & (c("g_season") >= c("season") - 1))
    .group_by("game_id", "team", "gsis_id")
    .agg(yds=c("yds").sum(), tgt=c("tgt").sum())
)
# the average to pull toward: all backs' games published by the moment, this season and last
mom = exp.select("game_id", "team", "season", "at").unique()
lg_rows = []
dg = db_games.select("season", "known", "yds", "tgt")
tgp = team_games_pfr
team_rows = []
for r in mom.iter_rows(named=True):
    lg = dg.filter((c("known") <= r["at"]) & (c("season") >= r["season"] - 1) & (c("season") <= r["season"]))
    mu = lg["yds"].sum() / lg["tgt"].sum() if lg.height else None
    own = tgp.filter((c("team") == r["team"]) & (c("season") == r["season"]) & (c("known") <= r["at"]))
    n, y = float(own["den"].sum()), float(own["num"].sum())
    lg_rows.append((r["game_id"], r["team"], mu))
    team_rows.append((r["game_id"], r["team"], None if mu is None else (y + K_T[r["season"]] * mu) / (n + K_T[r["season"]])))
mu = pl.DataFrame(lg_rows, schema=["game_id", "team", "mu"], orient="row")
team_rate = pl.DataFrame(team_rows, schema=["game_id", "team", "team_ypt"], orient="row")
e = exp.join(known, on=["game_id", "team", "gsis_id"], how="left").join(mu, on=["game_id", "team"], how="left")
e = e.with_columns(c("yds", "tgt").fill_null(0.0), k=c("season").replace_strict(K_P, return_dtype=pl.Float64))
e = e.with_columns(r=(c("yds") + c("k") * c("mu")) / (c("tgt") + c("k")))
sec = e.group_by("game_id", "team").agg(sec_ypt=c("r").mean(), sec_ypt_w=(c("r") * c("w")).sum() / c("w").sum(), backs=pl.len())
defense = sec.join(team_rate, on=["game_id", "team"])
out(f"  {defense.height:,} defense-games; {float(defense['backs'].mean()):.1f} backs expected each; secondary's average spread (sd) {float(defense['sec_ypt'].std()):.2f} yards a target; with the team's rate r = {float(np.corrcoef(defense['sec_ypt'].to_numpy(), defense['team_ypt'].to_numpy())[0, 1]):.2f}")

feats = board.features.join(sched.select("game_id", "team", "opponent"), on=["game_id", "team"], how="left", maintain_order="left")
feats = feats.join(defense.drop("backs").rename({"team": "opponent"}), on=["game_id", "opponent"], how="left", maintain_order="left").drop("opponent")
cols = ["team_ypt", "sec_ypt", "sec_ypt_w"]
feats = feats.with_columns(c(k).fill_null(c(k).median()) for k in cols)


def season_gain(new, base) -> dict:
    j = new.select(*board.keys, "season", a=(c("y") - c("mean")) ** 2).join(base.select(*board.keys, b=(c("y") - c("mean")) ** 2), on=board.keys)
    by = j.group_by("season").agg(g=100 * (1 - c("a").sum() / c("b").sum()))
    return dict(zip(by["season"].to_list(), by["g"].to_list(), strict=True))


def show(label: str, new, base, tag: str):
    g = Y.gain(new, base, board.keys)
    out(f"  {label}: {100 * g.share:+.3f}% of squared error (90% {100 * g.lo:+.3f} to {100 * g.hi:+.3f}), range score {100 * g.range_share:+.3f}% ({100 * g.range_lo:+.3f} to {100 * g.range_hi:+.3f}), {g.verdict}; {g.rows:,} rows")
    by = season_gain(new, base)
    out(f"      per season (%): {seasons_txt({k: round(v, 3) for k, v in by.items()})}")
    out.season(tag, by)
    return g


crude = board.forecast(())
team = board.forecast((), extra=["team_ypt"], feats=feats)
show("the team's own rate, against the crude forecast", team, crude, "I418|team rate")
both = board.forecast((), extra=["team_ypt", "sec_ypt"], feats=feats)
g = show("the secondary beside the team's rate (the verdict)", both, team, "I418|secondary beside team")
null = [Y.gain(board.forecast((), extra=["team_ypt", "sec_ypt"], feats=Y.shuffle_within_weeks(feats, ["sec_ypt"], seed=1000 + i)), team, board.keys).share for i in range(1, 20)]
out(f"      19 copies shuffled within each week: largest {100 * max(null):+.3f}%")
out(f"  VERDICT I418: {'passes' if g.lo > 0 and g.share > max(null) else 'does not pass'}")
show("reading: the secondary alone, against the crude forecast", board.forecast((), extra=["sec_ypt"], feats=feats), crude, "I418|secondary alone")
show("reading: snap-weighted secondary beside the team's rate", board.forecast((), extra=["team_ypt", "sec_ypt_w"], feats=feats), team, "I418|weighted")

# ================================================================ I592
out("\n== I592: the charted coverage defender as VOE's cover job")
d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])
S_DEF = ["rush", "run_d"]
ship = L.ship_vals(inp)
SHIP = {k: ship[k] for k in S_DEF}

passes = p.filter(c("pass") == 1).select("game_id", "play_id")
snaps_pg = (
    inp.on.filter(c("side") == "defense").join(passes, on=["game_id", "play_id"], how="semi")
    .filter(c("season") >= 2018).group_by("gsis_id", "game_id", "season").agg(snaps=pl.len().cast(pl.Float64))
)  # fmt: skip
x = snaps_pg.join(pfr.select("gsis_id", "game_id", "tgt", "yds", "adot"), on=["gsis_id", "game_id"], how="left").with_columns(c("tgt", "yds").fill_null(0.0))
x = x.join(inp.info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left").filter(c("group").is_not_null())
ps = x.group_by("gsis_id", "season", "group").agg(snaps=c("snaps").sum(), tgt=c("tgt").sum(), yds=c("yds").sum(), air=(c("adot").fill_null(0.0) * c("tgt")).sum())
ps = ps.with_columns(depth=pl.when(c("tgt") > 0).then(c("air") / c("tgt")), rate=(c("tgt").sum() / c("snaps").sum()).over("group", "season"))
# yards a target expected at his throw depth: a line per group and season, weighted by targets
fits = []
for (grp, season), part in ps.filter(c("tgt") > 0).group_by("group", "season"):
    X = np.column_stack([np.ones(part.height), part["depth"].to_numpy()])
    w = part["tgt"].to_numpy()
    beta = st.wls(X, part["yds"].to_numpy() / w, w) if part.height > 10 else np.array([part["yds"].sum() / w.sum(), 0.0])
    fits.append((grp, season, float(beta[0]), float(beta[1])))
fit = pl.DataFrame(fits, schema=["group", "season", "a", "b"], orient="row").with_columns(c("season").cast(ps.schema["season"]))
ps = ps.join(fit, on=["group", "season"], how="left")
ps = ps.with_columns(exp_ypt=c("a") + c("b") * c("depth"))
x = x.join(ps.select("gsis_id", "season", "rate", "exp_ypt"), on=["gsis_id", "season"], how="left")


def values(num: pl.Expr, den: pl.Expr, name: str) -> pl.DataFrame:
    g_ = x.with_columns(num=num, den=den).filter(c("den") > 0)
    out_ = []
    for season in sorted(g_["season"].unique().to_list()):
        k = pull_k(g_.filter(c("season") <= season).select("gsis_id", "season", "num", "den"), ["gsis_id", "season"])
        s = g_.filter(c("season") == season).group_by("gsis_id", "season").agg(num=c("num").sum(), den=c("den").sum())
        out_.append(s.select("gsis_id", "season", v=c("num") / (c("den") + k)))
        if season == LAST - 1:
            out(f"  {name}: pull {k:.0f} chances (fit through {season})" if k < 1e6 else f"  {name}: no true spread between defenders (fit through {season}), so every value is pulled to 0")
    return pl.concat(out_)


cov_t = values(c("tgt") - c("rate") * c("snaps"), c("snaps"), "targets over expected a pass snap")
cov_y = values(pl.when(c("tgt") > 0).then(c("yds") - c("tgt") * c("exp_ypt")).otherwise(0.0), c("tgt"), "yards over expected a target")

# does it repeat, and do movers keep it (a reading)
from pcf.experts.voe.run import main_team  # noqa: E402
from pcf.validation import owners  # noqa: E402

tm = main_team(inp.on)
for name, v, floor_col, floor in (("targets over expected", cov_t, "snaps", 200), ("yards over expected", cov_y, "tgt", 30)):
    s = v.join(ps.select("gsis_id", "season", "snaps", "tgt"), on=["gsis_id", "season"]).filter(c(floor_col) >= floor)
    nxt = s.select("gsis_id", season=c("season") - 1, v_n="v")
    pr = s.join(nxt, on=["gsis_id", "season"])
    t_ = tm.rename({"gsis_id": "pid"}) if "gsis_id" in tm.columns else tm
    t_ = t_.select("pid", "season", "team")
    pr = pr.with_columns(pid="gsis_id").join(t_, on=["pid", "season"], how="left").join(t_.select("pid", season=c("season") - 1, team_n="team"), on=["pid", "season"], how="left")
    pr = pr.with_columns(moved=(c("team") != c("team_n")).fill_null(False))
    k = owners.kept(pr, "v")
    out(f"  {name}: repeats {k['repeat']:.2f} ({k['lo90']:.2f} to {k['hi90']:.2f}) over {k['pairs']:,} pairs; movers keep {100 * k['share_kept']:.0f}% ({k['movers']} movers)")

# a reading: the groups are broad (a corner and a safety are both DBs), so the repeat within the finer position
dcp = src.part("player_game", "roster").select("gsis_id", season=season_of, pos="depth_chart_position").filter(c("pos").is_not_null())
dcp = dcp.group_by("gsis_id", "season", "pos").len().sort(["gsis_id", "season", "len", "pos"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
s = cov_t.join(ps.select("gsis_id", "season", "snaps"), on=["gsis_id", "season"]).filter(c("snaps") >= 200).join(dcp.select("gsis_id", "season", "pos"), on=["gsis_id", "season"])
s = s.with_columns(v=c("v") - c("v").mean().over("pos", "season"))
pr = s.join(s.select("gsis_id", season=c("season") - 1, v_n="v"), on=["gsis_id", "season"]).with_columns(pid="gsis_id")
t_ = tm.rename({"gsis_id": "pid"}) if "gsis_id" in tm.columns else tm
t_ = t_.select("pid", "season", "team")
pr = pr.join(t_, on=["pid", "season"], how="left").join(t_.select("pid", season=c("season") - 1, team_n="team"), on=["pid", "season"], how="left").with_columns(moved=(c("team") != c("team_n")).fill_null(False))
k = owners.kept(pr, "v")
out(f"  targets over expected within the depth chart's position (CB, FS, SS, ...): repeats {k['repeat']:.2f} ({k['lo90']:.2f} to {k['hi90']:.2f}); movers keep {100 * k['share_kept']:.0f}%")

base_s = rct.sums_of(inp.on, SHIP)
new_s = rct.sums_of(inp.on, {**SHIP, "cov_t": cov_t, "cov_y": cov_y})
base = rct.gain(inp.tr, base_s, "defense", S_DEF)
new = rct.gain(inp.tr, new_s, "defense", [*S_DEF, "cov_t", "cov_y"])
txt, dd, lo, hi = versus_txt(rct, new, base)
out(f"  shipped defense {fmt(base)}; with coverage {fmt(new)}")
out(f"  over shipped, points of last season's error, 2019-2024: {txt}; harness no_noise: {harness(new, base)}")
by = by_season_diff(new, base)
out(f"      per season: {seasons_txt(by)}")
out.season("I592|defense", by)
out(f"  VERDICT I592: {'passes' if lo > 0 else 'does not pass'}")
for name in ("cov_t", "cov_y"):
    one = rct.gain(inp.tr, new_s, "defense", [*S_DEF, name])
    out(f"  reading, {name} alone beside shipped: {versus_txt(rct, one, base)[0]}")
out.save()
