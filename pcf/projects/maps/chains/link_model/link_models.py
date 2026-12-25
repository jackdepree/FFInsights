"""The rivals and the four models of METHOD.md. A model is fit on rows of the input table that
carry a measured value (r, se) and forecasts rows that need not. This file reads inputs.csv,
stats.csv and links_open.csv, nothing else of the link grid."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import polars as pl
import torch
from sklearn.ensemble import HistGradientBoostingRegressor

c = pl.col
HERE = Path(__file__).resolve().parent
WORDS = ["count", "event", "per", "source", "choices", "sign"]  # a stat's spelling
REPEATS = ["within_a", "next_a", "within_b", "next_b"]
POSITIONS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]
KEYS = ["position", "a", "b"]
FLOOR = 0.05  # added to every se before weighting
SEEDS = 5


def weights(se: np.ndarray) -> np.ndarray:
    return 1.0 / (se**2 + FLOOR**2)


def score(pred: np.ndarray, r: np.ndarray, se: np.ndarray) -> float:
    w = weights(se)
    return float(np.sum(w * (pred - r) ** 2) / np.sum(w))


# ---------------------------------------------------------------- the tables
def load() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(labelled, unlabelled): the open train and tune links that count, with r and se; and every
    other input row, which has no value here."""
    inputs = pl.read_csv(HERE / "inputs.csv", infer_schema_length=None).with_columns(
        c("ceo").fill_null(""))  # "", "copy" or "claim"
    opened = pl.read_csv(HERE / "links_open.csv").select(*KEYS, "r", "se")
    labelled = inputs.join(opened, on=KEYS, how="inner", maintain_order="left")
    assert set(labelled["part"]) <= {"train", "tune"} and (labelled["ceo"] == "").all()
    targets = inputs.filter(c("part").is_in(["final", "half", "ceo"]) | (c("ceo") != ""))
    assert targets.join(opened, on=KEYS, how="semi").height == 0
    return labelled.filter(c("excluded") == 0), targets


def spellings() -> dict[str, dict]:
    with open(HERE / "stats.csv", encoding="utf-8") as f:
        return {s["stat"]: {k: str(s[k]) for k in WORDS} for s in csv.DictReader(f)}


def shuffled(sp: dict[str, dict], seed: int) -> dict[str, dict]:
    """Whole spellings dealt to the wrong stats; position and the numeric inputs stay."""
    names = sorted(sp)
    order = np.random.default_rng(seed).permutation(len(names))
    return {n: sp[names[j]] for n, j in zip(names, order)}


class Coder:
    """One-hot columns for the parts of a spelling, fixed from the whole vocabulary."""

    def __init__(self, sp: dict[str, dict]):
        self.levels = {k: sorted({s[k] for s in sp.values()}) for k in WORDS}

    def parts(self, stats: list, sp: dict) -> np.ndarray:
        return np.array([[float(sp[s][k] == v) for k, vals in self.levels.items() for v in vals]
                         for s in stats])


def position_columns(rows: pl.DataFrame) -> np.ndarray:
    return np.array([[float(p == q) for q in POSITIONS] for p in rows["position"]])


class Numbers:
    """The numeric inputs, blanks filled with the training mean (with a flag for each)."""

    def __init__(self, train: pl.DataFrame):
        self.fill = {k: float(train[k].mean()) for k in REPEATS}

    def get(self, rows: pl.DataFrame) -> dict[str, np.ndarray]:
        out = {}
        for k in REPEATS:
            v = rows[k].cast(pl.Float64).to_numpy().astype(float)
            miss = ~np.isfinite(v)
            out[k] = np.where(miss, self.fill[k], v)
            out[f"{k}_blank"] = miss.astype(float)
        out["r_ab"] = rows["r_ab"].to_numpy().astype(float)
        out["logn"] = np.log(rows["n"].to_numpy().astype(float))
        return out


