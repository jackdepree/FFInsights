# ruff: noqa: E501
"""A second build of version 7's back and passer values, counting from the play table with its own
code (nothing from `ratings.touch`, `value_involvements` or `split`): the rate, replacement, season
and forward points of every QB and RB, and the two shares of a target to a back.
Run from pcf/:  python projects/war/backs/rebuild.py"""

from __future__ import annotations

import polars as pl

from pcf.core import registry
from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import data as D

c = pl.col


def main() -> None:
    run = registry.projects()["war"]["history_runs"][7]
    h = pl.read_parquet(get_config().zone("outputs") / "war" / run / "history.parquet")
    f = D.frames()
    listed = f.on.select("game_id", "play_id").unique()
    plays = f.plays.join(listed, on=["game_id", "play_id"], how="semi")
    group = {(r["gsis_id"], r["season"]): r["group"] for r in h.filter(c("side") == "o").iter_rows(named=True)}
    on_field = {(r["gsis_id"], r["season"]): r["plays"] for r in h.filter(c("side") == "o").iter_rows(named=True)}
    tot: dict = {}  # (pid, season, grp) -> [touches, shares, share x epa]
    pairs = both = 0

    def add(pid, season, grp, share, epa):
        if pid is None or group.get((pid, season)) != grp:
            return False
        t = tot.setdefault((pid, season, grp), [0, 0.0, 0.0])
        t[0] += 1
        t[1] += share
        t[2] += share * epa if epa is not None else 0.0
        return True

    cols = ["season", "qb_dropback", "passer_player_id", "receiver_player_id", "rusher_player_id", "epa"]
    for season, db, passer, receiver, rusher, epa in plays.select(cols).iter_rows():
        if db == 1:
            to_back = receiver is not None and group.get((receiver, season)) == "RB"
            paid = add(passer, season, "QB", 0.5 if to_back else 1.0, epa)
            if to_back:
                add(receiver, season, "RB", 0.5, epa)
                pairs += 1
                both += paid
        else:
            add(rusher, season, "RB", 1.0, epa)
    t = pl.DataFrame(
        [(p, s, g, k, w, total / w) for (p, s, g), (k, w, total) in tot.items()],
        schema={"gsis_id": pl.String, "season": pl.Int32, "group": pl.String, "k": pl.Int64, "w": pl.Float64, "e": pl.Float64},
        orient="row",
    )
    q = t.filter(c("k") >= 50).group_by("season", "group").agg(q=c("e").quantile(0.25))
    t = t.join(q, on=["season", "group"])
    j = h.filter(c("group").is_in(["QB", "RB"])).join(t, on=["gsis_id", "season", "group"], how="full", coalesce=True)
    rate = (c("e") - c("q")) * c("w") / c("plays")
    j = j.with_columns(
        d_rate=(c("rate") - rate).abs(),
        d_season=(c("season_points") - (c("e") - c("q")) * c("w")).abs(),
        d_forward=(c("forward_points") - c("multiplier") * (c("e") - c("q")) * c("w")).abs(),
    )
    print(f"QB and RB player-seasons: history {h.filter(c('group').is_in(['QB', 'RB'])).height}, rebuilt {t.height}, "
          f"matched {j.drop_nulls(['rate', 'e']).height}, in one only {j.filter(c('rate').is_null() | c('e').is_null()).height}")
    for col in ("d_rate", "d_season", "d_forward"):
        print(f"  {col[2:]}: largest difference {float(j[col].max()):.1e}")
    print(f"targets to backs {pairs}; passer also a listed quarterback on {both} (0.5 + 0.5 = the play); "
          f"the rest the passer is no quarterback (no passer share was ever paid): {pairs - both}")
    assert len(on_field) > 0 and float(j["d_rate"].max()) < 1e-9 and float(j["d_season"].max()) < 1e-6


if __name__ == "__main__":
    seal()
    main()
