# ruff: noqa: E501
"""N8b / I500 (with I99): the composition against VOE's job-value sums on the roster-change test.
Offense only (the line, the QB's pressure part and a receiver's separation are offensive parts).
Parts, each a player value from season s that reaches season s+1 through VOE's `roster_sum`
(his share of the team's plays x his last-season value):
  line  = line-play's ridge pm for linemen (points of pressure rate; above 0 is worse), negated
  qbp   = the same ridge's pm for the passer, negated
  sep   = NGS average separation (40+ targets), centered by season
  abs   = I81's absence term: -0.49 pts x the mean starting offensive linemen missing a game in the season (who
          actually played, like VOE's own shares), a team column
comp = the four z-scored (by season) and summed, one column: the simplest fair composition (no fitted weights).
Tests: added to the shipped offense columns (qb, back, receiver); used alone against them; each part added;
a shuffled null (20 copies); the earlier seasons (2017-2018); gains per season; share kept for movers."""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, "projects/retro/batches")
import n8b_lib as NL  # noqa: E402

from pcf.experts.line_play import ridge as RG  # noqa: E402
from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe.run import fmt, main_team, per_season  # noqa: E402
from pcf.validation import owners  # noqa: E402

c = pl.col
OUT = []
RAW = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/ngs_receiving/ngs_receiving.parquet"
NSHUF = 20


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


d = D.load()
path = D.cache_dir() / "outcomes.parquet"
p = pl.scan_parquet(path).filter(c("season") <= 2024).collect()
inp = L.Inputs(p, d["on_field"])
v0 = L.ship_vals(inp)
say(f"VOE inputs built: {p.height:,} plays; shipped offense columns {L.SHIP_COLS['offense']}")

# ---- the parts
rv = RG.values().filter(c("season") <= 2024)
vq = rv.filter(c("qb")).select(gsis_id="pid", season="season", v=-c("pm"))
vl = rv.filter(~c("qb")).select(gsis_id="pid", season="season", v=-c("pm"))
ngs = pl.scan_parquet(RAW).filter(c("season") <= 2024).collect().filter((c("week") == 0) & (c("season_type") == "REG") & (c("targets") >= 40) & c("player_position").is_in(["WR", "TE"]))
vs = ngs.select(gsis_id="player_gsis_id", season="season", v=c("avg_separation") - c("avg_separation").mean().over("season"))
say(f"parts: line {vl.height} linemen-seasons, qbp {vq.height} passer-seasons, sep {vs.height} receiver-seasons")
for nm, t in (("line", vl), ("qbp", vq), ("sep", vs)):
    say(f"  {nm}: {t['season'].min()}-{t['season'].max()}, sd {t['v'].std():.3f}")

