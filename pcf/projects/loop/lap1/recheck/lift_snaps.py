"""PLAN.md checks 4 and 5. Seasons 2016-2024."""
import numpy as np, polars as pl
c = pl.col; R = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/tables/"; rng = np.random.default_rng(12); Y = range(2016, 2025)
H = pl.read_parquet(R + "../interim/loop_lap1/search/history.parquet").filter(c("played"))
nm = dict(pl.concat([pl.read_parquet(R + f"player_game/roster/season={y}/data.parquet", columns=["gsis_id", "full_name"]) for y in Y]).unique("gsis_id").iter_rows())
pb = pl.scan_parquet(R + "play/pbp/season=2024/data.parquet").collect_schema().names()
drop = "qb_dropback" if "qb_dropback" in pb else "pass"
sn = []
for y in Y:
    p = pl.read_parquet(R + f"play/pbp/season={y}/data.parquet", columns=["game_id", "play_id", drop]).filter(c(drop) == 1).with_columns(c("play_id").cast(pl.Int64))
    o = pl.read_parquet(R + f"player_play/on_field/season={y}/data.parquet", columns=["game_id", "play_id", "side", "gsis_id"]).filter(c("side").str.starts_with("off")).unique(["game_id", "play_id", "gsis_id"])
    sn.append(o.join(p, on=["game_id", "play_id"]).group_by("game_id", "gsis_id").agg(snaps=pl.len()))
sn = pl.concat(sn); print("dropback column", drop, "| rows", sn.height)
co = pl.concat([pl.read_parquet(R + f"team_game/opening_coach/season={y}/data.parquet", columns=["season", "team", "opening_coach"]) for y in Y]).drop_nulls().unique(["season", "team"])  # the coach of the season's first game
rec = H.filter(c("pos").is_in(["WR", "TE", "RB"]) & c("qb_top_id").is_not_null()).join(sn, on=["game_id", "gsis_id"], how="inner").join(co, on=["season", "team"], how="left")
print("receiver-games matched to snaps", rec.height, "of", H.filter(c("pos").is_in(["WR", "TE", "RB"]) & c("qb_top_id").is_not_null()).height, "by season", rec.group_by("season").len().sort("season")["len"].to_list())
def cells(w): return rec.filter(c(w) > 0).group_by("season", "gsis_id", "pos", "opening_coach", qb="qb_top_id").agg(t=c(w).sum(), y=c("receiving_yards").sum())
def fit(a, coach, pr, pq):
    a = a.with_columns(e=c("y") - c("t") * (c("y").sum().over("pos") / c("t").sum().over("pos")))
    fac = [a["gsis_id"].to_numpy(), a["qb"].to_numpy()] + ([a["opening_coach"].fill_null("?").to_numpy()] if coach else [])
    t, e = a["t"].to_numpy().astype(float), a["e"].to_numpy(); lab = [np.unique(f, return_inverse=True) for f in fac]
    ru, r = lab[0]; ks = lab[1:]; off = np.cumsum([0] + [len(k[0]) for k in ks]); m = off[-1]
    W = np.zeros((len(ru), m)); C = np.zeros((m, m)); b = np.zeros(m)
    for i, (u, k) in enumerate(ks):
        np.add.at(W, (r, off[i] + k), t); np.add.at(b, off[i] + k, e)
        for j, (u2, k2) in enumerate(ks): np.add.at(C, (off[i] + k, off[j] + k2), t)
    Dr = np.bincount(r, t, len(ru)) + pr; A = C + pq * np.eye(m) - W.T @ (W / Dr[:, None]); s = np.linalg.solve(A, b - W.T @ (np.bincount(r, e, len(ru)) / Dr))
    n = np.diag(C); return [{u: (s[off[i] + j], n[off[i] + j]) for j, u in enumerate(ks[i][0])} for i in range(len(ks))]
res = {}
for lab, w, mn, pr, pq, nq in (("per target", "targets", 30, 60, 150, 200), ("per passing snap", "snaps", 150, 300, 750, 1000)):
    cell = cells(w)
    m = cell.group_by("season", "gsis_id", "qb").agg(c("t").sum(), c("y").sum()).sort("t", descending=True).group_by("season", "gsis_id", maintain_order=True).agg(qb=c("qb").first(), t=c("t").sum(), y=c("y").sum())
    mv = m.join(m.with_columns(season=c("season") + 1), on=["season", "gsis_id"], suffix="_old").filter((c("qb") != c("qb_old")) & (c("t") >= mn) & (c("t_old") >= mn) & (c("season") >= 2018)).sort("season", "gsis_id")
    x, d, se = [], [], []
    for s, g, q, q0, dd in mv.select("season", "gsis_id", "qb", "qb_old", c("y") / c("t") - c("y_old") / c("t_old")).iter_rows():
        f = fit(cell.filter((c("season") < s) & (c("gsis_id") != g)), False, pr, pq)[0]; a, b = f.get(q, (0, 0)), f.get(q0, (0, 0))
        if a[1] >= nq and b[1] >= nq: x.append(a[0] - b[0]); d.append(dd); se.append(s)
    x, d, se = map(np.array, (x, d, se)); sl = lambda x, d: np.cov(x, d)[0, 1] / x.var(ddof=1)
    bs = [(sl(x[i], d[i]), np.corrcoef(x[i], d[i])[0, 1]) for i in (rng.integers(0, len(x), len(x)) for _ in range(2000))]; lo, hi = np.percentile(bs, [5, 95], axis=0)
    sh = []
    for _ in range(1000):
        xs = x.copy()
        for s in np.unique(se): xs[se == s] = rng.permutation(x[se == s])
        sh.append(sl(xs, d))
    print(f"4. LIFT {lab}: n={len(x)} slope {sl(x,d):+.2f} ({lo[0]:+.2f} to {hi[0]:+.2f}), r {np.corrcoef(x,d)[0,1]:+.3f} ({lo[1]:+.3f} to {hi[1]:+.3f}), beats {np.mean(np.array(sh) < sl(x,d)):.1%}; planted +0.5: {sl(x,d+.5*x):+.2f}; lift gap sd {x.std():.3f}")
    F = fit(cell, False, pr, pq)[0]; G, K = fit(cell, True, pr, pq); big = [q for q in F if F[q][1] >= nq * 5]
    for nme, Z in (("no coach", F), ("coach held", G)):
        rk = sorted(big, key=lambda q: -Z[q][0]); print(f"   {nme}, {len(rk)} QBs, top 10:", [(nm.get(q), round(float(Z[q][0]), 2)) for q in rk[:10]])
        print("     named:", [(nm.get(q), i + 1) for i, q in enumerate(rk) if nm.get(q) in ("Tom Brady", "Matthew Stafford", "Aaron Rodgers", "Patrick Mahomes", "Brock Purdy")])
    ks = sorted((k for k in K if K[k][1] >= nq * 10), key=lambda k: -K[k][0]); print("   head coaches, top 5 of", len(ks), [(k, round(float(K[k][0]), 2)) for k in ks[:5]], "Shanahan rank", [i + 1 for i, k in enumerate(ks) if "Shanahan" in k])
    q49 = cell.filter(c("opening_coach").str.contains("Shanahan")).group_by("qb").agg(c("t").sum()).sort("t", descending=True).head(6); print("   Shanahan's QBs:", [(nm.get(q), int(t), round(float(F[q][0]), 2)) for q, t in q49.iter_rows()])
