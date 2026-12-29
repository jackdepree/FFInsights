# ruff: noqa: E501
"""Stage 2, the deciding test (RULES.md): next season's targeted plays of new passer-receiver pairs,
forecast by (a) a flat half with one slope, (b) a flat half with two slopes, (c) learned shares with
one slope. `plant [draws]` uses the TRUE shares (an upper limit on power, see READINGS); `open`
runs the real answer.
"""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import polars as pl
import stage1 as S1

c = pl.col
SEASONS = np.arange(2016, 2025)
TEST = range(2019, 2025)
W = (1.0, 0.5, 0.25)  # the three seasons before (VOE's pooling)
K = {"q": 200.0, "r": 60.0}
BOOT = 2000


class Base:
    """The fixed map: targets, pairs, teams. Values and outcomes are recomputed for any y."""

    def __init__(self, q: pl.DataFrame):
        f = q.filter("targeted")
        self.f = f
        self.si = f["season"].to_numpy() - 2016
        self.ids, self.pi, self.n_by = {}, {}, {}
        for role in ("q", "r"):
            ids, idx = np.unique(f[role].to_numpy().astype(str), return_inverse=True)
            self.ids[role], self.pi[role] = ids, idx
            self.n_by[role] = self._sum(role, np.ones(f.height))
        pair = C.codes(f["q"].to_numpy().astype(str), f["r"].to_numpy().astype(str), self.si)
        self.cell = pair
        first = np.unique(pair, return_index=True)[1]
        self.n = np.bincount(pair).astype(float)
        self.season = self.si[first]
        self.qi, self.ri = self.pi["q"][first], self.pi["r"][first]
        self.pos = f["pos"].to_numpy()[first]
        # the pair's team, and whether the receiver changed main team since the season before
        team = np.unique(f["team"].to_numpy().astype(str), return_inverse=True)[1]
        self.team = team[first]
        main = np.full((len(self.ids["r"]), 9), -1)
        counts = np.zeros((len(self.ids["r"]), 9, team.max() + 1))
        np.add.at(counts, (self.pi["r"], self.si, team), 1)
        main[counts.sum(2) > 0] = counts.argmax(2)[counts.sum(2) > 0]
        prev = np.where(self.season > 0, main[self.ri, np.maximum(self.season - 1, 0)], -1)
        self.moved = (prev >= 0) & (prev != self.team)
        have = set(zip(self.qi, self.ri, self.season, strict=True))
        self.new = np.array([not any((a, b, s - k) in have for k in (1, 2, 3))
                             for a, b, s in zip(self.qi, self.ri, self.season, strict=True)])  # fmt: skip
        seen = {role: self.pooled_n(role) for role in ("q", "r")}
        self.seen = (seen["q"][self.qi, self.season] > 0) & (seen["r"][self.ri, self.season] > 0)

    def _sum(self, role: str, x: np.ndarray) -> np.ndarray:
        out = np.zeros((len(self.ids[role]), 9))
        np.add.at(out, (self.pi[role], self.si), x)
        return out

    @staticmethod
    def pool(m: np.ndarray) -> np.ndarray:
        """Column t: the seasons before t, weighted."""
        out = np.zeros_like(m)
        for k, w in enumerate(W, start=1):
            out[:, k:] += w * m[:, :-k]
        return out

    def pooled_n(self, role: str) -> np.ndarray:
        return self.pool(self.n_by[role])

    def value(self, role: str, x: np.ndarray, extra: tuple | None = None) -> np.ndarray:
        """Each pair's shrunk pooled value of `role` from per-play credit `x`; `extra`: (sum, n) by
        player and season of the plays he keeps whole (sacks, throws with no target)."""
        s, n = self._sum(role, x), self.n_by[role]
        if extra is not None:
            s, n = s + extra[0], n + extra[1]
        v = self.pool(s) / (self.pool(n) + K[role])
        return v[self.ri if role == "r" else self.qi, self.season]


# ---------------------------------------------------------------- what carries (RULES additions, point 6)
FLOOR = 10  # targets on each side of a comparison


