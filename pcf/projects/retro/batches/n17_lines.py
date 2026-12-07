"""N17, line-play: I510b (usual starting linemen named out by Saturday, beside the shipped pressure
forecast) and I520 (the absence term fit on PFR's pressures). Odds and pass rules: N17_bets.md.

Shipped forecast (`pressure_next_game`): walk-forward weighted least squares of the team's pressure
over expected on `m_sh` and `qb_pm` (`line_play.ladder.walk`), 2016 on; test 2018-2024. The target
(participation's flag) starts in 2016, so there is no earlier-seasons check.

**Named out by Saturday:** the team's usual five offensive linemen (most offensive snaps over its
previous 8 games this season; in week 1, last season's last 8, counting only those still on the
roster) who are Out or Doubtful on an injury report known by the Saturday run, or are not on the
team's active roster that week.

Run from pcf/: <venv python> projects/retro/batches/n17_lines.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n8b_lib as NL  # noqa: E402
from n17_common import LAST, Out, data_dir, seasons_txt  # noqa: E402

from pcf.data.gateway import Gateway, TableSource  # noqa: E402
from pcf.experts.line_play import ceo  # noqa: E402
from pcf.experts.line_play import common as K  # noqa: E402
from pcf.experts.line_play import ladder as L  # noqa: E402
from pcf.validation import backtest as B  # noqa: E402
from pcf.validation.nulls import no_noise  # noqa: E402

c = pl.col
out = Out("n17_lines")
g = ceo.columns().filter(c("season") >= 2016).sort("kickoff", "team")

# ---------------------------------------------------------------- the count known by Saturday
gw = Gateway(TableSource(seasons=range(2015, LAST + 1)))
every = B.steps(gw.calendar, "in_season", range(2016, LAST + 1), "saturday", None)
moments = B.step_table(every).select("game_id", "as_of")
roster = gw.source.part("player_game", "roster").filter(c("on_roster")).select("gsis_id", "game_id", "team", "position")
injury = (
    gw.source.part("player_game", "injury")
    .filter(c("report_status").is_in(["Out", "Doubtful"]))
    .join(moments, on="game_id")
    .filter(c("known_at") <= c("as_of"))
    .select("gsis_id", "game_id", ruled=pl.lit(True))
    .unique(["gsis_id", "game_id"])
)
pg = NL.rd(NL.B + "interim/line_play_build/player_games.parquet").filter(c("position") == "OL").select("gsis_id", "game_id", "season", "week", "team", snaps=c("offense_snaps").fill_null(0))
tg = g.select("game_id", "team", "season", "week", "kickoff").sort("team", "kickoff")
prev_season = pg.group_by("team", "season", "gsis_id").agg(s=c("snaps").sum(), games=c("week").unique())
rows = []
snaps_by_game = {k: v for k, v in pg.group_by("game_id", "team")}
last_games: dict = {}
for (team, season), part in tg.group_by("team", "season", maintain_order=True):
    history: list = []
    for r in part.sort("kickoff").iter_rows(named=True):
        window = history[-8:] or last_games.get((team, season - 1), [])[-8:]
        have = [snaps_by_game[(gid, team)] for gid in window if (gid, team) in snaps_by_game]
        if have:
            top = pl.concat(have).group_by("gsis_id").agg(s=c("snaps").sum()).sort(["s", "gsis_id"], descending=[True, False]).head(5)
            for pid in top["gsis_id"]:
                rows.append((r["game_id"], team, pid, bool(history)))
        history.append(r["game_id"])
    last_games[(team, season)] = history
usual = pl.DataFrame(rows, schema=["game_id", "team", "gsis_id", "this_season"], orient="row")
u = usual.join(roster.select("gsis_id", "game_id", "team", on=pl.lit(True)), on=["gsis_id", "game_id", "team"], how="left").join(injury, on=["gsis_id", "game_id"], how="left")
u = u.with_columns(on=c("on").fill_null(False), ruled=c("ruled").fill_null(False))
u = u.with_columns(out=c("ruled") | (~c("on") & c("this_season")))
count = u.group_by("game_id", "team").agg(named_out=c("out").sum().cast(pl.Float64), ruled=c("ruled").sum(), off_roster=(~c("on") & c("this_season")).sum())
g = g.join(count, on=["game_id", "team"], how="left", maintain_order="left").with_columns(c("named_out").fill_null(0.0))

# how often "named out" is then missing (fewer than 5 snaps)
j = u.filter(c("out")).join(pg.select("gsis_id", "game_id", "snaps"), on=["gsis_id", "game_id"], how="left").with_columns(c("snaps").fill_null(0))
out(f"usual linemen named out: {j.height:,} of {u.height:,} ({100 * j.height / u.height:.1f}%); {100 * (j['snaps'] < 5).mean():.0f}% of them then played under 5 snaps")
out(f"mean named out a team-game {g['named_out'].mean():.2f}")

# ---------------------------------------------------------------- the shipped forecast
y, w, season = g["poe"].to_numpy(), g["pn"].cast(pl.Float64).to_numpy(), g["season"].to_numpy()
ids = g["ts_id"].to_numpy()
base = L.walk(g, ["m_sh", "qb_pm"], "poe", "pn")
for run in sorted((data_dir() / "outputs" / "line-play" / "in_season").iterdir()):
    h = pl.scan_parquet(run / "history.parquet").filter(c("season") <= LAST).filter(c("quantity") == "pressure_next_game").select("game_id", "team", "mean").collect()
    jj = g.select("game_id", "team").with_columns(pl.Series("base", base)).join(h, on=["game_id", "team"])
    if jj.height:
        d = (jj["base"] - jj["mean"]).abs().filter((jj["base"] - jj["mean"]).is_finite())
        out(f"  stored run {run.name[:8]}: {jj.height:,} shared rows, largest difference {float(d.max()):.2e}")


def report(label: str, new, ref, years, tag: str):
    m = np.isin(season, years) & np.isfinite(new) & np.isfinite(ref) & np.isfinite(y) & (w > 0)
    gd = K.gain(y[m], w[m], ref[m], new[m], ids[m])

    def scored(f):
        return pl.DataFrame({"row": np.flatnonzero(m), "wk": g["wk"].to_numpy()[m].astype(str), "loss": w[m] / w[m].mean() * (y[m] - f[m]) ** 2})

    verdict, comp = no_noise(scored(new), scored(ref), ["row"], block="wk")
    bl = scored(ref)["loss"].mean()
    by = {t: 100 * v for t, v in K.per_season(y[m], w[m], ref[m], new[m], season[m]).items()}
    out(f"  {label}: {100 * gd['gain']:+.2f}% (90% {100 * gd['lo']:+.2f} to {100 * gd['hi']:+.2f}, team-seasons); weeks resampled {-100 * comp.diff / bl:+.2f}% ({-100 * comp.hi / bl:+.2f} to {-100 * comp.lo / bl:+.2f}), {verdict}; n {gd['n']:,}")
    out(f"      per season (%): {seasons_txt({k: round(v, 2) for k, v in by.items()})}")
    out.season(tag, by)


# ---------------------------------------------------------------- I510b
out("\n== I510b: the count as one more column")
new = L.walk(g, ["m_sh", "qb_pm", "named_out"], "poe", "pn")
report("shipped + count against shipped, 2018-2024", new, base, L.TEST, "I510b")
X = np.column_stack([np.ones(g.height), g.select("m_sh", "qb_pm", "named_out").to_numpy()])
coefs = K.walk_coefs(np.nan_to_num(X), y, w, season)
out("  the count's weight by test season (points of pressure rate a man): " + ", ".join(f"{t} {100 * v[-1]:+.2f}" for t, v in coefs.items() if t >= 2018))
g = g.with_columns(off=c("off_roster").fill_null(0).cast(pl.Float64), rul=c("ruled").fill_null(0).cast(pl.Float64))
report("reading: injury report only", L.walk(g, ["m_sh", "qb_pm", "rul"], "poe", "pn"), base, L.TEST, "I510b|report only")
report("reading: off the roster only", L.walk(g, ["m_sh", "qb_pm", "off"], "poe", "pn"), base, L.TEST, "I510b|roster only")

# a check on the odd sign: the same count in the retrospective term's design (within a team-season)
fx = g.filter(c("poe").is_finite()).select("game_id", "team", "season", xs="named_out", y="poe", n=c("pn").cast(pl.Float64))
beta, lo, hi, _ = NL.wfit(fx, ["xs"], nboot=1000)
out(f"  check: within team-season, one more lineman named out moves pressure over expected {100 * beta[0]:+.2f} points (90% {100 * lo[0]:+.2f} to {100 * hi[0]:+.2f}), 2016-2024")
beta, lo, hi, _ = NL.wfit(fx.with_columns(cl_all=pl.lit(1)).with_columns(team=pl.lit("all"), season=pl.lit(0)), ["xs"], nboot=1)
out(f"  check: across all team-games (no team-season effect) {100 * beta[0]:+.2f} points")

# post-hoc: the retrospective absences (N8's definition), split by whether Saturday knew
f_all, _, ms = NL.build("offense")
known = (
    ms.select("gsis_id", "game_id", "team")
    .join(roster.select("gsis_id", "game_id", "team", on=pl.lit(True)), on=["gsis_id", "game_id", "team"], how="left")
    .join(injury, on=["gsis_id", "game_id"], how="left")
    .with_columns(known=c("ruled").fill_null(False) | ~c("on").fill_null(False))
)
split = known.group_by("game_id", "team").agg(xk=c("known").sum(), xu=(~c("known")).sum())
fs = f_all.join(split, on=["game_id", "team"], how="left").with_columns(c("xk", "xu").fill_null(0))
beta, lo, hi, _ = NL.wfit(fs, ["xk", "xu", "xb"], nboot=1000)
out(f"  post-hoc, N8's absences split: announced by Saturday {int(fs['xk'].sum()):,} men, {100 * beta[0]:+.2f} points ({100 * lo[0]:+.2f} to {100 * hi[0]:+.2f}); not announced {int(fs['xu'].sum()):,} men, {100 * beta[1]:+.2f} ({100 * lo[1]:+.2f} to {100 * hi[1]:+.2f})")

# ---------------------------------------------------------------- I520 (i)
out("\n== I520 (i): the absence term on PFR's pressure rate allowed, 2018-2024")
f, _, _ = NL.build("offense")
pfr = g.filter(c("pf").is_not_null()).select("game_id", "team", pf="pf", pf_n=c("pf_n").cast(pl.Float64))
fp = f.join(pfr, on=["game_id", "team"]).with_columns(y=c("pf") / c("pf_n"), n=c("pf_n")).filter(c("season") >= 2018)
for label, frame_ in (("PFR's pressures", fp), ("participation's pressure over expected, same seasons", f.filter(c("season") >= 2018))):
    beta, lo, hi, nl = NL.wfit(frame_, ["xs", "xb"], nboot=1000, nperm=200)
    by = {s: 100 * NL.wfit(frame_.filter(c("season") == s), ["xs", "xb"], nboot=1)[0][0] for s in range(2018, LAST + 1)}
    out(f"  {label}: a missing usual starter {100 * beta[0]:+.2f} points (90% {100 * lo[0]:+.2f} to {100 * hi[0]:+.2f}; shuffled within team-season {100 * nl[0][0]:+.2f} to {100 * nl[1][0]:+.2f}); {sum(v > 0 for v in by.values())} of {len(by)} seasons above 0")
    out(f"      by season: {seasons_txt({k: round(v, 2) for k, v in by.items()})}")

# ---------------------------------------------------------------- I520 (ii)
out("\n== I520 (ii): shipped forecast + slope x count named out; slope from earlier seasons")
count_v = g["named_out"].to_numpy()
slopes = {}
for label, frame_, first in (("participation", f, 2016), ("PFR", fp, 2018)):
    slopes[label] = {t: float(NL.wfit(frame_.filter(c("season").is_between(first, t - 1)), ["xs", "xb"], nboot=1)[0][0]) for t in range(2019, LAST + 1)}
    out(f"  {label}'s slope by test season (points): " + ", ".join(f"{t} {100 * v:+.2f}" for t, v in slopes[label].items()))
mean_before = {t: float(count_v[season < t].mean()) for t in range(2019, LAST + 1)}
years = tuple(range(2019, LAST + 1))
for centred in (False, True):
    fc = {}
    for label, sl in slopes.items():
        add = np.array([sl.get(int(t), np.nan) * (n - (mean_before.get(int(t), 0.0) if centred else 0.0)) for t, n in zip(season, count_v, strict=True)])
        fc[label] = base + add
    how = "reading, count centred on earlier seasons' mean" if centred else "as registered"
    out(f"  -- {how}")
    report("PFR's slope against participation's", fc["PFR"], fc["participation"], years, f"I520|PFR vs participation|{how}")
    report("PFR's term against the shipped forecast", fc["PFR"], base, years, f"I520|PFR vs shipped|{how}")
    report("participation's term against the shipped forecast", fc["participation"], base, years, f"I520|participation vs shipped|{how}")
out.save()
