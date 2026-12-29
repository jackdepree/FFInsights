# ruff: noqa: E501
"""The fresh check of RULES_2.md: quarterback changes inside a season. `--plant` adds the expected
size to outcomes dealt at random and writes what could be seen (`qb_change_plant.txt`, `.json`); it
computes no real link. Without it, only the answers the plant allows are opened (`qb_change.txt`).

    python projects/voe/half_each/qb_change.py --plant
    python projects/voe/half_each/qb_change.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.voe import data as D
from pcf.experts.voe import half_each as H
from pcf.experts.voe import half_each_zero as Z
from pcf.experts.voe import ladder as L

c = pl.col
HERE = Path(__file__).resolve().parent
SLOPE, SEE = 0.8, 0.60
DEALS, DRAWS_SIM, DRAWS = 200, 500, 4000
TEST = range(2019, 2025)
VERSIONS = {"3": "version 3", "first": "first try", "new": "this version"}
PAIRS = (("new", "3"), ("new", "first"), ("first", "3"))
GROUPS = ("all", "every starter has a past value", "a starter has none")


def stints() -> tuple[pl.DataFrame, list[str]]:
    """One row per team-season-starter (team-seasons with two or more starters, 2017-2024): y, the
    outcome less the opponent; w, dropbacks; each version's value from the season before."""
    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    assert p["season"].max() == 2024
    inputs = {"3": L.Inputs(p, d["on_field"]), "first": H.Inputs(p, d["on_field"]), "new": Z.Inputs(p, d["on_field"])}
    qbs = inputs["3"].info.filter(c("group") == "QB").select(passer_player_id="gsis_id", season="season")
    pa = p.filter((c("pass") == 1) & c("epa").is_not_null())
    start = pa.join(qbs, on=["passer_player_id", "season"], how="semi").sort("game_id", "play_id")
    start = start.group_by("game_id", "posteam", maintain_order=True).agg(qb=c("passer_player_id").first())
    game = pa.group_by("game_id", "season", "posteam", "defteam").agg(e=c("epa").sum(), n=pl.len())
    allowed = game.group_by("defteam", "season").agg(E=c("e").sum(), N=c("n").sum())
    pair = game.group_by("defteam", "season", "posteam").agg(pe=c("e").sum(), pn=c("n").sum())
    game = game.join(allowed, on=["defteam", "season"]).join(pair, on=["defteam", "season", "posteam"])
    game = game.with_columns(y=c("e") / c("n") - (c("E") - c("pe")) / (c("N") - c("pn")))
    s = game.join(start, on=["game_id", "posteam"]).group_by(team="posteam", season="season", qb="qb").agg(
        y=(c("y") * c("n")).sum() / c("n").sum(), w=c("n").sum().cast(pl.Float64), games=pl.len())  # fmt: skip
    s = s.filter(c("season").is_between(2017, 2024) & (pl.len().over("team", "season") >= 2))
    for v, inp in inputs.items():
        val = inp.vals(*L.OFF_CFG[:3])["qb"].select(qb="gsis_id", season=(c("season") + 1).cast(s["season"].dtype), **{f"x{v}": "v"})
        s = s.join(val, on=["qb", "season"], how="left")
    s = s.sort("season", "team", "qb").with_columns(none=c("x3").is_null())
    assert (s["xfirst"].is_null() == s["none"]).all() and (s["xnew"].is_null() == s["none"]).all()
    s = s.with_columns(c("x3", "xfirst", "xnew").fill_null(0.0), cluster=pl.struct("season", "team").rank("dense") - 1)
    notes = [
        f"team-seasons with two or more starting quarterbacks, 2017-2024: {s['cluster'].n_unique()}; stints {s.height}; games {s['games'].sum()}",
        f"stints by a man with no past value: {s['none'].sum()} ({s.filter('none')['games'].sum()} games)",
    ]
    return s, notes


