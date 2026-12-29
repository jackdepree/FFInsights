# ruff: noqa: E501
"""Checks made AFTER the quarterback's share was seen (0.90). They decide nothing new.

1. Planted the other way round (the quarterback a minor owner): does the fit still say "quarterback"?
2. Planted at the answer: how far off can the fit be there?
3. The most the team side could be if every team-season difference were theirs.
4. The share without scrambles in the dropbacks, by era, and with 2+-team passers only counted.
"""

from __future__ import annotations

import json

import common as C
import numpy as np
import plant
import polars as pl

c = pl.col


def planted(d, share, total, season, n=200):
    cells = C.Cells(d)
    cols = {"q": d["qb"], "l": d["line"].cast(str), "c": d["caller"], "ts": d["team"] + "|" + d["season"].cast(str)}
    cells.names = {k: np.unique(v.to_numpy().astype(str)) for k, v in cols.items()}
    noise = C.Noise(d)
    got = []
    for i in range(n):
        rng = np.random.default_rng([11, i])
        z = plant.terms_z(rng, cells)[0]
        got.append(C.shares(cells.fit(C.planted(cells, noise, rng, z, share, total, season)))[0])
    a = np.array(got)
    return {"true_q": share[0], "average": float(a.mean()), "q10_q90": np.quantile(a, [0.1, 0.9]).tolist(),
            "as_high_as_0.90": float(np.mean(a >= 0.90))}  # fmt: skip


def main():
    d = C.outcome("all")
    var = C.Cells(d).fit(d["res"].to_numpy())
    total = var["q"] + var["l"] + var["c"]
    out = {"line_heavy": planted(d, (0.20, 0.60, 0.20), total, var["ts"]),
           "half": planted(d, (0.50, 0.35, 0.15), total, var["ts"]),
           "at_answer": planted(d, tuple(C.shares(var)), total, var["ts"]),
           "q_of_all_lasting_and_team_season": var["q"] / (total + var["ts"])}  # fmt: skip
    cuts = {"2016-2019": d.filter(c("season") <= 2019), "2020-2024": d.filter(c("season") >= 2020),
            "sack or thrown (no scrambles)": C.with_residual(no_scrambles(), c("sack") == 1)}  # fmt: skip
    for name, x in cuts.items():
        v = C.Cells(x).fit(x["res"].to_numpy())
        out[name] = {"shares": C.shares(v), "variances": v}
    import carry

    p = carry.load()
    pas, sack = p["pas"].sum() / p.height, p["sv"].sum() / p.height
    out["average_passer_per_dropback"] = {"pass_part": pas, "sack_part": sack} | {f"at_{x}": pas + x * sack for x in (1.0, 0.9, 0.7, 0.5)}
    (C.OUT / "after.json").write_text(json.dumps(out))
    print(json.dumps(out, indent=1))


def no_scrambles() -> pl.DataFrame:
    """The dropbacks less scrambles (read from the play table, 2016-2024 only)."""
    import build

    s = pl.concat([pl.read_parquet(build.season_file("pbp", y), columns=["game_id", "play_id", "qb_scramble"])
                   for y in build.SEASONS], how="vertical_relaxed").filter(c("qb_scramble") == 1)  # fmt: skip
    return C.dropbacks().join(s.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="anti")


if __name__ == "__main__":
    main()
