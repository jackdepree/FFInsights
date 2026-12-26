# ruff: noqa: SIM115, E731, E501, E741, E402
import glob
import os

import numpy as np
import polars as pl
import yaml

D = os.environ["PCF_DATA_DIR"]
c = pl.col
fs = [
    f for f in glob.glob(D + "/outputs/qb-talent/**/*.parquet", recursive=True) if "f31eed14" in f
]
reg = yaml.safe_load(open("projects/registry.yaml", encoding="utf-8"))
q = [p for p in reg["projects"] if p["id"] == "qb-talent"][0]
hr = str(q.get("history_runs") or q)
print(hr[:500])
rid = None
for f in fs:
    x = pl.read_parquet(f)
    if "quantity" in x.columns and "value_points_game" in x["quantity"].unique().to_list():
        r = os.path.basename(os.path.dirname(f))
        hit = True
        print(os.path.basename(f), r[:8], hit, x["season"].min(), x["season"].max(), len(x))
        if hit:
            V = x.filter(c("quantity") == "value_points_game")
if "train_end" in V.columns:
    print(
        V.group_by("season")
        .agg(
            c("train_end").min().alias("te0"),
            c("train_end").max().alias("te1"),
            c("as_of").min(),
            c("mean").std().alias("sd"),
            pl.len(),
        )
        .sort("season")
    )
u = pl.read_parquet(glob.glob(D + "/outputs/war/d846b05c*/units.parquet")[0]).filter(
    c("side") == "o"
)
pc = [
    "season",
    "week",
    "game_id",
    "posteam",
    "passer_id" if False else "id",
    "qb_dropback",
    "qb_epa",
    "play_type",
]
P = pl.concat(
    [
        pl.read_parquet(
            glob.glob(f"{D}/raw/**/pbp/season={y}/*.parquet", recursive=True)[0], columns=pc
        ).with_columns(c("season", "week").cast(pl.Int64))
        for y in range(2014, 2025)
    ],
    how="vertical_relaxed",
).filter((c("qb_dropback") == 1) & c("qb_epa").is_not_null())
g = (
    P.group_by("season", "week", "game_id", "posteam", "id")
    .agg(c("qb_epa").sum().alias("e"), pl.len().alias("n"))
    .sort("season", "week")
)
st = (
    g.sort("n", descending=True)
    .unique(["game_id", "posteam"], keep="first")
    .rename({"posteam": "team"})
    .select("game_id", "team", "id", s1="season", w1="week")
)
# plain: his own earlier dropbacks, a season's age halving them, pulled by 300 average ones
H = {}
for s, w, _, _, i, e, n in g.iter_rows():
    H.setdefault(i, []).append((s, w, e, n))


def pl_(i, s, w):
    E = N = 0
    for a, b, e, n in H.get(i, []):
        if (a, b) < (s, w):
            k = 0.5 ** (s - a)
            E += k * e
            N += k * n
    return E / (N + 300)


st = st.with_columns(
    pl.Series("plain", [pl_(i, s, w) for i, s, w in st.select("id", "s1", "w1").iter_rows()])
)
val = V.select("game_id", "team", listed="mean")
x = (
    u.with_columns(c("qb").fill_null(0))
    .join(st, on=["game_id", "team"], how="left")
    .join(val, on=["game_id", "team"], how="left")
    .drop_nulls(["plain", "listed"])
)
B = ["Pv", "Pg", "P820", "Pgu"]


def wt(d, col):
    z = lambda a: (a - a.mean()) / a.std()
    X = np.column_stack([np.ones(len(d)), d.select(B).to_numpy(), z(d[col].to_numpy())])
    y = d["actual"].to_numpy()
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    C = np.linalg.pinv(X.T @ X) * (r @ r) / (len(y) - 6)
    return f"{1000 * b[-1]:+5.1f} (se {1000 * C[-1, -1] ** 0.5:.1f})"


print("weight for one spread, thousandths of EPA a play, beside today's columns")
for y in range(2018, 2025):
    d = x.filter(c("season") == y)
    print(
        y,
        len(d),
        "expert expected",
        wt(d, "qb"),
        "| expert listed",
        wt(d, "listed"),
        "| plain QB record",
        wt(d, "plain"),
        "| r with result: expert",
        round(np.corrcoef(d["qb"], d["actual"])[0, 1], 2),
        "plain",
        round(np.corrcoef(d["plain"], d["actual"])[0, 1], 2),
        "WAR today cols",
        round(np.corrcoef(d["Pg"], d["actual"])[0, 1], 2),
    )
