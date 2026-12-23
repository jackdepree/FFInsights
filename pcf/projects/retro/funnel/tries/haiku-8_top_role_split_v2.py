"""Who is out matters (v2): each player's target share when the team's top target-earner (last-8 share) was out, and when another mate was out (both = not played, one definition in every season), each shrunk to his own average; times the expected absences of each kind now."""

import polars as pl

c = pl.col
ROOM = ("team", "game_id")
K = 10.0


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    ins = past.with_columns(
        out=(~c("played")).cast(pl.Float64),
        tsr=c("t_sh_r8").fill_null(0.0),
    )
    ins = ins.with_columns(
        is_top=((c("tsr") == c("tsr").max().over(ROOM)) & (c("tsr") > 0)).cast(pl.Float64)
    ).with_columns(
        top_out=(c("out") * c("is_top")).sum().over(ROOM) - c("out") * c("is_top"),
        oth_out=(c("out") * (1 - c("is_top"))).sum().over(ROOM) - c("out") * (1 - c("is_top")),
    )
    p = ins.filter(c("played") & (c("team_targets") > 0)).with_columns(
        ts=c("targets") / c("team_targets").clip(1),
        ht=(c("top_out") > 0).cast(pl.Float64),
        ho=((c("oth_out") > 0) & (c("top_out") == 0)).cast(pl.Float64),
    )
    a = p.group_by("gsis_id").agg(
        n=pl.len(), nt=c("ht").sum(), st=(c("ts") * c("ht")).sum(),
        no=c("ho").sum(), so=(c("ts") * c("ho")).sum(), sa=c("ts").sum(),
    )
    n_t_not = (c("n") - c("nt")).clip(1.0)
    n_o_not = (c("n") - c("no")).clip(1.0)
    a = a.with_columns(
        b_top=pl.when(c("nt") >= 3).then(
            c("nt") / (c("nt") + K) * (c("st") / c("nt").clip(1.0) - (c("sa") - c("st")) / n_t_not)
        ).otherwise(0.0),
        b_oth=pl.when(c("no") >= 3).then(
            c("no") / (c("no") + K) * (c("so") / c("no").clip(1.0) - (c("sa") - c("so")) / n_o_not)
        ).otherwise(0.0),
    )
    nw = now.with_columns(xo=(1 - c("p_active").fill_null(1.0)).clip(0.0, 1.0))
    nw = nw.with_columns(
        is_top=((c("t_sh_r8").fill_null(0.0) == c("t_sh_r8").fill_null(0.0).max().over(ROOM))
                & (c("t_sh_r8").fill_null(0.0) > 0)).cast(pl.Float64)
    ).with_columns(
        top_e=(c("xo") * c("is_top")).sum().over(ROOM) - c("xo") * c("is_top"),
        oth_e=(c("xo") * (1 - c("is_top"))).sum().over(ROOM) - c("xo") * (1 - c("is_top")),
    )
    r = nw.join(a.select("gsis_id", "b_top", "b_oth"), on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_top_out=c("b_top").fill_null(0.0) * c("top_e") * c("team_targets_fc"),
        t_oth_out=c("b_oth").fill_null(0.0) * c("oth_e") * c("team_targets_fc"),
    )