class Carry:
    """The same men and games for any split: each man's plays by (season, odd/even game of his)."""

    def __init__(self, f: pl.DataFrame):
        self.season = f["season"].to_numpy()
        team = np.unique(f["team"].to_numpy().astype(str), return_inverse=True)[1]
        game = np.unique((f["season"].cast(pl.String) + "|" + f["week"].cast(pl.String).str.zfill(2)).to_numpy().astype(str), return_inverse=True)[1]
        self.men = {}
        for role in ("q", "r"):
            ids, idx = np.unique(f[role].to_numpy().astype(str), return_inverse=True)
            key = idx * 9 + self.season - 2016
            pairs = np.unique(np.stack([key, game], 1), axis=0)  # his games, in order
            rank = np.arange(len(pairs)) - np.searchsorted(pairs[:, 0], pairs[:, 0])
            at = np.searchsorted(pairs[:, 0] * 10_000 + pairs[:, 1], key * 10_000 + game)
            size = len(ids) * 9
            counts = np.zeros((size, team.max() + 1))
            np.add.at(counts, (key, team), 1)
            main = np.where(counts.sum(1) > 0, counts.argmax(1), -1).reshape(len(ids), 9)
            self.men[role] = {"key": key, "half": rank[at] % 2, "size": size, "main": main}

    def _means(self, role: str, x: np.ndarray, m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        k, size = self.men[role]["key"][m], self.men[role]["size"]
        n = np.bincount(k, minlength=size).reshape(-1, 9)
        return np.bincount(k, weights=x[m], minlength=size).reshape(-1, 9) / np.maximum(n, 1), n

    def pairs(self, role: str, credit) -> dict:
        """`credit(s)`: each play's value to this man under the split in use for season s. Returns the
        (before, after, weight, player) rows of both measures, 2019-2024."""
        info = self.men[role]
        move, odd = [], []
        for s in TEST:
            x, t = credit(s), s - 2016
            v, n = self._means(role, x, np.ones(len(x), bool))
            main = info["main"]
            keep = (n[:, t] >= FLOOR) & (n[:, t - 1] >= FLOOR) & (main[:, t] != main[:, t - 1])
            for i in np.flatnonzero(keep):
                move.append((v[i, t - 1], v[i, t], n[i, t - 1] * n[i, t] / (n[i, t - 1] + n[i, t]), i))
            (v0, n0), (v1, n1) = (self._means(role, x, info["half"] == h) for h in (0, 1))
            for i in np.flatnonzero((n0[:, t] >= FLOOR) & (n1[:, t] >= FLOOR)):
                odd.append((v0[i, t], v1[i, t], n0[i, t] * n1[i, t] / (n0[i, t] + n1[i, t]), i))
        return {"team_to_team": np.array(move), "game_to_game": np.array(odd)}


def corr(x: np.ndarray, count: np.ndarray) -> float:
    w = x[:, 2] * count
    a, b = x[:, 0] - np.average(x[:, 0], weights=w), x[:, 1] - np.average(x[:, 1], weights=w)
    return float((w * a * b).sum() / np.sqrt((w * a * a).sum() * (w * b * b).sum()))


def compare(new: dict, plain: dict, boot: int = 0, seed: int = 0) -> dict:
    """Correlation under the split less under the plain rule, on the same rows; ranges resample players."""
    out = {}
    for k in new:
        a, b = new[k], plain[k]
        one = np.ones(len(a))
        res = {"split": corr(a, one), "plain": corr(b, one), "n": len(a), "players": len(np.unique(a[:, 3]))}
        res["diff"] = res["split"] - res["plain"]
        if boot:
            ids, idx = np.unique(a[:, 3], return_inverse=True)
            rng = np.random.default_rng(seed)
            d = []
            for _ in range(boot):
                count = np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids))[idx]
                d.append(corr(a, count) - corr(b, count))
            res["range80"] = [float(np.quantile(d, 0.1)), float(np.quantile(d, 0.9))]
        out[k] = res
    return out


def carry(cv: Carry, A: np.ndarray, B: np.ndarray, shares: dict, boot: int = 0) -> dict:
    """Learned shares against half each, passers and receivers apart."""
    out = {}
    for j, role in enumerate(("q", "r")):
        new = cv.pairs(role, lambda s, j=j: shares[s]["A"][j] * A + shares[s]["B"][j] * B)
        plain = cv.pairs(role, lambda s: 0.5 * (A + B))
        out[role] = compare(new, plain, boot)
    return out


def carries(c_: dict) -> dict:
    return {f"carries_{role}_{k}": v["diff"] >= -1e-9 for role, d in c_.items() for k, v in d.items()}


