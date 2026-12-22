# ruff: noqa: E501, I001, B905
"""D13 Haiku, I924: pressures against a second charter (PFR vs the play-by-play's sacks and QB hits).
Design, fixed null and pass rule: D13_haiku_bets.md (committed first)."""

from __future__ import annotations

import numpy as np
import polars as pl

from d13h_common import B, COPIES, SEED, Out, c, raw, rd

O = Out("d13_haiku_i924")
SEASONS = range(2018, 2025)
FLOOR = 150
DL = ["DE", "DT", "NT", "DL"]


def per_game() -> pl.DataFrame:
    """One row per defender-game: dropbacks on the field, source B events, PFR pressures (source A)."""
    out = []
    for s in SEASONS:
        p = raw("pbp", [s]).filter(c("season_type") == "REG", c("qb_dropback") == 1)
        p = p.with_columns(play_id=c("play_id").cast(pl.Int64))
        keys = p.select("game_id", "play_id")
        pa = raw("participation", [s]).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64).cast(pl.Int64), who="defense_players")
        on = keys.join(pa, on=["game_id", "play_id"]).filter(c("who").str.len_chars() > 0)
        on = on.with_columns(c("who").str.split(";")).explode("who").rename({"who": "gsis_id"})
        cred = []
        for col in ("sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"):
            cred.append(p.select("game_id", "play_id", gsis_id=c(col)).drop_nulls("gsis_id"))
        cred = pl.concat(cred).unique().with_columns(ev=pl.lit(1.0))
        x = on.join(cred, on=["game_id", "play_id", "gsis_id"], how="left")
        g = x.group_by("gsis_id", "game_id").agg(nd=pl.len(), b=c("ev").fill_null(0).sum())
        out.append(g.with_columns(season=pl.lit(s)))
    g = pl.concat(out)

    ids = pl.read_csv(B + "raw/nflverse/player_ids/db_playerids.csv", columns=["gsis_id", "pfr_id"], null_values="NA")
    ids = ids.drop_nulls().unique("pfr_id").unique("gsis_id")
    pf = raw("pfr_week_def", SEASONS).filter(c("game_type") == "REG")
    pf = pf.select("game_id", pfr_id="pfr_player_id", a=c("def_pressures").cast(pl.Float64), h=c("def_times_hurried").cast(pl.Float64)).join(ids, on="pfr_id")
    pf = pf.group_by("gsis_id", "game_id").agg(a=c("a").sum(), h=c("h").sum())
    have = pf.select("game_id").unique()
    g = g.join(have, on="game_id").join(pf, on=["gsis_id", "game_id"], how="left").with_columns(c("a", "h").fill_null(0.0))
    return g.join(ids.select("gsis_id"), on="gsis_id")


def seasons_table() -> pl.DataFrame:
    g = per_game()
    pos = rd(B + "interim/dline_play_build/def_player_games.parquet").filter(c("season").cast(pl.Int32) >= 2018)
    pos = pos.with_columns(season=c("season").cast(pl.Int32), pg=pl.when(c("depth_chart_position") == "OLB").then(pl.lit("OLB")).when(c("depth_chart_position").is_in(DL)).then(pl.lit("DL")))
    who = pos.drop_nulls("pg").group_by("gsis_id", "season").agg(pg=c("pg").mode().sort().first(), team=c("team").mode().sort().first())
    s = g.group_by("gsis_id", "season").agg(c("nd", "a", "b", "h").sum()).with_columns(c("season").cast(pl.Int32))
    s = s.join(who, on=["gsis_id", "season"]).filter(c("nd") >= FLOOR)
    return s.with_columns(A=c("a") / c("nd"), Bb=c("b") / c("nd"), H=c("h") / c("nd")).sort("season", "pg", "gsis_id")


def dm(s: pl.DataFrame, col: str) -> pl.Expr:
    return c(col) - c(col).mean().over("season", "pg")


def corr(x, y) -> float:
    return float(np.corrcoef(np.asarray(x), np.asarray(y))[0, 1])


def repeat(s: pl.DataFrame, col: str) -> tuple[float, int]:
    s = s.with_columns(v=dm(s, col))
    n = s.select("gsis_id", (c("season") - 1).alias("season"), vn="v")
    p = s.select("gsis_id", "season", "v").join(n, on=["gsis_id", "season"])
    return corr(p["v"], p["vn"]), p.height


def cross(s: pl.DataFrame) -> float:
    return corr(s.select(dm(s, "A"))["A"], s.select(dm(s, "Bb"))["Bb"])


def boot_r(s: pl.DataFrame) -> tuple[float, float]:
    """90% interval resampling players."""
    d = s.with_columns(x=dm(s, "A"), y=dm(s, "Bb"))
    ids = d["gsis_id"].to_numpy()
    u, inv = np.unique(ids, return_inverse=True)
    mem = [np.flatnonzero(inv == i) for i in range(len(u))]
    x, y = d["x"].to_numpy(), d["y"].to_numpy()
    rng = np.random.default_rng(SEED)
    out = []
    for _ in range(1000):
        idx = np.concatenate([mem[i] for i in rng.integers(0, len(u), len(u))])
        out.append(corr(x[idx], y[idx]))
    return float(np.quantile(out, 0.05)), float(np.quantile(out, 0.95))


