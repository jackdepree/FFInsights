"""The final test's paired comparisons (rules in haiku_pilot.md, step 4, written before 2023-2024 was read).
usage: python head_to_head.py haiku|sonnet|final"""
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent)]
import core  # noqa: E402
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

c, K = pl.col, ["gsis_id", "game_id"]
FILES = {"funnel 1": "cand1_carrypie_posmix_ship", "funnel 2": "cand2_plus_carry_split",
         "single 1": "final_1_carries_slack", "single 2": "final_2_rank_and_slack"}  # fmt: skip
D = core.load_stage(sys.argv[1])
A, cols = None, {}
for n, f in FILES.items():
    x = core.run_try(H / f"{f}.py", D, 0)
    v = [z for z in x.columns if z not in K and z[:2] in ("t_", "c_")]
    x = x.select(*K, *[c(z).alias(f"{z}__{n[0]}{n[-1]}") for z in v])
    cols[n] = [z for z in x.columns if z not in K]
    A = x if A is None else A.join(x, on=K, how="full", coalesce=True)
cols["no change"] = []
cols["both sides' firsts"] = cols["funnel 1"] + cols["single 1"]
cols["funnel 1 + single 2"] = cols["funnel 1"] + cols["single 2"]
T = core.fold_tables(D, A)


def fit(t, s, y, use, frm):
    X = [t[f"raw_{y}"].to_numpy().astype(float), t["nohist"].to_numpy().astype(float)]
    X += [t[z].fill_null(0.0).to_numpy().astype(float) for z in use if z.startswith("t_" if y == "targets" else "c_")]
    X = np.nan_to_num(np.column_stack(X))
    pos, se, yy = t["pos"].to_numpy(), t["season"].to_numpy(), t[y].to_numpy().astype(float)
    tr, o = t["played"].to_numpy() & (se < s) & (se >= frm), np.zeros(t.height)
    for q in core.POS:
        g = pos == q
        o[g] = np.clip(core.M.predict(core.M.ols(X[g & tr], yy[g & tr]), X[g]), 0, None)
    return o


def err(name, frm):
    E = []
    for t in T:
        s = int(t["s"][0])
        te = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        a, b = (fit(t, s, y, cols[name], frm)[te] - t[y].to_numpy()[te] for y in core.TARGETS)
        E.append(np.stack([a**2, b**2, (a + b) ** 2]))
    return np.concatenate(E, 1)


J = pl.concat([t.filter(c("played") & (c("season") == c("s"))).select("gsis_id", "gw", "season", "pos") for t in T])
gw, pid, se = J["gw"].to_numpy(), J["gsis_id"].to_numpy(), J["season"].to_numpy()


def line(a, b, lab):
    g = [core.gain_line(a[i], b[i], gw, 0.98) for i in range(3)]
    u, iv = np.unique(pid, return_inverse=True)
    sa, sb = np.bincount(iv, a[2]), np.bincount(iv, b[2])
    w = np.random.default_rng(7).multinomial(len(u), np.full(len(u), 1 / len(u)), 1000)
    q = np.quantile(1 - (w @ sa) / (w @ sb), [0.01, 0.99]) * 100
    kp = ~np.isin(iv, np.argsort(sa - sb)[:10])
    ys = " ".join(f"{y}:{100 * (1 - a[2][se == y].sum() / b[2][se == y].sum()):+.2f}" for y in np.unique(se))
    print(f"{lab:38s} T {g[0][0]:+.2f} C {g[1][0]:+.2f} both {g[2][0]:+.2f} ({g[2][1]:+.2f},{g[2][2]:+.2f}) "
          f"players({q[0]:+.2f},{q[1]:+.2f}) less10 {100 * (1 - a[2][kp].sum() / b[2][kp].sum()):+.2f} {ys}")  # fmt: skip


for frm in (2016, 2017):
    E = {n: err(n, frm) for n in cols}
    print(f"== {sys.argv[1]}, fit from {frm}" + (" (as the scorer does)" if frm == 2016 else " (2016 left out, both sides)"))
    for n in cols:
        if n != "no change":
            line(E[n], E["no change"], f"{n} over shipped")
    line(E["funnel 1"], E["single 1"], "funnel 1 against single 1")
    line(E["funnel 1"], E["single 2"], "funnel 1 against single 2")
    line(E["single 2"], E["single 1"], "single 2 against single 1")
    line(E["funnel 2"], E["funnel 1"], "funnel 2 against funnel 1")
    line(E["both sides' firsts"], E["funnel 1"], "single 1's column beside funnel 1")
    line(E["funnel 1 + single 2"], E["funnel 1"], "single 2's columns beside funnel 1")
