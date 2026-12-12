"""Batch C4, I731: does the team's part of the v2 codes follow the coordinator?

Roles-archetypes v2 splits each player's codes into his own part, a team-season part, and a match part. A team's habits follow its play-caller. This card asks whether the team-season part also travels with the coordinator: when an offensive or defensive coordinator moves to a new team, does his new side look like his old one?

Odds: "35%; kept 40% (80% 0% to 80%)". Holds if a mover's part keeps 40%+ of the stayers' repeat with a 90% lower bound above zero.

Pass rule (written before the run): PASS if, for both sides pooled, the share kept is 0.40 or more and its 90% interval's low end is above 0. Otherwise FAIL.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from n10b_i410 import person  # noqa: E402
from n17_common import Out  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.validation import owners  # noqa: E402

HERE = Path(__file__).parent
LAST = 2024
c = pl.col
OFF = ["QB", "RB", "WR", "TE", "OL"]
DEF = ["DL", "LB", "CB", "S"]
KEYS = [f"v{k}" for k in range(2, 8)]


def coach_pairs(co: pl.DataFrame, side: str, col: str) -> pl.DataFrame:
    rows = [
        {"coach": person(r[col]), "team": r["team"], "season": int(r["season"])}
        for r in co.iter_rows(named=True)
    ]
    d = pl.DataFrame(rows).drop_nulls("coach")
    left = d.filter((c("season") >= 2016) & (c("season") <= 2023))
    nxt = d.select("coach", (c("season") - 1).alias("season"), team_n="team")
    p = left.join(nxt, on=["coach", "season"], how="inner")
    return p.with_columns(moved=(c("team") != c("team_n")), side=pl.lit(side))


def attach(p: pl.DataFrame, sp: pl.DataFrame) -> pl.DataFrame:
    """Join a side's scaled team parts at S and at S+1 under the next team."""
    p = p.with_columns(next_season=c("season") + 1)
    nxt = sp.rename({"team": "team_n", "season": "next_season"})
    return p.join(sp, on=["team", "season"], how="inner").join(nxt, on=["team_n", "next_season"], how="inner", suffix="_n")


def main() -> None:
    out = Out("c4_i731_coach_part")
    f = get_config().zone("outputs") / "roles-archetypes-v2" / "823d8d5969e24935b8f1e6c7d0af6458" / "history.parquet"
    try:
        h = pl.read_parquet(f).select(["team", "season", "pos", "snaps"] + [f"t{k}" for k in range(2, 8)])
    except Exception as exc:
        out(f"BLOCKED: history file missing or unreadable: {exc}")
        out.save()
        return
    h = h.with_columns(
        side=pl.when(c("pos").is_in(OFF)).then(pl.lit("offense")).when(c("pos").is_in(DEF)).then(pl.lit("defense")).otherwise(None)
    ).drop_nulls("side")
    agg = [((c(f"t{k}") * c("snaps")).sum() / c("snaps").sum()).alias(f"part{k}") for k in range(2, 8)]
    sp = h.group_by("team", "season", "side").agg(*agg)
    for side in ("offense", "defense"):
        for k in range(2, 8):
            sd = sp.filter(c("side") == side)[f"part{k}"].std()
            if sd and np.isfinite(sd) and sd > 0:
                sp = sp.with_columns((c(f"part{k}") / sd).alias(f"part{k}"))

    f2 = get_config().zone("interim") / "coordinators" / "coordinators.parquet"
    try:
        co = pl.scan_parquet(f2).filter(c("season") <= LAST).collect()
    except Exception as exc:
        out(f"BLOCKED: coordinators file missing or unreadable: {exc}")
        out.save()
        return
    po, pd = coach_pairs(co, "offense", "oc_open"), coach_pairs(co, "defense", "dc_open")
    mo, md = int(po["moved"].sum()), int(pd["moved"].sum())
    out(f"coach pairs: offense {po.height} pairs {mo} movers; defense {pd.height} pairs {md} movers")
    if (po.height, mo, pd.height, md) != (148, 23, 162, 21):
        out("BLOCKED: reproduce counts differ")
        out.save()
        return

    subframes = []
    for label, p in (("offense", po), ("defense", pd)):
        joined = attach(p, sp.filter(c("side") == label).drop("side"))
        for code in KEYS:
            k = code[1:]
            sub = joined.select(
                "season", "moved",
                pid=pl.concat_str([c("coach"), pl.lit("|"), pl.lit(label)]),
                part=f"part{k}", part_n=f"part{k}_n",
            ).with_columns(code=pl.lit(code))
            subframes.append(sub)
    stacked = pl.concat(subframes, how="vertical_relaxed").drop_nulls(["part", "part_n"])
    out(f"stacked rows: {stacked.height}")

    def reading(frame: pl.DataFrame, label: str):
        try:
            kk = owners.kept(frame, "part", seed=0, draws=2000)
            lo, hi = owners.kept_interval(frame, "part", seed=0, draws=2000)
        except Exception as exc:
            out(f"BLOCKED: owners.kept error for {label}: {exc}")
            out.save()
            return None
        if not np.isfinite(kk["stayers"]):
            out(f"BLOCKED: stayers' repeat not finite for {label}")
            out.save()
            return None
        out(f"{label}: pairs {kk['pairs']}, movers {kk['movers']}, stayers r {kk['stayers']:+.3f}, movers r {kk['movers_r']:+.3f}, kept {kk['share_kept']:.3f} (90% {lo:.3f} to {hi:.3f})")
        return kk, lo, hi

    pooled = reading(stacked, "pooled")
    if pooled is None:
        return
    for side in ("offense", "defense"):
        one = reading(stacked.filter(c("pid").str.ends_with(f"|{side}")), side)
        if one is None:
            return

    rows = []
    for code in KEYS:
        one = reading(stacked.filter(c("code") == code), code)
        if one is None:
            return
        kk, lo, hi = one
        rows.append({"code": code, "pairs": kk["pairs"], "movers": kk["movers"], "stayers_r": kk["stayers"], "movers_r": kk["movers_r"], "kept": kk["share_kept"]})
    pl.DataFrame(rows, schema=["code", "pairs", "movers", "stayers_r", "movers_r", "kept"]).write_csv(HERE / "c4_i731_coach_part_seasons.csv")

    kk, lo, hi = pooled
    clear = bool(kk["share_kept"] >= 0.40 and lo > 0)
    out(f"PASS RULE (kept 0.40+ and 90% low end above 0): {'YES' if clear else 'no'} (kept {kk['share_kept']:.3f}, 90% {lo:.3f} to {hi:.3f})")
    out.save()


if __name__ == "__main__":
    main()
