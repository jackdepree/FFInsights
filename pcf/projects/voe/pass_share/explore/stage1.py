# ruff: noqa: E501
"""Stage 1, the share fit (RULES.md). `calib`, then `plant A|B [draws]`; after both are read,
`open` (real shares) and `ranges` (their bootstrap).
"""

from __future__ import annotations

import json
import sys
import time

import common as C
import numpy as np
import polars as pl

c = pl.col
TRUTH = {"A": 0.53, "B": 0.25}  # the passer's share of passer + receiver (RULES)
DESIGN = 0.20


def part_rows(part: str, q: pl.DataFrame | None = None) -> pl.DataFrame:
    """The plays a part is fit on: every target (A), completions (B)."""
    q = C.plays() if q is None else q
    f = q.filter("targeted")
    return f.filter(c("comp") == 1) if part.startswith("B") else f


class Noise:
    def __init__(self, f: pl.DataFrame, col: str):
        self.y = f[col].to_numpy().astype(float)
        self.season = f["season"].to_numpy()
        self.game = (f["game_id"] + f["team"]).to_numpy().astype(str)

    def draw(self, rng) -> np.ndarray:
        out = np.empty_like(self.y)
        for s in np.unique(self.season):
            m = self.season == s
            out[m] = C.shuffle_games(self.y[m], self.game[m], rng)
        return out


class Repeats:
    """Full-credit season means: their spread and season-to-season repeat (passers 200+, receivers 50+)."""

    def __init__(self, f: pl.DataFrame):
        self.who = []
        for col, floor in (("q", 200), ("r", 50)):
            key = C.codes(f[col].to_numpy().astype(str), f["season"].to_numpy())
            n = np.bincount(key)
            first = np.unique(key, return_index=True)[1]
            ids = f[col].to_numpy()[first]
            seas = f["season"].to_numpy()[first]
            where = {(i, s): k for k, (i, s, m) in enumerate(zip(ids, seas, n, strict=True)) if m >= floor}
            a, b = zip(*[(k, where[(i, s + 1)]) for (i, s), k in where.items() if (i, s + 1) in where], strict=True)
            self.who.append((key, n, np.array(sorted(where.values())), np.array(a), np.array(b)))

    def __call__(self, y: np.ndarray) -> tuple[float, float]:
        var, rep = [], []
        for key, n, keep, a, b in self.who:
            m = np.bincount(key, weights=y) / n
            var.append(np.var(m[keep]))
            rep.append(np.corrcoef(m[a], m[b])[0, 1])
        return float(np.mean(var)), float(np.mean(rep))


def calibrate(part: str) -> dict:
    f = part_rows(part)
    d, noise, rep = C.Design(f), Noise(f, part[0]), Repeats(f)
    v0, r0 = rep(noise.y)
    s2 = float(np.var(noise.y))
    best = None
    for frac in (0.002, 0.004, 0.007, 0.01, 0.015, 0.022, 0.03, 0.045, 0.065):
        for lasting in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 0.97):
            tv = C.truth_var(TRUTH[part[0]], DESIGN, frac * s2, lasting)
            got = np.array([rep(noise.draw(rng) + C.effects(d, tv, rng))
                            for rng in (np.random.default_rng(k) for k in range(8))]).mean(0)  # fmt: skip
            miss = abs(np.log(got[0] / v0)) / 0.2 + abs(got[1] - r0) / 0.05
            if best is None or miss < best["miss"]:
                best = {"miss": float(miss), "total": frac * s2, "frac": frac, "lasting": lasting,
                        "var_real": v0, "rep_real": r0, "var_sim": float(got[0]), "rep_sim": float(got[1])}  # fmt: skip
    return best


def plant(part: str, draws: int) -> None:
    cal = json.loads((C.OUT / "calib.json").read_text())[part]
    f = part_rows(part)
    d, noise = C.Design(f), Noise(f, part)
    tv = C.truth_var(TRUTH[part], DESIGN, cal["total"], cal["lasting"])
    truth = C.shares(tv)
    rows, t0 = [], time.time()
    for i in range(draws):
        rng = np.random.default_rng(1000 + i)
        res = C.fit(d, noise.draw(rng) + C.effects(d, tv, rng))
        rows.append(C.shares(res["var"]))
        if i % 5 == 0 or i == draws - 1:
            print(f"{part} draw {i + 1}/{draws}, {time.time() - t0:.0f}s", flush=True)
        (C.OUT / f"plant1_{part}.json").write_text(json.dumps({"truth": truth, "draws": rows}))
    report(part)


