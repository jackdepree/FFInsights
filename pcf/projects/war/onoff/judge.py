# ruff: noqa: E501
"""I1547's tests, by RULES.md, on build.py's tables. `python projects/war/onoff/judge.py > projects/war/onoff/judge.txt`.
A planted effect is the null run plus the effect: the slope moves by exactly the planted size and the
errors don't change, so power and false alarms come from the same 200 shuffled runs."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import polars as pl
from scipy.sparse import csr_matrix
from scipy.stats import norm

c = pl.col
OUT = Path(os.environ["PCF_DATA_DIR"]) / "interim" / "onoff_judge"
JOBS = ["rush", "tackle", "corner", "receiver", "back", "rund"]
NAMES = {"rush": "pass rushers", "tackle": "tackles", "corner": "corners", "receiver": "receivers, tight ends", "back": "backs", "rund": "run defenders"}
SIGN = {"rush": -1, "tackle": 1, "corner": 1, "depth": 1, "receiver": -1, "back": -1, "rund": 1}  # predicted change in y when a better man sits
RANK = {"corner", "depth"}
PLANT = {"corner": 0.01, "depth": 0.3}
DEF = {"rush", "corner", "rund"}
REPS, Z90 = 200, 1.645
RESULT: dict = {}

GAP = pl.read_parquet(OUT / "gap.parquet")
RAT = pl.read_parquet(OUT / "ratings.parquet")
K = {r["season"]: r for r in pl.read_parquet(OUT / "constants.parquet").to_dicts()}


def rows_of(design: str, job: str, what: str) -> pl.DataFrame:
    """The design's rows for one outcome: `y`, or `z` (the unrelated group), or `y2` (corner depth)."""
    base = "corner" if job == "depth" else job
    d = pl.read_parquet(OUT / f"{design.split('|')[0]}.parquet").filter(c("job") == base)
    if design.endswith("|fake"):  # games played just before a miss marked missed; misses dropped
        d = d.filter(c("off") == 0).with_columns(off=c("fake")).filter((c("off").max().over("key") == 1) & (c("off").min().over("key") == 0))
    yards = c("yards_gained").cast(pl.Float64).clip(-5, 20)
    d = d.filter(c("is_z") if what == "z" else c("is_y"))
    if what == "y":
        if base in ("rush", "tackle"):
            y = c("press")
        elif job == "corner":
            y = (c("pass_location") == c("side_loc")).cast(pl.Float64)
        elif job == "depth":
            d = d.filter(c("pass_location") == c("side_loc"))
            y = c("air_yards").cast(pl.Float64)
        elif job == "receiver":
            y = c("epa")
        else:
            y = yards
    elif base == "corner":
        d = d.filter((c("pass_location") != c("side_loc")) & (c("pass_location") != "middle"))
        y = c("air_yards").cast(pl.Float64)
    elif base == "tackle":
        d = d.filter(c("run_location").is_in(["left", "right"]) & (c("run_location") != c("side_loc")))
        y = yards
    elif base in ("rush", "receiver"):
        y = yards
    else:
        y = c("air_yards").cast(pl.Float64)
    return d.with_columns(y=y).drop_nulls(["y", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining"])


class Design:
    def __init__(self, design: str, job: str, what: str):
        base = "corner" if job == "depth" else job
        d = rows_of(design, job, what)
        self.job, self.base = job, base
        d = d.filter((c("off").max().over("key") == 1) & (c("off").min().over("key") == 0))
        d = d.with_columns(c("season").cast(pl.Int64))
        keys = d.select("key", "pid", "season").unique("key", keep="first").sort("key").with_row_index("g")
        d = d.join(keys.select("key", "g"), on="key", how="left")
        self.n, self.nkeys = d.height, keys.height
        self.g = d["g"].to_numpy().astype(np.int64)
        self.season = keys["season"].to_numpy()
        self.off = d["off"].to_numpy().astype(float)
        self.y = d["y"].to_numpy().astype(float)
        pack = ["o_rb", "o_te", "o_wr"] if base in DEF else ["d_dl", "d_lb", "d_db"]
        ctrl = d.select(
            d2=(c("down") == 2), d3=(c("down") == 3), d4=(c("down") == 4), dist=c("ydstogo").clip(1, 20),
            long3=(c("down") == 3) & (c("ydstogo") >= 6), field=c("yardline_100") / 50,
            score=c("score_differential") / 10, clock=c("game_seconds_remaining") / 900, *[c(p) for p in pack],
        ).to_numpy().astype(float)  # fmt: skip
        self.cnt = np.bincount(self.g)
        self.offdm = self.dm(self.off)
        self.ctrl = np.column_stack([self.dm(ctrl[:, j]) for j in range(ctrl.shape[1])])
        Zm = np.column_stack([self.offdm, self.ctrl])
        u, s, _ = np.linalg.svd(Zm, full_matrices=False)
        self.Q = u[:, s > 1e-9 * s[0]]
        self.ry = self.resid(self.dm(self.y))
        self.level = float(self.y[self.off == 0].mean())
        self.offshare = float(self.off.mean())
        # clusters: man, team-game, and both together
        _, self.man = np.unique(d["pid"].to_numpy(), return_inverse=True)
        _, self.tg = np.unique((d["game_id"] + "|" + d["team"]).to_numpy(), return_inverse=True)
        _, self.mt = np.unique(self.man.astype(np.int64) * 1_000_000 + self.tg, return_inverse=True)
        self.men = int(self.man.max()) + 1
        # gap matrix over (player, season): 1 for the man, -w for his replacements
        gp = GAP.filter((c("design") == design.split("|")[0]) & (c("job") == base)).join(keys.select("key", "g", sub="pid", s="season"), on="key", how="inner")
        gp = gp.with_columns(pl.col("season").cast(pl.Int64))
        r = RAT.filter(c("job") == base)
        ids = pl.concat([keys.select("pid", "season"), gp.select(pid="mate", season="season")]).unique().sort("season", "pid").with_row_index("i")
        ids = ids.join(r, on=["pid", "season"], how="left").sort("i")
        self.ids = ids
        col = dict(zip(zip(ids["pid"].to_list(), ids["season"].to_list(), strict=True), ids["i"].to_list(), strict=True))
        gi = gp["g"].to_numpy()
        mj = np.array([col[(m, s)] for m, s in zip(gp["mate"].to_list(), gp["season"].to_list(), strict=True)])
        sj = np.array([col[(p, s)] for p, s in zip(keys["pid"].to_list(), keys["season"].to_list(), strict=True)])
        rows = np.concatenate([np.arange(self.nkeys), gi])
        cols = np.concatenate([sj, mj])
        vals = np.concatenate([np.ones(self.nkeys), -gp["w"].to_numpy()])
        self.G = csr_matrix((vals, (rows, cols)), shape=(self.nkeys, ids.height))
        sh = gp.unique("g", keep="first").sort("g")
        assert sh.height == self.nkeys, "a man-game with no replacement"
        self.share = {k: np.where(np.isfinite(v := sh[k].to_numpy().astype(float)), v, np.nanmedian(v)) for k in ("tgt_share", "car_share", "plays_per_run")}
        self.idseason = ids["season"].to_numpy()

    def dm(self, v: np.ndarray) -> np.ndarray:
        return v - (np.bincount(self.g, v) / self.cnt)[self.g]

    def resid(self, v: np.ndarray) -> np.ndarray:
        return v - self.Q @ (self.Q.T @ v)

    def vector(self, model: str) -> np.ndarray:
        """Each (player, season)'s rating in that model's own units; unrated is replacement."""
        if model == "voe":
            v, repl = ("voe_pts", "pts_repl") if self.base == "receiver" else ("voe", "voe_repl")
            fill = {r["season"]: r[repl] for r in RAT.filter(c("job") == self.base).unique("season").to_dicts()}
            x = self.ids[v].to_numpy().astype(float)
            f = np.array([fill.get(s, 0.0) for s in self.idseason], float)
            return np.where(np.isfinite(x), x, f)
        x = self.ids[model].to_numpy().astype(float)
        return np.where(np.isfinite(x), x, 0.0)

    def factor(self, model: str) -> np.ndarray:
        j, k = self.base, {n: np.array([K[s][n] for s in self.season]) for n in ("press_per_credit", "epa_per_press", "epa_per_yard", "tfl_yards", "plays_per_att")}
        war = model != "voe"
        if j in ("rush", "tackle"):
            return 1 / np.abs(k["epa_per_press"]) if war else k["press_per_credit"]
        if j == "rund":
            return 1 / k["epa_per_yard"] if war else np.abs(k["tfl_yards"])
        if j == "receiver":
            return k["plays_per_att"] if war else self.share["tgt_share"]
        if j == "back":
            return self.share["plays_per_run"] / k["epa_per_yard"] if war else self.share["car_share"]
        raise ValueError(j)

    def gap(self, model: str, vec: np.ndarray) -> np.ndarray:
        raw = self.G @ vec
        if self.job in RANK:
            out = np.zeros_like(raw)
            for s in np.unique(self.season):
                m = self.season == s
                rk = raw[m].argsort().argsort()
                out[m] = norm.ppf((rk + 0.5) / m.sum())
            return out / out.std()
        return SIGN[self.job] * self.factor(model) * raw

    def shuffles(self, model: str, rng_seed: int = 11):
        """Ratings moved among the players of each season, the same moves for every model."""
        rng = np.random.default_rng(rng_seed)
        base = self.vector(model)
        groups = [np.flatnonzero(self.idseason == s) for s in np.unique(self.idseason)]
        for _ in range(REPS):
            v = base.copy()
            for ix in groups:
                v[ix] = base[rng.permutation(ix)]
            yield self.gap(model, v)

    def x(self, d: np.ndarray) -> np.ndarray:
        return self.resid(d[self.g] * self.offdm)

    def cluster_cov(self, U: np.ndarray) -> np.ndarray:
        """Two-way (man, team-game) covariance of summed scores."""
        def meat(ix):
            n = ix.max() + 1
            S = np.column_stack([np.bincount(ix, U[:, j], n) for j in range(U.shape[1])])
            return S.T @ S * n / (n - 1)

        return meat(self.man) + meat(self.tg) - meat(self.mt)

    def one(self, d: np.ndarray) -> dict:
        rx = self.x(d)
        sxx = rx @ rx
        b = rx @ self.ry / sxx
        infl = rx * (self.ry - b * rx) / sxx
        se = float(np.sqrt(max(self.cluster_cov(infl[:, None])[0, 0], 0)))
        return {"b": float(b), "se": se, "infl": infl, "rx": rx, "sd": float(d.std())}

    def fit(self, model: str) -> dict:
        d = self.gap(model, self.vector(model))
        got = self.one(d)
        null = [self.one(p) for p in self.shuffles(model)]
        got["nb"] = np.array([n["b"] for n in null])
        got["nsd_b"] = np.array([n["b"] * n["sd"] for n in null])
        nse = np.array([n["se"] for n in null])
        spread = got["nb"].std()
        se_r = np.maximum(nse, spread)
        eff = PLANT.get(self.job, 1.0)
        got["power"] = float(np.mean(got["nb"] + eff - Z90 * se_r > 0))
        got["false"] = float(np.mean(np.abs(got["nb"]) > Z90 * se_r))
        got["range_se"] = max(got["se"], spread)
        got["open"] = bool(got["power"] >= 0.60 and got["false"] <= 0.15)
        # b0: what sitting does at a zero predicted change
        C = self.ctrl
        X = np.column_stack([d[self.g] * self.offdm, self.offdm, C])
        got["b0"] = float(np.linalg.lstsq(X, self.dm(self.y), rcond=None)[0][1])
        return got


def interval(b: float, se: float) -> list[float]:
    return [round(b, 4), round(b - Z90 * se, 4), round(b + Z90 * se, 4)]


def verdict(job: str, lo: float, hi: float) -> str:
    if job in RANK:
        return "right way" if lo > 0 else "wrong way" if hi < 0 else "nothing shown"
    if lo > 0:
        return "too big" if hi < 1 else "too small" if lo > 1 else "sized"
    if hi < 0:
        return "wrong way"
    return "nothing shown, and too big" if hi < 1 else "nothing shown"


def run(design: str, job: str, models: list[str], extras: bool) -> None:
    D = Design(design, job, "y")
    key = f"{design}|{job}"
    info = {"rows": D.n, "units": D.nkeys, "men": D.men, "off_share": round(D.offshare, 3), "level_on": round(D.level, 4)}
    res = RESULT[key] = {"info": info, "models": {}}
    print(f"\n## {design}: {job}  {info}", flush=True)
    fits = {}
    for m in models:
        f = fits[m] = D.fit(m)
        r = res["models"][m] = {"power": f["power"], "false": f["false"], "gap_sd": round(f["sd"], 4), "open": f["open"]}
        if not f["open"]:
            print(f"- {m}: planted found {f['power']:.0%}, false alarms {f['false']:.0%} -> CAN'T SEE IT (gap spread {f['sd']:.4f})")
            continue
        iv = interval(f["b"], f["range_se"])
        r.update(slope=iv, per_sd=interval(f["b"] * f["sd"], f["range_se"] * f["sd"]), verdict=verdict(job, iv[1], iv[2]),
                 cluster_se=round(f["se"], 4), b0=round(f["b0"], 4), shuffle_sd=round(float(f["nb"].std()), 4), beats=int((f["b"] > f["nb"]).sum()))
        print(f"- {m}: planted {f['power']:.0%}, false {f['false']:.0%}; slope {iv[0]:+.3f} (90% {iv[1]:+.3f} to {iv[2]:+.3f}) -> {r['verdict']}; per spread {r['per_sd']}; gap spread {f['sd']:.4f}; above {r['beats']}/{REPS} shuffles")
    if not extras:
        return
    both = [m for m in ("voe", "war") if m in fits and res["models"][m]["open"]]
    if len(both) == 2:
        v, w = fits["voe"], fits["war"]
        diff = v["b"] * v["sd"] - w["b"] * w["sd"]
        se = max(float(np.sqrt(max(D.cluster_cov((v["infl"] * v["sd"] - w["infl"] * w["sd"])[:, None])[0, 0], 0))), float((v["nsd_b"] - w["nsd_b"]).std()))
        res["diff_per_sd"] = interval(diff, se)
        raw_se = float(np.sqrt(max(D.cluster_cov((v["infl"] - w["infl"])[:, None])[0, 0], 0)))
        res["diff_slope"] = interval(v["b"] - w["b"], max(raw_se, float((v["nb"] - w["nb"]).std())))
        gv, gw = D.gap("voe", D.vector("voe")), D.gap("war", D.vector("war"))
        res["gap_corr"] = round(float(np.corrcoef(gv, gw)[0, 1]), 3)
        X = np.column_stack([v["rx"], w["rx"]])
        A = np.linalg.inv(X.T @ X)
        b = A @ (X.T @ D.ry)
        U = (X * (D.ry - X @ b)[:, None]) @ A
        cov = D.cluster_cov(U)
        null = []
        for pv, pw in zip(D.shuffles("voe"), D.shuffles("war"), strict=True):
            Xn = np.column_stack([D.x(pv), D.x(pw)])
            null.append(np.linalg.solve(Xn.T @ Xn, Xn.T @ D.ry))
        nsd = np.std(null, axis=0)
        res["joint"] = {m: interval(b[i] * (v, w)[i]["sd"], max(float(np.sqrt(max(cov[i, i], 0))), float(nsd[i])) * (v, w)[i]["sd"]) for i, m in enumerate(("voe", "war"))}
        print(f"- VOE minus WAR, per spread: {res['diff_per_sd']}; converted slopes: {res['diff_slope']}; gaps correlate {res['gap_corr']}")
        print(f"- both together, per spread: {res['joint']}")


def placebo(job: str, models: list[str]) -> None:
    D = Design("main", job, "z")
    res = RESULT[f"main|{job}"]["placebo"] = {"rows": D.n}
    for m in models:
        f = D.fit(m)
        res[m] = interval(f["b"] * f["sd"], f["range_se"] * f["sd"])
        res[m + "_zero"] = bool(res[m][1] <= 0 <= res[m][2])
        print(f"- unrelated group, {m}, per spread: {res[m]} {'zero' if res[m + '_zero'] else 'NOT ZERO'} ({D.n} rows)")


def main() -> None:
    for job in [*JOBS, "depth"]:
        models = ["war"] if job == "tackle" else ["voe", "war"]
        run("main", job, models, True)
        if job != "depth":
            placebo(job, models)
    for design in ("hurt", "whole", "whole|fake"):
        for job in JOBS:
            run(design, job, ["war"] if job == "tackle" else ["voe", "war"], False)
    print("\n## WAR not sized (season_points)")
    for job in ["rush", "tackle", "corner", "receiver", "back", "rund"]:
        D = Design("main", job, "y")
        f = D.fit("war_raw")
        r = RESULT[f"main|{job}"]["war_raw"] = {"power": f["power"], "false": f["false"], "open": f["open"]}
        if f["open"]:
            iv = interval(f["b"], f["range_se"])
            r.update(slope=iv, verdict=verdict(job, iv[1], iv[2]))
        print(f"- {job}: {r}")
    (OUT / "results.json").write_text(json.dumps(RESULT, indent=1))


if __name__ == "__main__":
    main()
