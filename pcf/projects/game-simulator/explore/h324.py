"""H324 (MEASURES.md): are blowouts one side being much better that day? `python h324.py build`
reads 2012-2018 only and fixes the day's sd; `python h324.py final` reports 2012-2024 and 2019-2024.
Run `run.py sim build` (and `sim final`) first: B and the planted-day B come from there."""

# ruff: noqa: E501
from __future__ import annotations

import json
import sys

import numpy as np
import polars as pl
from data import CACHE, HERE
from measures import edges, h324_stats, measures, yardstick
from run import PLANTED_DAY, REPS, VERSIONS, load, parallel, pooled, real_stats, season_games

c = pl.col
BOOT = 2000


def real_h(seasons: list[int]) -> dict:
    """The real games' stats, one row per game, in season then game-id order."""
    rec, _, ep = load()
    parts = []
    for s in seasons:
        r = rec.filter(c("season") == s).with_columns(sim=c("game_id").rank("dense").cast(pl.Int32) - 1)
        parts.append(h324_stats(r, season_games(s)["gap"].to_numpy(), ep))
    g = join(parts)
    games = pl.concat([season_games(s) for s in seasons])
    g["gap"] = games["gap"].to_numpy()
    g["margin"] = np.concatenate([real_stats(s)["margin"].to_numpy() for s in seasons]).astype(float)
    return g


def sim_h(name: str, seasons: list[int]) -> dict:
    parts = []
    for s in seasons:
        path = CACHE / f"sim_{name}_{s}_0_{REPS}.npz"
        with np.load(path) as z:
            p = dict(z)
        p["gap"] = np.tile(season_games(s)["gap"].to_numpy(), REPS)
        p["margin"] = pl.read_parquet(path.with_suffix(".parquet")).sort("sim")["margin"].to_numpy().astype(float)
        parts.append(p)
    return join(parts)


def join(parts: list[dict]) -> dict:
    out = {k: np.concatenate([p[k] for p in parts]) for k in parts[0] if k not in ("xtx", "xty")}
    out["xtx"], out["xty"] = sum(p["xtx"] for p in parts), sum(p["xty"] for p in parts)
    return out


def boot_mean(x: np.ndarray, rng) -> np.ndarray:
    return np.array([x[rng.integers(0, x.size, x.size)].mean() for _ in range(BOOT)])


def diff(a: np.ndarray, b: np.ndarray, seed: int = 1) -> dict:
    """mean(a) - mean(b) with a 95% interval, resampling each set's games."""
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    rng = np.random.default_rng(seed)
    d = boot_mean(a, rng) - boot_mean(b, rng) if b.size < 100_000 else boot_mean(a, rng) - b.mean()
    return {"diff": float(a.mean() - b.mean()), "lo": float(np.quantile(d, 0.025)), "hi": float(np.quantile(d, 0.975)),
            "a": float(a.mean()), "b": float(b.mean()), "n": int(a.size)}  # fmt: skip


def day_of(excess: float) -> float:
    return float(np.sign(excess) * np.sqrt(abs(excess) / 2))


NO_MARGIN = [0, *range(8, 13)]  # the gap and the quarter only


def no_margin(st: dict) -> np.ndarray:
    """Added after the 2012-2018 look, not deciding: the margin at the snap soaks up part of a good day
    (the written fit recovers 0.029 of the planted 0.05), so also fit without it."""
    keep = np.ix_(NO_MARGIN, NO_MARGIN)
    beta = np.zeros(st["xty"].size)
    beta[NO_MARGIN] = np.linalg.lstsq(st["xtx"][keep], st["xty"][NO_MARGIN], rcond=None)[0]
    return beta


def real_question(real: dict, b: dict, planted: dict | None, fit=lambda st: None) -> dict:
    out = {}
    (ro, re), (bo, be) = edges(real, fit(real)), edges(b, fit(b))
    for name, rm, bm in (("all", np.ones(ro.size, bool), np.ones(bo.size, bool)),
                         ("17+", np.abs(real["margin"]) >= 17, np.abs(b["margin"]) >= 17)):  # fmt: skip
        d = diff((ro * re)[rm], (bo * be)[bm])
        d["day"] = [day_of(d[k]) for k in ("diff", "lo", "hi")]
        out[name] = d
    if planted is not None:
        po, pe = edges(planted, fit(planted))
        d = diff(po * pe, bo * be)
        d["day"] = [day_of(d[k]) for k in ("diff", "lo", "hi")]
        out["planted"] = d
    return out


