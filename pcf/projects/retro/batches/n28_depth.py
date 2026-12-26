# ruff: noqa: E501, I001
"""N28: I612, the passer's previous-season depth of target as one more field of context-live's
air-yards trees, beside today's shipped 4-live-trees (2023-2024), and on the back-history's
situation trees (2019-2022) as the earlier check. Bets: N28_bets.md.

Run from pcf/:  PYTHONPATH=src python projects/retro/batches/n28_depth.py
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n28_common as N28  # noqa: E402
import n4_common as K4  # noqa: E402

from pcf.data.gateway import TableSource  # noqa: E402
from pcf.experts.context_live import back, models, plays, run  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
MIN_ATT, COPIES, COL = 50, 19, "passer_depth"


def passer_depth() -> tuple[pl.DataFrame, pl.DataFrame]:
    """Per (play) its passer; and per passer-season the depth of target he carried into it."""
    pbp = TableSource(seasons=list(range(2015, 2025))).part("play", "pbp").select("game_id", c("play_id").cast(pl.Int64), "season", "passer_player_id", "air_yards", "pass_attempt", "sack")
    pa = pbp.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("air_yards").is_not_null() & c("passer_player_id").is_not_null())
    qb = pa.group_by("passer_player_id", "season").agg(n=pl.len(), dep=c("air_yards").mean())
    lg = pa.group_by("season").agg(lg=c("air_yards").mean()).with_columns(season=c("season") + 1)
    prior = qb.filter(c("n") >= MIN_ATT).select("passer_player_id", season=c("season") + 1, dep="dep")
    who = pa.select("game_id", "play_id", "season", "passer_player_id")
    out = who.join(prior, on=["passer_player_id", "season"], how="left").join(lg, on="season", how="left")
    return out.select("game_id", "play_id", "season", "passer_player_id", pl.coalesce("dep", "lg").alias(COL)), prior


def main() -> None:
    R = N28.Rep("n28_depth")
    depth, _ = passer_depth()
    o23 = next(o for o in run.OUTCOMES if o.name == "air_yards_exp")
    d23 = run.load(range(2022, 2025))
    eras = (
        ("2023-2024, beside 4-live-trees", d23, o23, plays.FIELD_SETS["live"], (2023, 2024)),
        ("earlier 2019-2022, beside the back-history's situation trees", back.load(range(2016, 2023)), back.outcome("air_yards_exp"), plays.SITUATION, (2019, 2020, 2021, 2022)),
    )  # fmt: skip
    for label, data, o, fields, seasons in eras:
        data = data.with_columns(c("play_id").cast(pl.Int64)).join(depth.select(plays.KEYS + [COL]), on=plays.KEYS, how="left")

        def walk(flds, table, shift=None):
            out = []
            for s in seasons:
                train = run.training_rows(table, o, s)
                test = o.rows(table.filter(c("season") == s))
                if shift is not None:
                    train, test = shift(train), shift(test)
                m = models.fit(run.with_weights(train, s), o, flds, "trees")
                out.append(test.select(*plays.KEYS, "season", "week", "y", COL, mean=m.predict(test)["mean"]))
            return pl.concat(out)

        base = walk(fields, data)

        def gain_of(new, y=None):
            j = base.rename({"mean": "base"}).join(new.select(*plays.KEYS, new="mean"), on=plays.KEYS)
            y_ = j["y"].to_numpy()
            ea, eb = (j["new"].to_numpy() - y_) ** 2, (j["base"].to_numpy() - y_) ** 2
            key = (j["season"] * 100 + j["week"]).to_numpy()
            g, lo, hi = K4.gain(ea, eb, key)
            per = {int(s): float(1 - ea[j["season"].to_numpy() == s].sum() / eb[j["season"].to_numpy() == s].sum()) for s in seasons}
            return g, lo, hi, per

        new = walk([*fields, COL], data)
        g = gain_of(new)
        R(f"\nI612 {label}: {base.height:,} plays; squared error removed {100 * g[0]:+.3f}% (90% {100 * g[1]:+.3f} to {100 * g[2]:+.3f}); seasons " + " ".join(f"{s % 100:02d}:{100 * v:+.3f}" for s, v in g[3].items()) + f"; negative {sum(v < 0 for v in g[3].values())} of {len(g[3])}")
        for s, v in g[3].items():
            N28.ROWS.append({"idea": "I612", "what": label, "window": "", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})
        R.save()
        if label.startswith("2023"):
            # 19 copies: the passer's value moved to another passer of the season
            who = depth.group_by("season", "passer_player_id").agg(c(COL).first()).sort("season", "passer_player_id")
            copies = []
            for k in range(COPIES):
                fake = N28.shuffle_rows(who, [COL], 3100 + k)
                z = depth.drop(COL).join(fake, on=["season", "passer_player_id"], how="left")
                table = data.drop(COL).join(z.select(plays.KEYS + [COL]), on=plays.KEYS, how="left")
                copies.append(gain_of(walk([*fields, COL], table))[0])
            R(f"  19 shuffled copies (depth moved between passers of a season): best {100 * max(copies):+.3f}%, mean {100 * np.mean(copies):+.3f}%: {'beats all' if g[0] > max(copies) else 'does NOT beat all'}")
            # planted: the passer's depth, centred, written into the outcome at 0.1 yards a yard
            mean = float(data[COL].mean())
            planted = data.with_columns(air_yards_y=c("air_yards_y") + 0.3 * (c(COL) - mean).fill_null(0.0))
            pb = walk(fields, planted)
            pn = walk([*fields, COL], planted)
            j = pb.rename({"mean": "base"}).join(pn.select(*plays.KEYS, new="mean"), on=plays.KEYS)
            y_ = j["y"].to_numpy()
            pg = K4.gain((j["new"].to_numpy() - y_) ** 2, (j["base"].to_numpy() - y_) ** 2, (j["season"] * 100 + j["week"]).to_numpy())
            R(f"  planted (0.3 yards of target depth per yard of the passer's earlier depth): {100 * pg[0]:+.3f}% (90% {100 * pg[1]:+.3f} to {100 * pg[2]:+.3f}); y moved {float((pb['y'] - base['y']).abs().mean()):.3f} yards on average")
    R.save()
    N28.save_rows("n28_depth")


if __name__ == "__main__":
    main()
