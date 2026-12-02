# ruff: noqa: E501
"""N7b, the CEO's spot-check of H164 (2026-12-02). Every check here is after the result.

1. The mirror: the leading and trailing samples are the two sides of the same games. Re-run both forms with one side per game
   (picked at random, seeded), so the two samples share no game.
2. The habit window: the previous 8, 16 and 32 games.
3. Close games: within one score (8 points) at the start of the fourth quarter. The fourth quarter's own calls (in-game form) and
   the 16-game habit, against the expected win chance at the start of the fourth quarter (refit, leave one season out).

Run from pcf/:  python projects/retro/batches/n7b_spot.py > projects/retro/batches/n7b_spot.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n7b as B  # noqa: E402

c = pl.col
R = B.R


def habit(t: pl.DataFrame, col: str, n: str, w: int) -> pl.DataFrame:
    """The team's plays-weighted mean of col over its previous w games (games before this one only)."""
    t = t.sort("team", "season", "week").with_columns(_s=(c(col) * c(n)).fill_null(0).cum_sum().over("team"), _w=c(n).fill_null(0).cum_sum().over("team"))
    t = t.with_columns(_ps=(c("_s").shift(1) - c("_s").shift(w + 1).fill_null(0)).over("team"), _pw=(c("_w").shift(1) - c("_w").shift(w + 1).fill_null(0)).over("team"))
    return t.with_columns((c("_ps") / c("_pw")).alias(f"h{w}_{col}"), c("_pw").alias(f"hw{w}_{col}")).drop("_s", "_w", "_ps", "_pw")