def carry(real: dict, seasons: list[int]) -> dict:
    """Does a side's whole-game edge carry into its next game of the same season? The mean product of the
    two edges (points-value a play, squared) is what a season-long edge of one side would give."""
    beta = np.linalg.lstsq(real["xtx"], real["xty"], rcond=None)[0]
    res = real["sy"].sum(2) - real["sx"].sum(2) @ beta
    edge = res / real["cnt"].sum(2)
    home = edge[:, 0] - edge[:, 1]
    games = pl.concat([season_games(s) for s in seasons]).with_columns(edge=pl.Series(home))
    long = pl.concat([games.select("season", "week", team=c("home_team"), edge="edge"),
                      games.select("season", "week", team=c("away_team"), edge=-c("edge"))]).sort("season", "team", "week")  # fmt: skip
    long = long.with_columns(nxt=c("edge").shift(-1).over("season", "team")).drop_nulls("nxt")
    x = (long["edge"] * long["nxt"]).to_numpy()
    d = boot_mean(x, np.random.default_rng(3))
    return {"product": float(x.mean()), "lo": float(np.quantile(d, 0.025)), "hi": float(np.quantile(d, 0.975)),
            "corr": float(np.corrcoef(long["edge"], long["nxt"])[0, 1]), "n": int(x.size)}  # fmt: skip


def whose(real: dict, b: dict) -> dict:
    out = {}
    parts = {}
    for name, g in (("real", real), ("B", b)):
        big = np.abs(g["margin"]) >= 17
        win = np.sign(g["margin"][big])
        m = np.abs(g["margin"][big])
        gap = g["gap"][big] * win
        wf = np.where(win > 0, g["home5"][big], g["away5"][big])
        lf = np.where(win > 0, g["away5"][big], g["home5"][big])
        parts[name] = {"margin": m, "elo": gap, "five": wf - lf, "steady": m - gap - (wf - lf), "winner_five": wf, "steady_w": m - gap - wf}  # fmt: skip
        out[name] = {k: float(v.mean()) for k, v in parts[name].items()} | {"games": int(big.sum()), "share": float(big.mean())}
    out["steady_diff"] = diff(parts["real"]["steady"], parts["B"]["steady"], 5)
    out["steady_w_diff"] = diff(parts["real"]["steady_w"], parts["B"]["steady_w"], 6)
    half = out["real"]["margin"] / 2
    out["half_margin"] = half
    out["held"] = bool(out["real"]["steady"] > half and out["steady_diff"]["lo"] > 0)
    return out


def add_day(seasons: list[int], sd: float, name: str = "B_real_day") -> None:
    spec = {"tilt": True, "day_sd": sd}
    parallel([(s, name, spec, REPS, 0, False) for s in seasons], workers=10)


def pays(seasons: list[int], yard: list[int], day_name: str = "B_real_day") -> dict:
    real = {s: measures(real_stats(s)) for s in yard}
    sigma = yardstick(real, yard)["sigma"]
    rp = measures(pl.concat([real_stats(s).with_columns(sim=c("sim") + i * 10_000) for i, s in enumerate(seasons)]))
    keys = ["blowout", "margin_size", "big_bunch", "tov_bunch"]
    out = {"measures": {k: {"real": rp[k], "sigma": sigma[k]} for k in keys}}
    for name in ("B", day_name):
        m = measures(pl.concat([pooled(name, [s]).with_columns(sim=c("sim").cast(pl.Int64) + i * 10_000_000) for i, s in enumerate(seasons)]))  # fmt: skip
        z = [(m[k] - rp[k]) / sigma[k] for k in keys]
        for k in keys:
            out["measures"][k][name] = m[k]
        out[f"rms_z_{name}"] = float(np.sqrt(np.mean(np.square(z))))
    out["pays"] = out[f"rms_z_{day_name}"] < out["rms_z_B"]
    return out


def main(window: str) -> None:
    build = list(range(2012, 2019))
    if window == "build":
        real, b = real_h(build), sim_h("B", build)
        q = real_question(real, b, sim_h("B_day", build))
        sd = max(q["all"]["day"][0], 0.0)
        add_day(build, sd)
        alt = real_question(real, b, sim_h("B_day", build), no_margin)
        alt_sd = max(alt["all"]["day"][0], 0.0)
        add_day(build, alt_sd, "B_alt_day")
        out = {"seasons": build, "day_sd": sd, "real": q, "carry": carry(real, build), "whose": whose(real, b), "pays": pays(build, build),
               "no_margin": alt, "alt_day_sd": alt_sd, "alt_pays": pays(build, build, "B_alt_day")}  # fmt: skip
        (HERE / "h324_build.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    else:
        built = json.loads((HERE / "h324_build.json").read_text())
        sd, alt_sd = built["day_sd"], built["alt_day_sd"]
        later, every = list(range(2019, 2025)), list(range(2012, 2025))
        add_day(later, sd)
        add_day(later, alt_sd, "B_alt_day")
        out = {"alt_day_sd": alt_sd, "day_sd": sd, "planted_size": PLANTED_DAY}
        for name, seasons in (("2012-2024", every), ("2019-2024", later)):
            real, b = real_h(seasons), sim_h("B", seasons)
            out[name] = {"real": real_question(real, b, sim_h("B_day", seasons)), "carry": carry(real, seasons), "whose": whose(real, b),
                         "no_margin": real_question(real, b, sim_h("B_day", seasons), no_margin)}  # fmt: skip
        out["pays"] = pays(later, every)
        out["alt_pays"] = pays(later, every, "B_alt_day")
        (HERE / "h324_final.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    assert set(VERSIONS) >= {"B", "B_day"}
    main(sys.argv[1])
