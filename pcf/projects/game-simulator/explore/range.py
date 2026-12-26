"""Reported, not a test (BRIEF.md): the simulator's range for each game's margin and total against
Elo's simple curve (Elo's expected margin, or the league's total, plus the spread of the six seasons
before). Run from pcf/ after the windows are simulated:
PYTHONPATH=src python projects/game-simulator/explore/range.py"""

import numpy as np
import polars as pl

from pcf.composites.game_simulator import harness as H

c = pl.col
LEVELS = np.arange(0.05, 0.96, 0.05)


def pinball(quantiles: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The range score of each game: the mean quantile loss over 19 levels, in points."""
    d = y[:, None] - quantiles
    return np.maximum(LEVELS * d, (LEVELS - 1) * d).mean(1)


def season(s: int) -> dict[str, np.ndarray]:
    d, _ = H.data(s)
    games = H.season_games(d, s).with_columns(
        margin=c("home_score") - c("away_score"), total=c("home_score") + c("away_score")
    )
    past = d.games.filter(c("season").is_between(max(s - 6, 2000), s - 1)).with_columns(
        margin=c("home_score") - c("away_score"), total=c("home_score") + c("away_score")
    )
    n = games.height
    sims = pl.concat(
        [H.store.saved_frame(H.sim_name(H.FINAL_SPEC, "clean", s, seed)) for seed in range(5)]
    )
    game = sims["sim"].to_numpy() % n
    out = {}
    for what in ("margin", "total"):
        y = games[what].to_numpy().astype(float)
        v = sims[what].to_numpy().astype(float)
        mine = np.array([np.quantile(v[game == i], LEVELS) for i in range(n)])
        if what == "margin":
            resid = (past["margin"] - past["gap"]).drop_nulls().to_numpy()
            simple = games["gap"].to_numpy()[:, None] + np.quantile(resid, LEVELS)[None, :]
        else:
            simple = np.tile(np.quantile(past["total"].to_numpy(), LEVELS), (n, 1))
        out[what] = np.column_stack([pinball(mine, y), pinball(simple, y)])
        lo, hi = mine[:, 1], mine[:, -2]  # the 10th and 90th
        out[f"{what}_cover"] = ((y >= lo) & (y <= hi)).astype(float)
    return out


def main() -> None:
    rng = np.random.default_rng(0)
    per = {s: season(s) for s in H.WINDOWS["all"]}
    for window in ("fresh", "build", "final"):
        for what in ("margin", "total"):
            x = np.concatenate([per[s][what] for s in H.WINDOWS[window]])
            i = rng.integers(0, len(x), (2000, len(x)))
            r = x[i, 0].mean(1) / x[i, 1].mean(1) - 1
            cover = np.concatenate([per[s][f"{what}_cover"] for s in H.WINDOWS[window]]).mean()
            by = [per[s][what][:, 0].mean() / per[s][what][:, 1].mean() - 1 for s in H.WINDOWS[window]]
            print(
                f"{window:6s}{what:7s} simulator {x[:, 0].mean():.3f}, simple {x[:, 1].mean():.3f}: "
                f"{100 * (x[:, 0].mean() / x[:, 1].mean() - 1):+.2f}% "
                f"({100 * np.quantile(r, 0.025):+.2f} to {100 * np.quantile(r, 0.975):+.2f}); "
                f"10-90 covers {100 * cover:.1f}%; worse in {sum(b > 0 for b in by)} of {len(by)} seasons"
            )
    for s in H.WINDOWS["all"]:
        m, t = (per[s][w][:, 0].mean() / per[s][w][:, 1].mean() - 1 for w in ("margin", "total"))
        print(f"  {s}: margin {100 * m:+.2f}%, total {100 * t:+.2f}%")


if __name__ == "__main__":
    main()
