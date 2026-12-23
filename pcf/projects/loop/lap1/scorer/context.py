"""Who is out, who throws, and which defenders are missing: columns for `now`, all known a day before kickoff.

Built from the injury report as it stood a day before kickoff (`injuries()` in build_data: a later
`known_at` is dropped), the depth chart when its `known_at` is that early, and each team's own previous
games. No result of the game itself is used. A 'last 8' is the TEAM's previous 8 games (a game the
player missed counts as zero), so a player who has been out for weeks fades to 0 after 8 games.
"""

from __future__ import annotations

import polars as pl

c = pl.col
OUT = ["Out", "Doubtful"]
DEF_GROUPS = {"dl": ("position", ["DL"]), "lb": ("position", ["LB"]), "cb": ("depth_chart_position", ["CB"]), "s": ("depth_chart_position", ["S", "SS", "FS", "SAF"])}


def _prior8(df: pl.DataFrame, vals: list[str]) -> pl.DataFrame:
    """For each (team, gsis_id, team-game index k): the sum of `vals` over that team's games k-8..k-1."""
    parts = [df.with_columns(k=c("k") + d) for d in range(1, 9)]
    return pl.concat(parts).group_by("team", "gsis_id", "k").agg([c(v).sum() for v in vals])


def build(data, upto: int, stack, hist: pl.DataFrame, inj: pl.DataFrame, seasons) -> dict[str, pl.DataFrame]:
    """Returns {'off': by (team, game_id) and gsis_id-free, 'self': by (gsis_id, game_id), 'qb': ..., 'def': ...}."""
    sch = stack(data, "team_game/schedule", seasons).select("game_id", "team", "opponent", "week", "season", "kickoff")
    sch = sch.with_columns(gw=c("season") * 100 + c("week")).filter(c("gw") <= upto).sort("team", "gw", "game_id")
    sch = sch.with_columns(k=pl.int_range(pl.len()).over("team"))
    kk = sch.select("team", "game_id", "k")
    ro = stack(data, "player_game/roster", seasons).select("gsis_id", "game_id", "team", "position", "depth_chart_position")
    out = inj.filter(c("report_status").is_in(OUT)).select("gsis_id", "game_id")
    # ---- teammates listed Out or Doubtful: their share of the team's last-8 targets and carries
    p = hist.select("team", "gsis_id", "game_id", "pos", "targets", "carries", "attempts").join(kk, on=["team", "game_id"])
    s8 = _prior8(p, ["targets", "carries"])
    tot = s8.group_by("team", "k").agg(tt=c("targets").sum(), tc=c("carries").sum())
    outs = (
        ro.join(out, on=["gsis_id", "game_id"]).join(kk, on=["team", "game_id"])
        .join(p.select("team", "gsis_id", "k", "pos").unique(["team", "gsis_id", "k"]), on=["team", "gsis_id", "k"], how="left")
        .join(s8, on=["team", "gsis_id", "k"], how="left").join(tot, on=["team", "k"], how="left")
        .with_columns(pos=c("pos").fill_null(c("position")), st=(c("targets") / c("tt")).fill_null(0.0), sc=(c("carries") / c("tc")).fill_null(0.0))
    )  # fmt: skip
    agg = [c("st").sum().alias("out_tgt_share"), c("sc").sum().alias("out_car_share")]
    for q in ("WR", "TE", "RB"):
        agg += [c("st").filter(c("pos") == q).sum().alias(f"out_tgt_{q.lower()}"), c("sc").filter(c("pos") == q).sum().alias(f"out_car_{q.lower()}")]
    team_out = outs.group_by("team", "game_id").agg(agg)
    own = outs.select("gsis_id", "game_id", own_st="st", own_sc="sc", own_pos="pos")  # his own share, taken back out when he is himself listed
    # ---- the expected starting QB
    qs = ro.filter(c("position") == "QB").select("gsis_id", "game_id", "team")
    a8 = _prior8(p.filter(c("attempts") > 0).select("team", "gsis_id", "k", "attempts"), ["attempts"])
    top8 = a8.sort("attempts", descending=True, maintain_order=True).group_by("team", "k").agg(top8=c("gsis_id").first())
    lastg = (p.filter(c("attempts") > 0).sort("attempts", descending=True).group_by("team", "k").agg(lg=c("gsis_id").first())
             .with_columns(k=c("k") + 1))  # the game k's top passer is the "last game" of game k+1
    dp = stack(data, "player_game/depth", seasons).filter(c("depth_position") == "QB").select("gsis_id", "game_id", "depth", "known_at")
    dp = dp.join(qs, on=["gsis_id", "game_id"]).join(sch.select("game_id", "team", "kickoff"), on=["game_id", "team"])
    dp = dp.with_columns(early=c("known_at") <= c("kickoff") - pl.duration(days=1)).join(out.with_columns(isout=pl.lit(True)), on=["gsis_id", "game_id"], how="left")
    dp = dp.filter(c("early") & c("isout").is_null()).sort("depth").group_by("team", "game_id").agg(qb_depth=c("gsis_id").first())
    cand = a8.join(kk, on=["team", "k"]).join(out.with_columns(isout=pl.lit(True)), on=["game_id", "gsis_id"], how="left").filter(c("isout").is_null())
    # fallback: last game's top passer if he is not out, else the not-out passer with most attempts over the last 8
    cand = cand.join(lastg, on=["team", "k"], how="left").with_columns(islast=(c("gsis_id") == c("lg")).fill_null(False))
    fb = cand.sort(["islast", "attempts"], descending=[True, True], maintain_order=True).group_by("team", "game_id").agg(qb_fb_id=c("gsis_id").first())
    qb = (
        kk.join(top8, on=["team", "k"], how="left").join(lastg, on=["team", "k"], how="left").join(dp, on=["team", "game_id"], how="left").join(fb, on=["team", "game_id"], how="left")
        .with_columns(qb_exp_id=c("qb_depth").fill_null(c("qb_fb_id")), qb_exp_src=pl.when(c("qb_depth").is_not_null()).then(pl.lit("depth")).when(c("qb_fb_id").is_not_null()).then(pl.lit("fallback")))
        .with_columns(qb_diff_last=(c("qb_exp_id") != c("lg")).cast(pl.Int8), qb_diff_r8=(c("qb_exp_id") != c("top8")).cast(pl.Int8))
        .with_columns(qb_diff_last=pl.when(c("qb_exp_id").is_null() | c("lg").is_null()).then(None).otherwise(c("qb_diff_last")),
                      qb_diff_r8=pl.when(c("qb_exp_id").is_null() | c("top8").is_null()).then(None).otherwise(c("qb_diff_r8")))
        .select("team", "game_id", "qb_exp_id", "qb_exp_src", "qb_fb_id", "qb_diff_last", "qb_diff_r8")
    )  # fmt: skip
    # ---- the opponent's defenders listed Out or Doubtful, weighted by their last-8 defensive snap share
    sn = stack(data, "player_game/snaps", seasons).select("gsis_id", "game_id", "defense_pct")
    dpl = ro.join(sn, on=["gsis_id", "game_id"], how="inner").filter(c("defense_pct") > 0).join(kk, on=["team", "game_id"]).select("team", "gsis_id", "k", "game_id", sh=c("defense_pct"))
    d8 = _prior8(dpl.select("team", "gsis_id", "k", "sh"), ["sh"]).with_columns(w=c("sh") / pl.min_horizontal(c("k"), pl.lit(8)).clip(lower_bound=1))  # mean over the team's prior games (at most 8)
    do = ro.join(out, on=["gsis_id", "game_id"]).join(kk, on=["team", "game_id"]).join(d8, on=["team", "gsis_id", "k"], how="left").with_columns(w=c("w").fill_null(0.0))
    dagg = [c("w").filter(pl.col(col).is_in(vals)).sum().alias(f"opp_out_{g}") for g, (col, vals) in DEF_GROUPS.items()]
    dfn = do.group_by("team", "game_id").agg(dagg)
    # a defense with nobody out still has a row of zeros
    dfn = kk.join(dfn, on=["team", "game_id"], how="left").with_columns([c(f"opp_out_{g}").fill_null(0.0) for g in DEF_GROUPS]).drop("k")
    return {"team_out": team_out, "own": own, "qb": qb, "def": dfn}


