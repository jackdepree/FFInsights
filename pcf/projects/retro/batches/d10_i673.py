# ruff: noqa: E501, I001
"""D10, I673: AKM (two-way fixed effects) for receivers: does the player effect keep more across a move? (D10_bets.md)

Run from pcf/ with PYTHONPATH=src.
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import Out, c, owners, per_season, plays, positions, read, receivers, teams_of, text  # noqa: E402

FLOOR = 30
out = Out("d10_i673")
r = receivers(plays(2009))
pos = positions()
teams = teams_of(r)
cells = r.group_by("pid", "team", "season").agg(n=c("targets").sum(), e=c("epa").sum(), t=c("targets").sum()).join(pos, on=["pid", "season"], how="left").filter(c("position").is_in(["WR", "TE"]))
cells = cells.with_columns(y=c("e") / c("n"))
cells = cells.with_columns(y=c("y") - (c("e").sum().over("season") / c("n").sum().over("season")))  # each season's target-weighted mean out
cells = cells.with_columns(ts=(c("team") + c("season").cast(pl.Utf8)))


def akm(cs: pl.DataFrame, lam_p: float, lam_t: float, rounds: int = 40) -> pl.DataFrame:
    """pid, a: the player effect, ridge-shrunk, by backfitting on `cs` (cells up to a season)."""
    pu, pi = np.unique(cs["pid"].to_numpy(), return_inverse=True)
    tu, ti = np.unique(cs["ts"].to_numpy(), return_inverse=True)
    y, n = cs["y"].to_numpy(), cs["n"].to_numpy()
    a, b = np.zeros(len(pu)), np.zeros(len(tu))
    dp, dt = np.bincount(pi, n) + lam_p, np.bincount(ti, n) + lam_t
    for _ in range(rounds):
        a = np.bincount(pi, n * (y - b[ti])) / dp
        b = np.bincount(ti, n * (y - a[pi])) / dt
    return pl.DataFrame({"pid": pu, "a": a})


def pair_frame(lam_p: float, lam_t: float) -> pl.DataFrame:
    s = cells.group_by("pid", "season").agg(n=c("n").sum(), e=c("e").sum(), pos=c("position").first()).filter(c("n") >= FLOOR)
    s = s.with_columns(epat=c("e") / c("n"))
    p = owners.season_pairs(s, ["n", "e"], "n", FLOOR, {"epat": ("e", "n")}, teams)
    fits = []
    for yr in range(2009, 2024):
        f = akm(cells.filter(c("season") <= yr), lam_p, lam_t).with_columns(season=pl.lit(yr, dtype=pl.Int32))
        fits.append(f)
    f = pl.concat(fits)
    p = p.join(f, on=["pid", "season"], how="inner")
    return p.with_columns(akm=c("a"), akm_n=c("epat_n")).filter(c("epat").is_finite() & c("epat_n").is_finite())


res = {}
for tag, lp, lt in (("main (150, 300)", 150, 300), ("lighter (75, 150)", 75, 150), ("heavier (300, 600)", 300, 600)):
    p = pair_frame(lp, lt)
    out(f"\n== penalty {tag}: pairs {p.height}, movers {p.filter(c('moved')).height}, season pairs 2009-2023 (WR and TE, {FLOOR}+ targets both seasons; effect fit on seasons up to the move)")
    ka, kr = read(p, "akm"), read(p, "epat")
    out(f"player effect: {text(ka)}")
    out(f"raw EPA a target (shipped form), same rows: {text(kr)}")
    res[tag] = (ka, kr, p)
ka, kr, p = res["main (150, 300)"]
rows = per_season(p, "akm", "WR+TE") + per_season(p, "epat", "WR+TE")
pl.DataFrame(rows).write_csv(Path(__file__).parent / "d10_i673_seasons.csv")
t = pl.DataFrame(rows).filter(c("movers") >= 8)
for m in ("akm", "epat"):
    a = t.filter(c("measure") == m)
    out(f"{m}: season pairs with 8+ movers {a.height}; movers keep half or more in {a.filter(c('kept') >= 0.5).height}; movers' r above 0 in {a.filter(c('movers_r') > 0).height}")
ok = ka["share_kept"] >= 0.5 and ka["mv_lo"] > 0 and ka["share_kept"] > kr["share_kept"]
out(f"\nPASS RULE (kept 50%+, movers' interval above 0, kept above the raw value's): {'YES' if ok else 'no'}")
out(f"  player effect kept {100 * ka['share_kept']:.0f}% (90% {100 * ka['kept_lo']:.0f} to {100 * ka['kept_hi']:.0f}); raw kept {100 * kr['share_kept']:.0f}% (90% {100 * kr['kept_lo']:.0f} to {100 * kr['kept_hi']:.0f})")
out("  tie rule: an interval including the other's value reads 'not shown to keep more'")
out.save()
