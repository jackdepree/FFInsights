# ruff: noqa: E501, I001
"""I879: voe on our walk-forward expected yards after the catch and completion chance. EA1_bets.md."""

from __future__ import annotations

import numpy as np
import polars as pl

from ea1_common import HERE, SEED, Out, c, pct
from pcf.data.tables.store import read_part
from pcf.experts.voe import data as D
from pcf.experts.voe import ladder as L
from pcf.experts.voe import outcome as O
from pcf.experts.voe import rct
from pcf.experts.voe import run as R
from pcf.experts.voe import values as V
from pcf.validation import owners

RUNGS = ("R1 jobs only", "R2b + nearer offensive jobs", "R3 all additions")


def with_ours(p: pl.DataFrame, x: pl.DataFrame, only_filled: bool) -> pl.DataFrame:
    """The built plays with cpoe and yacoe recomputed from our expectations (outcome.py's formulas)."""
    j = p.join(x, on=["game_id", "play_id"], how="left", maintain_order="left")
    cp = pl.when(c("cp").is_not_null()).then(c("pcf_cp")) if only_filled else c("pcf_cp")
    xy = pl.when(c("xyac_mean_yardage").is_not_null()).then(c("pcf_xyac")) if only_filled else c("pcf_xyac")
    return j.with_columns(
        cpoe=pl.when(c("pass") == 1).then(c("complete_pass") - cp.fill_null(c("complete_pass"))).otherwise(0.0),
        yacoe=pl.when(c("complete_pass") == 1).then(c("yards_after_catch") - xy.fill_null(c("yards_after_catch"))).otherwise(0.0),
    ).drop("pcf_cp", "pcf_xyac")


def rung_gains(inp: L.Inputs, name: str) -> dict:
    sums = inp.sums(*L.RUNGS[name])
    cols = L.cols_for(L.RUNGS[name][3])
    test = R.both(inp, sums, cols)
    early = R.both(inp, sums, cols, seasons=rct.EARLIER, others=True)
    return {"test": test, "early": early}


def verdict(a, b) -> str:
    d, lo, hi = rct.versus(a, b)
    return "beats" if lo > 0 else "loses" if hi < 0 else "ties"


def main() -> None:
    out = Out("ea1_i879")
    out("I879: voe with pcf_cp and pcf_xyac in place of nflverse's cp and xyac_mean_yardage")
    data = D.load()
    p = O.build(data["plays"])
    x = read_part("play", "xyac", D.PLAY_SEASONS).select("game_id", c("play_id").cast(pl.Int64), "pcf_cp", "pcf_xyac").collect()
    worlds = {"theirs": p, "ours": with_ours(p, x, False), "ours_where_filled": with_ours(p, x, True)}
    for name, col, rows in (("completion chance", "cpoe", c("pass") == 1), ("yards after catch", "yacoe", c("complete_pass") == 1)):
        a, b = worlds["theirs"].filter(rows)[col].to_numpy(), worlds["ours"].filter(rows)[col].to_numpy()
        out(f"- play level, {name}: {len(a)} plays, correlation theirs/ours {np.corrcoef(a, b)[0, 1]:.4f}, mean {a.mean():+.3f} -> {b.mean():+.3f}")
    inp = {k: L.Inputs(w, data["on_field"]) for k, w in worlds.items()}

    # the shipped values: every player value and every history point
    base = inp["theirs"]
    for k in ("ours", "ours_where_filled"):
        va, vb = L.ship_vals(base), L.ship_vals(inp[k])
        worst = max(float((va[j].sort("gsis_id", "season")["v"] - vb[j].sort("gsis_id", "season")["v"]).abs().max()) for j in va)
        pa, pb = V.points_per_unit(base.p), V.points_per_unit(inp[k].p)
        dpts = max(float((pa[j]["pts"] - pb[j]["pts"]).abs().max()) for j in ("rush", "cover", "run_d"))
        moved = {j: float((pa[j]["pts"] - pb[j]["pts"]).abs().max()) for j in ("qb", "receiver")}
        out(f"- shipped values, theirs against {k}: largest difference {worst:.2e}; defense points per unit {dpts:.2e}; "
            f"qb and receiver points per unit (printed by the run, not used in any shipped value) {moved}")

    res = {k: {n: rung_gains(inp[k], n) for n in RUNGS} for k in inp}
    table = []
    for k, by in res.items():
        for n, r in by.items():
            for side in ("offense",):
                g = r["test"][side]
                table.append({"world": k, "rung": n, "side": side, "gain": g.gain, "lo": g.lo, "hi": g.hi,
                              "earlier": r["early"][side].gain, **{str(s): v for s, v in g.by_season.items()}})
                out(f"- {k}, {n}, {side}: {R.fmt(g)}; 2017-2018 {R.fmt(r['early'][side])}; verdict against R1: {verdict(g, by['R1 jobs only']['test'][side])}")
    pl.DataFrame(table).write_csv(HERE / "ea1_i879_seasons.csv")
    for k in ("ours", "ours_where_filled"):
        for n in RUNGS[1:]:
            for part in ("test", "early"):
                d, lo, hi = rct.versus(res[k][n][part]["offense"], res["theirs"][n][part]["offense"])
                out(f"- {k} less theirs, {n}, {part}: {100 * d:+.2f} points of last season's error (90% {100 * lo:+.2f} to {100 * hi:+.2f})")

    out("\nNearer jobs, season to season (repeat, and share kept by movers):")
    team = R.main_team(base.on)
    for k in ("theirs", "ours"):
        for job in ("qb", "receiver"):
            q = R.pairs_of(inp[k].raw[(True, False)][job], team, R.FLOOR[job])
            r = owners.kept(q, "rate", seed=0, draws=500)
            out(f"  {k} {job}: {r['pairs']} pairs, repeat {r['repeat']:.3f} ({r['lo90']:.2f} to {r['hi90']:.2f}), kept {100 * r['share_kept']:.0f}%")

    # planted (W37): what size of real improvement could the old-against-new comparison see?
    out("\nPlanted: a random column made to explain a share of the offense's error, added to R2b's columns")
    i = inp["ours"]
    n = "R2b + nearer offensive jobs"
    sums = i.sums(*L.RUNGS[n])
    cols = L.cols_for(False)["offense"]
    ref = res["ours"][n]["test"]["offense"]
    for share in (0.01, 0.03, 0.06):
        found, size = 0, []
        for draw in range(20):
            rng = np.random.default_rng(SEED + draw)
            tr = i.tr.sort("side", "season", "team")
            z = rng.standard_normal(tr.height)
            off = (tr["side"] == "offense").to_numpy()
            lam = float(np.sqrt(share / (1 - share) * ref.se1.mean()))
            tr2 = tr.with_columns(rate=pl.Series(np.where(off, tr["rate"].to_numpy() + lam * z, tr["rate"].to_numpy())))
            s2 = sums.join(tr.select("team", "season", "side").with_columns(z=pl.Series(z)), on=["team", "season", "side"], how="left")
            a = rct.gain(tr2, s2, "offense", cols)
            b = rct.gain(tr2, s2, "offense", [*cols, "z"])
            d, lo, _ = rct.versus(b, a)
            found += lo > 0
            size.append(d)
        out(f"- planted {pct(share)}: found {found} of 20; middle estimate {100 * np.median(size):+.2f} points")
    out.done()


if __name__ == "__main__":
    main()
