"""Version 3 (step 5), written before its score. The carry split (his last-eight carry share times his chance of a snap, over the team-game's sum, times the team's carries) is the base's biggest piece; targets have no twin. This is the same for targets: his last-eight target share times his chance of a snap, over the sum, times the team's forecast targets."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(ta=c("t_sh_r8").fill_null(0.0) * p).with_columns(ta_all=c("ta").sum().over(["team", "game_id"]))
    return r.select(
        "gsis_id", "game_id", t_act=c("ta") / c("ta_all").clip(1e-9) * c("team_targets_fc")
    )