print(
    x.group_by("season")
    .agg([c(b).std().round(4) for b in B] + [c("qb").std().round(2), c("actual").std().round(3)])
    .sort("season")
)
x = x.sort("season")
for a, b in ((2018, 2019), (2020, 2021), (2022, 2024), (2018, 2024)):
    d = x.filter(c("season").is_between(a, b))
    print(a, b, "expected", wt(d, "qb"), "plain", wt(d, "plain"))


# walk-forward with a gentle pull on the new weight, or with the seat's weight learned only once two seasons exist
def go(seas, cols, lam=0, start=2018):
    e0 = e1 = 0
    for s in seas:
        tr, te = x.filter(c("season") < s), x.filter(c("season") == s)
        if len(tr) == 0:
            continue
        f = lambda q: np.column_stack(
            [np.ones(len(q)), q.select(B).to_numpy(), q[cols].to_numpy() / 3.0]
        )
        X, T = f(tr), f(te)
        y = tr["actual"].to_numpy()
        b0 = np.linalg.lstsq(X[:, :5], y, rcond=None)[0]
        P = np.zeros((6, 6))
        P[5, 5] = lam
        b1 = np.linalg.pinv(X.T @ X + P) @ (X.T @ y)
        e0 += ((te["actual"].to_numpy() - T[:, :5] @ b0) ** 2).sum()
        e1 += ((te["actual"].to_numpy() - T @ b1) ** 2).sum()
    return f"{100 * (1 - e1 / e0):+.2f}%"


print(
    "2019 only (needs earlier rows)",
    [(l, go([2019], "qb", l)) for l in (0, 250, 500)],
    "2020-24",
    [(l, go(range(2020, 2025), "qb", l)) for l in (0, 250, 500)],
    "plain 2020-24",
    go(range(2020, 2025), "plain"),
)
print("FAIR: both for the listed starter")
li = (
    V.select("game_id", "team", "gsis_id", "week" if "week" in V.columns else "game_id")
    if False
    else V.select("game_id", "team", "gsis_id")
)
x = x.join(li, on=["game_id", "team"], how="left")
x = x.with_columns(
    pl.Series(
        "pl_listed", [pl_(i, s, w) for i, s, w in x.select("gsis_id", "season", "week").iter_rows()]
    )
).sort("season")
sc = x["pl_listed"].std()
x = x.with_columns(pl_listed=c("pl_listed") / sc * 3)
Y = range(2020, 2025)


def errs(cols):
    out = []
    for s in Y:
        tr, te = x.filter(c("season") < s), x.filter(c("season") == s)
        f = lambda q: np.column_stack([np.ones(len(q)), q.select(B + cols).to_numpy()])
        b = np.linalg.lstsq(f(tr), tr["actual"].to_numpy(), rcond=None)[0]
        out.append((te["actual"].to_numpy() - f(te) @ b) ** 2)
    return np.concatenate(out)


w = x.filter(c("season") >= 2020).select(c("season") * 100 + c("week")).to_series().to_numpy()


def cmp(a, b, n):
    U, ix = np.unique(w, return_inverse=True)
    E, F = np.bincount(ix, a), np.bincount(ix, b)
    r = np.random.default_rng(3)
    z = [1 - F[i].sum() / E[i].sum() for i in r.integers(0, len(U), (2000, len(U)))]
    print(
        f"{n}: {100 * (1 - F.sum() / E.sum()):+.2f}% ({100 * np.quantile(z, 0.05):+.2f} to {100 * np.quantile(z, 0.95):+.2f})"
    )


e0, eL, eP, eB = errs([]), errs(["listed"]), errs(["pl_listed"]), errs(["listed", "pl_listed"])
cmp(e0, eL, "expert over today")
cmp(e0, eP, "plain record over today")
cmp(eL, eP, "plain over expert")
cmp(eL, eB, "both over expert")
cmp(eP, eB, "both over plain")
print("r expert, plain", np.corrcoef(x["listed"], x["pl_listed"])[0, 1])
