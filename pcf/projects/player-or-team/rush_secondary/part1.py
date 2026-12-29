# ruff: noqa: E501
"""RUSH_RULES.md, Parts 1 and 2. Run from pcf/: python .../part1.py plant | open | zones_plant | zones_open"""
import os
import sys

import numpy as np
import polars as pl
from base import FRONT, OUT, VOE, load

DRAWS = 200
Z = 1.645


def cnt(col, names):
    return sum((pl.col(col).str.extract(rf"(\d+) {n}(?:,|$)").cast(pl.Int32).fill_null(0) for n in names), pl.lit(0))


def frame():
    d = pl.read_parquet(f"{OUT}/dropbacks.parquet")
    d = d.with_columns(
        rb=cnt("offense_personnel", ["RB", "FB"]), te=cnt("offense_personnel", ["TE"]), wr=cnt("offense_personnel", ["WR"]),
        dl=cnt("defense_personnel", ["DL", "DE", "DT", "NT"]), lb=cnt("defense_personnel", ["LB", "ILB", "OLB", "MLB"]), dbk=cnt("defense_personnel", ["DB", "CB", "FS", "SS", "S"]),
    ).with_columns(
        off=pl.format("{}-{}-{}", "rb", "te", "wr"), pkg=pl.format("{}-{}-{}", "dl", "lb", "dbk"),
        cell=pl.concat_str("game_id", "defteam", "dbset", separator="|"), dseason=pl.format("{}-{}", "season", "defteam"),
        throw=((pl.col("pass_attempt") == 1) & (pl.col("sack") == 0)),
        hs=((pl.col("sack") == 1) | (pl.col("qb_hit") == 1)).cast(pl.Float64),
        press=pl.when(pl.col("season") >= 2023).then(pl.col("was_pressure").cast(pl.Float64)),
    ).with_row_index("row")
    return d


def controls(d):
    yl = d["yardline_100"].to_numpy() / 50
    dn, tg = d["down"].to_numpy(), np.clip(d["ydstogo"].to_numpy(), 0, 20)
    cols = [dn == 2, dn == 3, dn == 4, tg, (dn == 3) & (tg >= 6), yl, yl**2, d["score_differential"].fill_null(0).to_numpy() / 10, d["game_seconds_remaining"].fill_null(0).to_numpy() / 900, np.clip(d["drive_n"].to_numpy(), 0, 15)]
    for name, k in (("off", 8), ("pkg", 15)):
        top = d[name].value_counts(sort=True).head(k)[name].to_list()
        cols += [(d[name] == v).to_numpy() for v in top[1:]]
        cols.append((~d[name].is_in(top)).to_numpy())
    return np.column_stack([np.asarray(c, float) for c in cols])


class Sample:
    """Plays of one reading: demean in the comparison group, strip the controls, then one-variable fits."""

    def __init__(self, d, C, mask):
        self.idx = np.flatnonzero(mask)
        s = d[self.idx]
        codes = lambda c: np.unique(s[c].to_numpy(), return_inverse=True)[1]  # noqa: E731
        self.cell, self.game, self.ds = codes("cell"), codes("game_id"), codes("dseason")
        self.nc = np.bincount(self.cell)
        M = self.within(C[self.idx])
        u, sv, _ = np.linalg.svd(M, full_matrices=False)
        self.Q = u[:, sv > 1e-8 * sv[0]]

    def within(self, a):
        if a.ndim == 1:
            return a - (np.bincount(self.cell, a) / self.nc)[self.cell]
        return np.column_stack([self.within(a[:, j]) for j in range(a.shape[1])])

    def resid(self, a):
        w = self.within(a)
        return w - self.Q @ (self.Q.T @ w)

    def fit(self, x, y):
        """x, y already residualised. Slope and its two clustered standard errors."""
        xx = x @ x
        b = x @ y / xx
        e = x * (y - b * x)
        se = [np.sqrt((np.bincount(g, e) ** 2).sum()) / xx for g in (self.game, self.ds)]
        return b, se[0], se[1]


