"""Step 1 explanations: the shipped forecast times each candidate "chance he plays / usual share" (p_snap, p_active, snap_hat, usual snap share, last-game share, unconditional share), and times the injury report's flags alone."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    st, sc = c("shipped_targets"), c("shipped_carries")
    rep, pra = c("report_status"), c("practice_status").fill_null("")
    flags = {
        "rq": (rep == "Questionable"),
        "rd": rep.is_in(["Doubtful", "Out"]),
        "pl": pra.str.starts_with("Limited"),
        "pn": pra.str.starts_with("Did Not"),
    }
    mult = {
        "snap": c("p_snap").fill_null(0.5),
        "act": c("p_active").fill_null(0.5),
        "hat": c("snap_hat").fill_null(c("snap_r8")).fill_null(0.5),
        "usual": c("snap_r8").fill_null(0.5),
        "last": c("snap_last").fill_null(c("snap_r8")).fill_null(0.5),
        "shr": c("share_hat").fill_null(0.5),
    }
    cols = {}
    for k, m in mult.items():
        cols[f"t_pd_{k}"] = st * m
        cols[f"c_pd_{k}"] = sc * m
    for k, f in flags.items():
        cols[f"t_rep_{k}"] = st * f.cast(pl.Float64)
        cols[f"c_rep_{k}"] = sc * f.cast(pl.Float64)
    return now.select("gsis_id", "game_id", **cols)
