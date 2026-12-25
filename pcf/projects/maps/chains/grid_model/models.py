"""The rivals and the four models of METHOD.md, cold and warm. Nothing here reads a file of
values: callers pass the training cells and the cells to forecast.

A cell is a row with stat, position, era, question, r, se and family. A warm row also has
`within` and `next`, the stat's own easy answers for that position and era (blank if none)."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import polars as pl
import torch

c = pl.col
HERE = Path(__file__).resolve().parent
QUESTIONS = ["within", "next", "moved", "inherit", "forecast"]
HARD = ["moved", "inherit", "forecast"]
WORDS = ["count", "event", "per", "source", "choices", "sign"]  # the stat's own words
FLOOR = 0.05  # added to every se before weighting
ITEM = ["stat", "position", "era"]
SEEDS = 5


def weights(se: np.ndarray) -> np.ndarray:
    return 1.0 / (se**2 + FLOOR**2)


def score(pred: np.ndarray, r: np.ndarray, se: np.ndarray) -> float:
    w = weights(se)
    return float(np.sum(w * (pred - r) ** 2) / np.sum(w))


# ---------------------------------------------------------------- spellings
def spellings() -> dict[str, dict]:
    with open(HERE / "stats.csv", encoding="utf-8") as f:
        return {s["stat"]: {k: str(s[k]) for k in WORDS} for s in csv.DictReader(f)}


def shuffled(sp: dict[str, dict], seed: int) -> dict[str, dict]:
    """Whole spellings dealt to the wrong stats. Position, era and question stay: the rival
    uses them too."""
    names = sorted(sp)
    order = np.random.default_rng(seed).permutation(len(names))
    return {n: sp[names[j]] for n, j in zip(names, order)}


class Coder:
    """One-hot columns for the parts, fixed from the whole vocabulary (no values used)."""

    def __init__(self, sp: dict[str, dict]):
        self.levels = {k: sorted({s[k] for s in sp.values()}) for k in WORDS}
        self.levels["position"] = ["DB", "DL", "K", "LB", "OL", "P", "QB", "RB", "TE",
                                   "TEAM_D", "TEAM_O", "WR"]
        self.levels["side"] = ["defence", "offence", "special"]
        self.levels["era"] = ["2006-2015", "2016-2024"]

    def parts(self, cells: pl.DataFrame, sp: dict[str, dict]) -> np.ndarray:
        rows = []
        for stat, pos, era in zip(cells["stat"], cells["position"], cells["era"]):
            word = dict(sp[stat], position=pos, era=era,
                        side="defence" if pos in ("DL", "LB", "DB", "TEAM_D")
                        else "special" if pos in ("K", "P") else "offence")
            rows.append([float(word[k] == v) for k, vals in self.levels.items() for v in vals])
        return np.array(rows).reshape(cells.height, sum(len(v) for v in self.levels.values()))


def q_index(cells: pl.DataFrame) -> np.ndarray:
    return np.array([QUESTIONS.index(q) for q in cells["question"]])


# ---------------------------------------------------------------- model 1: the average
class Mean:
    """The weighted average by question and position: the cold rival and everyone's start."""

    def __init__(self, train: pl.DataFrame):
        t = train.with_columns(w=pl.Series(weights(train["se"].to_numpy())))
        m = lambda by: {tuple(k): v for *k, v in t.group_by(by).agg(
            (c("r") * c("w")).sum() / c("w").sum()).iter_rows()}
        self.cell, self.q = m(["question", "position"]), m(["question"])

    def at(self, question, position) -> float:
        return self.cell.get((question, position), self.q.get((question,), 0.0))

    def predict(self, cells: pl.DataFrame) -> np.ndarray:
        return np.array([self.at(q, p) for q, p in zip(cells["question"], cells["position"])])


class Line:
    """The warm rival: one straight line per question from the stat's next-season repeat."""

    def __init__(self, train: pl.DataFrame):
        self.mean = Mean(train)
        self.fit = {}
        for q in HARD:
            f = train.filter((c("question") == q) & c("next").is_not_null())
            if f.height < 10:
                continue
            w = np.sqrt(weights(f["se"].to_numpy()))
            X = np.column_stack([np.ones(f.height), f["next"].to_numpy()])
            self.fit[q] = np.linalg.lstsq(X * w[:, None], f["r"].to_numpy() * w, rcond=None)[0]

    def predict(self, cells: pl.DataFrame) -> np.ndarray:
        out = self.mean.predict(cells)
        for i, (q, x) in enumerate(zip(cells["question"], cells["next"])):
            if x is not None and q in self.fit:
                out[i] = self.fit[q][0] + self.fit[q][1] * x
        return out