def main() -> None:
    d = B.plays()
    tg = B.team_games(B.games())
    t = B.team_state(d, tg)
    s = t["season"].to_numpy()
    X = np.column_stack([t["hmar"].to_numpy(), t["exp"].to_numpy(), t["hmar"].to_numpy() * t["exp"].to_numpy() / 10])
    t = t.with_columns(p_half=pl.Series(B.loso_logit(X, t["win"].to_numpy(), s)))
    for w in (8, 16, 32):
        t = habit(habit(t, "r_lead", "n_lead", w), "r_trail", "n_trail", w)
    mw = {8: 30, 16: 60, 32: 120}  # the habit's plays floor scales with its window

    R("# N7b spot-check of H164 (the CEO's pick, 2026-12-02). Every check is after the result.")
    R("\n== 1. The mirror: one side per game (seeded at random), so the leading and trailing samples share no game")
    gids = t["game_id"].unique().sort()
    pick = pl.DataFrame({"game_id": gids, "side": np.random.default_rng(20261202).integers(0, 2, len(gids))})
    o = t.join(pick, on="game_id").with_columns(home=c("team") == c("home")).filter(c("home") == (c("side") == 1))
    R(f"   {o.height:,} team-games (of {t.height:,}), one per game")
    B.thirds(o.filter(c("hmar") > 0, c("n_lead") >= 8), "r_lead", "p_half", "one side: leading at the half, in-game", "S1", True)
    B.thirds(o.filter(c("hmar") < 0, c("n_trail") >= 8), "r_trail", "p_half", "one side: trailing at the half, in-game", "S1", False)
    B.thirds(o.filter(c("hmar") > 0, c("hw16_r_lead") >= 60), "h16_r_lead", "p_half", "one side: leading at the half, habit 16", "S1", True)
    B.thirds(o.filter(c("hmar") < 0, c("hw16_r_trail") >= 60), "h16_r_trail", "p_half", "one side: trailing at the half, habit 16", "S1", False)
    both = t.filter(c("hmar") != 0, c("n_lead").fill_null(0) + c("n_trail").fill_null(0) > 0).group_by("game_id").agg(
        lead_ok=((c("hmar") > 0) & (c("n_lead") >= 8)).any(), trail_ok=((c("hmar") < 0) & (c("n_trail") >= 8)).any())  # fmt: skip
    R(f"   for scale: games with the leader measured {both['lead_ok'].sum():,}, the trailer measured {both['trail_ok'].sum():,}, both {(both['lead_ok'] & both['trail_ok']).sum():,}")
    only = both.filter(c("lead_ok") ^ c("trail_ok")).select("game_id")
    q = t.join(only, on="game_id")
    B.thirds(q.filter(c("hmar") > 0, c("n_lead") >= 8), "r_lead", "p_half", "only the leader measured, in-game", "S1", True)
    B.thirds(q.filter(c("hmar") < 0, c("n_trail") >= 8), "r_trail", "p_half", "only the trailer measured, in-game", "S1", False)

    R("\n== 2. The habit window: previous 8, 16 and 32 games (leading or trailing at the half, every team-game)")
    for w in (8, 16, 32):
        B.thirds(t.filter(c("hmar") > 0, c(f"hw{w}_r_lead") >= mw[w]), f"h{w}_r_lead", "p_half", f"leading at the half, habit {w}", "S2", True)
        B.thirds(t.filter(c("hmar") < 0, c(f"hw{w}_r_trail") >= mw[w]), f"h{w}_r_trail", "p_half", f"trailing at the half, habit {w}", "S2", False)
        z = t.filter(c(f"hw{w}_r_lead") >= mw[w], c("n_lead") >= 8)
        R(f"   habit {w}: r with this game's second-half risk while leading {float(np.corrcoef(z[f'h{w}_r_lead'].to_numpy(), z['r_lead'].to_numpy())[0, 1]):+.2f} ({z.height:,})")

    R("\n== 3. Close games: within 8 points at the start of the fourth quarter; the fourth quarter's calls, and the 16-game habit; win less expected at the start of the fourth (refit)")
    dd = d.with_columns(rel=c("risk") - c("risk").mean().over("season", "sbin", "half"))
    q4s = dd.filter(c("qtr") >= 4).sort("game_id", "play_id").group_by("game_id", maintain_order=True).agg(q4h=c("total_home_score").first(), q4a=c("total_away_score").first())
    q4 = dd.filter(c("qtr") == 4)
    l4 = q4.filter(c("score_differential") > 0).group_by("game_id", "posteam").agg(r4_lead=c("rel").mean(), n4_lead=pl.len()).rename({"posteam": "team"})
    t4 = q4.filter(c("score_differential") < 0).group_by("game_id", "posteam").agg(r4_trail=c("rel").mean(), n4_trail=pl.len()).rename({"posteam": "team"})
    u = t.join(q4s, on="game_id").with_columns(m4=pl.when(c("team") == c("home")).then(c("q4h") - c("q4a")).otherwise(c("q4a") - c("q4h")).cast(pl.Float64))
    u = u.join(l4, on=["game_id", "team"], how="left").join(t4, on=["game_id", "team"], how="left")
    s4 = u["season"].to_numpy()
    X4 = np.column_stack([u["m4"].to_numpy(), u["exp"].to_numpy(), u["m4"].to_numpy() * u["exp"].to_numpy() / 10])
    u = u.with_columns(p_q4=pl.Series(B.loso_logit(X4, u["win"].to_numpy(), s4))).filter(c("m4").abs() <= 8)
    R(f"   {u.height:,} team-games within 8 at the start of the fourth")
    B.thirds(u.filter(c("m4") > 0, c("n4_lead") >= 5), "r4_lead", "p_q4", "close, leading at the fourth, its calls", "S3", True)
    B.thirds(u.filter(c("m4") < 0, c("n4_trail") >= 5), "r4_trail", "p_q4", "close, trailing at the fourth, its calls", "S3", False)
    B.thirds(u.filter(c("m4") > 0, c("hw16_r_lead") >= 60), "h16_r_lead", "p_q4", "close, leading at the fourth, habit 16", "S3", True)
    B.thirds(u.filter(c("m4") < 0, c("hw16_r_trail") >= 60), "h16_r_trail", "p_q4", "close, trailing at the fourth, habit 16", "S3", False)
    pl.DataFrame(B.ROWS, infer_schema_length=None).write_csv(Path(__file__).parent / "n7b_spot_seasons.csv")


if __name__ == "__main__":
    main()
