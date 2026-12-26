# ruff: noqa: E501
"""I1239 (METHOD.md): the run value against runs-only tackles for loss, forecasting a defense's
next-season run result. Run from pcf/: python projects/war/run_value/rv_yardstick.py"""

import sys
from pathlib import Path

import numpy as np
import polars as pl
import rv_lib as L

from pcf.core.seal import seal
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.voe import rct

c = pl.col
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "player-or-team"))


def fmt(g):
    return f"{100 * g.gain:+.2f} ({100 * g.lo:+.2f} to {100 * g.hi:+.2f})"


def vs(a, b):
    return "%+.2f (%+.2f to %+.2f)" % tuple(100 * q for q in rct.versus(a, b))


def rates(plays, col):
    return rct.team_rates(plays.with_columns(resid=c(col)))


def plant(tr, sums, col, share=0.2):
    """The defense's rate given `share` of its sd per sd of the sum."""
    x = tr.join(sums.select("team", "season", "side", col), on=["team", "season", "side"], how="left")
    d = x.filter(c("side") == "defense")
    z = (c(col).fill_null(0) - d[col].mean()) / d[col].std()
    add = pl.when(c("side") == "defense").then(share * d["rate"].std() * z).otherwise(0.0)
    return x.with_columns(rate=c("rate") + add).drop(col)


def defense_sums(on, vals):
    s = rct.sums_of(on, vals).filter(c("side") == "defense")
    return s.with_columns(c("season").cast(pl.Int32)).with_columns(c(pl.Float64).fill_null(0.0))


def scrambles(plays):
    """Game and play of each QB scramble, from the gateway."""
    parts = []
    for s in L.SEASONS:
        v = Gateway(TableSource(seasons=[s])).view(END_OF_TIME, "retrospective", {"play": ("pbp",)})
        t = v.table("play", seasons=[s]).select("game_id", c("play_id").cast(pl.Int64), "qb_scramble")
        parts.append(t.filter(c("qb_scramble") == 1))
    return pl.concat(parts).join(plays.select("game_id", "play_id"), on=["game_id", "play_id"])


def main():
    import ideas_rebuild as I

    plays, on = L.load()
    ON = I.ON
    qb = I.INFO.filter(c("group") == "QB").select(rusher_player_id="gsis_id", season="season")
    scr = scrambles(plays)
    sneaks = (
        plays.join(qb, on=["rusher_player_id", "season"], how="semi")
        .join(scr, on=["game_id", "play_id"], how="anti")
        .filter((c("ydstogo") <= 2) & (c("run_location").is_null() | (c("run_location") == "middle")))
    )
    print(f"run plays {plays.height:,}: scrambles {scr.height:,} ({scr.height / plays.height:.1%}), QB sneaks {sneaks.height:,} ({sneaks.height / plays.height:.1%}), kneels 0 (nflverse types them qb_kneel)")
    n_team = ON.group_by("team", "season", "side").agg(u=c("play_id").n_unique(), g=pl.struct("game_id", "play_id").n_unique())
    print(f"note: the published roster sum's denominator counts distinct play_id (median {n_team['u'].median():.0f}), real team snaps median {n_team['g'].median():.0f}")

    vals = {y: pl.read_parquet(L.out_dir() / f"values_{y}.parquet") for y in ("succ", "epa")}
    v1 = I.values(I.tables(I.P1))["run_d"].with_columns(c("season").cast(pl.Int32))

    def as_vals(y, reader):
        return L.pick(vals[y], y, reader).select(gsis_id="pid", season="season", v="value")

    sums = defense_sums(ON, {"v1": v1, **{f"{y}_{r}": as_vals(y, r) for y in vals for r in ("chosen", "one", "three")}})
    targets = {"success allowed": rates(plays, "succ_oe"), "EPA a run": rates(plays, "epa")}
    windows = (("2019-2024", {}), ("2017-2018", {"seasons": rct.EARLIER, "others": True}))
    for tname, tr in targets.items():
        print(f"\n=== target: {tname} (gain over last season's rate alone, % of squared error, 90% teams resampled)")
        for yrs, kw in windows:
            G = {k: rct.gain(tr, sums, "defense", [k], **kw) for k in sums.columns if k not in ("team", "season", "side")}
            print(f"  {yrs}: " + " | ".join(f"{k} {fmt(G[k])}" for k in G))
            for y in vals:
                main_ = G[f"{y}_chosen"]
                both = rct.gain(tr, sums, "defense", [f"{y}_chosen", "v1"], **kw)
                print(f"    {y} value against V1: {vs(main_, G['v1'])} | both over V1 alone: {vs(both, G['v1'])}")
            if yrs == "2019-2024":
                for y in vals:
                    by = G[f"{y}_chosen"].by_season
                    print(f"    {y} value by season: " + " ".join(f"{s}:{100 * v:+.1f}" for s, v in by.items()))
                print("    V1 by season: " + " ".join(f"{s}:{100 * v:+.1f}" for s, v in G["v1"].by_season.items()))

    print("\n=== planted: the success rate given 0.2 sd per sd of the success-value sum")
    p = plant(targets["success allowed"], sums, "succ_chosen")
    print("  succ value", fmt(rct.gain(p, sums, "defense", ["succ_chosen"])), "| V1", fmt(rct.gain(p, sums, "defense", ["v1"])))

    print("\n=== without scrambles (same settings; reported only)")
    keep = plays.join(scr, on=["game_id", "play_id"], how="anti")
    kon = on.join(scr, on=["game_id", "play_id"], how="anti")
    g = pl.read_parquet(L.out_dir() / "grid_succ.parquet")
    v = L.values(keep, kon, g, "succ_oe").with_columns(y=pl.lit("succ"))
    s2 = defense_sums(ON, {"v1": v1, "pm": L.pick(v, "succ").select(gsis_id="pid", season="season", v="value")})
    tr = rates(keep, "succ_oe")
    for yrs, kw in windows:
        a, b = rct.gain(tr, s2, "defense", ["pm"], **kw), rct.gain(tr, s2, "defense", ["v1"], **kw)
        print(f"  {yrs}: value {fmt(a)} | V1 {fmt(b)} | value against V1 {vs(a, b)}")

    np.random.seed(0)


if __name__ == "__main__":
    seal()
    main()