class Rush:
    """The play's rating from any assignment of values to front man-seasons."""

    def __init__(self, d):
        _, _, ros = load()
        long = d.select("row", "season", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(ros, on=["season", "p"], how="left").filter(pl.col("depth_chart_position").is_in(FRONT))
        v = pl.read_parquet(VOE, columns=["gsis_id", "season", "job", "value"]).filter(pl.col("job") == "rush").select(pl.col("gsis_id").alias("p"), (pl.col("season").cast(pl.Int64) + 1).alias("season"), "value")
        ids = ros.filter(pl.col("depth_chart_position").is_in(FRONT)).select("p").unique()
        repl = v.join(ids, on="p").group_by("season").agg(r=pl.col("value").quantile(0.25))
        men = long.select("season", "p").unique().sort("season", "p").join(v, on=["season", "p"], how="left").join(repl, on="season").with_columns(val=pl.col("value").fill_null(pl.col("r"))).sort("season", "p").with_row_index("m")
        long = long.join(men.select("season", "p", "m"), on=["season", "p"])
        self.row, self.man = long["row"].to_numpy(), long["m"].to_numpy()
        self.n = np.bincount(self.row, minlength=d.height)
        self.val = men["val"].to_numpy()
        self.groups = [np.flatnonzero(men["season"].to_numpy() == s) for s in np.unique(men["season"].to_numpy())]

    def rating(self, val):
        return np.bincount(self.row, val[self.man], minlength=len(self.n)) / self.n

    def deal(self, rng):
        v = self.val.copy()
        for g in self.groups:
            v[g] = v[rng.permutation(g)]
        return self.rating(v)


def worse(S, rating, U_from):
    """Residual of 'worse rush' in units of U (twice the spread of the residual rating over U_from's dropbacks)."""
    U = 2 * U_from.resid(rating[U_from.idx]).std()
    return S.resid(-rating[S.idx] / U), U


# name, column, sample, planted size
READ = [("points a throw", "epa", "throw", 0.015), ("completion over expected", "cpoe", "throw", 1.0), ("depth of throw", "air_yards", "throw", 0.3),
        ("points a dropback", "epa", "db", 0.02), ("hit or sack", "hs", "db", 0.0), ("pressure flag 2023-24", "press", "db", 0.0),
        ("shotgun (zero)", "shotgun", "db", 0.0), ("points the play before (zero)", "prev_epa", "db", 0.0)]


def samples(d, C, keys):
    out = {}
    for name, col, kind, _ in keys:
        m = d[col].is_not_null().to_numpy() & (d["throw"].to_numpy() if kind == "throw" else True)
        S = Sample(d, C, m)
        out[name] = (S, S.resid(d[col].cast(pl.Float64).to_numpy()[S.idx]))
    return out


def plant():
    d = frame()
    C, R = controls(d), Rush(d)
    all_db = Sample(d, C, np.ones(d.height, bool))
    SS = samples(d, C, READ)
    rng = np.random.default_rng(11)
    res = {n: [] for n, *_ in READ}
    for _ in range(DRAWS):
        rt = R.deal(rng)
        for name, _, _, size in READ:
            S, y = SS[name]
            x, _ = worse(S, rt, all_db)
            b0 = S.fit(x, y)
            b1 = S.fit(x, y + size * x) if size else b0
            res[name].append((*b0, *b1))
    rows = []
    for name, _, _, size in READ:
        a = np.array(res[name])
        sd = a[:, 0].std()
        se0, se1 = np.maximum(a[:, 1:3].max(1), sd), np.maximum(a[:, 4:6].max(1), sd)
        fa = np.mean(np.abs(a[:, 0]) > Z * se0)
        found = np.mean(a[:, 3] - Z * se1 > 0) if size else float("nan")
        rows.append({"reading": name, "planted": size, "found": found, "false_alarms": fa, "dealt_sd": sd, "mean_dealt": a[:, 0].mean(), "plays": len(SS[name][0].idx)})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/part1_planted.csv")
    with pl.Config(tbl_cols=-1, tbl_rows=20, fmt_str_lengths=40):
        print(t)


def open_():
    d = frame()
    C, R = controls(d), Rush(d)
    all_db = Sample(d, C, np.ones(d.height, bool))
    P = {r["reading"]: r for r in pl.read_csv(f"{OUT}/part1_planted.csv").iter_rows(named=True)}
    # a reported reading with a planted size opens only if it is found 60% of the time
    keys = [k for k in READ if not k[3] or P[k[0]]["found"] >= 0.6]
    SS = samples(d, C, keys)
    rt = R.rating(R.val)
    rows = []
    for name, col, _, _ in keys:
        S, y = SS[name]
        x, U = worse(S, rt, all_db)
        b, s1, s2 = S.fit(x, y)
        se = max(s1, s2, P[name]["dealt_sd"])
        rows.append({"reading": name, "per_U": b, "lo": b - Z * se, "hi": b + Z * se, "se_game": s1, "se_dseason": s2, "se_dealt": P[name]["dealt_sd"], "level": float(d[col].cast(pl.Float64).to_numpy()[S.idx].mean()), "plays": len(S.idx), "U": U})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/part1_open.csv")
    with pl.Config(tbl_cols=-1, tbl_rows=20, fmt_str_lengths=40, float_precision=5):
        print(t)


ZONE = {"slot": (pl.col("air_yards") < 15) & (pl.col("pass_location") == "middle"), "outside": (pl.col("air_yards") < 15) & (pl.col("pass_location") != "middle"), "deep": pl.col("air_yards") >= 20}
PLANT = {"slot": 0.03, "outside": 0.01, "deep": -0.01}


class Zones:
    def __init__(self, d, C, col="epa"):
        base = d["throw"].to_numpy() & (d["dbk"] >= 5).to_numpy() & d[col].is_not_null().to_numpy() & d["pass_location"].is_not_null().to_numpy() & d["air_yards"].is_not_null().to_numpy()
        self.S, self.y = {}, {}
        for z, e in ZONE.items():
            S = Sample(d, C, base & d.select(e.fill_null(False)).to_series().to_numpy())
            self.S[z], self.y[z] = S, S.resid(d[col].cast(pl.Float64).to_numpy()[S.idx])
        # shared cluster codes so that gaps between places are clustered together
        self.codes = [np.unique(d[c].to_numpy(), return_inverse=True)[1] for c in ("game_id", "dseason")]

    def fit(self, rt, all_db, add=None):
        b, inf = {}, {}
        for z, S in self.S.items():
            x, _ = worse(S, rt, all_db)
            y = self.y[z] + (add[z] * x if add else 0)
            xx = x @ x
            b[z] = x @ y / xx
            e = x * (y - b[z] * x) / xx
            inf[z] = [np.bincount(g[S.idx], e, minlength=g.max() + 1) for g in self.codes]
        out = {k: (b[k], max(np.sqrt((i**2).sum()) for i in inf[k])) for k in b}
        for a, c in (("slot", "outside"), ("outside", "deep")):
            out[f"{a}-{c}"] = (b[a] - b[c], max(np.sqrt(((i - j) ** 2).sum()) for i, j in zip(inf[a], inf[c], strict=True)))
        return out


def zones_plant():
    d = frame()
    C, R = controls(d), Rush(d)
    all_db = Sample(d, C, np.ones(d.height, bool))
    Zs = Zones(d, C)
    rng = np.random.default_rng(12)
    null, with_ = [], []
    for _ in range(DRAWS):
        rt = R.deal(rng)
        null.append(Zs.fit(rt, all_db))
        with_.append(Zs.fit(rt, all_db, PLANT))
    keys = list(null[0])
    rows, hit = [], {}
    for k in keys:
        sd = np.std([q[k][0] for q in null])
        fa = np.mean([abs(q[k][0]) > Z * max(q[k][1], sd) for q in null])
        hit[k] = np.array([q[k][0] - Z * max(q[k][1], sd) > 0 for q in with_])
        rows.append({"reading": k, "found": float(hit[k].mean()), "false_alarms": float(fa), "dealt_sd": float(sd), "plays": len(Zs.S[k].idx) if k in Zs.S else None})
    rows.append({"reading": "both gaps", "found": float((hit["slot-outside"] & hit["outside-deep"]).mean()), "false_alarms": None, "dealt_sd": None, "plays": None})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/zones_planted.csv")
    with pl.Config(tbl_rows=20):
        print(t)


def zones_open(cols=("epa", "cpoe")):
    d = frame()
    C, R = controls(d), Rush(d)
    all_db = Sample(d, C, np.ones(d.height, bool))
    P = {r["reading"]: r for r in pl.read_csv(f"{OUT}/zones_planted.csv").iter_rows(named=True)}
    rows = []
    rt = R.rating(R.val)
    for col in cols:
        q = Zones(d, C, col).fit(rt, all_db)
        for k, (b, se) in q.items():
            if col == "epa":
                se = max(se, P[k]["dealt_sd"])
            rows.append({"measure": col, "reading": k, "per_U": b, "lo": b - Z * se, "hi": b + Z * se})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/zones_open.csv")
    with pl.Config(tbl_rows=20, float_precision=4):
        print(t)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    {"plant": plant, "open": open_, "zones_plant": zones_plant, "zones_open": zones_open}[sys.argv[1]]()
