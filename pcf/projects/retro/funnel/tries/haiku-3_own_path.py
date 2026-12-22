"""Own path: each player's miss from his own last eight played weeks, weighted toward the latest week."""

import polars as pl

c = pl.col
N = 8
DECAY = 0.8
SHRINK = 4.0


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    h = (
        past.filter(c("played") & c("shipped_targets").is_not_null())
        .sort(["season", "week"])
        .with_columns(
            mt=(c("targets").fill_null(0) - c("shipped_targets").fill_null(0)).cast(pl.Float64),
            mc=(c("carries").fill_null(0) - c("shipped_carries").fill_null(0)).cast(pl.Float64),
        )
        .with_columns(
            seq=pl.int_range(0, pl.len()).over("gsis_id"),
            cnt=pl.len().over("gsis_id"),
        )
        .with_columns(age=c("cnt") - 1 - c("seq"))
        .filter(c("age") < N)
        .with_columns(w=pl.lit(DECAY) ** c("age").cast(pl.Float64))
    )
    own = h.group_by("gsis_id").agg(
        ws=c("w").sum(),
        wt=(c("w") * c("mt")).sum(),
        wc=(c("w") * c("mc")).sum(),
    ).select(
        "gsis_id",
        # weighted mean miss times the share of weight that is real, so thin histories count for less
        mt_own=c("wt") / (c("ws") + SHRINK),
        mc_own=c("wc") / (c("ws") + SHRINK),
    )
    m = now.select("gsis_id", "game_id", "shipped_targets", "shipped_carries").join(
        own, on="gsis_id", how="left"
    )
    return m.select(
        "gsis_id",
        "game_id",
        t_path=pl.max_horizontal(c("shipped_targets").fill_null(0) + c("mt_own").fill_null(0), pl.lit(0.0)),
        c_path=pl.max_horizontal(c("shipped_carries").fill_null(0) + c("mc_own").fill_null(0), pl.lit(0.0)),
    )
