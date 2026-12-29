"""Test 2's deciding numbers again, sharing no code with games.py (RULES.md, "Method").

Full dummy columns for offense-season and defense-season, game-clustered standard errors.
"""

import numpy as np
import pandas as pd

from pcf.config import load_config

RAW = load_config().zone("raw") / "nflverse"


def one(y: int) -> pd.DataFrame:
    p = pd.read_parquet(
        RAW / f"pbp/season={y}/play_by_play_{y}.parquet",
        columns=[
            "season", "season_type", "game_id", "posteam", "defteam", "home_team", "game_half",
            "play_type", "qb_scramble", "qb_kneel", "qb_spike", "aborted_play",
            "two_point_attempt", "qb_dropback", "epa", "first_down_rush", "first_down_pass",
            "rush_touchdown", "pass_touchdown",
        ],
    )
    return p[
        (p.season_type == "REG") & p.play_type.isin(["run", "pass"]) & (p.two_point_attempt == 0)
        & p.game_half.isin(["Half1", "Half2"])
    ].dropna(subset=["epa"])


def main():
    d = pd.concat([one(y) for y in range(2016, 2025)], ignore_index=True)
    keys = ["season", "game_id", "posteam", "defteam", "home_team", "game_half"]
    runs = d[
        (d.play_type == "run") & (d.qb_scramble == 0) & (d.qb_kneel == 0) & (d.aborted_play == 0)
    ]
    drops = d[(d.qb_dropback == 1) & (d.qb_spike == 0)].copy()
    drops["moved"] = drops[
        ["first_down_rush", "first_down_pass", "rush_touchdown", "pass_touchdown"]
    ].max(axis=1)
    a = runs.groupby(keys).epa.agg(["mean", "size"])
    b = drops.groupby(keys).agg(fd=("moved", "mean"), epa=("epa", "mean"), n=("epa", "size"))
    t = a.join(b, how="inner")
    t = t[(t["size"] >= 5) & (t.n >= 5)].unstack("game_half").dropna()
    t.columns = [f"{c}_{h[-1]}" for c, h in t.columns]
    t = t.reset_index()
    fe = np.hstack(
        [
            pd.get_dummies(t.season.astype(str) + t.posteam).to_numpy(float),
            pd.get_dummies(t.season.astype(str) + t.defteam).to_numpy(float),
        ]
    )
    home = (t.posteam == t.home_team).to_numpy(float)
    game = pd.factorize(t.game_id)[0]
    u, s, _ = np.linalg.svd(fe, full_matrices=False)
    q = u[:, s > 1e-8 * s[0]]

    def out(x):
        return x - q @ (q.T @ x)

    print(f"{len(t)} team-games, {q.shape[1]} season columns")
    for res in ("fd", "epa"):
        fits = {}
        for name, h, o in (("forward", "1", "2"), ("backward", "2", "1")):
            x = t[f"mean_{h}"].to_numpy()
            sd = out(x).std()
            xs = out(np.column_stack([x / sd, t[f"{res}_{h}"], home]))
            y = out(t[f"{res}_{o}"].to_numpy())
            bread = np.linalg.pinv(xs.T @ xs)
            beta = bread @ xs.T @ y
            e = y - xs @ beta
            # each game's pull on the slope
            score = np.zeros((game.max() + 1, 3))
            np.add.at(score, game, xs * e[:, None])
            pull = (score @ bread)[:, 0]
            small = len(t) / (len(t) - q.shape[1] - 3)
            se = np.sqrt((pull**2).sum() * small)
            fits[name] = (beta[0], pull)
            print(f"{res} {name:9s} {beta[0]:+.4f} (SE {se:.4f}); SD of run result {sd:.3f}")
            if name == "forward":
                d_std = beta[0] / y.std()
                rr = np.exp(0.91 * abs(d_std))
                print(
                    f"   in SDs of the held result {d_std:+.3f}; "
                    f"E-value {rr + np.sqrt(rr * (rr - 1)):.2f}"
                )
        gap = fits["forward"][0] - fits["backward"][0]
        se = np.sqrt(((fits["forward"][1] - fits["backward"][1]) ** 2).sum() * small)
        print(f"{res} forward - backward {gap:+.4f} (SE {se:.4f})")


if __name__ == "__main__":
    main()
