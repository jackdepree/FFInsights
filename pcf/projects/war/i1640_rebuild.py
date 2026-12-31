"""I1640's deciding numbers again, sharing no code with i1640.py or war.opponent: pandas and normal
equations, straight from the two saved runs' files.

    python projects/war/i1640_rebuild.py <out folder of i1640.py>
"""

import sys

import numpy as np
import pandas as pd

from pcf.config import get_config

RUN = {7: "2793e2786d7645f1a76142f18ca3629c", 8: "87e1a3b2d8f4459b8435c795aff3d400"}
AMOUNTS = [0, 0.25, 0.5, 1, 2, 4, 8]


def fit(X, y, new):
    return new @ np.linalg.solve(X.T @ X, X.T @ y)


def run(v):
    path = get_config().zone("outputs") / "war" / RUN[v] / "units.parquet"
    u = pd.read_parquet(path)
    off = u.loc[u.side == "o", ["game_id", "team", "own", "qb"]]
    off = off.rename(columns={"team": "them", "own": "their", "qb": "their_qb"})
    d = u[u.side == "d"].merge(off, on="game_id", how="left")
    d = d[(d.them != d.team) & d.their.notna()].copy()
    assert not d.duplicated(["game_id", "team"]).any()
    d["their_qb"], d["new"], d["one"] = d.their_qb.fillna(0), d.own, 1.0
    past = {k: 0.0 for k in AMOUNTS}
    used = {}
    for s in range(2019, 2025):
        cols = ["one", "own", "their"] + (["their_qb"] if s >= 2020 else [])
        train, test = d[d.season < s], d[d.season == s]
        y = train.actual.to_numpy()
        full = fit(train[cols].to_numpy(), y, test[cols].to_numpy())
        plain = fit(train[["one", "own"]].to_numpy(), y, test[["one", "own"]].to_numpy())
        used[s] = 1 if s == 2019 else sorted(AMOUNTS, key=lambda k: (past[k], k))[0]
        S = s - 2018
        d.loc[d.season == s, "new"] = S / (S + used[s]) * full + used[s] / (S + used[s]) * plain
        for k in AMOUNTS:
            mix = (S * full + k * plain) / (S + k)
            past[k] += float(((test.actual.to_numpy() - mix) ** 2).sum())
    out = u[u.side == "d"][["game_id", "team", "season", "actual", "mean"]]
    out = out.merge(d[["game_id", "team", "new"]], on=["game_id", "team"], how="left")
    out["new"] = out.new.fillna(out["mean"])
    print(f"version {v}: amount by season {used}")
    return out.sort_values(["game_id", "team"]).reset_index(drop=True)


def gain(x, a, b):
    sums = pd.DataFrame(
        {"team": x.team, "a": (x.actual - a) ** 2, "b": (x.actual - b) ** 2}
    ).groupby("team")[["a", "b"]].sum().to_numpy()
    pick = np.random.default_rng(2028).integers(0, len(sums), (20000, len(sums)))
    draws = 1 - sums[pick, 1].sum(1) / sums[pick, 0].sum(1)
    lo, hi = np.quantile(draws, [0.05, 0.95])
    point = 1 - sums[:, 1].sum() / sums[:, 0].sum()
    return f"{100 * point:+.3f}% ({100 * lo:+.3f} to {100 * hi:+.3f})"


def main(folder):
    r7, r8 = run(7), run(8)
    assert r7[["game_id", "team"]].equals(r8[["game_id", "team"]])
    theirs = pd.read_parquet(f"{folder}/i1640.parquet")
    keys = ["game_id", "team"]
    for v, r in ((7, r7), (8, r8)):
        m = r.merge(theirs[theirs.side == "d"], on=keys, validate="1:1")
        gap = np.abs(m.new - m[f"v{v}"]).max()
        print(f"version {v}: largest gap to i1640.py's forecast {gap:.1e}, {len(m)} defenses")
    for label, a, x in (
        ("v8 held vs v7", r7["mean"], r8),
        ("v8 held vs v8", r8["mean"], r8),
        ("v7 held vs v7", r7["mean"], r7),
    ):
        for name, lo, hi in (("2018-19", 2018, 2019), ("2020-24", 2020, 2024),
                             ("2019-24", 2019, 2024), ("2019", 2019, 2019), ("2020", 2020, 2020)):
            m = (x.season >= lo) & (x.season <= hi)
            print(f"  {label}, defense {name}: {gain(x[m], a[m], x.new[m])}")


if __name__ == "__main__":
    main(sys.argv[1])
