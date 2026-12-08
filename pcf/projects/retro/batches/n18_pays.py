"""N18, H193 "pays?": do the measures that travel help forecast a moved receiver's next season
beside VOE's receiver value? (N18_bets.md)

Run from pcf/:  python projects/retro/batches/n18_pays.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.experts.voe import values as V  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402
import n18_style as S  # noqa: E402

c = pl.col
TEST = tuple(range(2019, 2025))
TRAVELS = ["adot", "yac_share"]  # the measures n18_style read as travelling
out = C.Out("n18_pays")


def voe_value() -> pl.DataFrame:
    """VOE's receiver value in the shipped form: smoothed EPA over expected a target."""
    p, on_field = C.voe_plays()
    on = V.on_with_plays(p, on_field)
    t = V.job_tables(p, on, V.player_info(on), near=False, by_group=True)["receiver"]
    return t.select(pid="gsis_id", season=c("season").cast(pl.Int32), voe=c("x") / c("n"))


def frame(first_season: int) -> pl.DataFrame:
    """One row per moved WR: last season's figures (30+ targets) and the new season's (any
    target). `season` is the new season."""
    p = S.charted(S.targets())
    teams = S.teams_of(p)
    s = S.season_sums(p).join(S.positions(), on=["pid", "season"], how="left")
    s = s.with_columns(tpg=c("targets") / c("games"), ypg=c("yds") / c("games"), adot=c("air") / c("air_n"), yac_share=c("yac") / c("rec_yds"))
    s = s.join(teams, on=["pid", "season"])
    old = s.filter((c("position") == "WR") & (c("targets") >= S.FLOOR) & (c("season") >= first_season))
    new = s.select("pid", season=c("season") - 1, tpg_n="tpg", ypg_n="ypg", team_n="team")
    j = old.join(new, on=["pid", "season"]).filter(c("team") != c("team_n"))
    return j.with_columns(old_season=c("season"), season=c("season") + 1)


def gain(df: pl.DataFrame, base: list[str], new: list[str], y: str, test) -> dict:
    p0, p1 = C.walk(df, base, y, test=test), C.walk(df, new, y, test=test)
    m = np.isfinite(p0) & np.isfinite(p1)
    yy = df[y].to_numpy().astype(float)[m]
    e0, e1 = (yy - p0[m]) ** 2, (yy - p1[m]) ** 2
    ss = df["season"].to_numpy()[m]
    u, inv = np.unique(df["pid"].to_numpy().astype(str)[m], return_inverse=True)
    s0, s1 = np.bincount(inv, e0), np.bincount(inv, e1)
    pick = np.random.default_rng(0).integers(0, len(u), (4000, len(u)))
    lo, hi = np.percentile(1 - s1[pick].sum(1) / s0[pick].sum(1), [5, 95])
    by = {int(t): float(100 * (1 - e1[ss == t].sum() / e0[ss == t].sum())) for t in np.unique(ss)}
    return {"gain": float(1 - e1.sum() / e0.sum()), "lo": float(lo), "hi": float(hi), "by": by, "rows": int(m.sum())}


def main() -> None:
    f = frame(2006)
    v = voe_value()
    j = f.join(v, left_on=["pid", "old_season"], right_on=["pid", "season"]).sort("season", "pid")
    out(f"moved WRs with a VOE value for the old season: {j.height} (new seasons {j['season'].min()}-{j['season'].max()})")
    for y, last in (("tpg_n", "tpg"), ("ypg_n", "ypg")):
        name = "targets a game" if y == "tpg_n" else "receiving yards a game"
        g = gain(j, [last, "voe"], [last, "voe", *TRAVELS], y, TEST)
        out(f"{name}: depth and YAC share beside last season and VOE: {C.txt(g)}")
        out("    by season: " + C.seasons_txt(g["by"]))
        out.season(y, g["by"], form="beside_voe")
        for col in TRAVELS:
            h = gain(j, [last, "voe"], [last, "voe", col], y, TEST)
            out(f"    {col} alone: {C.txt(h)}")
            out.season(y, h["by"], form=f"{col}_alone")
    out("\nadded beside the bet: no VOE (so every season), test 2012-2024, 2009 on")
    long = f.filter(c("old_season") >= 2009).sort("season", "pid")
    for y, last in (("tpg_n", "tpg"), ("ypg_n", "ypg")):
        g = gain(long, [last], [last, *TRAVELS], y, tuple(range(2012, 2025)))
        out(f"{y}: {C.txt(g)}")
        out.season(y, g["by"], form="no_voe_long")
    out.save()


main()
