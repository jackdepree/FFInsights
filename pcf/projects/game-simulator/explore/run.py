"""Runs: `noise` (the yardstick on 2012-2018, seed wobble, games needed), `sim WINDOW` (every version
for the window's seasons, saved per game), `report WINDOW` (the five checks and planted checks).
WINDOW is `build` (2012-2018) or `final` (2019-2024). Usage: python run.py noise | sim build | report build"""

# ruff: noqa: E501
from __future__ import annotations

import json
import sys
from functools import cache
from multiprocessing import Pool as Workers

import numpy as np
import polars as pl
from data import CACHE, HERE, PASS, PEN, RUN
from engine import Options, Pool, simulate
from measures import CHECKS, distance, epa_home, game_stats, h324_stats, measures, yardstick

c = pl.col
WINDOWS = {"build": list(range(2012, 2019)), "final": list(range(2019, 2025))}
REPS = 200  # games per matchup (see noise.txt)
CHUNK = 25
CAL_GAMES = 100_000
PLANTED_DAY = 0.05
VERSIONS = {
    "A": {"tilt": False},
    "B": {"tilt": True},
    "B_day": {"tilt": True, "day_fixed": PLANTED_DAY},
    "B_turnovers": {"tilt": True, "turnover": 0.2},
    "B_lateclock": {"tilt": True, "late": 0.85},
}


@cache
def load():
    return pl.read_parquet(CACHE / "records.parquet"), pl.read_parquet(CACHE / "games.parquet"), np.load(CACHE / "ep.npy")


def real_stats(season: int) -> pl.DataFrame:
    rec, _, _ = load()
    r = rec.filter(c("season") == season).with_columns(sim=c("game_id").rank("dense").cast(pl.Int32) - 1)
    return game_stats(r)


def calibrate(season: int) -> dict:
    """Margin points (k) and points-value per snap (kappa) for a unit of tilt, from the season's own pool."""
    path = CACHE / f"cal_{season}.json"
    if path.exists():
        return json.loads(path.read_text())
    rec, _, ep = load()
    pool = Pool(rec, season, ep)
    out = {}
    for name, t in (("zero", 0.0), ("up", 0.1)):
        ev = simulate(pool, np.full(CAL_GAMES, t), seed=10_000 + season)
        v = epa_home(ev, ep)
        live = (ev["kind"].is_in([RUN, PASS, PEN])).to_numpy()
        off = ev["off"].to_numpy()
        sim = ev["sim"].to_numpy()
        margin = np.bincount(sim, weights=np.where(off == 0, 1, -1) * (ev["pts_off"].to_numpy() - ev["pts_def"].to_numpy()).astype(float))
        out[name] = {"margin": float(margin.mean()), "home": float(v[live & (off == 0)].mean()), "away": float((-v)[live & (off == 1)].mean())}
    k = (out["up"]["margin"] - out["zero"]["margin"]) / 0.1
    kappa = ((out["up"]["home"] - out["zero"]["home"]) - (out["up"]["away"] - out["zero"]["away"])) / 2 / 0.1
    res = {"k": k, "kappa": kappa, "zero_margin": out["zero"]["margin"]}
    path.write_text(json.dumps(res))
    return res


def season_games(season: int) -> pl.DataFrame:
    _, games, _ = load()
    return games.filter(c("season") == season).sort("game_id")