def forecasts(b: Base, A: np.ndarray, B: np.ndarray, shares: dict, int_passer: bool = False, extra=None) -> dict:
    """shares[s][part] = (passer, receiver) for target season s. Returns each scheme's squared error
    per test pair, on the pairs that have both histories."""
    y = A + B
    out_y = np.bincount(b.cell, weights=y) / b.n
    ints = b.f["int"].to_numpy() == 1
    Yp, Yr = b.value("q", y if extra is None else 0.5 * y, extra), b.value("r", y if extra is None else 0.5 * y)
    se = {k: np.full(len(b.n), np.nan) for k in ("a", "b", "c")}
    slopes = {}
    for s in TEST:
        (pa, ra), (pb, rb) = shares[s]["A"], shares[s]["B"]
        xp, xr = pa * A + pb * B, ra * A + rb * B
        if int_passer:
            xp, xr = np.where(ints, y, xp), np.where(ints, 0.0, xr)
        Vc = b.value("q", xp, extra) + b.value("r", xr)
        fit = b.new & b.seen & (b.season >= 1) & (b.season < s - 2016)
        test = b.seen & (b.season == s - 2016)
        for name, X in (("a", [Yp + Yr]), ("b", [Yp, Yr]), ("c", [Vc])):
            M = np.column_stack([np.ones(len(b.n)), *X])
            w = np.sqrt(b.n[fit])
            coef = np.linalg.lstsq(M[fit] * w[:, None], out_y[fit] * w, rcond=None)[0]
            se[name][test] = b.n[test] * (out_y[test] - M[test] @ coef) ** 2
            slopes[(s, name)] = coef[1:].tolist()
    return {"se": se, "slopes": slopes}


def gain(b: Base, se: dict, over: str, mask: np.ndarray, seed: int = 0, boot: int = BOOT) -> dict:
    """1 - SSE(c) / SSE(over), with a 90% range from resampling teams, and each season's."""
    m = mask & ~np.isnan(se["c"])
    T = b.team.max() + 1
    num = np.bincount(b.team[m], weights=se["c"][m], minlength=T)
    den = np.bincount(b.team[m], weights=se[over][m], minlength=T)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, T, (boot, T))
    d = 1 - num[pick].sum(1) / den[pick].sum(1)
    by = {int(s): float(1 - se["c"][m & (b.season == s - 2016)].sum() / se[over][m & (b.season == s - 2016)].sum())
          for s in TEST if (m & (b.season == s - 2016)).any()}  # fmt: skip
    return {"gain": float(1 - num.sum() / den.sum()), "lo": float(np.quantile(d, 0.05)),
            "hi": float(np.quantile(d, 0.95)), "by_season": by, "pairs": int(m.sum()), "targets": int(b.n[m].sum())}  # fmt: skip


def rule(b: Base, se: dict, held: dict) -> dict:
    """`held`: the carry-over comparisons, which can only make a win harder."""
    ca, cb = gain(b, se, "a", b.new), gain(b, se, "b", b.new)
    al = gain(b, se, "a", np.ones(len(b.n), bool))
    ups = lambda g: sum(v > 0 for v in g["by_season"].values())  # noqa: E731
    parts = {"c_over_a_range_above_0": ca["lo"] > 0, "c_over_a_4_of_6": ups(ca) >= 4,
             "c_over_b_above_0": cb["gain"] > 0, "c_over_b_4_of_6": ups(cb) >= 4,
             "all_pairs_not_below_0": al["hi"] >= 0, **carries(held)}  # fmt: skip
    return {"pass": all(parts.values()), "parts": parts, "c_over_a": ca, "c_over_b": cb, "all_pairs_c_over_a": al}


# ---------------------------------------------------------------- planted
class Truth:
    """Synthetic parts on the real map: drifting passer, receiver and team effects plus team-game noise."""

    def __init__(self, b: Base, split: dict, design: float):
        cal = json.loads((C.OUT / "calib.json").read_text())
        self.n = b.f.height
        self.parts = {}
        for part in ("A", "B"):
            mask = (b.f["comp"] == 1).to_numpy() if part == "B" else np.ones(self.n, bool)
            f = b.f.filter(pl.Series(mask))
            tv = C.truth_var(split[part], design, cal[part]["total"], cal[part]["lasting"])
            self.parts[part] = (mask, C.Design(f), S1.Noise(f, part), tv)
        self.shares = {p: (C.shares(v[3])["passer"], C.shares(v[3])["receiver"]) for p, v in self.parts.items()}

    def draw(self, rng) -> dict:
        out = {}
        for part, (mask, d, noise, tv) in self.parts.items():
            x = np.zeros(self.n)
            x[mask] = noise.draw(rng) + C.effects(d, tv, rng)
            out[part] = x
        return out