def ridge(X, y, w, lam: float) -> np.ndarray:
    Xw = X * w[:, None]
    return np.linalg.solve(X.T @ Xw + lam * np.eye(X.shape[1]), Xw.T @ y)


def easy_inputs(cells: pl.DataFrame, mean: Mean) -> np.ndarray:
    """within and next, each less its own average, and a flag for each when present."""
    cols = []
    for q in ("within", "next"):
        v = cells[q].to_list()
        cols.append([0.0 if x is None else x - mean.at(q, p)
                     for x, p in zip(v, cells["position"])])
        cols.append([float(x is not None) for x in v])
    return np.array(cols).T


class Ridge:
    """Model 2. Cold: the parts. Warm: the stat's other answers. Both on top of model 1."""

    def __init__(self, train, sp, coder, warm: bool, lam: float):
        self.sp, self.coder, self.warm, self.mean = sp, coder, warm, Mean(train)
        w = weights(train["se"].to_numpy())
        y = train["r"].to_numpy() - self.mean.predict(train)
        self.b = ridge(self.design(train), y, w / w.mean(), lam)

    def design(self, cells):
        Q = np.eye(len(QUESTIONS))[q_index(cells)]
        if self.warm:
            E = easy_inputs(cells, self.mean)
            return np.column_stack([Q[:, :, None].repeat(E.shape[1], 2).reshape(len(E), -1)
                                    * np.tile(E, len(QUESTIONS)), Q])
        P = self.coder.parts(cells, self.sp)
        inter = (Q[:, :, None] * P[:, None, :]).reshape(len(P), -1)
        return np.column_stack([P, inter, Q])

    def predict(self, cells):
        return self.mean.predict(cells) + self.design(cells) @ self.b


class Completion:
    """Model 3: a low-rank stat-by-question table. Each stat-position-era's factors are a map of
    its parts (W x) plus, warm only, its own factors (z) learned from the answers it does show."""

    def __init__(self, train, sp, coder, warm: bool, k: int, lam: float, lam_z: float = 0.0,
                 targets: pl.DataFrame | None = None, seed: int = 2026, iters: int = 40):
        self.sp, self.coder, self.warm, self.mean = sp, coder, warm, Mean(train)
        seen = train.select(*ITEM, "question", "r", "se")
        if warm and targets is not None:  # the targets' easy answers are known
            easy = []
            both = [x.select(*ITEM, "within", "within_se", "next", "next_se")
                    for x in (train, targets)]
            for q in ("within", "next"):
                t = pl.concat(both).filter(c(q).is_not_null()).unique(ITEM, maintain_order=True)
                easy.append(t.select(*ITEM, question=pl.lit(q), r=c(q), se=c(f"{q}_se")))
            seen = pl.concat([seen, *easy]).unique([*ITEM, "question"], keep="first",
                                                   maintain_order=True)
        items = seen.select(ITEM).unique(maintain_order=True)
        self.index = {tuple(r): i for i, r in enumerate(items.iter_rows())}
        X = np.column_stack([coder.parts(items, sp), np.ones(items.height)])
        i = np.array([self.index[tuple(r)] for r in seen.select(ITEM).iter_rows()])
        q = q_index(seen)
        y = seen["r"].to_numpy() - self.mean.predict(seen)
        w = weights(seen["se"].to_numpy())
        w = w / w.mean()
        rng = np.random.default_rng(seed)
        V = rng.normal(0, 0.1, (len(QUESTIONS), k))
        W = np.zeros((X.shape[1], k))
        Z = np.zeros((items.height, k))
        for _ in range(iters):
            # W: the parts map, given V and each stat's own factors
            D = (X[i][:, :, None] * V[q][:, None, :]).reshape(len(y), -1)
            W = ridge(D, y - (Z[i] * V[q]).sum(1), w, lam).reshape(X.shape[1], k)
            if warm:
                rest = y - (X[i] @ W * V[q]).sum(1)
                for a in range(items.height):
                    m = i == a
                    Z[a] = ridge(V[q[m]], rest[m], w[m], lam_z)
            F = X @ W + Z
            for j in range(len(QUESTIONS)):
                m = q == j
                if m.any():
                    V[j] = ridge(F[i[m]], y[m], w[m], lam)
        self.W, self.V, self.Z = W, V, Z

    def predict(self, cells):
        X = np.column_stack([self.coder.parts(cells, self.sp), np.ones(cells.height)])
        F = X @ self.W
        if self.warm:
            for n, key in enumerate(cells.select(ITEM).iter_rows()):
                if tuple(key) in self.index:
                    F[n] += self.Z[self.index[tuple(key)]]
        return self.mean.predict(cells) + (F * self.V[q_index(cells)]).sum(1)


