# ruff: noqa: E501
"""H355 (rules: H355_RULES.md): how much of a defender's tackle-for-loss rate on runs he keeps in a new setup."""

import sys

import numpy as np
import polars as pl

sys.argv = ["x", "links", "x"]
import ideas_rebuild as B  # noqa: E402

c = pl.col
team = B.ON.group_by("gsis_id", "season", "team").len().sort("len", "team", descending=True).unique(["gsis_id", "season"], keep="first").select("gsis_id", c("season").cast(pl.Int32), "team")
co = pl.read_parquet(B.D_ + "interim/coordinators/coordinators.parquet").select("team", c("season").cast(pl.Int32), dc="dc_open")
odd = set(team["team"].unique()) - set(co["team"].unique())
print("teams with no coordinator rows:", odd)


def pairs(p, floor):
    r = B.tables(p)["run_d"].with_columns(c("season").cast(pl.Int32)).filter((c("n") >= floor) & (c("season") >= 2016))
    r = r.join(B.INFO.select("gsis_id", c("season").cast(pl.Int32), "group"), on=["gsis_id", "season"]).filter(c("group").is_in(["DL", "LB", "DB"]))
    r = r.join(team, on=["gsis_id", "season"]).join(co, on=["team", "season"], how="left").with_columns(v=c("x") / c("n"))
    d = r.join(r.select("gsis_id", season=c("season") - 1, y="v", n2="n", t2="team", dc2="dc"), on=["gsis_id", "season"])
    d = d.with_columns(kind=pl.when(c("team") != c("t2")).then(pl.lit("moved")).when(c("dc").is_null() | c("dc2").is_null()).then(pl.lit("unknown")).when(c("dc") != c("dc2")).then(pl.lit("new dc")).otherwise(pl.lit("same")))
    return d.with_columns((c(k) - c(k).mean().over("group", "season")).alias(k) for k in ("v", "y"))


def slopes(d, new, w):
    k = d["kind"].to_numpy()
    x, y = d["v"].to_numpy(), d["y"].to_numpy()
    out = []
    for m in (np.isin(k, new), k == "same"):
        a, b, W = x[m], y[m], w[:, m]
        out.append((W * a * b).sum(1) / (W * a * a).sum(1))
    return out


def kept(d, new=("moved", "new dc"), n=4000):
    ids, inv = np.unique(d["gsis_id"].to_numpy(), return_inverse=True)
    w = np.random.default_rng(5).poisson(1.0, (n, len(ids)))[:, inv]
    a, b = slopes(d, new, np.ones((1, d.height)))
    A, S = slopes(d, new, w)
    q = np.quantile(A / S, [0.05, 0.95])
    return a[0], b[0], a[0] / b[0], q[0], q[1], np.isin(d["kind"].to_numpy(), new).sum(), (d["kind"] == "same").sum()


def show(lab, r):
    print(f"{lab:34s} new {r[0]:+.2f} same {r[1]:+.2f} | kept {100 * r[2]:.0f}% ({100 * r[3]:.0f} to {100 * r[4]:.0f}) | pairs {r[5]} new, {r[6]} same", flush=True)


main = pairs(B.P1, 200)
print(main["kind"].value_counts().to_dicts())
show("MAIN, 200+ run snaps", kept(main))
show("movers only", kept(main, ("moved",)))
show("new coordinator, same team", kept(main, ("new dc",)))
for g in ("DL", "LB", "DB"):
    show(g, kept(main.filter(c("group") == g)))
show("300+ run snaps", kept(pairs(B.P1, 300)))
show("with sacks in, as published", kept(pairs(B.P0, 200)))

# made-up results: true rate all his, or all his setup's; luck as real (Poisson credits at the real snaps)
same = main.filter(c("kind") == "same")
base = float((B.tables(B.P1)["run_d"]["n"].sum()) and 0.0)
rate = pl.concat([B.P1.select(k=q) for q in B.VD.RUND_IDS]).drop_nulls().height / B.P1.filter(c("pass") == 0).height / 11 * 1.6
s2 = float(np.cov(same["v"], same["y"])[0, 1])
sd = np.sqrt(max(s2, 1e-9))
print(f"credit a run snap about {rate:.4f}, lasting spread {sd:.4f}")
rng = np.random.default_rng(11)
for lab, frac in (("all his", 1.0), ("half and half", 0.5), ("all the setup's", 0.0)):
    calls, pts = [], []
    for _ in range(60):
        m = main.height
        ids, inv = np.unique(main["gsis_id"].to_numpy(), return_inverse=True)
        own = rng.normal(0, 1, len(ids))[inv]
        s1 = rng.normal(0, 1, m)
        s2_ = np.where(main["kind"].to_numpy() == "same", s1, rng.normal(0, 1, m))
        t1 = np.clip(rate + sd * (np.sqrt(frac) * own + np.sqrt(1 - frac) * s1), 0.0005, None)
        t2 = np.clip(rate + sd * (np.sqrt(frac) * own + np.sqrt(1 - frac) * s2_), 0.0005, None)
        n1, n2 = main["n"].to_numpy(), main["n2"].to_numpy()
        f = main.with_columns(v=pl.Series(rng.poisson(t1 * n1) / n1), y=pl.Series(rng.poisson(t2 * n2) / n2))
        f = f.with_columns((c(k) - c(k).mean().over("group", "season")).alias(k) for k in ("v", "y"))
        r = kept(f, n=400)
        pts.append(r[2])
        calls.append("held" if r[4] < 0.5 else "failed" if r[3] > 0.5 else "unclear")
    print(f"made up, {lab}: kept {100 * np.median(pts):.0f}% (middle); calls", {k: calls.count(k) for k in ("held", "failed", "unclear")})
