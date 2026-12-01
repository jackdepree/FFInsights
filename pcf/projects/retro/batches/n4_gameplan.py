# ruff: noqa: E501
"""H141's untested part (the CEO, 2026-12-01: "I think we can keep Hunch 141 open for the game plan
built around him part"), and a first look at I381 (the CEO's I54 read: "maybe your scheme doesn't
change, but maybe a specific part in your scheme changes ... you start to throw the ball downfield
less"). Odds in N4.md ("The CEO's asks"), written before this ran.

The play mix per team-game (regular season, play-by-play): pass rate over expected (runs and
passes), air yards a pass attempt, the deep share (20+ air yards), shotgun, and play action (FTN,
2022-2024). Two comparisons, each within the same team and season, team-seasons resampled:

- **H141 (5):** the team's backup starts against its usual starter's games (qb-talent v2's rows:
  QB games with 15+ dropbacks), all, forced (usual Out, Doubtful or off the roster) and planned;
  then, on backup starts, whether the game's shift in air yards goes with v2's miss.
- **I381, first look:** games 1-4 after an in-season change of starter (N4's flag) against the
  team's games before the change that season.

Run from pcf/:  python projects/retro/batches/n4_gameplan.py > projects/retro/batches/n4_gameplan.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import TableSource
from pcf.experts.qb_talent import spotcheck as S

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
QBT = "cfa68589a8f64f238f565524d81c34f5"
MIX = {"proe": "pass rate over expected", "air": "air yards a pass", "deep": "deep share (20+ air yards)", "shotgun": "shotgun", "pa": "play action (2022-2024)"}
RNG = np.random.default_rng(N.SEED)


def R(s=""):
    print(s, flush=True)


def mix() -> pl.DataFrame:
    out = []
    for s in range(2006, 2025):
        p = TableSource(seasons=[s]).part("play", "pbp").filter(c("season_type") == "REG", c("posteam").is_not_null(), (c("pass") == 1) | (c("rush") == 1))
        p = p.select("game_id", "play_id", "posteam", "pass_oe", "shotgun", "air_yards", "pass_attempt", "sack")
        if s >= 2022:
            f = TableSource(seasons=[s]).part("play", "ftn").select("game_id", "play_id", pa=c("is_play_action").cast(pl.Float64))
            p = p.join(f, on=["game_id", "play_id"], how="left")
        else:
            p = p.with_columns(pa=pl.lit(None, pl.Float64))
        att = (c("pass_attempt") == 1) & (c("sack") != 1) & c("air_yards").is_not_null()
        out.append(p.group_by("game_id", c("posteam").alias("team")).agg(
            proe=c("pass_oe").mean(), shotgun=c("shotgun").mean(),
            air=c("air_yards").filter(att).mean(), deep=(c("air_yards") >= 20).filter(att).cast(pl.Float64).mean(),
            pa=c("pa").filter(c("pass_attempt") == 1).mean(),
        ))  # fmt: skip
    return pl.concat(out)


def paired(df: pl.DataFrame, flag: str, label: str, key: str = "ts") -> dict:
    """Per team-season: flagged games' mean less the other games' mean; the average over
    team-seasons with both, resampled."""
    res = {}
    R(f"  {label}:")
    for m, name in MIX.items():
        x = df.drop_nulls(m).group_by(key, flag).agg(v=c(m).mean(), n=pl.len())
        a = x.filter(c(flag)).join(x.filter(~c(flag)), on=key, suffix="_o")
        if a.height < 10:
            R(f"    {name:30s} too few team-seasons ({a.height})")
            continue
        dlt = (a["v"] - a["v_o"]).to_numpy()
        bs = [dlt[RNG.integers(0, len(dlt), len(dlt))].mean() for _ in range(N.DRAWS)]
        lo, hi = np.quantile(bs, [0.05, 0.95])
        sd = float(df[m].std())
        R(f"    {name:30s} {dlt.mean():+.3f} (90% {lo:+.3f} to {hi:+.3f}; {dlt.mean() / sd:+.2f} of a game's sd) over {a.height} team-seasons {'CLEAR' if lo > 0 or hi < 0 else 'tie'}")
        res[m] = (float(dlt.mean()), float(lo), float(hi))
    return res


def main() -> None:
    mx = mix()
    d = S.rows(QBT)
    starts = d.filter(c("gsis_id") == c("qb_id")).select("game_id", "team", "season", "week", "how", "bstart", "miss", "st_seen")
    t = starts.join(mx, on=["game_id", "team"], how="inner").with_columns(ts=c("team") + c("season").cast(pl.String))
    R("# H141's game-plan part and I381's first look: the play mix when the QB changes")
    R(f"\n## H141 (5): backup starts against the usual starter's games, same team and season (2006-2024, {t.filter(c('bstart')).height} backup starts)")
    use = t.filter(c("bstart") | (c("how") == S.HOW[0]))
    paired(use, "bstart", "every backup start")
    paired(use.filter(~c("bstart") | c("how").is_in(S.HOW[2:4])), "bstart", "forced starts (usual Out, Doubtful or off the roster)")
    paired(use.filter(~c("bstart") | (c("how") == S.HOW[4])), "bstart", "planned starts")
    paired(use.filter(~c("bstart") | (c("st_seen") <= 100)), "bstart", "backups seen under 100 dropbacks")
    # does the game's shift in depth go with the miss?
    base = use.filter(~c("bstart")).group_by("ts").agg(air_u=c("air").mean(), proe_u=c("proe").mean())
    b = use.filter(c("bstart")).join(base, on="ts").drop_nulls(["air", "air_u", "miss"]).filter(c("season") >= 2016)
    r1 = float(np.corrcoef(b["air"] - b["air_u"], b["miss"])[0, 1])
    r2 = float(np.corrcoef(b["proe"] - b["proe_u"], b["miss"])[0, 1])
    R(f"  on backup starts 2016-2024 ({b.height}), r of v2's miss with the game's shift: air yards {r1:+.3f}, pass rate over expected {r2:+.3f} (a reading: the shift is seen only in the game)")
    R("\n## I381, first look: games 1-4 after an in-season change of starter against the team's games before it that season (2015-2024)")
    ev = N.events(N.gateway().source).select("game_id", "team", "season", "since_qb", "qb_change_1_4", "game_no")
    e = ev.join(mx, on=["game_id", "team"], how="inner").with_columns(ts=c("team") + c("season").cast(pl.String))
    before = e.filter(c("since_qb").is_null())  # the season's first starter's run (before any change)
    paired(pl.concat([before.with_columns(flag=pl.lit(False)), e.filter(c("qb_change_1_4")).with_columns(flag=pl.lit(True))]), "flag", "games 1-4 after the change against the games before it")


if __name__ == "__main__":
    main()
