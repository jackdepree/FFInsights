"""N17, the CEO's H71: a latent space of the 22 players. Odds and pass rules: N17_bets.md.

**The method** (the exploratory one): each player gets 8 numbers, learned by a small network that
reads only the sum of the offense's eleven, the sum of the defense's eleven and the situation, and
predicts six play outcomes at once. Embeddings used for a play in season u are learned from the
seasons before u (a three-season window, warm-started and rotated onto the last year's so the axes
keep their meaning). A ridge then forecasts each held-out play of season t from them, fit on the
seasons before t, beside the same ridge on the plus-minus sums (also last season's). Epochs and
the embeddings' weight decay are chosen on 2018 (before any test season). Five seeds.

Run from pcf/: <venv python> projects/retro/batches/n17_h71.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import polars as pl
import torch
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import Out, read_to_last  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402
from pcf.validation.compare import compare, compare_seeds  # noqa: E402

warnings.filterwarnings("ignore")
torch.set_num_threads(4)
c = pl.col
DIM, WINDOW, SEEDS = 8, 3, (0, 1, 2, 3, 4)
TEST = tuple(range(2019, 2025))
TARGETS = ["leftover", "sack", "completion", "air_yards", "yac", "first_down"]
out = Out("n17_h71")
t0 = time.time()

d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
on = V.on_with_plays(p, d["on_field"])
pm = V.plus_minus(on)

# ---------------------------------------------------------------- arrays
lists = on.group_by("game_id", "play_id", "side").agg(ids=c("gsis_id").sort())
wide = p.select("game_id", "play_id", "season", "week", "pass", "down", "ydstogo", "yardline_100", "resid",
                "sack", "complete_pass", "air_yards", "yards_after_catch", "first_down")  # fmt: skip
for side in ("offense", "defense"):
    wide = wide.join(lists.filter(c("side") == side).select("game_id", "play_id", c("ids").alias(side)), on=["game_id", "play_id"])
wide = wide.sort("season", "week", "game_id", "play_id")
players = sorted(on["gsis_id"].unique().to_list())
index = {g: i + 1 for i, g in enumerate(players)}
n_players = len(players)


def padded(col: str) -> np.ndarray:
    a = np.zeros((wide.height, 11), dtype=np.int64)
    for i, ids in enumerate(wide[col].to_list()):
        for j, g in enumerate(ids[:11]):
            a[i, j] = index[g]
    return a


OFF, DEF = padded("offense"), padded("defense")
season = wide["season"].to_numpy()
isp = wide["pass"].to_numpy() == 1
sack, comp = wide["sack"].to_numpy(), wide["complete_pass"].to_numpy()
Y = np.column_stack([wide["resid"], wide["sack"], wide["complete_pass"], wide["air_yards"], wide["yards_after_catch"], wide["first_down"]]).astype(np.float64)
M = np.column_stack([np.ones(len(season), bool), isp, isp & (sack == 0), isp & (sack == 0), isp & (comp == 1), np.ones(len(season), bool)])
Y = np.nan_to_num(Y)
sit = np.column_stack([wide["down"].fill_null(1), wide["ydstogo"].clip(1, 20), wide["yardline_100"], wide["pass"]]).astype(np.float64)
sit = (sit - sit[season <= 2017].mean(0)) / sit[season <= 2017].std(0)
out(f"{wide.height:,} plays with both elevens, {n_players:,} players, 2016-2024 ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------- the network
class Net(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = torch.nn.Embedding(n_players + 1, DIM, padding_idx=0)
        torch.nn.init.normal_(self.emb.weight, 0, 0.05)
        with torch.no_grad():
            self.emb.weight[0] = 0
        self.mlp = torch.nn.Sequential(torch.nn.Linear(2 * DIM + 4, 64), torch.nn.ReLU(), torch.nn.Linear(64, len(TARGETS)))

    def forward(self, off, de, s):
        return self.mlp(torch.cat([self.emb(off).sum(1), self.emb(de).sum(1), s], 1))


def tensors(rows: np.ndarray, mu: np.ndarray, sd: np.ndarray):
    return (torch.from_numpy(OFF[rows]), torch.from_numpy(DEF[rows]), torch.from_numpy(sit[rows]).float(),
            torch.from_numpy((Y[rows] - mu) / sd).float(), torch.from_numpy(M[rows].astype(np.float32)))  # fmt: skip


def loss_of(net, off, de, s, y, m):
    return (((net(off, de, s) - y) ** 2) * m).sum() / m.sum()


def train(last: int, seed: int, epochs: int, wd: float, init=None) -> Net:
    torch.manual_seed(seed)
    rows = np.flatnonzero((season <= last) & (season > last - WINDOW))
    mu = np.array([Y[rows][M[rows][:, k], k].mean() for k in range(len(TARGETS))])
    sd = np.array([Y[rows][M[rows][:, k], k].std() for k in range(len(TARGETS))])
    net = Net()
    if init is not None:
        with torch.no_grad():
            net.emb.weight.copy_(init.emb.weight)
    opt = torch.optim.AdamW([{"params": net.emb.parameters(), "weight_decay": wd}, {"params": net.mlp.parameters(), "weight_decay": 1e-3}], lr=5e-3)
    data = tensors(rows, mu, sd)
    g = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        order = torch.randperm(len(rows), generator=g)
        for b in order.split(2048):
            opt.zero_grad()
            loss_of(net, *(x[b] for x in data)).backward()
            opt.step()
    net.mu, net.sd = mu, sd
    return net


# nested choice on 2018, trained through 2017: no test season is read
best = None
for epochs in (3, 8, 20):
    for wd in (0.1, 0.5, 2.0):
        net = train(2017, 0, epochs, wd)
        rows = np.flatnonzero(season == 2018)
        with torch.no_grad():
            v = float(loss_of(net, *tensors(rows, net.mu, net.sd)))
        out(f"  choose: epochs {epochs}, embedding decay {wd}: 2018 standardized loss {v:.5f}")
        if best is None or v < best[0]:
            best = (v, epochs, wd)
_, EPOCHS, WD = best
out(f"chosen: epochs {EPOCHS}, decay {WD} ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------- embeddings by season, aligned
def rotation(new: np.ndarray, old: np.ndarray, ids: np.ndarray) -> np.ndarray:
    u, _, vt = np.linalg.svd(new[ids].T @ old[ids])
    return u @ vt


off_ids_by = {s: np.unique(OFF[season == s]) for s in range(2016, 2025)}
def_ids_by = {s: np.unique(DEF[season == s]) for s in range(2016, 2025)}


def embeddings(seed: int) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    """For each season u in 2017-2024: (offense table, defense table) learned from seasons < u."""
    out_, prev_net, prev = {}, None, None
    for u in range(2017, 2025):
        net = train(u - 1, seed, EPOCHS, WD, init=prev_net)
        e = net.emb.weight.detach().numpy().astype(np.float64)
        seen = np.zeros(len(e), bool)
        rows = (season <= u - 1) & (season > u - 1 - WINDOW)
        seen[np.unique(np.concatenate([OFF[rows].ravel(), DEF[rows].ravel()]))] = True
        e = np.where(seen[:, None], e, 0.0)
        e[0] = 0
        eo, ed = e.copy(), e.copy()
        if prev is not None:
            for k, (tab, ids_by) in enumerate(((eo, off_ids_by), (ed, def_ids_by))):
                ids = ids_by[u - 1]
                ids = ids[(ids > 0) & (np.abs(prev[k][ids]).sum(1) > 0) & seen[ids]]
                tab[:] = tab @ rotation(tab, prev[k], ids)
        out_[u], prev, prev_net = (eo, ed), (eo, ed), net
    return out_


# plus-minus sums from the season before
pm_tab = {}
for u in range(2017, 2025):
    a = np.zeros(n_players + 1)
    for g, v in pm.filter(c("season") == u - 1).select("gsis_id", "pm").iter_rows():
        if g in index:
            a[index[g]] = v
    pm_tab[u] = a


def feature_blocks(emb) -> tuple[np.ndarray, np.ndarray]:
    pms = np.zeros((len(season), 2))
    es = np.zeros((len(season), 2 * DIM))
    for u in range(2017, 2025):
        r = season == u
        pms[r, 0] = pm_tab[u][OFF[r]].sum(1)
        pms[r, 1] = pm_tab[u][DEF[r]].sum(1)
        if emb is not None:
            eo, ed = emb[u]
            es[r, :DIM] = eo[OFF[r]].sum(1)
            es[r, DIM:] = ed[DEF[r]].sum(1)
    return pms, es


def ridge_walk(X: np.ndarray, k: int) -> np.ndarray:
    """Season t's forecast of target k from a ridge on seasons 2017..t-1 (standardized inside)."""
    pred = np.full(len(season), np.nan)
    for t in TEST:
        tr = (season >= 2017) & (season < t) & M[:, k]
        te = (season == t) & M[:, k]
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-12
        A = (X[tr] - mu) / sd
        yc = Y[tr, k] - Y[tr, k].mean()
        b = np.linalg.solve(A.T @ A + 100.0 * np.eye(A.shape[1]), A.T @ yc)
        pred[te] = (X[te] - mu) / sd @ b + Y[tr, k].mean()
    return pred


