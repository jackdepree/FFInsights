# ruff: noqa: E501
"""I1524's weight check (every target pays one play, a planted double payment is caught) and I1523's
report on the running backs' order. Reads pipeline.py's output. Run from pcf/:
python projects/debate/credit/tests/checks.py OUT"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import pipeline as PL

from pcf.core.seal import seal
from pcf.experts.war import data as D

c = pl.col
PLAY = ["game_id", "play_id"]


def payments(plays: pl.DataFrame, inv: pl.DataFrame, m: pl.DataFrame) -> pl.DataFrame:
    """One row per target: what its counted involvements (the player is in that group) add to."""
    targets = plays.filter((c("qb_dropback") == 1) & c("receiver_player_id").is_not_null())
    counted = inv.join(m.filter(c("side") == "o").select("pid", "season", "grp"), on=["pid", "season", "grp"], how="semi")
    paid = counted.group_by(PLAY).agg(
        total=c("w").sum(), passer=c("w").filter(c("grp") == "QB").sum(), receiver=c("w").filter(c("grp") != "QB").sum()
    )
    return targets.select(*PLAY, "season").join(paid, on=PLAY, how="left").with_columns(c("total", "passer", "receiver").fill_null(0))


def weights(out: Path) -> dict:
    plays, m = pl.read_parquet(out / "plays.parquet"), pl.read_parquet(out / "meta.parquet")
    res = {}
    for name in ("v5", "A", "B"):
        t = payments(plays, PL.involvements(plays, m, PL.VARIANTS[name]), m)
        res[name] = {
            "targets": t.height,
            "pay one play": t.filter((c("total") - 1).abs() < 1e-9).height,
            "shares (passer, receiver) and count": sorted(t.group_by("passer", "receiver").len().rows()),
        }
    inv = PL.involvements(plays, m, PL.VARIANTS["B"])
    good = payments(plays, inv, m)
    row = good.filter((c("passer") == 0.5) & (c("receiver") == 0.5)).row(0, named=True)
    hit = (c("game_id") == row["game_id"]) & (c("play_id") == row["play_id"]) & (c("grp") == "QB")
    bad = payments(plays, inv.with_columns(w=pl.when(hit).then(1.0).otherwise(c("w"))), m)
    res["planted double payment"] = {
        "over one before": good.filter(c("total") > 1 + 1e-9).height,
        "over one after": bad.filter(c("total") > 1 + 1e-9).height,
        "caught the planted play": bad.filter((c("total") > 1 + 1e-9) & (c("game_id") == row["game_id"]) & (c("play_id") == row["play_id"])).height == 1,
    }
    return res


def backs(out: Path) -> dict:
    def table(name: str) -> pl.DataFrame:
        v = pl.read_parquet(out / f"values_{name}.parquet").filter((c("side") == "o") & (c("grp") == "RB") & (c("n") >= 200))
        return v.select("pid", "season", "n", "forward_points").drop_nulls().with_columns(
            rank=c("forward_points").rank(descending=True, method="min").over("season").cast(pl.Int32)
        )

    j = table("v5").join(table("A"), on=["pid", "season"], suffix="_A")
    pg = D._view(2024).table("player_game")
    col = next(k for k in ("player_display_name", "full_name", "player_name", "name") if k in pg.columns)
    names = dict(pg.select("gsis_id", col).drop_nulls().unique("gsis_id", keep="first").iter_rows())
    res = {"floor": "backs with 200+ plays on the field", "rank correlation with v5": {}}
    for s in range(2021, 2025):
        d = j.filter(c("season") == s)
        res["rank correlation with v5"][s] = {"backs": d.height, "r": round(d.select(pl.corr("forward_points", "forward_points_A", method="spearman")).item(), 3)}
    d = j.filter(c("season").is_between(2021, 2024))
    res["rank correlation with v5"]["2021-2024"] = {"backs": d.height, "r": round(d.select(pl.corr("forward_points", "forward_points_A", method="spearman")).item(), 3)}
    move = j.filter(c("season") == 2024).with_columns(up=c("rank") - c("rank_A")).sort("up")
    cols = ["pid", "rank", "rank_A", "up"]
    named = lambda d: [{"name": names.get(r["pid"], r["pid"]), **r} for r in d.select(cols).to_dicts()]
    res["2024 biggest fallers"] = named(move.head(6))
    res["2024 biggest risers"] = named(move.tail(6).reverse())
    res["2024 moved 5+ places"] = move.filter(c("up").abs() >= 5).height
    res["McCaffrey"] = j.filter(c("pid") == "00-0033280").sort("season").select(
        "season", "n", "rank", "rank_A", pts=c("forward_points").round(1), pts_A=c("forward_points_A").round(1),
    ).to_dicts()
    size = dict(j.group_by("season").len().rows())
    for r in res["McCaffrey"]:
        r["backs ranked"] = size[r["season"]]
    return res


if __name__ == "__main__":
    seal()
    out = Path(sys.argv[1])
    res = {"weights": weights(out), "backs": backs(out)}
    (Path(__file__).parent / "results" / "checks.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
