"""D8, I583: does an absence cost the gap to the backup, rather than the starter's value? (D8_bets.md).

Run from pcf/:  python projects/retro/batches/d8_i583.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.experts.voe import values as V  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402

c = pl.col
SLOTS = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "DL": 4, "LB": 3, "DB": 5}
OFF = ("QB", "RB", "WR", "TE")
JOBS = {"QB": ["qb"], "RB": ["back", "receiver"], "WR": ["receiver"], "TE": ["receiver"], "DL": ["rush", "cover", "run_d"], "LB": ["rush", "cover", "run_d"], "DB": ["rush", "cover", "run_d"]}
CHANCE = {"qb": "passer_player_id", "back": "rusher_player_id", "receiver": "receiver_player_id"}
out = C.Out("d8_i583")


def values(p: pl.DataFrame, on_field: pl.DataFrame) -> pl.DataFrame:
    """gsis_id, season (the season the value is used in), job, v: expected points a chance, the
    shipped forms (offense pooled over three seasons; defense over the position group), signed so
    more is better for the player's side."""
    on = V.on_with_plays(p, on_field)
    info = V.player_info(on)
    off = V.job_tables(p, on, info, near=False, by_group=False)
    de = V.job_tables(p, on, info, near=False, by_group=True)
    pts = V.points_per_unit(p)
    frames = []
    for j in ("qb", "back", "receiver"):
        frames.append(V.value(off[j], V.K[j], pooled=True).select("gsis_id", season=c("season") + 1, job=pl.lit(j), v="v"))
    for j in ("rush", "cover", "run_d"):
        v = V.value(de[j], V.K[j]).select("gsis_id", season=c("season") + 1, v="v")
        use = pts[j].with_columns(c("season").cast(v["season"].dtype))
        out(f"  points a {j} event (the offense's EPA), 2020's: {use.filter(c('season') == 2020)['pts'][0]:+.2f}")
        frames.append(v.join(use, on="season").select("gsis_id", "season", job=pl.lit(j), v=-c("v") * c("pts")))
    return pl.concat(frames)


