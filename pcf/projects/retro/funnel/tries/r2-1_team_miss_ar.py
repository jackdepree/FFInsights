"""Team miss carried: a team's last game's miss on its own total, with a slope fit on past team-games, added to the team's total."""

import polars as pl

c = pl.col


def _team_games(past: pl.DataFrame) -> pl.DataFrame:
    tg = past.group_by("gw", "team", "game_id").agg(
        tt=c("team_targets").first(), tc=c("team_carries").first(),
        ft=c("team_targets_fc").first(), fc=c("team_carries_fc").first(),
    ).sort("team", "gw")
    return tg.with_columns(rt=c("tt") - c("ft"), rc=c("tc") - c("fc")).with_columns(
        pt=c("rt").shift(1).over("team"), pc=c("rc").shift(1).over("team"),
    )


def _slope(tg: pl.DataFrame, x: str, y: str) -> float:
    d = tg.drop_nulls([x, y])
    den = d.select((c(x) ** 2).sum()).item()
    if not den:
        return 0.0
    return float(min(max(d.select((c(x) * c(y)).sum()).item() / den, 0.0), 0.5))


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    tg = _team_games(past)
    kt, kc = _slope(tg, "pt", "rt"), _slope(tg, "pc", "rc")
    last = tg.with_columns(mx=c("gw").max().over("team")).filter(c("gw") == c("mx")).select("team", "rt", "rc")
    r = now.join(last, on="team", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_ar=c("t_sh_r8").fill_null(0) * (c("rt").fill_null(0) * kt),
        c_ar=c("c_sh_r8").fill_null(0) * (c("rc").fill_null(0) * kc),
    )