def swapped(s: pl.DataFrame, seed: int) -> float:
    """The same-team swap: each rusher's A against a random other same-team, same-position rusher's B."""
    rng = np.random.default_rng(seed)
    d = s.with_columns(x=dm(s, "A"), y=dm(s, "Bb")).with_row_index("i")
    x, y = d["x"].to_numpy(), d["y"].to_numpy()
    xs, ys = [], []
    for grp in d.group_by("season", "team", "pg", maintain_order=True).agg(c("i"))["i"].to_list():
        if len(grp) < 2:
            continue
        shift = rng.integers(1, len(grp))
        order = rng.permutation(grp)
        other = np.roll(order, shift)
        xs.extend(x[order])
        ys.extend(y[other])
    return corr(xs, ys)


def plant(s: pl.DataFrame, amount: float, seed: int) -> float:
    """Raise 20 players' A rate; the 20's mean residual (A on B) less everyone else's."""
    rng = np.random.default_rng(seed)
    players = np.unique(s["gsis_id"].to_numpy())
    pick = set(rng.choice(players, 20, replace=False).tolist())
    flag = c("gsis_id").is_in(list(pick))
    d = s.with_columns(A=c("A") + pl.when(flag).then(amount).otherwise(0.0), f=flag)
    X = np.column_stack([np.ones(d.height), d["Bb"].to_numpy()])
    b = np.linalg.lstsq(X, d["A"].to_numpy(), rcond=None)[0]
    res = d["A"].to_numpy() - X @ b
    f = d["f"].to_numpy()
    return float(res[f].mean() - res[~f].mean())


def main() -> None:
    s = seasons_table()
    O(f"== I924: {s.height} rusher-seasons with {FLOOR}+ dropbacks on the field, 2018-2024 (DL {s.filter(c('pg') == 'DL').height}, OLB {s.filter(c('pg') == 'OLB').height})")
    O(f"   mean rate a dropback on the field: A (PFR pressures) {s['A'].mean():.4f}, B (sack or QB hit credited) {s['Bb'].mean():.4f}")
    res = {}
    for lab, q in (("DL and OLB", s), ("DL", s.filter(c("pg") == "DL")), ("OLB", s.filter(c("pg") == "OLB"))):
        r = cross(q)
        ra, n = repeat(q, "A")
        rb, _ = repeat(q, "Bb")
        lo, hi = boot_r(q)
        res[lab] = (r, ra, rb)
        O(f"   {lab}: cross-source r {r:+.3f} (90% {lo:+.3f} to {hi:+.3f}); season to season A {ra:.3f}, B {rb:.3f} ({n} pairs); disattenuated r {r / np.sqrt(max(ra * rb, 1e-9)):.3f}")
    O(f"   raw cross-source r, no season or position means removed: {corr(s['A'], s['Bb']):+.3f}")
    by = {}
    for season in SEASONS:
        by[season] = cross(s.filter(c("season") == season))
    O("   cross-source r by season: " + ", ".join(f"{k} {v:+.2f}" for k, v in by.items()))
    O.season("cross_r", by)
    # earlier-half / later-half (the 2023 provider change is not in either source, shown for completeness)
    r, ra, rb = res["DL and OLB"]
    sw = [swapped(s, SEED + k) for k in range(COPIES)]
    q90 = float(np.quantile(sw, 0.9))
    O(f"   same-team swap null (19 copies): mean r {np.mean(sw):+.3f}, 90th percentile {q90:+.3f}, max {max(sw):+.3f}")
    pl_ = [plant(s, 0.04, SEED + 100 + k) for k in range(20)]
    none = [plant(s, 0.0, SEED + 100 + k) for k in range(20)]
    O(f"   W37: +0.04 on 20 rushers in source A: their residual less the rest's {np.mean(pl_):+.4f} (over 20 draws, min {min(pl_):+.4f}); nothing planted {np.mean(none):+.4f} (sd {np.std(none):.4f}, worst {max(np.abs(none)):.4f})")
    first = (plant(s, 0.04, SEED + 100), plant(s, 0.0, SEED + 100))
    O(f"        the pre-registered single draw: planted {first[0]:+.4f}, unplanted {first[1]:+.4f}")
    ok = first[0] >= 0.03 and abs(first[1]) <= 0.01
    O(f"        planted check passes (>= 0.03 and unplanted within 0.01): {ok}")
    # added after the run (not in the odds): A contains B's sacks and hits, so the pass above is partly the same events twice
    O("   [added after the run] PFR hurries only (no sacks, no knockdowns: none of B's events) against B:")
    d = s.with_columns(hh=dm(s, "H"), bb=dm(s, "Bb"), aa=dm(s, "A"))
    nx = d.select("gsis_id", (c("season") - 1).alias("season"), bn="bb", hn="hh", an="aa")
    pr = d.join(nx, on=["gsis_id", "season"])
    hr, _ = repeat(s, "H")
    O(f"      same season r {corr(d['hh'], d['bb']):+.3f}; across seasons: hurries(t) with B(t+1) {corr(pr['hh'], pr['bn']):+.3f}, B(t) with hurries(t+1) {corr(pr['bb'], pr['hn']):+.3f} ({pr.height} pairs); hurries repeat {hr:.3f}")
    ind = corr(pr["hh"], pr["bn"])
    O(f"      disattenuated across seasons (over root of the two repeats): {ind / np.sqrt(hr * rb):.3f}")
    O("== pass rule: cross r >= 0.6:", bool(r >= 0.6), "| each source repeats >= 0.5:", bool(ra >= 0.5 and rb >= 0.5), f"(A {ra:.3f}, B {rb:.3f})", "| above swap floor by 0.1:", bool(r >= q90 + 0.1), "| planted check:", ok)
    O.save()


if __name__ == "__main__":
    main()