def team_games(p: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    """game_id, team: each side's EPA over expected a play and the margin, against the opponent's
    other games (positive = better)."""
    o = p.group_by("game_id", "season", team=c("posteam")).agg(off=c("resid").mean())
    d = p.group_by("game_id", "season", team=c("defteam")).agg(allow=c("resid").mean())
    m = C.margins()
    mg = pl.concat([m.select("game_id", team="home_team", margin=c("result").cast(pl.Float64)), m.select("game_id", team="away_team", margin=-c("result").cast(pl.Float64))])
    t = sched.select("game_id", "team", "opponent", "season").join(o.drop("season"), on=["game_id", "team"]).join(d.drop("season"), on=["game_id", "team"]).join(mg, on=["game_id", "team"])
    # the opponent's mean over its other games
    for col in ("off", "allow", "margin"):
        t = t.with_columns(((c(col).sum().over("team", "season") - c(col)) / (pl.len().over("team", "season") - 1)).alias(f"{col}_other"))
    opp = t.select("game_id", opponent="team", o_off="off_other", o_allow="allow_other", o_margin="margin_other")
    t = t.join(opp, on=["game_id", "opponent"])
    return t.select("game_id", "team", "season", offense=c("off") - c("o_allow"), defense=c("o_off") - c("allow"), margin=c("margin") + c("o_margin"))


def main() -> None:
    sched, sn = C.schedule(), C.snaps()
    p, on_field = C.voe_plays()
    val = values(p, on_field)
    tg = team_games(p, sched)
    sn = sn.with_columns(snaps=pl.when(c("group").is_in(OFF)).then(c("offense_snaps")).otherwise(c("defense_snaps")).cast(pl.Float64)).filter(c("group").is_in(list(SLOTS)))
    played = sn.filter(c("snaps") >= 5)
    ps = played.group_by("gsis_id", "team", "season", "group").agg(tot=c("snaps").sum(), first=c("week").min(), last=c("week").max(), games=pl.len())
    ps = ps.filter(c("games") >= 4).sort("team", "season", "group", "gsis_id").with_columns(rank=c("tot").rank("ordinal", descending=True).over("team", "season", "group"))
    starters = ps.filter((c("rank") <= c("group").replace_strict(SLOTS, return_dtype=pl.Int64)) & (c("season") >= 2017))
    games = starters.join(sched.select("game_id", "team", "season", "week"), on=["team", "season"]).filter((c("week") >= c("first")) & (c("week") <= c("last")))
    games = games.join(played.select("gsis_id", "game_id", "team", "snaps"), on=["gsis_id", "game_id", "team"], how="left")
    missed = games.filter(c("snaps").is_null())
    out(f"starters {starters.height:,} player-seasons; whole games missed {missed.height:,}")

    # usual level: the team's games he played that season
    usual = games.filter(c("snaps").is_not_null()).join(tg.drop("season"), on=["game_id", "team"]).group_by("gsis_id", "team", "season").agg(u_offense=c("offense").mean(), u_defense=c("defense").mean(), u_margin=c("margin").mean())
    ab = missed.join(tg.drop("season"), on=["game_id", "team"]).join(usual, on=["gsis_id", "team", "season"])
    side = pl.when(c("group").is_in(OFF))
    ab = ab.with_columns(cost=side.then(c("u_offense") - c("offense")).otherwise(c("u_defense") - c("defense")), cost_margin=c("u_margin") - c("margin"))

    # the starter's share of plays, per job, in the games he played
    base = games.filter(c("snaps").is_not_null()).select("gsis_id", "team", "season", "game_id", "snaps")
    plays_off = p.group_by("game_id", team=c("posteam")).agg(n_off=pl.len())
    plays_def = p.group_by("game_id", team=c("defteam")).agg(n_def=pl.len())
    b = base.join(plays_off, on=["game_id", "team"]).join(plays_def, on=["game_id", "team"])
    shares = []
    for job, col in CHANCE.items():
        ch = p.drop_nulls(col).group_by("game_id", gsis_id=c(col)).agg(ch=pl.len())
        s = b.join(ch, on=["game_id", "gsis_id"], how="left").group_by("gsis_id", "team", "season").agg(share=c("ch").fill_null(0).sum() / c("n_off").sum())
        shares.append(s.with_columns(job=pl.lit(job)))
    pass_frac = float(p["pass"].mean())
    snap = b.group_by("gsis_id", "team", "season").agg(s=c("snaps").sum() / c("n_def").sum())
    for job, frac in (("rush", pass_frac), ("cover", pass_frac), ("run_d", 1 - pass_frac)):
        shares.append(snap.select("gsis_id", "team", "season", share=c("s").clip(upper_bound=1.0) * frac, job=pl.lit(job)))
    shares = pl.concat(shares, how="diagonal_relaxed")

    # the backup: the group's non-starter with the most snaps for the team before this game
    ab = ab.with_row_index("a")
    non = sn.filter(c("snaps") > 0).join(starters.select("gsis_id", "team", "season"), on=["gsis_id", "team", "season"], how="anti")
    cand = ab.select("a", "team", "season", "group", "week").join(non.select("gsis_id", "team", "season", "group", w0="week", n="snaps"), on=["team", "season", "group"]).filter(c("w0") < c("week"))
    backup = cand.group_by("a", "gsis_id").agg(n=c("n").sum()).sort(["a", "n", "gsis_id"], descending=[False, True, False]).unique("a", keep="first", maintain_order=True).select("a", backup="gsis_id")
    # the sensitivity: who actually took the snaps (retrospective)
    act = ab.select("a", "game_id", "team", "season", "group").join(non.select("gsis_id", "game_id", "team", "group", n="snaps"), on=["game_id", "team", "group"]).sort(["a", "n", "gsis_id"], descending=[False, True, False]).unique("a", keep="first", maintain_order=True).select("a", actual="gsis_id")
    ab = ab.join(backup, on="a", how="left").join(act, on="a", how="left")
    out(f"absences with a backup knowable before kickoff: {ab['backup'].drop_nulls().len():,} of {ab.height:,}")

    long = ab.select("a", "gsis_id", "team", "season", "group", "backup", "actual").with_columns(job=c("group").replace_strict(JOBS, return_dtype=pl.List(pl.String))).explode("job")
    long = long.join(shares, on=["gsis_id", "team", "season", "job"], how="left").with_columns(c("share").fill_null(0.0))
    long = long.join(val.rename({"v": "vs"}), on=["gsis_id", "season", "job"], how="left")
    info = V.player_info(V.on_with_plays(p, on_field)).sort("gsis_id", "season").select("gsis_id", season=c("season") + 1, group="group")
    q25 = val.join(info, on=["gsis_id", "season"]).group_by("season", "group", "job").agg(q=c("v").quantile(0.25))
    long = long.join(q25, on=["season", "group", "job"], how="left")
    for who in ("backup", "actual"):
        long = long.join(val.rename({"gsis_id": who, "v": f"v_{who}"}), on=[who, "season", "job"], how="left")
    agg = long.group_by("a").agg(
        known=c("vs").is_not_null().any(),
        value=(c("share") * c("vs").fill_null(0.0)).sum(),
        gap=(c("share") * (c("vs").fill_null(0.0) - c("v_backup").fill_null(c("q")))).sum(),
        gap0=(c("share") * (c("vs").fill_null(0.0) - c("v_backup").fill_null(0.0))).sum(),
        gap_actual=(c("share") * (c("vs").fill_null(0.0) - c("v_actual").fill_null(c("q")))).sum(),
        backup_known=c("v_backup").is_not_null().any(),
    )
    d = ab.join(agg, on="a").filter(c("known") & c("backup").is_not_null() & c("cost").is_not_null()).drop_nulls(["gap", "gap_actual"]).sort("a")
    d = d.with_columns(ts=c("team") + c("season").cast(pl.Utf8))
    out(f"scored: {d.height:,} absences (starter has a value from last season); backup has one in {d['backup_known'].mean():.0%}")
    out(f"mean cost, EPA a play: {d['cost'].mean():+.4f}; in margin points {d['cost_margin'].mean():+.2f}")

    def line(label: str, z: pl.DataFrame, y: str, gap: str = "gap") -> tuple[float, float]:
        x, v, g, k = z[y].to_numpy(), z["value"].to_numpy(), z[gap].to_numpy(), z["ts"].to_numpy()
        rv, vlo, vhi = C.boot_r(v, x, k, 2000)
        rg, glo, ghi = C.boot_r(g, x, k, 2000)
        diff, lo, hi = C.boot_r(g, x, k, 2000, other=v)
        out(f"  {label:26s} n {z.height:5d}: value r {rv:+.3f} ({vlo:+.3f} to {vhi:+.3f}); gap r {rg:+.3f} ({glo:+.3f} to {ghi:+.3f}); gap - value {diff:+.3f} ({lo:+.3f} to {hi:+.3f})")
        return diff, lo

    out("\n== the side's EPA (the pass rule is the first row)")
    diff, lo = line("all", d, "cost")
    out(f"  pass rule (gap's r above value's, interval above 0): {'PASS' if diff > 0 and lo > 0 else 'fail'}")
    for g in SLOTS:
        line(g, d.filter(c("group") == g), "cost")
    line("backup with a value only", d.filter(c("backup_known")), "cost")
    line("backup filled with 0", d, "cost", "gap0")
    line("who actually took over", d, "cost", "gap_actual")
    out("\n== by season (the side's EPA)")
    by = {}
    for s in sorted(d["season"].unique().to_list()):
        z = d.filter(c("season") == s)
        by[s] = float(np.corrcoef(z["gap"], z["cost"])[0, 1] - np.corrcoef(z["value"], z["cost"])[0, 1])
        line(str(s), z, "cost")
    out.season("I583 r(gap) - r(value)", by)
    out("\n== second outcome: the game's margin")
    line("all", d, "cost_margin")
    line("QB", d.filter(c("group") == "QB"), "cost_margin")
    out("\n== the sizes: cost per standard deviation of each (least squares, EPA a play)")
    for name in ("value", "gap"):
        x = d[name].to_numpy()
        b = np.polyfit((x - x.mean()) / x.std(), d["cost"].to_numpy(), 1)[0]
        out(f"  {name}: {b:+.4f}")
    out(f"  r of value with gap: {np.corrcoef(d['value'], d['gap'])[0, 1]:+.3f}")
    out.save()


main()