def run_season(job: tuple) -> pl.DataFrame | dict:
    """(season, version name, spec, reps, seed, want_h324). Saves the per-game rows; returns their path."""
    season, name, spec, reps, seed, want_h = job
    rec, _, ep = load()
    pool = Pool(rec, season, ep)
    cal = calibrate(season)
    gap = season_games(season)["gap"].to_numpy()
    stats, hs, xtx, xty = [], [], 0, 0
    for i, start in enumerate(range(0, reps, CHUNK)):
        r = min(CHUNK, reps - start)
        g = np.tile(gap, r)
        rng = np.random.default_rng([seed, season, i, 7])
        t = np.clip(g / cal["k"], -1, 1) if spec["tilt"] else np.zeros(g.size)
        day = None
        if "day_fixed" in spec:
            day = rng.choice([-1.0, 1.0], (g.size, 2)) * spec["day_fixed"] / cal["kappa"]
        if "day_sd" in spec:
            day = rng.standard_normal((g.size, 2)) * spec["day_sd"] / cal["kappa"]
        opts = Options(turnover_extra=spec.get("turnover", 0.0), late_clock=spec.get("late", 1.0))
        ev = simulate(pool, t, seed=np.random.SeedSequence([seed, season, i]).generate_state(1)[0], day=day, opts=opts)
        stats.append(game_stats(ev).with_columns(sim=c("sim") + start * gap.size))
        if want_h:
            h = h324_stats(ev, g if spec["tilt"] else np.zeros(g.size), ep)
            xtx, xty = xtx + h.pop("xtx"), xty + h.pop("xty")
            hs.append(h)
    out = CACHE / f"sim_{name}_{season}_{seed}_{reps}.parquet"
    pl.concat(stats).write_parquet(out)
    if want_h:
        keys = hs[0].keys()
        np.savez(out.with_suffix(".npz"), xtx=xtx, xty=xty, **{k: np.concatenate([h[k] for h in hs]) for k in keys})
    return str(out)


def pooled(name: str, seasons: list[int], seed: int = 0, reps: int = REPS) -> pl.DataFrame:
    return pl.concat([pl.read_parquet(CACHE / f"sim_{name}_{s}_{seed}_{reps}.parquet") for s in seasons])


def parallel(jobs: list[tuple], workers: int = 8) -> None:
    for s in sorted({j[0] for j in jobs}):
        calibrate(s)
    with Workers(workers) as w:
        w.map(run_season, jobs, chunksize=1)


