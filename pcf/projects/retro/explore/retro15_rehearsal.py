# ruff: noqa: E501
"""Retro 15, step 5 (2026-12-24): re-run the two findings later work leans on most, from saved files, refitting nothing.

  F1050 (+3.46% to +3.82%, player-opportunity round three, shipped): score the saved histories v3 against v2 on the
        actual targets plus carries of games played 2019-2024.
  F1017 (inside its own 5 an offense passes about 14 points less than from its own 16-30, the simulator's build leans
        on it): count it again from play-by-play, 2012-2018, the finding's seasons, and on 2019-2024, which it didn't use.

No season after 2024 is read. Run from the main checkout's pcf/ (the data lives there):
  PYTHONIOENCODING=utf-8 python <worktree>/pcf/projects/retro/explore/retro15_rehearsal.py > <worktree>/.../retro15_rehearsal.txt
"""

import numpy as np
import polars as pl

RUNS = {"v2": "ab0970f2822c431e97cb3f9c1482a6fb", "v3": "4acff84698fc42cfa32b43f521be9534"}
SEASONS = list(range(2019, 2025))
rng = np.random.default_rng(15)


def boot(groups, stat, draws=2000):
    """98% interval of stat(per-group sums), resampling groups."""
    out = [stat(groups[rng.integers(0, len(groups), len(groups))].sum(0)) for _ in range(draws)]
    return np.quantile(out, [.01, .99])


# ---------- F1050 ----------
stats = pl.read_parquet([f"data/tables/player_game/stats/season={s}/data.parquet" for s in SEASONS], columns=["gsis_id", "game_id", "targets", "carries"])
snaps = pl.read_parquet([f"data/tables/player_game/snaps/season={s}/data.parquet" for s in SEASONS], columns=["gsis_id", "game_id", "offense_snaps"])
played = snaps.filter(pl.col("offense_snaps") > 0).select("gsis_id", "game_id")
d = None
for v, run in RUNS.items():
    h = pl.read_parquet(f"data/outputs/player-opportunity/{run}/history.parquet", columns=["gsis_id", "game_id", "quantity", "mean"])
    h = h.filter(pl.col("game_id").str.slice(0, 4).cast(pl.Int32).is_in(SEASONS), pl.col("quantity").is_in(["targets_if_plays", "carries_if_plays"]))
    h = h.pivot(on="quantity", index=["gsis_id", "game_id"], values="mean").rename({"targets_if_plays": f"t_{v}", "carries_if_plays": f"c_{v}"})
    d = h if d is None else d.join(h, on=["gsis_id", "game_id"], how="inner")
d = d.join(played, on=["gsis_id", "game_id"], how="inner").join(stats, on=["gsis_id", "game_id"], how="left")
d = d.with_columns(pl.col("targets", "carries").fill_null(0), season=pl.col("game_id").str.slice(0, 4).cast(pl.Int32), week=pl.col("game_id").str.slice(0, 7))
print(f"F1050: {d.height} player-games played, 2019-2024, both histories")
for name, a, c in (("targets + carries", "targets", "carries"), ("targets alone", "targets", None), ("carries alone", None, "carries")):
    def err(v, a=a, c=c):
        pred = (pl.col(f"t_{v}") if a else 0) + (pl.col(f"c_{v}") if c else 0)
        real = (pl.col("targets") if a else 0) + (pl.col("carries") if c else 0)
        return (pred - real) ** 2
    e = d.with_columns(e2=err("v2"), e3=err("v3"))
    w = e.group_by("week").agg(pl.col("e2").sum(), pl.col("e3").sum()).sort("week").select("e2", "e3").to_numpy()
    gain = lambda s: 100 * (s[0] - s[1]) / s[0]  # noqa: E731
    lo, hi = boot(w, gain)
    by = e.group_by("season").agg(pl.col("e2").sum(), pl.col("e3").sum()).sort("season")
    print(f"  {name:18} v3 against v2: {gain(w.sum(0)):+.2f}% of squared error (98% {lo:+.2f} to {hi:+.2f}); by season " + " ".join(f"{s}:{100 * (x - y) / x:+.2f}" for s, x, y in by.iter_rows()))

# ---------- F1017 ----------
print("\nF1017: pass share of downs 1-4 runs and passes (dropbacks count as passes; kneels, spikes and two-point tries out), regular season")
for label, seasons in (("2012-2018 (the finding's)", range(2012, 2019)), ("2019-2024 (not used)", SEASONS)):
    p = pl.concat([pl.read_parquet(f"data/tables/play/pbp/season={s}/data.parquet", columns=["game_id", "season_type", "down", "yardline_100", "qb_dropback", "rush", "pass", "qb_kneel", "qb_spike", "interception", "fumble_lost", "air_yards"]) for s in seasons], how="vertical_relaxed")
    p = p.filter(pl.col("season_type") == "REG", pl.col("down").is_not_null(), (pl.col("rush") == 1) | (pl.col("pass") == 1), pl.col("qb_kneel") != 1, pl.col("qb_spike") != 1)
    p = p.with_columns(spot=pl.when(pl.col("yardline_100") >= 95).then(pl.lit("own5")).when(pl.col("yardline_100").is_between(70, 84)).then(pl.lit("own30")),
                       db=(pl.col("qb_dropback") == 1).cast(pl.Int32), deep=(pl.col("air_yards") >= 20).fill_null(False).cast(pl.Int32),
                       to=((pl.col("interception") == 1) | (pl.col("fumble_lost") == 1)).cast(pl.Int32)).filter(pl.col("spot").is_not_null())
    g = p.group_by("game_id").agg(*(((pl.col("spot") == sp) & True).sum().alias(f"n_{sp}") for sp in ("own5", "own30")),
                                  *(pl.col(x).filter(pl.col("spot") == sp).sum().alias(f"{x}_{sp}") for x in ("db", "deep", "to") for sp in ("own5", "own30"))).sort("game_id")
    cols = g.columns[1:]
    m = g.select(cols).to_numpy().astype(float)
    ix = {c: i for i, c in enumerate(cols)}
    for x, what in (("db", "pass share"), ("deep", "20+ air-yard throws a snap"), ("to", "turnovers a snap")):
        diff = lambda s, x=x: 100 * (s[ix[f"{x}_own5"]] / s[ix["n_own5"]] - s[ix[f"{x}_own30"]] / s[ix["n_own30"]])  # noqa: E731
        lo, hi = boot(m, diff)
        t = m.sum(0)
        print(f"  {label:26} {what:28} own 1-5 {100 * t[ix[f'{x}_own5']] / t[ix['n_own5']]:5.1f}%  own 16-30 {100 * t[ix[f'{x}_own30']] / t[ix['n_own30']]:5.1f}%  difference {diff(t):+5.1f} points (98% {lo:+.1f} to {hi:+.1f}); {int(t[ix['n_own5']])} and {int(t[ix['n_own30']])} snaps")
