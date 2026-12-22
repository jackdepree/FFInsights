"""Left-early games: in his last eight played games, a game with under half his usual snap share is treated as a shortened game and dropped from his snap average."""

import statistics

import polars as pl

c = pl.col


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_early=c("shipped_targets").fill_null(0.0) * adj,
        c_early=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played") & c("snap_share").is_not_null()).sort("gw")
    rows = p.group_by("gsis_id", maintain_order=True).agg(v=c("snap_share").tail(8))
    est_ids, est_vals = [], []
    for gid, v in zip(rows["gsis_id"].to_list(), rows["v"].to_list()):
        vals = [x for x in v if x is not None]
        if len(vals) < 3:
            continue
        med = statistics.median(vals)
        kept = [x for x in vals if x >= 0.5 * med]
        if not kept:
            continue
        est_ids.append(gid)
        est_vals.append(sum(kept) / len(kept))
    est = pl.DataFrame({"gsis_id": est_ids, "est": est_vals}, schema={"gsis_id": pl.String, "est": pl.Float64})
    r = now.join(est, on="gsis_id", how="left", maintain_order="left")
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    r = r.with_columns(ratio=(c("est") / sh).fill_null(1.0).clip(0.5, 1.5))
    return _out(r)
