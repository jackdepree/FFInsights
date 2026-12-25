"""The ladder. Each rung: fit(world, version, setting) -> a chance for every row.
`family` and `diff` say which blocks are in; `claude` adds Claude's log-odds (fifth version)."""
import itertools

import numpy as np
import torch
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression

torch.set_num_threads(1)


def logit(p):
    p = np.clip(p, 0.01, 0.99)
    return np.log(p / (1 - p))


def expit(z):
    return 1 / (1 + np.exp(-z))


class World:
    """One set of features and fit outcomes. `y` is NaN wherever it may not be fitted or scored."""

    def __init__(self, feats, y, train, m):
        self.f, self.S, self.y, self.m = feats, feats.S, y, m
        self.train = train & ~np.isnan(y)
        self.base_rate = rival(feats, m)


def rival(f, m):
    h, n, hk, nk = f.rate
    return (hk + m * (h + 1) / (n + 2)) / (nk + m)


def ridge(X, offset, y, lam):
    """Logistic weights beside a fixed offset, no intercept."""
    def loss(b):
        z = offset + X @ b
        return np.sum(np.logaddexp(0, z) - y * z) + lam * b @ b / 2, X.T @ (expit(z) - y) + lam * b

    return minimize(loss, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B").x


def shift(w, offset, X, rows, lam):
    """offset + a fitted shift from the columns X (centred on the fit rows)."""
    Xc = X - X[rows].mean(0)
    return offset + Xc @ ridge(Xc[rows], offset[rows], w.y[rows], lam)


# ---------------------------------------------------------------- rung 1
def rung1(w, setting, family, diff, claude):
    k, ws, wf, lam = setting
    f, p = w.f, w.base_rate
    if family:
        held = f.ph + ws * f.sh + wf * f.fh
        total = f.ph + f.pf + ws * (f.sh + f.sf) + wf * (f.fh + f.ff)
        p = (held + k * p) / (total + k)
    z = logit(p)
    if diff:
        z = shift(w, z, w.S.D, w.train, lam)
    if claude:
        has = ~np.isnan(w.S.claude)
        rows = w.train & has
        X = np.column_stack([np.where(has, logit(np.nan_to_num(w.S.claude, nan=0.5)) - z, 0.0)])
        z = z + X[:, 0] * ridge(X[rows], z[rows], w.y[rows], 1.0)[0]
        z = np.where(has, z, np.nan)
    return expit(z)


# ---------------------------------------------------------------- rungs 2 and 3
def design(w, family, diff, claude, near=None):
    cols = [w.S.base]
    if family:
        cols.append(w.f.family(w.m))
    if diff:
        cols.append(w.S.D)
    if near:
        cols.append(w.f.nearest(near, w.m))
    rows = w.train
    if claude:
        has = ~np.isnan(w.S.claude)
        cols.append(logit(np.nan_to_num(w.S.claude, nan=0.5))[:, None])
        rows = rows & has
    X = np.hstack(cols)
    sd = X[rows].std(0)
    X = (X - X[rows].mean(0)) / np.where(sd > 1e-9, sd, 1.0)
    X[:, sd <= 1e-9] = 0.0
    return X, rows


def logistic(w, C, family, diff, claude, near=None):
    X, rows = design(w, family, diff, claude, near)
    fit = LogisticRegression(C=C, max_iter=5000).fit(X[rows], w.y[rows])
    p = fit.predict_proba(X)[:, 1]
    return np.where(np.isnan(w.S.claude), np.nan, p) if claude else p


def rung2(w, setting, family, diff, claude):
    return logistic(w, setting[0], family, diff, claude)


def rung3(w, setting, family, diff, claude):
    return logistic(w, setting[0], family, diff, claude, near=setting[1])


# ---------------------------------------------------------------- rung 4
class Net(torch.nn.Module):
    def __init__(self, width, h, messages):
        super().__init__()
        self.messages = messages
        self.own = torch.nn.Linear(width, h)
        self.msg = torch.nn.ModuleList([torch.nn.Linear(width + 2, h) for _ in range(3 if messages else 0)])
        self.out = torch.nn.Linear(h * (4 if messages else 1), 1)

    def forward(self, x, edges):
        parts = [torch.tanh(self.own(x))]
        for layer, (to, xs, count) in zip(self.msg, edges):
            total = torch.zeros(len(x), layer.out_features)
            total.index_add_(0, to, torch.tanh(layer(xs)))
            parts.append(total / count)
        return self.out(torch.cat(parts, 1))[:, 0]


def rung4_path(w, h, wd, stops, family, diff, claude, seeds=3):
    """Chances at each number of epochs in `stops`, averaged over seeds."""
    X, rows = design(w, False, diff, claude)
    if family:                                   # steps is the family's own column
        s = w.f.steps
        X = np.column_stack([X, (s - s[rows].mean()) / (s[rows].std() + 1e-9)])
    x = torch.tensor(X, dtype=torch.float32)
    edges = []
    if family:
        data = w.S.data
        row_of = np.full(len(data.ids), -1)
        row_of[data.ri] = np.arange(len(data.rows))
        for mask in (w.f.parents, w.f.sib_nodes, w.f.found):
            to, node = np.nonzero(mask)
            q = row_of[node]                     # -1: a finding, or a row with no pre-test words
            xs = torch.where(torch.tensor(q >= 0)[:, None], x[np.maximum(q, 0)], torch.zeros(len(q), x.shape[1]))
            v = w.f.V[to, node]
            known = torch.tensor(np.column_stack([v == 1, v == 0]), dtype=torch.float32)
            count = torch.tensor(np.maximum(mask.sum(1), 1), dtype=torch.float32)[:, None]
            edges.append((torch.tensor(to), torch.cat([xs, known], 1), count))
    idx = torch.tensor(np.nonzero(rows)[0])
    y = torch.tensor(w.y[rows], dtype=torch.float32)
    where = torch.full((len(x),), -1)
    where[idx] = torch.arange(len(idx))
    fit_edges = []                                # only the fitted rows, for speed
    for to, xs, count in edges:
        keep = where[to] >= 0
        fit_edges.append((where[to][keep], xs[keep], count[idx]))
    total = {s: 0.0 for s in stops}
    for seed in range(seeds):
        torch.manual_seed(seed)
        net = Net(x.shape[1], h, bool(family))
        opt = torch.optim.AdamW(net.parameters(), lr=0.02, weight_decay=wd)
        for epoch in range(1, max(stops) + 1):
            opt.zero_grad()
            loss = torch.nn.functional.binary_cross_entropy_with_logits(net(x[idx], fit_edges), y)
            loss.backward()
            opt.step()
            if epoch in total:
                with torch.no_grad():
                    total[epoch] = total[epoch] + torch.sigmoid(net(x, edges)).numpy() / seeds
    if claude:
        total = {s: np.where(np.isnan(w.S.claude), np.nan, p) for s, p in total.items()}
    return total


def rung4(w, setting, family, diff, claude):
    h, wd, epochs = setting
    return rung4_path(w, h, wd, [epochs], family, diff, claude)[epochs]


GRIDS = {
    1: list(itertools.product([2, 5, 10, 20, 50], [0.25, 0.5, 1.0], [0.0, 0.25, 0.5], [1.0, 10.0, 100.0])),
    2: [(c,) for c in (0.003, 0.01, 0.03, 0.1, 0.3)],
    3: list(itertools.product([0.003, 0.01, 0.03, 0.1, 0.3], [5, 15, 30])),
    4: list(itertools.product([4, 8], [0.1, 1.0], [50, 150, 300])),
}
RUNGS = {1: rung1, 2: rung2, 3: rung3, 4: rung4}