class Group:
    """One group's stints, clustered by team-season, with fast within-cluster sums."""

    def __init__(self, s: pl.DataFrame, name: str):
        if name != GROUPS[0]:
            has_none = c("none").any().over("season", "team")
            s = s.filter(has_none if name == GROUPS[2] else ~has_none)
        self.name = name
        _, self.k = np.unique(s["cluster"].to_numpy(), return_inverse=True)
        self.n = int(self.k.max()) + 1
        self.w = s["w"].to_numpy()
        self.W = np.bincount(self.k, self.w)
        self.season = np.zeros(self.n, int)
        self.season[self.k] = s["season"].to_numpy()
        self.x = {v: self.within(s[f"x{v}"].to_numpy()) for v in VERSIONS}
        self.y = s["y"].to_numpy()
        self.stints = s.height

    def within(self, a: np.ndarray) -> np.ndarray:
        return a - (np.bincount(self.k, self.w * a) / self.W)[self.k]

    def sums(self, v: str, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        x = self.x[v]
        return tuple(np.bincount(self.k, self.w * a, minlength=self.n) for a in (x * y, x * x, y * y))

    def slope(self, v: str, y: np.ndarray, pick: np.ndarray) -> tuple[float, float, float]:
        sxy, sxx, _ = self.sums(v, y)
        boot = sxy[pick].sum(1) / sxx[pick].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        return float(sxy.sum() / sxx.sum()), float(lo), float(hi)

    def forward(self, v: str, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, list[float]]:
        """Per test team-season: squared error with the gap (slope from earlier seasons) and with none."""
        sxy, sxx, syy = self.sums(v, y)
        with_, none, slopes = [], [], []
        for t in TEST:
            past, now = self.season < t, self.season == t
            b = sxy[past].sum() / sxx[past].sum()
            slopes.append(float(b))
            with_.append(syy[now] - 2 * b * sxy[now] + b * b * sxx[now])
            none.append(syy[now])
        return np.concatenate(with_), np.concatenate(none), slopes

    def versus(self, a: str, b: str, y: np.ndarray, pick: np.ndarray) -> tuple[float, float, float]:
        ea, e0, _ = self.forward(a, y)
        eb = self.forward(b, y)[0]
        boot = (eb[pick].sum(1) - ea[pick].sum(1)) / e0[pick].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        return float((eb.sum() - ea.sum()) / e0.sum()), float(lo), float(hi)

    def picks(self, draws: int, rng) -> tuple[np.ndarray, np.ndarray]:
        tests = int(np.isin(self.season, list(TEST)).sum())
        return rng.integers(0, self.n, (draws, self.n)), rng.integers(0, tests, (draws, tests))


def plant(g: Group, seed: int = 0) -> dict:
    """The share of random deals in which the planted size is found."""
    rng = np.random.default_rng(seed)
    w, W = g.w, g.W[g.k]
    z = g.within(g.y) * np.sqrt(w / (1 - w / W))  # equal spread whatever the stint's size
    found = {"A": 0, **{f"{a}>{b}": 0.0 for a, b in PAIRS}}
    for _ in range(DEALS):
        noise = rng.permutation(z) / np.sqrt(w)
        pick_all, pick_test = g.picks(DRAWS_SIM, rng)
        world = {v: g.within(noise + SLOPE * g.x[v]) for v in VERSIONS}
        found["A"] += g.slope("3", world["3"], pick_all)[1] > 0
        for a, b in PAIRS:
            hit = (g.versus(a, b, world[a], pick_test)[1] > 0) + (g.versus(b, a, world[b], pick_test)[1] > 0)
            found[f"{a}>{b}"] += hit / 2
    return {k: float(v) / DEALS for k, v in found.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant", action="store_true")
    args = ap.parse_args()
    s, notes = stints()
    lines = list(notes)
    jpath = HERE / "qb_change_plant.json"
    if args.plant:
        seen = {}
        for name in GROUPS:
            g = Group(s, name)
            seen[name] = plant(g)
            lines.append(f"\n{name}: {g.n} team-seasons, {g.stints} stints ({int(np.isin(g.season, list(TEST)).sum())} team-seasons in 2019-2024)")
            lines.append(f"  A, a true slope of {SLOPE} on version 3's gap is found: {seen[name]['A']:.0%}")
            lines += [f"  B, {VERSIONS[a]} against {VERSIONS[b]}, the true one is found to be better: {seen[name][f'{a}>{b}']:.0%}" for a, b in PAIRS]
        jpath.write_text(json.dumps(seen, indent=1), encoding="utf-8")
        out = "qb_change_plant.txt"
    else:
        seen = json.loads(jpath.read_text(encoding="utf-8"))
        rng = np.random.default_rng(1)
        for name in GROUPS:
            g = Group(s, name)
            pick_all, pick_test = g.picks(DRAWS, rng)
            y = g.within(g.y)
            lines.append(f"\n{name}: {g.n} team-seasons, {g.stints} stints")
            if seen[name]["A"] < SEE:
                lines.append(f"  A: can't see it ({seen[name]['A']:.0%}): not opened")
            else:
                for v, label in VERSIONS.items():
                    b, lo, hi = g.slope(v, y, pick_all)
                    e, e0, slopes = g.forward(v, y)
                    lines.append(f"  A, {label}: slope {b:+.2f} (90% {lo:+.2f} to {hi:+.2f}); walk-forward 2019-2024 gain over no gap {100 * (1 - e.sum() / e0.sum()):+.1f}%; slopes used {min(slopes):+.2f} to {max(slopes):+.2f}")
            for a, b in PAIRS:
                share = seen[name][f"{a}>{b}"]
                if share < SEE:
                    lines.append(f"  B, {VERSIONS[a]} against {VERSIONS[b]}: can't see it ({share:.0%}): not opened")
                else:
                    d, lo, hi = g.versus(a, b, y, pick_test)
                    lines.append(f"  B, {VERSIONS[a]} less {VERSIONS[b]}: {100 * d:+.2f} points (90% {100 * lo:+.2f} to {100 * hi:+.2f})")
        out = "qb_change.txt"
    print("\n".join(lines))
    (HERE / out).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
