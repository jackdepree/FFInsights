# ruff: noqa: E501, I001, B905
"""D13 Haiku, I927: the OLBs' rush share beside the front's stuff forecast. Design and pass rule: D13_haiku_bets.md."""

from __future__ import annotations

import numpy as np
import polars as pl

from d13h_common import B, COPIES, SEED, Out, c, f_ci, gain_ci, ols, raw, rd

O = Out("d13_haiku_i927")
K = 10  # pressures + targets of the league's share
BASE = ["d_st", "o_st", "prior_st"]


def term() -> pl.DataFrame:
    """Per defense-game: the previous game's OLBs' snap-weighted rush share (each from earlier games only)."""
    pos = rd(B + "interim/dline_play_build/def_player_games.parquet").with_columns(season=c("season").cast(pl.Int32), week=c("week").cast(pl.Int32))
    pos = pos.filter(c("season") >= 2018)
    pf = raw("pfr_week_def", range(2018, 2025)).select("game_id", pfr_id="pfr_player_id", p=c("def_pressures").cast(pl.Float64), t=c("def_targets").cast(pl.Float64))
    ids = pl.read_csv(B + "raw/nflverse/player_ids/db_playerids.csv", columns=["gsis_id", "pfr_id"], null_values="NA").drop_nulls().unique("pfr_id").unique("gsis_id")
    pf = pf.join(ids, on="pfr_id").group_by("gsis_id", "game_id").agg(p=c("p").sum(), t=c("t").sum())
    x = pos.select("gsis_id", "game_id", "season", "week", "team", "depth_chart_position", snaps=c("defense_snaps").fill_null(0)).join(pf, on=["gsis_id", "game_id"], how="left")
    x = x.with_columns(c("p", "t").fill_null(0.0)).sort("gsis_id", "season", "week")
    x = x.with_columns(cp=c("p").cum_sum().over("gsis_id") - c("p"), ct=c("t").cum_sum().over("gsis_id") - c("t"))
    # the league's share among OLBs, earlier seasons only (2018 uses 2018's)
    lg = x.filter(c("depth_chart_position") == "OLB").group_by("season").agg(p=c("p").sum(), t=c("t").sum()).sort("season")
    lg = lg.with_columns(lp=c("p").cum_sum() - c("p"), lt=c("t").cum_sum() - c("t")).with_columns(lm=pl.when(c("lp") + c("lt") > 0).then(c("lp") / (c("lp") + c("lt"))).otherwise(c("p") / (c("p") + c("t"))))
    x = x.join(lg.select("season", "lm"), on="season")
    x = x.with_columns(share=(c("cp") + K * c("lm")) / (c("cp") + c("ct") + K))
    olb = x.filter(c("depth_chart_position") == "OLB", c("snaps") > 0)
    tm = olb.group_by("team", "season", "week").agg(v=(c("share") * c("snaps")).sum() / c("snaps").sum())
    # the previous game of each team
    games = x.select("team", "season", "week", "game_id").unique().sort("team", "season", "week")
    games = games.join(tm, on=["team", "season", "week"], how="left").with_columns(prev=c("v").shift(1).over("team", "season"))
    return games.select(dft="team", game_id="game_id", season="season", v="prev")


def frame() -> pl.DataFrame:
    f = rd(B + "interim/dline_play_build/features.parquet").with_columns(season=c("season").cast(pl.Int32), week=c("week").cast(pl.Int32))
    f = f.filter(c("season") >= 2018, c("r") > 0).with_columns(y=c("stuffs") / c("r"))
    car = rd(B + "interim/dline_play_build/carriers.parquet", "game_id") if False else pl.scan_parquet(B + "interim/dline_play_build/carriers.parquet").filter(c("game_id") < "2025").collect()
    runs = pl.scan_parquet(B + "interim/dline_play_build/runs.parquet").filter(c("season") <= 2024).collect()
    yd = runs.join(car, on=["game_id", "play_id"]).group_by("game_id", dft="defteam").agg(ypc=c("yards_gained").mean())
    f = f.join(yd, on=["game_id", "dft"], how="left")
    t = term()
    f = f.join(t.select("dft", "game_id", "v"), on=["dft", "game_id"], how="left")
    f = f.drop_nulls(["v", *BASE, "y", "ypc"])
    return f.with_columns(z=(c("v") - c("v").mean().over("season")) / c("v").std().over("season")).sort("season", "week", "game_id", "dft")


