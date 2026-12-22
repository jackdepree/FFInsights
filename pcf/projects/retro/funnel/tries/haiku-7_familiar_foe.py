"""Familiar foe: a player's target and carry share against this opponent in past meetings, against his own share, weighted by how many meetings."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        st=c("targets") / c("team_targets").clip(1),
        sk=c("carries") / c("team_carries").clip(1),
    )
    own = p.group_by("gsis_id").agg(ot=c("st").mean(), ok=c("sk").mean())
    vs = p.group_by("gsis_id", "opponent").agg(vt=c("st").mean(), vk=c("sk").mean(), n=c("st").count())
    vs = vs.join(own, on="gsis_id", how="left").with_columns(w=c("n") / (c("n") + 2))
    r = now.join(vs, on=["gsis_id", "opponent"], how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_fam=(c("vt") - c("ot")).fill_null(0) * c("w").fill_null(0) * c("team_targets_fc").fill_null(0),
        c_fam=(c("vk") - c("ok")).fill_null(0) * c("w").fill_null(0) * c("team_carries_fc").fill_null(0),
    )
