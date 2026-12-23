"""Writes round 4's six files: five are r1e_yards (or r3f) with one thing changed, one is the
learned profiles."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = (HERE / "r1e_yards.py").read_text(encoding="utf-8")
BASE = BASE[BASE.index("import polars"):]


def put(name, idea, text):
    (HERE / f"{name}.py").write_text(f'"""{idea}"""\n\n{text}', encoding="utf-8", newline="\n")


def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def less_others(by):
    """Each target's catch and yards-after less what `by`'s throws to everyone else averaged."""
    return swap(BASE, "    t = plays(data)\n", f'''    t = plays(data).with_columns(own_catch=c("catch"), x=c("catch") + c("yac"))
    all_ = t.group_by("{by}", "season").agg(sx=c("x").sum(), sn=pl.len())
    his = t.group_by("{by}", "season", "receiver_id").agg(hx=c("x").sum(), hn=pl.len())
    his = his.join(all_, on=["{by}", "season"]).with_columns(others=(c("sx") - c("hx")) / (c("sn") - c("hn") + K_QB))
    t = t.join(his.select("{by}", "season", "receiver_id", "others"), on=["{by}", "season", "receiver_id"], how="left", maintain_order="left")
    t = t.with_columns(catch=c("catch") - c("others"))
''').replace('agg(x=c("catch").sum(), n=pl.len())', 'agg(x=c("own_catch").sum(), n=pl.len())')


put("r4a_passer_out", "The catch chain on yards, less what his passer's throws to others got", less_others("passer_id"))
put("r4b_defense_out", "The catch chain on yards, less what the defenses he faced gave everyone else", less_others("opponent"))
put("r4c_rb_blank", "The catch chain on yards, running backs' hands and yards after set to their position's",
    swap(BASE, '    rec = rec.with_columns(\n        stage_earn', '''    rec = rec.with_columns(
        catch_s=pl.when(c("pos") == "RB").then(c("m_catch").fill_null(0)).otherwise(c("catch_s")),
        yac_s=pl.when(c("pos") == "RB").then(c("m_yac").fill_null(0)).otherwise(c("yac_s")),
    )
    rec = rec.with_columns(
        stage_earn'''))
put("r4d_earn_pooled", "The catch chain on yards, with targets a snap also pooled over three seasons",
    swap(BASE, '    sn = sn.join(rate, on=["season", "pos"]).with_columns(share_s=', '''    old = pl.concat([
        sn.with_columns(season=c("season") + lag, snaps=c("snaps") * w, tg=c("tg") * w).select("gsis_id", "season", "snaps", "tg")
        for lag, w in POOL.items()
    ]).group_by("gsis_id", "season").agg(c("snaps", "tg").sum())
    sn = sn.drop("snaps", "tg").join(old, on=["gsis_id", "season"], how="left")
    sn = sn.join(rate, on=["season", "pos"]).with_columns(share_s='''))

r3f = (HERE / "r3f_over_role.py").read_text(encoding="utf-8")
r3f = r3f[r3f.index("import polars"):]
put("r4e_te_role", "Tight ends only: yards a snap over the average of his throw-depth role",
    swap(r3f, 'return out(r, ((c("yds") - c("mu") * c("snaps")) / (c("snaps") + 150.0)).fill_null(0.0))',
         'r = within(r, (c("yds") - c("mu") * c("snaps")) / (c("snaps") + 150.0), (c("pos") == "TE") & c("mu").is_not_null())\n    return out(r, c("v"))'))

put("r4f_profiles", "I1109: learned profiles, throw depth by middle or outside, three patterns, body as the starting guess",
    '''import numpy as np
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
''')