# ---------------------------------------------------------------- rivals
class Zero:
    def __init__(self, train):
        pass

    def predict(self, rows):
        return np.zeros(rows.height)


class Average:
    """The weighted mean of the training links at the position."""

    def __init__(self, train):
        t = train.with_columns(w=pl.Series(weights(train["se"].to_numpy())))
        self.pos = dict(t.group_by("position").agg((c("r") * c("w")).sum() / c("w").sum())
                        .iter_rows())
        w, r = weights(train["se"].to_numpy()), train["r"].to_numpy()
        self.all = float(np.sum(w * r) / np.sum(w))

    def predict(self, rows):
        return np.array([self.pos.get(p, self.all) for p in rows["position"]])


VARIANTS = [("next", False), ("next", True), ("both", False), ("both", True)]


def smart_terms(x: dict, rows: pl.DataFrame, variant) -> np.ndarray:
    kind, by_position = variant
    reps = ["next_a", "next_b"] if kind == "next" else REPEATS
    cols = [x[k] for k in reps] + [x["r_ab"]] + [x["r_ab"] * x[k] for k in reps]
    base = position_columns(rows) if by_position else np.ones((rows.height, 1))
    return np.column_stack([base, *cols])


def solve(X: np.ndarray, y: np.ndarray, w: np.ndarray, pen: np.ndarray) -> np.ndarray:
    Xw = X * w[:, None]
    return np.linalg.solve(X.T @ Xw + np.diag(pen), Xw.T @ y)


class Smart:
    """Weighted least squares on the two stats' repeats, r_ab and their products."""

    def __init__(self, train, variant):
        self.variant, self.numbers = variant, Numbers(train)
        w = weights(train["se"].to_numpy())
        X = smart_terms(self.numbers.get(train), train, variant)
        # the tiny penalty only settles position columns with no training links
        self.b = solve(X, train["r"].to_numpy(), w / w.mean(), np.full(X.shape[1], 1e-8))

    def predict(self, rows):
        return smart_terms(self.numbers.get(rows), rows, self.variant) @ self.b


# ---------------------------------------------------------------- models
class Base:
    """What every model shares: the smart rule, the numbers and the spellings."""

    def __init__(self, train, sp, coder, variant):
        self.sp, self.coder, self.variant = sp, coder, variant
        self.numbers = Numbers(train)
        w = weights(train["se"].to_numpy())
        self.w = w / w.mean()
        self.y = train["r"].to_numpy()
        self.smart = Smart(train, variant)

    def parts(self, rows):
        return (self.coder.parts(rows["a"].to_list(), self.sp),
                self.coder.parts(rows["b"].to_list(), self.sp))

    def extras(self, rows):
        x = self.numbers.get(rows)
        return np.column_stack([x["logn"], *[x[f"{k}_blank"] for k in REPEATS]])

    def features(self, rows):
        """All inputs, for the models that fit the smart rule's errors."""
        x = self.numbers.get(rows)
        A, B = self.parts(rows)
        nums = np.column_stack([x[k] for k in [*REPEATS, "r_ab"]])
        return np.column_stack([nums, self.extras(rows), position_columns(rows), A, B])


class Ridge(Base):
    def __init__(self, train, sp, coder, variant, lam: float):
        super().__init__(train, sp, coder, variant)
        X, self.free = self.design(train)
        pen = np.where(np.arange(X.shape[1]) < self.free, 1e-8, lam)
        self.lam, self.pen, self.X = lam, pen, X
        self.b = solve(X, self.y, self.w, pen)

    def design(self, rows):
        S = smart_terms(self.numbers.get(rows), rows, self.variant)
        A, B = self.parts(rows)
        return np.column_stack([S, A, B, position_columns(rows), self.extras(rows)]), S.shape[1]

    def predict(self, rows):
        return self.design(rows)[0] @ self.b


