"""Features from a "world": the records V, the links and the difficulty scores. Real, fake and
planted worlds go through the same code."""
import datetime as dt

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

SUBJECTS = ["QB", "RB", "WR/TE", "OL", "defense", "special_teams", "coach", "team"]
GRAINS = ["lineup", "play", "player", "team"]
M_GRID = [2, 5, 10, 20, 50]
NEAR = [5, 15, 30]
DAY0 = dt.date(2026, 11, 1).toordinal()


class Static:
    """What never changes between worlds."""

    def __init__(self, data):
        self.data = data
        r = data.rows
        subj = [set(s.split(";")) for s in r.subject]
        self.base = np.column_stack(
            [(r.kind == "idea").astype(float), (data.node_day[data.ri] - DAY0) / 30.0, r.first_look]
            + [[float(s in x) for x in subj] for s in SUBJECTS]
            + [(r.grain == g).astype(float) for g in GRAINS])
        self.idea = (r.kind == "idea").to_numpy()
        vec = TfidfVectorizer(sublinear_tf=True, min_df=2)
        vec.fit(r.words[(r.part == "train") & ~r.excluded])
        X = vec.transform(r.words)
        self.sim = (X @ X.T).toarray()
        claude = np.array([float(c) / 100 if c else np.nan for c in r.claude_pct])
        self.claude = np.clip(claude, 0.02, 0.98)
        self.D = r[["obvious", "builds_on", "computing"]].to_numpy(float) / 100.0


def structure(data, links):
    """Masks from the links: hunch/idea parents, finding parents, siblings, steps."""
    n, N = len(data.rows), len(data.ids)
    finding = data.node_kind == "finding"
    A = np.zeros((n, N), dtype=bool)
    for k, ps in enumerate(links):
        A[k, ps] = True
    parents, found = A & ~finding, A & finding
    Af = A.astype(np.float32)
    sib = (Af @ Af.T) > 0
    np.fill_diagonal(sib, False)
    row_of = {j: k for k, j in enumerate(data.ri)}
    steps = np.zeros(n)
    memo = {}

    def depth(k, path):
        if k not in memo:
            d, cut = 0, False
            for j in links[k]:
                q = row_of.get(j)
                if q is None:
                    d = max(d, 1)
                elif q in path:
                    cut = True              # a loop (only fake trees make them)
                else:
                    d = max(d, 1 + depth(q, path | {q}))
            if cut:
                return d
            memo[k] = d
        return memo[k]

    for k in range(n):
        steps[k] = depth(k, {k})
    return parents, found, sib, steps


def rates(S, V):
    """Held and total among all past rows, and among past rows of the same kind."""
    R = V[:, S.data.ri]
    same = S.idea[:, None] == S.idea[None, :]
    held, total = (R == 1), (R >= 0)
    return held.sum(1), total.sum(1), (held & same).sum(1), (total & same).sum(1)


def rival(rate, m):
    h, n, hk, nk = rate
    overall = (h + 1) / (n + 2)
    return (hk + m * overall) / (nk + m)


def counts(V, mask_nodes):
    return ((V == 1) & mask_nodes).sum(1), ((V == 0) & mask_nodes).sum(1)


class Features:
    def __init__(self, S, V, links, D):
        data = S.data
        self.S, self.V, self.D = S, V, D
        parents, found, sib, steps = structure(data, links)
        self.parents, self.found, self.sib = parents, found, sib
        self.sib_nodes = np.zeros_like(parents)
        self.sib_nodes[:, data.ri] = sib
        self.ph, self.pf = counts(V, parents)
        self.fh, self.ff = counts(V, found)
        self.sh, self.sf = counts(V, self.sib_nodes)
        self.rate = rates(S, V)
        self.steps = steps
        nhi, nf = parents.sum(1), found.sum(1)
        self.links_block = np.column_stack(
            [np.log1p(nhi), np.log1p(nf), (nhi + nf > 0).astype(float), steps])
        R = V[:, data.ri]
        sim = np.where(R >= 0, S.sim, -1.0)
        order = np.argsort(-sim, axis=1, kind="stable")[:, :max(NEAR)]
        self.near_sim = np.maximum(np.take_along_axis(sim, order, 1), 0.0)
        self.near_y = (np.take_along_axis(R, order, 1) == 1).astype(float)

    def family(self, m):
        base = rival(self.rate, m)
        cols = [self.links_block]
        for h, f in ((self.ph, self.pf), (self.fh, self.ff), (self.sh, self.sf)):
            cols.append(np.column_stack([np.log1p(h), np.log1p(f)]))
        rel_h, rel_n = self.ph + self.sh, self.ph + self.pf + self.sh + self.sf
        cols.append(((rel_h + 2 * base) / (rel_n + 2) - base)[:, None])
        return np.hstack(cols)

    def nearest(self, k, m):
        base = rival(self.rate, m)
        s, y = self.near_sim[:, :k], self.near_y[:, :k]
        return np.column_stack([((s * y).sum(1) + base) / (s.sum(1) + 1), s[:, 0]])
