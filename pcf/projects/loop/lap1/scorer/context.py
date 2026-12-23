"""Who is out, who throws, and which defenders are missing: columns for `now`, all known a day before kickoff.

Built from the injury report as it stood a day before kickoff (`injuries()` in build_data: a later
`known_at` is dropped), and each team's own previous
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

    def shares(statuses: list[str], pre: str):
        o = inj.filter(c("report_status").is_in(statuses)).select("gsis_id", "game_id")
        x = (
            ro.join(o, on=["gsis_id", "game_id"]).join(kk, on=["team", "game_id"])
            .join(p.select("team", "gsis_id", "k", "pos").unique(["team", "gsis_id", "k"]), on=["team", "gsis_id", "k"], how="left")
            .join(s8, on=["team", "gsis_id", "k"], how="left").join(tot, on=["team", "k"], how="left")
            .with_columns(pos=c("pos").fill_null(c("position")), st=(c("targets") / c("tt")).fill_null(0.0), sc=(c("carries") / c("tc")).fill_null(0.0))
        )  # fmt: skip
        agg = [c("st").sum().alias(f"{pre}_tgt_share"), c("sc").sum().alias(f"{pre}_car_share")]
        for q in ("WR", "TE", "RB"):
            agg += [c("st").filter(c("pos") == q).sum().alias(f"{pre}_tgt_{q.lower()}"), c("sc").filter(c("pos") == q).sum().alias(f"{pre}_car_{q.lower()}")]
        return x.group_by("team", "game_id").agg(agg), x.select("gsis_id", "game_id", **{f"{pre}_own_st": "st", f"{pre}_own_sc": "sc", f"{pre}_own_pos": "pos"})

    team_out, own = shares(OUT, "out")
    team_q, own_q = shares(["Questionable"], "q")
    team_out = team_out.join(team_q, on=["team", "game_id"], how="full", coalesce=True)
    own = own.join(own_q, on=["gsis_id", "game_id"], how="full", coalesce=True)
    # ---- target-share rank among teammates who are not out, and whether the team's top target man is out
    outset = out.with_columns(isout=pl.lit(True))
    st8 = s8.join(tot, on=["team", "k"]).with_columns(sh=c("targets") / c("tt")).filter(c("tt") > 0).select("team", "gsis_id", "k", "sh")
    gk = kk.select("team", "game_id", "k")
    st8g = st8.join(gk, on=["team", "k"]).join(outset, on=["gsis_id", "game_id"], how="left")
    topman = st8g.sort(["sh", "gsis_id"], descending=[True, False]).group_by("team", "game_id").agg(top_tgt_out=c("isout").first().is_not_null().cast(pl.Int8))
    rankcand = st8g.filter(c("isout").is_null()).select("team", "game_id", cand="gsis_id", csh="sh")
    # ---- the expected starting QB
    qs = ro.filter(c("position") == "QB").select("gsis_id", "game_id", "team")
    a8 = _prior8(p.filter(c("attempts") > 0).select("team", "gsis_id", "k", "attempts"), ["attempts"])
    top8 = a8.sort(["attempts", "gsis_id"], descending=[True, False]).group_by("team", "k").agg(top8=c("gsis_id").first())
    lastg = (p.filter(c("attempts") > 0).sort(["attempts", "gsis_id"], descending=[True, False]).group_by("team", "k").agg(lg=c("gsis_id").first())
             .with_columns(k=c("k") + 1))  # the game k's top passer is the "last game" of game k+1
    cand = a8.join(kk, on=["team", "k"]).join(out.with_columns(isout=pl.lit(True)), on=["game_id", "gsis_id"], how="left").filter(c("isout").is_null())
    # fallback: last game's top passer if he is not out, else the not-out passer with most attempts over the last 8
    cand = cand.join(lastg, on=["team", "k"], how="left").with_columns(islast=(c("gsis_id") == c("lg")).fill_null(False))
    fb = cand.sort(["islast", "attempts", "gsis_id"], descending=[True, True, False]).group_by("team", "game_id").agg(qb_fb_id=c("gsis_id").first())
    qb = (
        kk.join(top8, on=["team", "k"], how="left").join(lastg, on=["team", "k"], how="left").join(fb, on=["team", "game_id"], how="left")
        .select("team", "game_id", "qb_fb_id", qb_lastgame="lg", qb_top8="top8")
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
    # ---- what the opponent allowed per game to his position (the line's own stat), over its previous 8 and 3 games
    pos_stats = ["passing_yards", "rushing_yards", "receiving_yards", "receptions"]
    off = hist.group_by("team", "game_id", "pos").agg([c(x).sum() for x in pos_stats]).unpivot(index=["team", "game_id", "pos"], on=pos_stats, variable_name="stat", value_name="val")
    dgame = sch.select("team", "game_id", "opponent", "k").join(pl.DataFrame({"pos": ["QB", "RB", "WR", "TE"]}), how="cross").join(pl.DataFrame({"stat": pos_stats}), how="cross")
    dgame = dgame.join(off.rename({"team": "opponent"}), on=["opponent", "game_id", "pos", "stat"], how="left").with_columns(val=c("val").fill_null(0.0)).sort("team", "pos", "stat", "k")
    opp_pos = dgame.with_columns(
        opp_allowed_pos_r8=c("val").shift(1).rolling_mean(8, min_samples=3).over("team", "pos", "stat"),
        opp_allowed_pos_r3=c("val").shift(1).rolling_mean(3, min_samples=2).over("team", "pos", "stat"),
    ).select(opponent="team", game_id="game_id", pos="pos", stat="stat", opp_allowed_pos_r8="opp_allowed_pos_r8", opp_allowed_pos_r3="opp_allowed_pos_r3")  # fmt: skip
    return {"opp_pos": opp_pos, "team_out": team_out, "own": own, "qb": qb, "def": dfn, "topman": topman, "rankcand": rankcand, "st8": st8.join(gk, on=["team", "k"]).select("team", "game_id", "gsis_id", "sh")}


def attach(lines: pl.DataFrame, parts: dict[str, pl.DataFrame], after: pl.DataFrame) -> pl.DataFrame:
    """Joins the context onto the lines. `after` is the per-player state after each played game (for the QB's last 8)."""
    t = parts["team_out"]
    cols = [x for x in t.columns if x.startswith(("out_", "q_"))]
    ln = lines.join(t, on=["team", "game_id"], how="left").join(parts["own"], on=["gsis_id", "game_id"], how="left")
    fix = []
    for x in cols:
        pre, kind = x.split("_", 1)
        base = c(x).fill_null(0.0)
        if kind == "tgt_share":
            own = c(f"{pre}_own_st")
        elif kind == "car_share":
            own = c(f"{pre}_own_sc")
        elif kind.startswith("tgt_"):
            own = pl.when(c(f"{pre}_own_pos") == kind[-2:].upper()).then(c(f"{pre}_own_st")).otherwise(0.0)
        else:
            own = pl.when(c(f"{pre}_own_pos") == kind[-2:].upper()).then(c(f"{pre}_own_sc")).otherwise(0.0)
        fix.append((base - own.fill_null(0.0)).clip(lower_bound=0.0).alias(x))
    ln = ln.with_columns(fix).drop([f"{p}_own_{y}" for p in ("out", "q") for y in ("st", "sc", "pos")])
    # target-share rank on his team over its last 8 games among teammates not Out/Doubtful (himself counted); 1 = most
    mine = parts["st8"].rename({"gsis_id": "gsis_id", "sh": "my_sh"})
    rk = (ln.select("team", "game_id", "gsis_id").unique().join(mine, on=["team", "game_id", "gsis_id"], how="left").with_columns(my_sh=c("my_sh").fill_null(0.0))
          .join(parts["rankcand"], on=["team", "game_id"], how="left")
          .group_by("team", "game_id", "gsis_id", "my_sh").agg(n_above=(c("cand").is_not_null() & (c("cand") != c("gsis_id")) & (c("csh") > c("my_sh"))).sum())
          .select("team", "game_id", "gsis_id", tgt_rank_in=c("n_above") + 1, tgt_share_r8=c("my_sh")))
    ln = ln.join(rk, on=["team", "game_id", "gsis_id"], how="left").join(parts["topman"], on=["team", "game_id"], how="left")
    # the expected QB: the one holding the team's passing-yards line for the game (known at the close, not earlier), else the fallback
    pl_qb = (lines.filter(c("stat") == "passing_yards").sort("close", descending=True, nulls_last=True)
             .group_by("team", "game_id", maintain_order=True).agg(qb_line_id=c("gsis_id").first()))
    ln = ln.join(parts["qb"], on=["team", "game_id"], how="left").join(pl_qb, on=["team", "game_id"], how="left")
    ln = ln.with_columns(qb_exp_id=c("qb_line_id").fill_null(c("qb_fb_id")),
                         qb_exp_src=pl.when(c("qb_line_id").is_not_null()).then(pl.lit("line")).when(c("qb_fb_id").is_not_null()).then(pl.lit("fallback")))
    ln = ln.with_columns(qb_diff_last=pl.when(c("qb_exp_id").is_null() | c("qb_lastgame").is_null()).then(None).otherwise((c("qb_exp_id") != c("qb_lastgame")).cast(pl.Int8)),
                         qb_diff_r8=pl.when(c("qb_exp_id").is_null() | c("qb_top8").is_null()).then(None).otherwise((c("qb_exp_id") != c("qb_top8")).cast(pl.Int8))).drop("qb_line_id", "qb_lastgame", "qb_top8")
    q = (
        ln.select("gsis_id", "game_id", "gw", qb=c("qb_exp_id")).filter(c("qb").is_not_null()).unique(["game_id", "qb"])
        .with_columns(gw_before=c("gw") - 1).sort("gw_before")
        .join_asof(after.select(qb="gsis_id", gw_after="gw_after", qb_exp_att_r8="attempts_r8", qb_exp_pyds_r8="passing_yards_r8", qb_exp_games="games_played").sort("gw_after"),
                  left_on="gw_before", right_on="gw_after", by="qb", strategy="backward")
        .select("game_id", "qb", "qb_exp_att_r8", "qb_exp_pyds_r8", "qb_exp_games")
    )  # fmt: skip
    ln = ln.join(q, left_on=["game_id", "qb_exp_id"], right_on=["game_id", "qb"], how="left")
    ln = ln.join(parts["def"].rename({"team": "opponent"}), on=["opponent", "game_id"], how="left")
    ln = ln.join(parts["opp_pos"], on=["opponent", "game_id", "pos", "stat"], how="left")
    # games he has played for THIS team before this one, and whether he is new to it this season (no earlier-season game for it)
    tg = after.select("gsis_id", team="team_after", gw_after="gw_after", tg="team_games").sort("gw_after")
    def tenure(col: str, cut):
        return (ln.select("gsis_id", "game_id", "team", "gw").unique().with_columns(gw_before=cut).sort("gw_before")
                .join_asof(tg, left_on="gw_before", right_on="gw_after", by=["gsis_id", "team"], strategy="backward")
                .select("gsis_id", "game_id", "team", **{col: c("tg").fill_null(0)}))
    t1 = tenure("team_games_before", c("gw") - 1)
    t2 = tenure("team_games_prior_seasons", (c("gw") // 100) * 100)
    ln = ln.join(t1, on=["gsis_id", "game_id", "team"], how="left").join(t2, on=["gsis_id", "game_id", "team"], how="left")
    ln = ln.with_columns(joined_this_season=(c("team_games_prior_seasons") == 0).cast(pl.Int8)).drop("team_games_prior_seasons")
    return ln