keys = wide.select("game_id", "play_id", step=c("season") * 100 + c("week"), season="season")


def scored(pred: np.ndarray, k: int) -> pl.DataFrame:
    r = np.isfinite(pred)
    return keys.filter(pl.Series(r)).with_columns(loss=pl.Series((Y[r, k] - pred[r]) ** 2))


pms, _ = feature_blocks(None)
base = {k: scored(ridge_walk(np.column_stack([sit, pms]), k), k) for k in range(len(TARGETS))}
none = {k: scored(ridge_walk(sit, k), k) for k in range(len(TARGETS))}
with_e: dict = {k: [] for k in range(len(TARGETS))}
only_e: dict = {k: [] for k in range(len(TARGETS))}
trees: dict = {"base": None, "emb": []}


def trees_walk(X: np.ndarray) -> np.ndarray:
    pred = np.full(len(season), np.nan)
    for t in TEST:
        tr, te = (season >= 2017) & (season < t), season == t
        m = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.03, max_depth=3, min_samples_leaf=500, early_stopping=False, random_state=0)
        pred[te] = m.fit(X[tr], Y[tr, 0]).predict(X[te])
    return pred


trees["base"] = scored(trees_walk(np.column_stack([sit, pms])), 0)
for seed in SEEDS:
    emb = embeddings(seed)
    pms_, es = feature_blocks(emb)
    X1, Xe = np.column_stack([sit, pms_, es]), np.column_stack([sit, es])
    for k in range(len(TARGETS)):
        with_e[k].append(scored(ridge_walk(X1, k), k))
        only_e[k].append(scored(ridge_walk(Xe, k), k))
    trees["emb"].append(scored(trees_walk(X1), 0))
    out(f"  seed {seed} done ({time.time() - t0:.0f}s)")