class Network:
    """Model 4: two hidden layers over the parts and the question (warm: and the easy answers),
    trained from scratch on model 1's errors, averaged over 5 seeds."""

    def __init__(self, train, sp, coder, warm: bool, hidden: int, decay: float, epochs: int):
        self.sp, self.coder, self.warm, self.mean = sp, coder, warm, Mean(train)
        X = torch.tensor(self.design(train), dtype=torch.float32)
        y = torch.tensor(train["r"].to_numpy() - self.mean.predict(train), dtype=torch.float32)
        w = weights(train["se"].to_numpy())
        w = torch.tensor(w / w.mean(), dtype=torch.float32)
        self.nets = []
        for seed in range(SEEDS):
            torch.manual_seed(seed)
            net = torch.nn.Sequential(
                torch.nn.Linear(X.shape[1], hidden), torch.nn.ReLU(),
                torch.nn.Linear(hidden, hidden), torch.nn.ReLU(), torch.nn.Linear(hidden, 1))
            torch.nn.init.zeros_(net[-1].weight)
            torch.nn.init.zeros_(net[-1].bias)
            opt = torch.optim.AdamW(net.parameters(), lr=0.01, weight_decay=decay)
            for _ in range(epochs):
                opt.zero_grad()
                (w * (net(X)[:, 0] - y) ** 2).mean().backward()
                opt.step()
            self.nets.append(net)

    def design(self, cells):
        Q = np.eye(len(QUESTIONS))[q_index(cells)]
        cols = [self.coder.parts(cells, self.sp), Q]
        if self.warm:
            cols.append(easy_inputs(cells, self.mean))
        return np.column_stack(cols)

    def predict(self, cells):
        X = torch.tensor(self.design(cells), dtype=torch.float32)
        with torch.no_grad():
            out = torch.stack([net(X)[:, 0] for net in self.nets]).mean(0)
        return self.mean.predict(cells) + out.numpy().astype(float)


GRIDS = {
    "ridge": [dict(lam=v) for v in (0.3, 1, 3, 10, 30, 100, 300)],
    "completion_cold": [dict(k=k, lam=v) for k in (1, 2, 3, 5) for v in (1, 3, 10, 30, 100)],
    "completion_warm": [dict(k=k, lam=v, lam_z=z) for k in (1, 2, 3)
                        for v in (3, 10, 30) for z in (1, 3, 10, 30)],
    "network": [dict(hidden=h, decay=d, epochs=e)
                for h in (16, 32, 64) for d in (0.1, 1.0, 3.0) for e in (50, 150, 500)],
}
LADDER = ["mean", "ridge", "completion", "network"]


def build(name: str, train, targets, sp, coder, warm: bool, setting: dict):
    if name == "mean":
        return Mean(train)
    if name == "ridge":
        return Ridge(train, sp, coder, warm, **setting)
    if name == "completion":
        return Completion(train, sp, coder, warm, targets=targets, **setting)
    return Network(train, sp, coder, warm, **setting)


def grid_of(name: str, warm: bool) -> list[dict]:
    if name == "mean":
        return [{}]
    if name == "completion":
        return GRIDS["completion_warm" if warm else "completion_cold"]
    return GRIDS[name]


# ---------------------------------------------------------------- warm rows
def with_easy(cells: pl.DataFrame, easy: pl.DataFrame) -> pl.DataFrame:
    """Join each cell's own within and next (value and se) from `easy` cells."""
    for q in ("within", "next"):
        e = easy.filter(c("question") == q).select(*ITEM, c("r").alias(q),
                                                   c("se").alias(f"{q}_se"))
        cells = cells.join(e, on=ITEM, how="left", maintain_order="left")
    return cells


def family_interval(a: np.ndarray, b: np.ndarray, r, se, fam, draws: int = 2000,
                    seed: int = 2026) -> tuple[float, float, float]:
    """Error of `a` less error of `b` (positive: b is better) with its 95% interval from
    resampling families."""
    w = weights(se)
    names, inv = np.unique(np.asarray(fam), return_inverse=True)
    num = np.bincount(inv, w * ((a - r) ** 2 - (b - r) ** 2))
    den = np.bincount(inv, w)
    pick = np.random.default_rng(seed).integers(0, len(names), (draws, len(names)))
    boot = num[pick].sum(1) / den[pick].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return float(num.sum() / den.sum()), float(lo), float(hi)
