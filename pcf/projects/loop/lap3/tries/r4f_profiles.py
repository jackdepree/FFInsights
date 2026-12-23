"""I1109: learned profiles, throw depth by middle or outside, three patterns, body as the starting guess"""

import numpy as np
import polars as pl

c = pl.col
RANK, LAM, K_EARN = 3, 100.0, 100.0
POOL = {0: 1.0, 1: 0.6, 2: 0.4}


def patterns(R, W, X):
    """Weighted low-rank R ~ U V', each receiver's pattern pulled toward what his body says."""
    _, _, vt = np.linalg.svd(R * W / (W + LAM), full_matrices=False)
    V = vt[:RANK].T
    U, B = np.zeros((len(R), RANK)), np.zeros((X.shape[1], RANK))
    ridge = np.eye(RANK) * LAM
    for _ in range(15):
        prior = X @ B
        for i in range(len(R)):
            U[i] = np.linalg.solve((V * W[i][:, None]).T @ V + ridge, (V * W[i][:, None]).T @ R[i] + LAM * prior[i])
        B = np.linalg.solve(X.T @ X + 5 * np.eye(X.shape[1]), X.T @ U)
        for j in range(R.shape[1]):
            V[j] = np.linalg.solve((U * W[:, j][:, None]).T @ U + ridge, (U * W[:, j][:, None]).T @ R[:, j])
        V = np.linalg.qr(V)[0]  # unit patterns, so the pull lands on the receivers and can't shrink twice
    return U @ V.T


def credit(data):
    t = data["targets"]
    depth = pl.when(c("air_yards") < 0).then(0).when(c("air_yards") < 10).then(1).when(c("air_yards") < 20).then(2).otherwise(3)
    t = t.with_columns(cell=depth.fill_null(1) * 2 + (c("pass_location") == "middle").fill_null(False).cast(pl.Int32))
    t = t.with_columns(y=(c("yards") - c("yards").mean().over("season", "cell")) / 10.0)
    sn = data["snaps"].filter(c("position") != "QB").group_by("gsis_id", "season").agg(
        snaps=pl.len(), tg=c("targeted").sum(), pos=c("position").mode().sort().first())
    rate = sn.group_by("season", "pos").agg(share=c("tg").sum() / c("snaps").sum())
    sn = sn.join(rate, on=["season", "pos"]).with_columns(share_s=(c("tg") + K_EARN * c("share")) / (c("snaps") + K_EARN))
    body = data["players"].select("gsis_id", "height", "weight", "forty")
    out = []
    for s in sorted(t["season"].unique().to_list()):
        w = t.filter(c("season").is_between(s - 2, s)).with_columns(
            w=(s - c("season")).replace_strict(POOL, return_dtype=pl.Float64))
        cells = w.group_by("receiver_id", "cell").agg(x=(c("y") * c("w")).sum(), n=c("w").sum(), pos=c("rec_position").first())
        cells = cells.sort("receiver_id", "cell")
        ids = cells["receiver_id"].unique(maintain_order=True).to_list()
        at = {g: k for k, g in enumerate(ids)}
        i = np.array([at[g] for g in cells["receiver_id"]])
        j = cells["cell"].to_numpy().astype(int)
        X_, N = np.zeros((len(ids), 8)), np.zeros((len(ids), 8))
        X_[i, j], N[i, j] = cells["x"].to_numpy(), cells["n"].to_numpy()
        who = pl.DataFrame({"gsis_id": ids}).join(body, on="gsis_id", how="left", maintain_order="left")
        pos = cells.group_by("receiver_id", maintain_order=True).agg(c("pos").first())["pos"].fill_null("WR").to_numpy()
        cols = []
        for name in ("height", "weight", "forty"):
            v = who[name].cast(pl.Float64).fill_null(who[name].median()).to_numpy()
            cols.append((v - v.mean()) / v.std())
        design = np.column_stack([np.ones(len(ids)), *cols, pos == "RB", pos == "TE"]).astype(float)
        R = np.where(N > 0, X_ / np.maximum(N, 1e-9), 0.0)
        P = patterns(R, N, design)
        # every receiver on the same mix of throws: his position's
        mix = {p: N[pos == p].sum(0) / N[pos == p].sum() for p in set(pos.tolist())}
        value = np.array([P[k] @ mix[pos[k]] for k in range(len(ids))])
        out.append(pl.DataFrame({"gsis_id": ids, "profile": value}).with_columns(season=pl.lit(s, t["season"].dtype)))
    prof = pl.concat(out)
    league = t.group_by("season").agg(cm=c("yards").mean() / 10.0)
    r = sn.join(prof, on=["gsis_id", "season"], how="left").join(league, on="season")
    return r.select("gsis_id", "season", value=c("share_s") * (c("cm") + c("profile").fill_null(0.0)),
                    sd=1.2 / (c("snaps") + 100.0).sqrt()).sort("gsis_id", "season")