def line(label: str, new: list, ref: pl.DataFrame):
    r = compare_seeds(new, [ref] * len(new), ["game_id", "play_id"], block="step")
    b = ref["loss"].mean()
    g, lo, hi = -100 * r.diff / b, -100 * r.hi / b, -100 * r.lo / b
    out(f"  {label}: {g:+.3f}% of squared error (90% {lo:+.3f} to {hi:+.3f}), {r.rows:,} plays, 5 seeds")
    return g, lo, hi


def per_season(new: list, ref: pl.DataFrame) -> dict:
    mean_new = pl.concat(new).group_by("game_id", "play_id", "season").agg(c("loss").mean())
    j = mean_new.join(ref.select("game_id", "play_id", base="loss"), on=["game_id", "play_id"])
    s = j.group_by("season").agg(g=100 * (1 - c("loss").sum() / c("base").sum())).sort("season")
    return dict(zip(s["season"].to_list(), s["g"].to_list(), strict=True))


out("\n== beside the plus-minus sums (what the embedding adds)")
adds = {}
for k, name in enumerate(TARGETS):
    adds[name] = line(name, with_e[k], base[k])
    by = per_season(with_e[k], base[k])
    out("      by season: " + ", ".join(f"{s} {v:+.3f}" for s, v in by.items()))
    out.season(f"H71 embedding beside plus-minus|{name}", by)
out("\n== against no player information at all (is it real?)")
reals = {name: line(name, with_e[k], none[k]) for k, name in enumerate(TARGETS)}
out("\n== readings: the embedding alone against plus-minus alone; plus-minus against nothing")
for k, name in enumerate(TARGETS):
    line(f"{name}, embedding in place of plus-minus", only_e[k], base[k])
    r = compare(base[k], none[k], ["game_id", "play_id"], block="step")
    out(f"  {name}, plus-minus sums against nothing: {-100 * r.diff / none[k]['loss'].mean():+.3f}% ({r.verdict})")
out("\n== reading: boosted trees downstream (EPA leftover)")
line("trees with the embedding against trees on plus-minus", trees["emb"], trees["base"])

others = ["sack", "completion", "air_yards", "yac", "first_down"]
n_other = sum(adds[n][1] > 0 for n in others)
pays = (adds["leftover"][0] >= 0.2 and adds["leftover"][1] > 0) or n_other >= 3
n_real = sum(reals[n][1] > 0 for n in others)
real = reals["leftover"][1] > 0 or n_real >= 3
out(f"\nVERDICT H71 pays: {'yes' if pays else 'no'} (leftover {adds['leftover'][0]:+.3f}%; {n_other} of 5 other targets clear)")
out(f"VERDICT H71 real: {'yes' if real else 'no'} (leftover against nothing {reals['leftover'][0]:+.3f}%; {n_real} of 5 other targets clear)")
out(f"done ({time.time() - t0:.0f}s)")
out.save()