fO, _, _ = NL.build("offense")
absr = fO.group_by("team", "season").agg(a=c("xs").mean()).with_columns(v=-0.49 * c("a"))
parts = {"line": vl, "qbp": vq, "sep": vs}
base = rct.sums_of(inp.on, {**v0, **parts}).join(inp.known, on=["team", "season", "side"], how="left")
ab = absr.select("team", "season", side=pl.lit("offense"), abs="v")
S = base.join(ab, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
say(f"abs term joined for {S.filter((c('side')=='offense') & (c('abs')!=0)).height} of {S.filter(c('side')=='offense').height} offense team-seasons")


def zed(s: pl.DataFrame, col: str) -> pl.Expr:
    return (c(col) - c(col).mean().over("season")) / c(col).std().over("season")


off = S.filter(c("side") == "offense")
comp = off.with_columns(comp=zed(off, "line") + zed(off, "qbp") + zed(off, "sep") + zed(off, "abs")).select("team", "season", "side", "comp")
S = S.join(comp, on=["team", "season", "side"], how="left").with_columns(c("comp").fill_null(0.0))
# the line's rating is last season's ridge; the plain 'line without the absence term'
SHIP = L.SHIP_COLS["offense"]
ref = {"g": rct.gain(inp.tr, S, "offense", SHIP), "e": rct.gain(inp.tr, S, "offense", SHIP, seasons=rct.EARLIER, others=True)}
say(f"\nshipped offense columns alone: {fmt(ref['g'])}; earlier seasons {fmt(ref['e'])}")
rows = []


def line(lab, cols, null=True):
    g = rct.gain(inp.tr, S, "offense", cols)
    e = rct.gain(inp.tr, S, "offense", cols, seasons=rct.EARLIER, others=True)
    dd, a, b = rct.versus(g, ref["g"])
    de, ae, be = rct.versus(e, ref["e"])
    say(f"  {lab}: {fmt(g)}; over the shipped columns {100*dd:+.2f} ({100*a:+.2f} to {100*b:+.2f}); earlier seasons {100*de:+.2f} ({100*ae:+.2f} to {100*be:+.2f}); per season {per_season(g)}")
    rows.append({"form": lab, "added_pts": 100 * dd, "lo": 100 * a, "hi": 100 * b, "earlier_pts": 100 * de, "earlier_lo": 100 * ae, "earlier_hi": 100 * be, "gain_pct": 100 * g.gain, **{f"s{k}": 100 * v for k, v in g.by_season.items()}})
    return g, dd, a, b


say("\n== added to the shipped offense columns (points of last season's error; 90% from resampling teams)")
res = {}
for lab, extra in (("+ comp (the composition)", ["comp"]), ("+ line", ["line"]), ("+ qbp", ["qbp"]), ("+ sep", ["sep"]), ("+ abs", ["abs"]), ("+ line + qbp + sep + abs (four columns)", ["line", "qbp", "sep", "abs"])):
    res[lab] = line(lab, [*SHIP, *extra])
say("\n== used alone, against the shipped sums (a negative number: the composition loses to them)")
for lab, cols in (("comp alone", ["comp"]), ("four parts alone", ["line", "qbp", "sep", "abs"])):
    line(lab, cols)

# the shuffled null for the composition: parts dealt at random among same-group players (abs among teams within a season)
say("\n== shuffled null for '+ comp' (20 copies; added points over the shipped columns)")
nulls = []
for sd in range(NSHUF):
    sh = rct.shuffled(parts, inp.info, sd)
    Sx = rct.sums_of(inp.on, {**v0, **sh}).join(inp.known, on=["team", "season", "side"], how="left")
    a_sh = ab.with_columns(abs=c("abs").shuffle(seed=sd).over("season"))
    Sx = Sx.join(a_sh, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
    o2 = Sx.filter(c("side") == "offense")
    cp = o2.with_columns(comp=zed(o2, "line") + zed(o2, "qbp") + zed(o2, "sep") + zed(o2, "abs")).select("team", "season", "side", "comp")
    Sx = Sx.join(cp, on=["team", "season", "side"], how="left").with_columns(c("comp").fill_null(0.0))
    g = rct.gain(inp.tr, Sx, "offense", [*SHIP, "comp"])
    nulls.append(rct.versus(g, ref["g"])[0] * 100)
say(f"  null mean {np.mean(nulls):+.2f}, best {np.max(nulls):+.2f}, worst {np.min(nulls):+.2f}; the real composition {100*res['+ comp (the composition)'][1]:+.2f}")

# the absence term alone, 20 copies dealt among teams within a season
an = []
for sd in range(NSHUF):
    a_sh = ab.with_columns(abs=c("abs").shuffle(seed=sd).over("season"))
    Sx = S.drop("abs").join(a_sh, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
    an.append(rct.versus(rct.gain(inp.tr, Sx, "offense", [*SHIP, "abs"]), ref["g"])[0] * 100)
say(f"\n== shuffled null for '+ abs' (20 copies): mean {np.mean(an):+.2f}, best {np.max(an):+.2f}; the real term {100*res['+ abs'][1]:+.2f} ({100*res['+ abs'][2]:+.2f} to {100*res['+ abs'][3]:+.2f})")

# ---- who travels: share kept for the parts' player values (movers' repeat over stayers')
say("\n== do the parts follow a mover? (repeat season to season, share kept = movers' r / stayers' r)")
team = main_team(inp.on)
for nm, t in (("line (ridge)", vl), ("qbp (ridge)", vq), ("sep (NGS)", vs), *((j, v0[j]) for j in ("qb", "back", "receiver"))):
    x = t.select("gsis_id", "season", rate="v").join(team, on=["gsis_id", "season"])
    nx = x.select("gsis_id", season=c("season") - 1, rate_n="rate", team_n="team")
    pr = x.join(nx, on=["gsis_id", "season"]).select(pid="gsis_id", season="season", rate="rate", rate_n="rate_n", moved=c("team") != c("team_n"))
    k = owners.kept(pr, "rate", seed=0, draws=500)
    say(f"  {nm}: {k['pairs']} pairs ({k['movers']} movers); repeat {k['repeat']:.2f}; stayers {k['stayers']:.2f}, movers {k['movers_r']:.2f}; share kept {100*k['share_kept']:.0f}%")
    rows.append({"form": f"kept: {nm}", "added_pts": 100 * k["share_kept"], "lo": k["repeat"], "hi": k["movers_r"]})
pl.DataFrame(rows, strict=False).write_csv("projects/retro/batches/n8b_i500_compose_seasons.csv")
open("projects/retro/batches/n8b_i500_compose.txt", "w", encoding="utf-8").write("\n".join(OUT))