def plant(draws: int) -> None:
    b = Base(C.plays())
    cv = Carry(b.f)
    t = Truth(b, S1.TRUTH, S1.DESIGN)
    shares = {s: t.shares for s in TEST}
    rows = []
    for i in range(draws):
        x = t.draw(np.random.default_rng(2000 + i))
        r = rule(b, forecasts(b, x["A"], x["B"], shares)["se"], carry(cv, x["A"], x["B"], shares))
        rows.append({"pass": r["pass"], **r["parts"], "ca": r["c_over_a"]["gain"], "cb": r["c_over_b"]["gain"]})
        if i % 20 == 0:
            print(f"draw {i + 1}/{draws}", flush=True)
    (C.OUT / "plant2.json").write_text(json.dumps({"shares": t.shares, "draws": rows}))
    print("true shares (passer, receiver):", t.shares)
    for k in rows[0]:
        x = np.array([r[k] for r in rows], float)
        if k in ("ca", "cb"):
            print(f"  gain {k}: mean {x.mean():+.4%}, middle 80% {np.quantile(x, .1):+.4%} to {np.quantile(x, .9):+.4%}")
        else:
            print(f"  {k}: {x.mean():.0%}")


# ---------------------------------------------------------------- real
def real_shares(key: str = "") -> dict:
    x = json.loads((C.OUT / "stage1_shares.json").read_text())
    return {s: {p: (x[f"{p}{key}|through {s - 1}"]["shares"]["passer"], x[f"{p}{key}|through {s - 1}"]["shares"]["receiver"])
                for p in ("A", "B")} for s in TEST}  # fmt: skip


def open_(split_only: bool) -> None:
    q = C.plays()
    b = Base(q)
    A, B = b.f["A"].to_numpy(), b.f["B"].to_numpy()
    sh = real_shares()
    if split_only:  # no design share: the passer-to-receiver split alone
        sh = {s: {p: (v[0] / (v[0] + v[1]), v[1] / (v[0] + v[1])) for p, v in d.items()} for s, d in sh.items()}
    main = forecasts(b, A, B, sh)
    held = carry(Carry(b.f), A, B, sh, boot=2000)
    out = {"shares": sh, "carry": held, "rule": rule(b, main["se"], held), "slopes": {f"{k[0]} {k[1]}": v for k, v in main["slopes"].items()}}
    cuts = {"new, receiver moved": b.new & b.moved, **{f"new, {p}": b.new & (b.pos == p) for p in ("WR", "TE", "RB")},
            "all pairs": np.ones(len(b.n), bool), "returning pairs": ~b.new}  # fmt: skip
    out["cuts"] = {k: {o: gain(b, main["se"], o, m) for o in ("a", "b")} for k, m in cuts.items()}
    # as VOE would ship it: the passer keeps sacks and throws with no target whole
    other = q.filter(~c("targeted") & c("q").is_not_null())
    known = {v: i for i, v in enumerate(b.ids["q"])}
    s_sum, s_n = np.zeros((len(b.ids["q"]), 9)), np.zeros((len(b.ids["q"]), 9))
    for pid, season, y in other.select("q", "season", "y").iter_rows():
        if pid in known:
            s_sum[known[pid], season - 2016] += y
            s_n[known[pid], season - 2016] += 1
    ship = forecasts(b, A, B, sh, extra=(s_sum, s_n))
    out["with sacks"] = {o: gain(b, ship["se"], o, b.new) for o in ("a", "b")}
    ip = forecasts(b, A, B, sh, int_passer=True)
    out["interceptions all to the passer"] = {o: gain(b, ip["se"], o, b.new) for o in ("a", "b")}
    (C.OUT / "stage2.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "plant":
        plant(int(sys.argv[2]))
    else:
        open_(split_only=len(sys.argv) > 2)