def report(part: str) -> None:
    x = json.loads((C.OUT / f"plant1_{part}.json").read_text())
    truth, rows = x["truth"], x["draws"]
    got = {k: np.array([r[k] for r in rows]) for k in truth}
    three = ("passer", "receiver", "design")
    for k in truth:
        print(f"  {part} {k}: truth {truth[k]:.3f}, mean {got[k].mean():.3f}, middle 80% {np.quantile(got[k], .1):.3f} to {np.quantile(got[k], .9):.3f}, within .10 in {np.mean(np.abs(got[k] - truth[k]) <= .1):.0%}")
    all3 = np.all([np.abs(got[k] - truth[k]) <= 0.1 for k in three], axis=0).mean()
    ok3 = all(abs(got[k].mean() - truth[k]) <= 0.07 for k in three) and all3 >= 0.6
    oks = abs(got["split"].mean() - truth["split"]) <= 0.07 and np.mean(np.abs(got["split"] - truth["split"]) <= 0.1) >= 0.6
    print(f"  {part}: all three within .10 in {all3:.0%}; three-share plant {'PASSES' if ok3 else 'FAILS'}; split plant {'PASSES' if oks else 'FAILS'} ({len(rows)} draws)")


# ---------------------------------------------------------------- the real shares
def one(f: pl.DataFrame, col: str, terms=C.TERMS) -> dict:
    res = C.fit(C.Design(f), f[col].to_numpy().astype(float), terms=terms)
    return {"shares": C.shares(res["var"]), "var": res["var"], "sigma2": res["sigma2"], "n": f.height}


def open_() -> None:
    q = C.plays()
    ftn = C.read("play/ftn", 2022).select("game_id", c("play_id").cast(pl.Int64), "is_screen_pass")
    out = {}
    for part in ("A", "B", "A2", "B2"):
        f = part_rows(part, q)
        out[f"{part}|all"] = one(f, part)
        for s in range(2019, 2025):  # the windows the deciding test uses: seasons before s
            out[f"{part}|through {s - 1}"] = one(f.filter(c("season") < s), part)
        print(part, "windows done", flush=True)
    for part in ("A", "B"):
        f = part_rows(part, q)
        for s in range(2016, 2025):  # one season: lasting and season spreads can't be told apart
            out[f"{part}|season {s}"] = one(f.filter(c("season") == s), part, terms=("qs", "rs", "ts"))
        for pos in ("WR", "TE", "RB"):
            out[f"{part}|{pos}"] = one(f.filter(c("pos") == pos), part)
        out[f"{part}|screens"] = one(f.join(ftn, on=["game_id", "play_id"]).filter(c("is_screen_pass")), part)
        out[f"{part}|not screens"] = one(f.join(ftn, on=["game_id", "play_id"]).filter(~c("is_screen_pass")), part)
        print(part, "cuts done", flush=True)
    (C.OUT / "stage1_shares.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        s, var = v["shares"], v["var"]
        swap = {n: np.sqrt(var[a] + var[b]) for n, (a, b) in C.PAIR.items()}
        print(f"{k:22s} n={v['n']:6d} passer {s['passer']:.3f} receiver {s['receiver']:.3f} design {s['design']:.3f} split {s['split']:.3f} | spread a play " +
              " ".join(f"{n} {x:.3f}" for n, x in swap.items()))  # fmt: skip
    move = [(k, n, out[k]["shares"][n] - out[k.replace(k[0], k[0] + "2", 1)]["shares"][n])
            for k in out if k.split("|")[0] in ("A", "B") and k.replace(k[0], k[0] + "2", 1) in out
            for n in ("passer", "receiver", "design", "split")]  # fmt: skip
    worst = max(move, key=lambda m: abs(m[2]))
    print(f"other order: largest move {worst[2]:+.3f} ({worst[1]}, {worst[0]})")


def ranges(part: str, draws: int = 100) -> None:
    real = json.loads((C.OUT / "stage1_shares.json").read_text())[f"{part}|all"]
    f = part_rows(part)
    d, noise = C.Design(f), Noise(f, part)
    rows = []
    for i in range(draws):
        rng = np.random.default_rng(5000 + i)
        res = C.fit(d, noise.draw(rng) + C.effects(d, real["var"], rng))
        rows.append(C.shares(res["var"]))
        if i % 10 == 0:
            print(f"{part} range draw {i + 1}/{draws}", flush=True)
    (C.OUT / f"stage1_ranges_{part}.json").write_text(json.dumps(rows))
    for k in rows[0]:
        x = np.array([r[k] for r in rows])
        print(f"  {part} {k}: {real['shares'][k]:.3f}, 80% {np.quantile(x, .1):.3f} to {np.quantile(x, .9):.3f}, 90% {np.quantile(x, .05):.3f} to {np.quantile(x, .95):.3f}")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "calib":
        out = {p: calibrate(p) for p in ("A", "B")}
        (C.OUT / "calib.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
    elif what == "plant":
        plant(sys.argv[2], int(sys.argv[3]))
    elif what == "open":
        open_()
    elif what == "ranges":
        ranges(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 100)
