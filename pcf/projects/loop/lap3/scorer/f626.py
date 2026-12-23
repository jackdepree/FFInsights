"""Proof 1: rebuild VOE's receiver value and the share it keeps on a move (F626) from the
scorer's own targets table. `python f626.py`."""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import sys

import polars as pl

from pcf.experts.voe import values as V
from pcf.experts.voe.run import main_team, pairs_of
from pcf.validation import owners

c = pl.col


def main() -> int:
    tg = pl.read_parquet(paths.BUILD / "targets.parquet")
    voe = pl.read_parquet(paths.BUILD / "judge" / "voe.parquet").filter(c("job") == "receiver")
    raw = tg.group_by(gsis_id=c("receiver_id"), season=c("season")).agg(x=c("voe_outcome").sum(), n=pl.len())

    mine = V.value(raw, V.K["receiver"], pooled=True).filter(c("season") <= paths.LAST)
    j = voe.join(mine, on=["gsis_id", "season"], how="inner")
    gap = (j["value"] - j["v"]).abs().max()
    print(f"VOE's receiver value: {voe.height:,} shipped rows, {j.height:,} rebuilt, biggest gap {gap:.2e}")

    on = pl.read_parquet(paths.DATA / "interim" / "voe" / "on_field.parquet").filter(c("game_id").str.slice(0, 4) <= str(paths.LAST))
    keys = pl.read_parquet(paths.DATA / "interim" / "voe" / "plays.parquet", columns=["game_id", "play_id", "season", "posteam", "defteam"])
    on = on.join(keys.filter((c("season") <= paths.LAST)), on=["game_id", "play_id"])
    on = on.filter(c("group").is_not_null()).with_columns(
        team=pl.when(c("side") == "offense").then(c("posteam")).otherwise(c("defteam"))
    )
    p = pairs_of(raw, main_team(on), V.FLOOR["receiver"])
    k = owners.kept(p, "rate", seed=0, draws=500)
    lo, hi = owners.kept_interval(p, "rate", seed=0, draws=1000)
    print(f"EPA a target, {k['pairs']} season pairs ({k['movers']} movers): stayers r {k['stayers']:+.3f}, movers r {k['movers_r']:+.3f}")
    print(f"share kept {100 * k['share_kept']:.0f}% (90% {100 * lo:.0f} to {100 * hi:.0f}); F626: 22% (-29 to 77), 104 movers")
    ok = bool(gap < 1e-9 and j.height == voe.height and -29 <= 100 * k["share_kept"] <= 77)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
