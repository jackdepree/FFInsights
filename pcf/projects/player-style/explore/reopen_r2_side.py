"""R2 side check (run after I708's rule): the mover's own rate beside roles-archetypes' table. Run from pcf/."""
# ruff: noqa: B023, SIM115, E402, E501, E702, I001
import sys
sys.path.insert(0, "projects/player-style/explore")
import reopen as R
import polars as pl
import numpy as np
from pcf.experts.player_style import target as T
c = pl.col
F = R.frames()
roles = T.roles_rows(F["rh"].filter(c("side") == "offense"))
s = F["s"].filter(c("group").is_in(R.PC))
R.out("== R2 side check (after the pass rule): the mover's own rate beside roles-archetypes' table (t0-t5, z0-z5) and the new team's rate")
for m, (num, den, first) in R.R2_MEASURES.items():
    a = s.filter((c("season") >= first) & (c(den) > 0)).with_columns(rate=c(num) / c(den))
    team = a.group_by("team", "season", "group").agg(t_rate=c(num).sum() / c(den).sum()).with_columns(t_c=c("t_rate") - c("t_rate").mean().over("season", "group"))
    pl_ = a.filter(c("targets") >= 30).with_columns(own=c("rate") - c("rate").mean().over("season", "group"))
    nx = pl_.select("gsis_id", season=c("season") - 1, y=c("own"), team_n=c("team"))
    p = pl_.select("gsis_id", "season", "team", "group", "own").join(nx, on=["gsis_id", "season"])
    p = p.join(team.select(team_n="team", season="season", group="group", tnew="t_c"), on=["team_n", "season", "group"], how="left")
    p = p.with_columns(moved=(c("team") != c("team_n")).fill_null(False), y_t=c("season") + 1, tnew=c("tnew").fill_null(0.0), mt=(c("team") != c("team_n")).fill_null(False).cast(pl.Float64))
    if m in {x for x, _ in R.CELLS}:
        sh = F["tshr"].filter(c("measure") == m).select("gsis_id", "season", "group", shr="shrunk_c")
        p = p.join(sh, on=["gsis_id", "season", "group"], how="left").with_columns(own=pl.coalesce("shr", "own")).drop("shr")
    p = p.join(roles.with_columns(c("season").cast(p["season"].dtype)), on=["gsis_id", "season"], how="inner").sort("group", "gsis_id", "season")
    def mk(cols):
        def f(grp):
            q = p.filter(c("group") == grp).with_columns(own_m=c("own") * c("mt"), t_m=c("tnew") * c("mt"))
            return q.select(cols).to_numpy()
        return f
    rc = ["tnew", "mt", "t_m", *T.TCOLS, *T.ZCOLS]
    pred = T.walk(p, {"roles": mk(rc), "both": mk([*rc, "own", "own_m"])}, R.TESTS)
    mv = pred.filter(c("moved"))
    g = T.gains(mv, "both", "roles")
    R.out(f"  {m}: held-out movers {mv.height}; roles + new team remove {g['share_base']:.1f}%; plus the mover's own rate {g['share_model']:.1f}%; gain {R.fmt(g)}")
    def run_copy(seed):
        rng = np.random.default_rng(seed)
        own = p["own"].to_numpy().copy()
        for idx in p.with_row_index().group_by("group", "season").agg(c("index"))["index"].to_list():
            i = np.array(idx); own[i] = own[i][rng.permutation(len(i))]
        q = p.with_columns(own=pl.Series(own))
        def mk2(cols):
            def f(grp):
                qq = q.filter(c("group") == grp).with_columns(own_m=c("own") * c("mt"), t_m=c("tnew") * c("mt"))
                return qq.select(cols).to_numpy()
            return f
        pr = T.walk(q, {"roles": mk2(rc), "both": mk2([*rc, "own", "own_m"])}, R.TESTS).filter(c("moved"))
        return T.gains(pr, "both", "roles", draws=10)["gain"]
    R.null(g["gain"], run_copy, f"  shuffled null ({m})")
open("projects/player-style/explore/reopen_r2_side.txt", "w", encoding="utf-8").write("\n".join(R.LINES) + "\n")
