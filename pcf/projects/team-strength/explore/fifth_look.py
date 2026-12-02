# ruff: noqa: E501
"""team-strength, the limits look, part 1 (2026-12-02): the power check and the drop-one check. Pass rules: BRIEF.md,
"The limits look" (committed 6e7a3f8 before this ran). Discovery only; the 2025 vault untouched.

Power: at each level a synthetic input z with a known true size is added to the outcome (y + beta * z) and to a base
forecast's inputs; the base and base + z are fit leave-one-season-out and compared with the exploration's
season-week interval. 20 runs per size; a size is "seen" when the interval clears zero in 16 of 20 (80%).
  - game:  next game's home margin; base Elo (2016-2024); z per game.
  - unit:  an offense's EPA a pass in a game; base team-efficiency's pass ratings (own offense, the opponent's
           defense); z per team-game.
  - play:  a pass play's EPA; base the same two ratings plus down, distance and field position; z per team-game
           (the same for all of that team's passes in that game), as a matchup effect would be.
Sizes are reported in each level's units and in points a game (a unit or play effect of d EPA a pass x the team's
mean passes a game x 0.80 points per EPA, the slope from the second look).

Drop-one: bottom-up (2021-2024) fit again with each part removed; and each unit's own forecast, top-down's ratings
against bottom-up's parts, on the unit's EPA a play in the game.

Run from pcf/ (PCF_DATA_DIR set):  python projects/team-strength/explore/fifth_look.py > projects/team-strength/explore/fifth_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/team-strength/explore")
from common import SEED, bottom_up_features, c, fmt, gain, games, hist, lazy, loso, src, top_down_features  # noqa: E402

RUNS, SIZES = 20, [0.05, 0.1, 0.25, 0.5, 1.0, 2.0]  # true gains, % of the base's squared error
rng = np.random.default_rng(SEED)
g = games(2016, 2024)


def power(df: pl.DataFrame, base: list[str], y: str, unit_ids: np.ndarray, label: str, to_points: float) -> None:
    yv = df[y].to_numpy()
    p0 = loso(df, base, y=y)
    mse = np.mean((yv - p0) ** 2)
    sw = df["sw"].to_numpy()
    uniq, inv = np.unique(unit_ids, return_inverse=True)
    seen_at = None
    for gsz in SIZES:
        beta = np.sqrt(gsz / 100 * mse / (1 - gsz / 100))
        hits = 0
        for _ in range(RUNS):
            z = rng.standard_normal(len(uniq))[inv]
            d = df.with_columns(_y=pl.Series(yv + beta * z), _z=pl.Series(z))
            ys = d["_y"].to_numpy()
            a = (ys - loso(d, base, y="_y")) ** 2
            b = (ys - loso(d, [*base, "_z"], y="_y")) ** 2
            hits += gain(a, b, sw)[1] > 0
        print(f"  {label}: true gain {gsz:.2f}% (an effect sd of {beta:.4f}, about {beta * to_points:.2f} points a game): seen in {hits} of {RUNS}")
        if seen_at is None and hits >= 16:
            seen_at = (gsz, beta * to_points)
    print(f"  -> {label}: the smallest seen: " + (f"{seen_at[0]:.2f}% (about {seen_at[1]:.2f} points a game)" if seen_at else "none of these sizes"))


print("== 1. The power check")
td, tdf = top_down_features(g)
power(td, ["elo"], "margin", np.arange(td.height), "game (n %d)" % td.height, 1.0)

pb = lazy(src.part("play", "pbp")).filter((c("season_type") == "REG") & c("season").is_between(2016, 2024) & (c("pass") == 1) & c("epa").is_not_null() & c("down").is_not_null())
pb = pb.select("game_id", "season", "week", "posteam", "defteam", "epa", "down", "ydstogo", "yardline_100").with_columns(sw=c("season") * 100 + c("week"))
eff = hist("eff").select("game_id", "team", "off_pass", "def_pass").unique(["game_id", "team"])
pb = pb.join(eff.rename({"team": "posteam"}), on=["game_id", "posteam"]).join(eff.select("game_id", defteam=c("team"), x_def_pass=c("def_pass")), on=["game_id", "defteam"]).sort("game_id", "posteam")
passes_a_game = pb.group_by("game_id", "posteam").len()["len"].mean()
print(f"  passes a team-game: {passes_a_game:.1f}; plays {pb.height:,}")
unit = pb.group_by("game_id", "season", "week", "sw", "posteam").agg(epa=c("epa").mean(), off_pass=c("off_pass").first(), x_def_pass=c("x_def_pass").first()).sort("game_id", "posteam")
power(unit, ["off_pass", "x_def_pass"], "epa", np.arange(unit.height), "unit (n %d team-games)" % unit.height, passes_a_game * 0.80)
pb = pb.with_columns(d2=(c("down") == 2).cast(pl.Float64), d3=(c("down") >= 3).cast(pl.Float64))
tgid = pb.select(pl.concat_str("game_id", "posteam")).to_series().to_numpy()
power(pb, ["off_pass", "x_def_pass", "d2", "d3", "ydstogo", "yardline_100"], "epa", tgid, "play (n %d passes)" % pb.height, passes_a_game * 0.80)

print("\n== 2. The drop-one check (bottom-up, 2021-2024, next game's margin)")
bu, buf = bottom_up_features(td)
bu = bu.filter(c("season") >= 2021).drop_nulls(buf).sort("game_id")
y, sw = bu["margin"].to_numpy(), bu["sw"].to_numpy()
full = (y - loso(bu, buf)) ** 2
print(f"  games {bu.height}; full bottom-up misses by {np.sqrt(full.mean()):.3f}")
for part in ["qb", "backup", "lp", "lr", "mp", "fp", "fru"]:
    keep = [f for f in buf if not f.endswith("_" + part)]
    print(f"  without {part:6}: " + fmt(gain(full, (y - loso(bu, keep)) ** 2, sw)) + "  (above zero: removing it helps)")

print("\n== 3. Each unit's own forecast (team-games 2021-2024; the unit's EPA a play in the game)")
pl_all = lazy(src.part("play", "pbp")).filter((c("season_type") == "REG") & c("season").is_between(2021, 2024) & c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null())
o = pl_all.group_by("game_id", team=c("posteam")).agg(o_pass=c("epa").filter(c("pass") == 1).mean(), o_run=c("epa").filter(c("rush") == 1).mean())
eff4 = hist("eff").select("game_id", "team", "off_pass", "off_run", "def_pass", "def_run").unique(["game_id", "team"])
sides = []
for me, op in [("h", "a"), ("a", "h")]:
    cols = {f"{me}_{k}": k for k in ["qb", "backup", "lp", "lr", "mp", "fp", "fru"]}
    cols.update({f"{op}_{k}": f"x_{k}" for k in ["qb", "backup", "lp", "lr", "mp", "fp", "fru"]})
    t = bu.select("game_id", "season", "week", "sw", team=c("home_team" if me == "h" else "away_team"), opp=c("away_team" if me == "h" else "home_team"), **{v: c(k) for k, v in cols.items()})
    sides.append(t)
tg = pl.concat(sides).join(o, on=["game_id", "team"]).join(o.select("game_id", opp=c("team"), d_pass=c("o_pass"), d_run=c("o_run")), on=["game_id", "opp"])
tg = tg.join(eff4, on=["game_id", "team"]).join(eff4.select("game_id", opp=c("team"), x_off_pass=c("off_pass"), x_off_run=c("off_run"), x_def_pass=c("def_pass"), x_def_run=c("def_run")), on=["game_id", "opp"]).drop_nulls().sort("game_id", "team")
spec = {
    "offensive passing": ("o_pass", ["off_pass", "x_def_pass"], ["qb", "backup", "lp", "mp", "x_fp"]),
    "offensive rushing": ("o_run", ["off_run", "x_def_run"], ["lr", "x_fru"]),
    "pass defense (allowed)": ("d_pass", ["def_pass", "x_off_pass"], ["fp", "x_qb", "x_backup", "x_lp", "x_mp"]),
    "run defense (allowed)": ("d_run", ["def_run", "x_off_run"], ["fru", "x_lr"]),
}
sw = tg["sw"].to_numpy()
for name, (yy, tdc, buc) in spec.items():
    yv = tg[yy].to_numpy()
    a = (yv - loso(tg, tdc, y=yy)) ** 2
    b = (yv - loso(tg, buc, y=yy)) ** 2
    ab = (yv - loso(tg, tdc + buc, y=yy)) ** 2
    r2 = 1 - a.mean() / yv.var()
    print(f"  {name:22}: top-down explains {r2:.1%}; bottom-up against top-down {fmt(gain(a, b, sw))}; both against top-down {fmt(gain(a, ab, sw))}")