class Lowrank(Ridge):
    """Ridge plus sum_k (A's parts . U_k)(B's parts . V_k), fit in turns."""

    def __init__(self, train, sp, coder, variant, lam: float, k: int, lam_uv: float,
                 iters: int = 30):
        super().__init__(train, sp, coder, variant, lam)
        A, B = self.parts(train)
        rng = np.random.default_rng(2026)
        U = np.zeros((A.shape[1], k))
        V = rng.normal(0, 0.1, (B.shape[1], k))
        pen = np.full(A.shape[1] * k, lam_uv)
        rows = len(self.y)
        for _ in range(iters):
            rest = self.y - self.X @ self.b
            D = (A[:, :, None] * (B @ V)[:, None, :]).reshape(rows, -1)
            U = solve(D, rest, self.w, pen).reshape(U.shape)
            D = (B[:, :, None] * (A @ U)[:, None, :]).reshape(rows, -1)
            V = solve(D, rest, self.w, pen).reshape(V.shape)
            self.b = solve(self.X, self.y - ((A @ U) * (B @ V)).sum(1), self.w, self.pen)
        self.U, self.V = U, V

    def predict(self, rows):
        A, B = self.parts(rows)
        return super().predict(rows) + ((A @ self.U) * (B @ self.V)).sum(1)


class Trees(Base):
    def __init__(self, train, sp, coder, variant, lr: float, leaves: int, min_leaf: int,
                 iters: int):
        super().__init__(train, sp, coder, variant)
        self.model = HistGradientBoostingRegressor(
            learning_rate=lr, max_leaf_nodes=leaves, min_samples_leaf=min_leaf, max_iter=iters,
            early_stopping=False, random_state=2026)
        self.model.fit(self.features(train), self.y - self.smart.predict(train),
                       sample_weight=self.w)

    def predict(self, rows):
        return self.smart.predict(rows) + self.model.predict(self.features(rows))


class Network(Base):
    """Two hidden layers, trained from scratch on the smart rule's errors, 5 seeds averaged."""

    def __init__(self, train, sp, coder, variant, hidden: int, decay: float, epochs: int):
        super().__init__(train, sp, coder, variant)
        F = self.features(train)
        self.mean, sd = F.mean(0), F.std(0)
        # numbers are standardised; yes/no columns are left alone
        self.num = np.arange(F.shape[1]) < 10
        self.mean = np.where(self.num, self.mean, 0.0)
        self.sd = np.where(self.num & (sd > 1e-9), sd, 1.0)
        X = torch.tensor((F - self.mean) / self.sd, dtype=torch.float32)
        y = torch.tensor(self.y - self.smart.predict(train), dtype=torch.float32)
        w = torch.tensor(self.w, dtype=torch.float32)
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

    def predict(self, rows):
        X = torch.tensor((self.features(rows) - self.mean) / self.sd, dtype=torch.float32)
        with torch.no_grad():
            out = torch.stack([net(X)[:, 0] for net in self.nets]).mean(0)
        return self.smart.predict(rows) + out.numpy().astype(float)


LADDER = ["ridge", "lowrank", "trees", "network"]
CLASSES = {"ridge": Ridge, "lowrank": Lowrank, "trees": Trees, "network": Network}


def grid(name: str, settings: dict) -> list[dict]:
    """`settings` holds the models already tuned (lowrank keeps ridge's own penalty)."""
    if name == "ridge":
        return [dict(lam=v) for v in (0.3, 1, 3, 10, 30, 100, 300, 1000)]
    if name == "lowrank":
        return [dict(lam=settings["ridge"]["lam"], k=k, lam_uv=v)
                for k in (1, 2, 3, 5) for v in (1, 3, 10, 30, 100, 300)]
    if name == "trees":
        return [dict(lr=lr, leaves=n, min_leaf=m, iters=i) for lr in (0.02, 0.05)
                for n in (7, 15, 31) for m in (20, 50, 200) for i in (50, 150, 400)]
    return [dict(hidden=h, decay=d, epochs=e)
            for h in (16, 32, 64) for d in (0.1, 1.0, 3.0) for e in (50, 150, 500)]