def noise() -> None:
    seasons = WINDOWS["build"]
    real = {s: measures(real_stats(s)) for s in seasons}
    y = yardstick(real, seasons)
    lines = ["Season-to-season noise, real 2012-2018 (the final look uses 2012-2024 pairs).", "",
             f"{'check / measure':28s}" + "".join(f"{s:>9d}" for s in seasons) + f"{'sigma':>9s}"]  # fmt: skip
    for check, ms in CHECKS.items():
        lines.append(f"{check}: threshold {y['threshold'][check]:.2f} (95th percentile of the gaps), median gap {y['median_gap'][check]:.2f}")
        for m in ms:
            lines.append(f"  {m:26s}" + "".join(f"{real[s][m]:9.3f}" for s in seasons) + f"{y['sigma'][m]:9.3f}")
    seeds = range(5)
    for reps in (50, 200):
        parallel([(s, "B", VERSIONS["B"], reps, seed, False) for s in seasons for seed in seeds], workers=10)
        runs = [measures(pooled("B", seasons, seed, reps)) for seed in seeds]
        rm = measures(pl.concat([real_stats(s).with_columns(sim=c("sim") + i * 1000) for i, s in enumerate(seasons)]))
        lines += ["", f"Seed wobble, B over 2012-2018, {reps} games a matchup, 5 seeds:"]
        for check, ms in CHECKS.items():
            d = [distance(r, rm, y["sigma"], check) for r in runs]
            w = max(ms, key=lambda m: np.std([r[m] for r in runs], ddof=1) / y["sigma"][m])
            worst = np.std([r[w] for r in runs], ddof=1) / y["sigma"][w]
            lines.append(f"  {check:26s} distance sd {np.std(d, ddof=1):.4f} ({100 * np.std(d, ddof=1) / y['threshold'][check]:.1f}% of threshold); "
                         f"worst measure {w} sd {worst:.3f} sigma")  # fmt: skip
    text = "\n".join(lines)
    (HERE / "noise.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


def h_day_sd() -> float:
    return json.loads((HERE / "h324_build.json").read_text())["day_sd"]


def sim(window: str) -> None:
    parallel([(s, name, spec, REPS, 0, name in ("A", "B", "B_day")) for s in WINDOWS[window] for name, spec in VERSIONS.items()], workers=10)


def report(window: str) -> None:
    seasons = WINDOWS[window]
    yard_seasons = seasons if window == "build" else list(range(2012, 2025))
    real = {s: measures(real_stats(s)) for s in yard_seasons}
    y = yardstick(real, yard_seasons)

    def together(frames):
        return measures(pl.concat([f.with_columns(sim=c("sim").cast(pl.Int64) + i * 10_000_000) for i, f in enumerate(frames)]))

    rp = together([real_stats(s) for s in seasons])
    sims = {n: together([pooled(n, [s]) for s in seasons]) for n in VERSIONS}
    by_season = {n: {s: measures(pooled(n, [s])) for s in seasons} for n in ("A", "B")}
    blind = {"Scores": ["B_day"], "Comebacks": ["B_day"], "Drives": ["B_turnovers"], "Big plays and turnovers": ["B_turnovers"], "Late game": ["B_lateclock"]}  # fmt: skip
    out = {"window": window, "yardstick_seasons": yard_seasons, "checks": {}, "measures": {}}
    lines = [f"The five checks, {seasons[0]}-{seasons[-1]}; yardstick from {yard_seasons[0]}-{yard_seasons[-1]} season pairs.", ""]
    lines.append(f"{'check':25s}{'threshold':>10s}{'A dist':>8s}{'B dist':>8s}{'A season':>9s}{'B season':>9s}  {'A':>6s}{'B':>6s}   planted (from clean B | from real)")
    for check in CHECKS:
        th = y["threshold"][check]
        d = {n: distance(sims[n], rp, y["sigma"], check) for n in VERSIONS}
        ds = {n: float(np.mean([distance(by_season[n][s], real[s], y["sigma"], check) for s in seasons])) for n in ("A", "B")}
        planted = {p: (distance(sims[p], sims["B"], y["sigma"], check), d[p]) for p in VERSIONS if p.startswith("B_")}
        sees = planted[blind[check][0]][0] > th
        verdict = {n: ("blind" if not sees else "pass" if d[n] <= th else "fail") for n in ("A", "B")}
        out["checks"][check] = {"threshold": th, "dist": d, "season_mean": ds, "planted": planted, "sees": bool(sees), "verdict": verdict}
        lines.append(f"{check:25s}{th:10.2f}{d['A']:8.2f}{d['B']:8.2f}{ds['A']:9.2f}{ds['B']:9.2f}  {verdict['A']:>6s}{verdict['B']:>6s}   "
                     + "  ".join(f"{p[2:]} {a:.2f}|{b:.2f}{'*' if p in blind[check] else ''}" for p, (a, b) in planted.items()))  # fmt: skip
    lines += ["(* the mistake that check must see; 'blind' = it did not, so the check passes no one)", "",
              f"{'measure':26s}{'real':>9s}{'A':>9s}{'B':>9s}{'sigma':>8s}{'z A':>7s}{'z B':>7s}{'z day':>7s}{'z tov':>7s}{'z late':>7s}"]  # fmt: skip
    for check, ms in CHECKS.items():
        lines.append(check)
        for m in ms:
            z = {n: (sims[n][m] - rp[m]) / y["sigma"][m] for n in VERSIONS}
            out["measures"][m] = {"real": rp[m], "sigma": y["sigma"][m], **{n: sims[n][m] for n in VERSIONS}}
            lines.append(f"  {m:24s}{rp[m]:9.3f}{sims['A'][m]:9.3f}{sims['B'][m]:9.3f}{y['sigma'][m]:8.3f}{z['A']:7.1f}{z['B']:7.1f}"
                         f"{z['B_day']:7.1f}{z['B_turnovers']:7.1f}{z['B_lateclock']:7.1f}{'  <--' if abs(z['B']) > 2 else ''}")  # fmt: skip
    text = "\n".join(lines)
    (HERE / f"checks_{window}.txt").write_text(text + "\n", encoding="utf-8")
    (HERE / f"checks_{window}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(text)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "noise":
        noise()
    else:
        {"sim": sim, "report": report}[cmd](sys.argv[2])