def walk(f: pl.DataFrame, ycol: str, zcol: str, first: int = 2019):
    ea, eb, keys, seas, slopes = [], [], [], [], []
    for T in range(first, 2025):
        tr, te = f.filter(c("season") < T), f.filter(c("season") == T)
        X0 = lambda d: np.column_stack([np.ones(d.height), *[d[k].to_numpy() for k in BASE]])  # noqa: E731
        X1 = lambda d: np.column_stack([X0(d), d[zcol].to_numpy()])  # noqa: E731
        b0, b1 = ols(X0(tr), tr[ycol].to_numpy()), ols(X1(tr), tr[ycol].to_numpy())
        y = te[ycol].to_numpy()
        eb.append((y - X0(te) @ b0) ** 2)
        ea.append((y - X1(te) @ b1) ** 2)
        keys.append((te["season"] * 100 + te["week"]).to_numpy())
        seas.append(np.full(te.height, T))
        slopes.append(b1[-1])
    ea, eb, keys, seas = map(np.concatenate, (ea, eb, keys, seas))
    by = {int(s): float(1 - ea[seas == s].sum() / eb[seas == s].sum()) for s in np.unique(seas)}
    return gain_ci(ea, eb, keys), by, np.array(slopes)


def swap_teams(f: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Each defense takes another defense's term series of the same season (matched by game order)."""
    rng = np.random.default_rng(seed)
    f = f.sort("season", "dft", "week").with_columns(n=pl.int_range(pl.len()).over("season", "dft"))
    out = []
    for s in sorted(f["season"].unique().to_list()):
        q = f.filter(c("season") == s)
        teams = q["dft"].unique().sort().to_list()
        other = dict(zip(teams, rng.permutation(teams).tolist()))
        src = q.group_by("dft").agg(zs=c("z"))
        series = {r["dft"]: r["zs"] for r in src.to_dicts()}
        z = [series[other[d]][n % len(series[other[d]])] for d, n in zip(q["dft"].to_list(), q["n"].to_list())]
        out.append(q.with_columns(zp=pl.Series(z)))
    return pl.concat(out)


def main() -> None:
    f = frame()
    O(f"== I927: {f.height:,} defense-games 2018-2024 with the previous game's OLB term; mean stuff rate {f['y'].mean():.3f}, sd {f['y'].std():.3f}; term (rush share) mean {f['v'].mean():.3f}, sd {f['v'].std():.3f}")
    g, by, sl = walk(f, "y", "z")
    O(f"   test seasons 2019-2024: gain in squared error from adding the term {f_ci(g, 100, '%')}; slope per sd by fit season {', '.join(f'{v:+.4f}' for v in sl)}")
    O("   by season: " + ", ".join(f"{s} {100 * v:+.2f}" for s, v in by.items()))
    O.season("stuff_rate", by)
    g2, by2, sl2 = walk(f, "ypc", "z")
    O(f"   second outcome, yards a designed run allowed: gain {f_ci(g2, 100, '%')}; slope per sd (yards) {sl2[-1]:+.3f}")
    O.season("yards_per_run", by2)
    cps = []
    for k in range(COPIES):
        cps.append(walk(swap_teams(f, SEED + k), "y", "zp")[0][0])
    O(f"   19 copies (defenses swap term series within season): gain best {100 * max(cps):+.3f}%, mean {100 * np.mean(cps):+.3f}%")
    plant = -0.02
    fk = swap_teams(f, SEED + 77)
    gp, _, sp = walk(fk.with_columns(y=c("y") + plant * c("zp")), "y", "zp")
    g0, _, s0 = walk(fk, "y", "zp")
    O(f"   W37 (fake league, term swapped): planted {plant:+.3f} a sd: slope back {sp[-1]:+.4f} ({100 * sp[-1] / plant:.0f}%), gain {f_ci(gp, 100, '%')}; nothing planted: slope {s0[-1]:+.4f}, gain {f_ci(g0, 100, '%')}")
    ok = sp[-1] / plant >= 0.5 and g0[1] <= 0 <= g0[2] and gp[1] > 0
    O(f"        planted check passes: {ok}")
    O("== pass rule: gain >= 2% with interval above zero:", bool(g[0] >= 0.02 and g[1] > 0), "| beats best copy:", bool(g[0] > max(cps)), "| planted check:", ok)
    O.save()


if __name__ == "__main__":
    main()
