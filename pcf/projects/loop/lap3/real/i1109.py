"""I1109: learned profiles. A grid of receivers by situation (man or zone, throw depth, short-role or
downfield-role), filled from three shared patterns, with body type as the starting guess. Test, as
the idea states it: points a target in each cell of the games held out (weeks 10 on), against the
receiver's own overall rate plus the cell's average; weeks 1-9 fit. 2018-2024.

Slot or wide isn't in free data; the role stand-in is the receiver's own average throw depth."""

from common import boot, c, fmt, man_flags, np, pl, table

SEASONS = list(range(2018, 2025))
RANK, K = 3, 60.0
LAMS = (30.0, 100.0, 300.0, 1000.0, 3000.0)  # chosen each season inside the fit weeks

t = table("targets").filter(c("season").is_in(SEASONS))
if "man" in t.columns:
    t = t.drop("man")
t = t.join(man_flags(SEASONS), on=["game_id", "play_id"], how="inner").filter(c("air_yards").is_not_null() & c("epa").is_not_null())
t = t.with_columns(dbin=pl.when(c("air_yards") < 0).then(0).when(c("air_yards") < 10).then(1).when(c("air_yards") < 20).then(2).otherwise(3))
t = t.with_columns(cell=(c("dbin") * 2 + c("man").cast(pl.Int32)).cast(pl.Int32))
who = table("players").select("gsis_id", "height", "weight", "forty", "position")


def profiles(R, N, X, LAM):
    """Weighted low-rank fit R ~ U V', each receiver's pattern pulled toward what his body says."""
    W = N
    filled = R * N / (N + K)
    _, _, vt = np.linalg.svd(filled, full_matrices=False)
    V = vt[:RANK].T * 0.3
    U = np.zeros((len(R), RANK))
    B = np.zeros((X.shape[1], RANK))
    scale = 1.0 / 100.0
    for _ in range(15):
        prior = X @ B
        for i in range(len(R)):
            A = (V * W[i][:, None]).T @ V * scale + np.eye(RANK) * LAM * scale
            U[i] = np.linalg.solve(A, (V * W[i][:, None]).T @ R[i] * scale + LAM * scale * prior[i])
        B = np.linalg.solve(X.T @ X + 5 * np.eye(X.shape[1]), X.T @ U)
        for j in range(R.shape[1]):
            A = (U * W[:, j][:, None]).T @ U + np.eye(RANK) * LAM
            V[j] = np.linalg.solve(A, (U * W[:, j][:, None]).T @ R[:, j])
        V = np.linalg.qr(V)[0]  # unit patterns, so the pull lands on the receivers and can't shrink twice
    return U @ V.T


picked = []


def season_errors(s, shuffle=None, plant=0.0, rng=None):
    d = t.filter(c("season") == s)
    d = d.with_columns(y=c("epa") - c("epa").mean().over("cell"))
    ids = sorted(d["receiver_id"].unique().to_list())
    at = {g: i for i, g in enumerate(ids)}
    i = np.array([at[g] for g in d["receiver_id"]])
    j = d["cell"].to_numpy().copy()
    y = d["y"].to_numpy().copy()
    train = d["week"].to_numpy() <= 9
    if plant:
        # half the receivers are truly better against man, half worse
        sign = np.where(np.random.default_rng(s).random(len(ids)) < 0.5, -1.0, 1.0)
        y = y + plant * sign[i] * np.where(j % 2 == 1, 1.0, -1.0)
    if shuffle is not None:
        # a receiver's fit-half throws keep their results but get each other's cells: shape erased
        for k in range(len(ids)):
            rows = np.flatnonzero((i == k) & train)
            j[rows] = shuffle.permutation(j[rows])
    body = pl.DataFrame({"gsis_id": ids}).join(who, on="gsis_id", how="left", maintain_order="left")
    cols = []
    for x in ("height", "weight", "forty"):
        v = body[x].cast(pl.Float64).fill_null(body[x].median()).to_numpy()
        cols.append((v - v.mean()) / v.std())
    pos = body["position"].fill_null("WR").to_numpy()
    X = np.column_stack([np.ones(len(ids)), *cols, (pos == "RB").astype(float), (pos == "TE").astype(float)])

    def fit(rows):
        R, N = np.zeros((len(ids), 8)), np.zeros((len(ids), 8))
        np.add.at(R, (i[rows], j[rows]), y[rows])
        np.add.at(N, (i[rows], j[rows]), 1)
        overall = R.sum(1) / (N.sum(1) + K)
        return overall, np.where(N > 0, R / np.maximum(N, 1) - overall[:, None], 0.0), N

    # pick the pull on weeks 7-9, fitted on weeks 1-6
    week = d["week"].to_numpy()
    early, late = week <= 6, (week > 6) & train
    overall, mean_cell, N = fit(early)
    errs = [((y[late] - overall[i[late]] - profiles(mean_cell, N, X, lam)[i[late], j[late]]) ** 2).sum() for lam in LAMS]
    lam = LAMS[int(np.argmin(errs))]
    picked.append(lam)
    overall, mean_cell, N = fit(train)
    P = profiles(mean_cell, N, X, lam)
    test = ~train
    e0 = (y[test] - overall[i[test]]) ** 2
    e1 = (y[test] - overall[i[test]] - P[i[test], j[test]]) ** 2
    return e0, e1, np.array(ids)[i[test]]


def run(**kw):
    out = [season_errors(s, **{k: (np.random.default_rng(v + s) if k == "shuffle" else v) for k, v in kw.items()}) for s in SEASONS]
    return [np.concatenate([o[k] for o in out]) for k in range(3)]


e0, e1, ids = run()
g = 100 * (1 - e1.sum() / e0.sum())
print(f"I1109: {len(e0)} held-out targets, {len(np.unique(ids))} receivers, 2018-2024")
print(f"  pull chosen each season: {picked}")
print(f"  profiles remove {fmt(boot(ids, lambda wt: 100 * (1 - (wt * e1).sum() / (wt * e0).sum())), '%', 3)} of squared error")
cop = []
for k in range(19):
    a, b, _ = run(shuffle=1000 * (k + 1))
    cop.append(100 * (1 - b.sum() / a.sum()))
print(f"  beats {sum(g > x for x in cop)} of 19 shape-shuffled copies (highest {max(cop):+.3f}%)")
for p in (0.1, 0.3):
    a, b, _ = run(plant=p)
    print(f"  planted: man against zone differs by +/-{p} points a target: profiles remove {100 * (1 - b.sum() / a.sum()):+.3f}%")