def attach(lines: pl.DataFrame, parts: dict[str, pl.DataFrame], after: pl.DataFrame) -> pl.DataFrame:
    """Joins the context onto the lines. `after` is the per-player state after each played game (for the QB's last 8)."""
    t = parts["team_out"]
    cols = [x for x in t.columns if x.startswith("out_")]
    ln = lines.join(t, on=["team", "game_id"], how="left").join(parts["own"], on=["gsis_id", "game_id"], how="left")
    sub = {"out_tgt_share": "own_st", "out_car_share": "own_sc"}
    fix = []
    for x in cols:
        base = (c(x).fill_null(0.0)).alias(x)
        own = None
        if x in sub:
            own = c(sub[x]).fill_null(0.0)
        elif x.startswith("out_tgt_"):
            own = pl.when(c("own_pos") == x[-2:].upper()).then(c("own_st")).otherwise(0.0).fill_null(0.0)
        elif x.startswith("out_car_"):
            own = pl.when(c("own_pos") == x[-2:].upper()).then(c("own_sc")).otherwise(0.0).fill_null(0.0)
        fix.append((base - own).clip(lower_bound=0.0).alias(x))
    ln = ln.with_columns(fix).drop("own_st", "own_sc", "own_pos")
    ln = ln.join(parts["qb"], on=["team", "game_id"], how="left")
    q = (
        ln.select("gsis_id", "game_id", "gw", qb=c("qb_exp_id")).filter(c("qb").is_not_null()).unique(["game_id", "qb"])
        .with_columns(gw_before=c("gw") - 1).sort("gw_before")
        .join_asof(after.select(qb="gsis_id", gw_after="gw_after", qb_exp_att_r8="attempts_r8", qb_exp_pyds_r8="passing_yards_r8", qb_exp_games="games_played").sort("gw_after"),
                  left_on="gw_before", right_on="gw_after", by="qb", strategy="backward")
        .select("game_id", "qb", "qb_exp_att_r8", "qb_exp_pyds_r8", "qb_exp_games")
    )  # fmt: skip
    ln = ln.join(q, left_on=["game_id", "qb_exp_id"], right_on=["game_id", "qb"], how="left")
    ln = ln.join(parts["def"].rename({"team": "opponent"}), on=["opponent", "game_id"], how="left")
    return ln
