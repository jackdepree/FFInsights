"""Round two (MEASURES2.md). Usage:

    python run2.py WINDOW SPEC [SPEC ...] [--planted] [--seed N]

WINDOW is `build` (2012-2018) or `final` (2019-2024). SPEC is `base` (round one's two teams), `A`
(round one's no teams) or comma-joined fixes: `late=10,decay=0.8,soft=1,rate=split:1.0,half=0.001:0`.
Prints each measure's miss in luck units and saves `round2/{window}_{spec}[_s{seed}].json`."""

# ruff: noqa: E501
from __future__ import annotations

import json
import os
import sys
from functools import cache
from multiprocessing import Pool as Workers

os.environ.setdefault("POLARS_MAX_THREADS", "2")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import polars as pl
from data import CACHE, HERE, PASS, PEN, RUN
from engine import Options, Pool, simulate
from measures import CHECKS, epa_home, game_stats, measures
from run import CAL_GAMES, CHUNK, PLANTED_DAY, REPS, WINDOWS, load, real_stats

c = pl.col
OUT = HERE / "round2"
PLANTED = {"day": {"day_fixed": PLANTED_DAY}, "turnovers": {"turnover": 0.2}, "lateclock": {"late_clock": 0.85}}
CATCHES = {"Scores": "day", "Comebacks": "day", "Drives": "turnovers", "Big plays and turnovers": "turnovers", "Late game": "lateclock"}


def parse(spec: str) -> dict:
    cfg = {"tilt": spec != "A", "late": 0, "decay": 1.0, "soft": False, "deep": False, "rate": None, "half": (0.0, 0.0)}
    for part in spec.split(","):
        if part in ("base", "A"):
            continue
        k, v = part.split("=")
        if k == "late":
            cfg[k] = int(v)
        elif k == "decay":
            cfg[k] = float(v)
        elif k in ("soft", "deep"):
            cfg[k] = v == "1"
        elif k == "rate":
            form, g = v.split(":")
            cfg[k] = (form, float(g))
        else:
            a, b = v.split(":")
            cfg[k] = (float(a), float(b))
    return cfg


def safe(spec: str) -> str:
    return spec.replace(":", "-").replace("=", "").replace(",", "_")


def make_pool(cfg: dict, season: int) -> Pool:
    rec, _, ep = load()
    return Pool(rec, season, ep, decay=cfg["decay"], late=cfg["late"] > 0, deep=cfg["deep"])


def options(cfg: dict, **extra) -> Options:
    return Options(late_min=cfg["late"] or 25, halftime=cfg["half"], **extra)


# ---------------------------------------------------------------- fix 4: ratings


@cache
def team_games() -> pl.DataFrame:
    """One row a team a game: its mean points-value a run, pass or penalty, and the same allowed."""
    rec, games, ep = load()
    v = epa_home(rec, ep) * (1 - 2 * rec["off"].to_numpy().astype(np.int64))
    p = rec.with_columns(v=pl.Series(v)).filter(c("kind").is_in([RUN, PASS, PEN]))
    a = p.group_by("game_id", "off").agg(v=c("v").mean())
    g = games.select("game_id", "season", "week", "home_team", "away_team")
    out = []
    for side, team in ((0, "home_team"), (1, "away_team")):
        out.append(g.join(a.filter(c("off") == side).select("game_id", offv=c("v")), on="game_id")
                   .join(a.filter(c("off") == 1 - side).select("game_id", defv=c("v")), on="game_id")
                   .select("game_id", "season", "week", "offv", "defv", team=c(team)))  # fmt: skip
    return pl.concat(out)


@cache
def surplus(season: int) -> np.ndarray:
    """(games, 2), in the order of the season's games by id: each side's expected points-value a snap
    above average, from both teams' games finished before the week (MEASURES2.md, fix 4)."""
    rec, games, _ = load()
    t = team_games()
    mean = t.filter(c("season") == season - 1)["offv"].mean()
    rows = games.filter(c("season") == season).sort("game_id")
    this, last = t.filter(c("season") == season), t.filter(c("season") == season - 1)
    cache_ = {}

    def rating(team: str, week: int) -> tuple[float, float]:
        if (team, week) not in cache_:
            a, b = this.filter(c("team") == team, c("week") < week), last.filter(c("team") == team)
            w = a.height + 0.4 * b.height + 8
            cache_[team, week] = tuple(float(((a[k] - mean).sum() + 0.4 * (b[k] - mean).sum()) / w) for k in ("offv", "defv"))
        return cache_[team, week]

    out = np.zeros((rows.height, 2))
    for i, r in enumerate(rows.iter_rows(named=True)):
        ho, hd = rating(r["home_team"], r["week"])
        ao, ad = rating(r["away_team"], r["week"])
        out[i] = ho + ad, ao + hd
    return out


def rating_tilt(cfg: dict, season: int, kappa: float) -> np.ndarray | float:
    if not cfg["rate"]:
        return 0.0
    form, g = cfg["rate"]
    u = surplus(season)
    return g * (u if form == "split" else np.repeat(u.mean(1, keepdims=True), 2, 1)) / kappa


# ---------------------------------------------------------------- calibration and runs


def season_games(season: int) -> pl.DataFrame:
    return load()[1].filter(c("season") == season).sort("game_id")


def tilts(cfg: dict, season: int, cal: dict, gap: np.ndarray, reps: int, lam: float) -> np.ndarray:
    """(games, 2): each side's tilt for `reps` copies of the season's matchups."""
    if not cfg["tilt"]:
        return np.zeros((gap.size * reps, 2))
    base = lam * gap / cal["k"]
    one = np.clip(np.column_stack([base, -base]) + rating_tilt(cfg, season, cal["kappa"]), -1, 1)
    return np.tile(one, (reps, 1))


def sim_margin(ev: pl.DataFrame, n: int) -> np.ndarray:
    pts = (ev["pts_off"].to_numpy().astype(float) - ev["pts_def"].to_numpy()) * np.where(ev["off"].to_numpy() == 0, 1, -1)
    return np.bincount(ev["sim"].to_numpy(), weights=pts, minlength=n)


def calibrate(job: tuple) -> dict:
    """k (margin points per unit of tilt), kappa (points-value a snap per unit) and, for fix 3, lambda."""
    spec, season = job
    path = CACHE / f"cal2_{safe(spec)}_{season}.json"
    if path.exists():
        return json.loads(path.read_text())
    cfg = parse(spec)
    rec, games, ep = load()
    pool = make_pool(cfg, season)
    out = {}
    plain = Options(late_min=cfg["late"] or 25)
    for name, t in (("zero", 0.0), ("up", 0.1)):
        ev = simulate(pool, np.full(CAL_GAMES, t), seed=10_000 + season, opts=plain)
        v = epa_home(ev, ep)
        live = ev["kind"].is_in([RUN, PASS, PEN]).to_numpy()
        off = ev["off"].to_numpy()
        out[name] = {"margin": float(sim_margin(ev, CAL_GAMES).mean()), "home": float(v[live & (off == 0)].mean()), "away": float((-v)[live & (off == 1)].mean())}
    res = {"k": (out["up"]["margin"] - out["zero"]["margin"]) / 0.1,
           "kappa": ((out["up"]["home"] - out["zero"]["home"]) - (out["up"]["away"] - out["zero"]["away"])) / 2 / 0.1, "lambda": 1.0}  # fmt: skip
    if cfg["soft"]:
        gap = season_games(season)["gap"].to_numpy()
        reps = CAL_GAMES // gap.size
        var = []
        for lam in (0.0, 1.0):
            t = tilts(cfg, season, res, gap, reps, lam)
            ev = simulate(pool, t, seed=20_000 + season, opts=options(cfg), gap=np.tile(gap, reps))
            var.append(sim_margin(ev, t.shape[0]).var())
        past = games.filter(c("season").is_between(season - 6, season - 1))
        target = float((past["home_score"] - past["away_score"]).to_numpy().std())
        res |= {"target_sd": target, "v0": var[0], "v1": var[1], "lambda": float(np.sqrt(np.clip((target**2 - var[0]) / (var[1] - var[0]), 0, 1)))}
    path.write_text(json.dumps(res))
    return res


def sim_path(spec: str, version: str, season: int, seed: int):
    return CACHE / f"r2_{safe(spec)}_{version}_{season}_{seed}.parquet"


def run_season(job: tuple) -> None:
    """(spec, season, version: clean or a planted mistake, seed). Saves the per-game rows."""
    spec, season, version, seed = job
    cfg = parse(spec)
    pool = make_pool(cfg, season)
    cal = calibrate((spec, season))
    gap = season_games(season)["gap"].to_numpy()
    mistake = PLANTED.get(version, {})
    stats = []
    for i, start in enumerate(range(0, REPS, CHUNK)):
        r = min(CHUNK, REPS - start)
        g = np.tile(gap, r)
        rng = np.random.default_rng([seed, season, i, 7])
        t = tilts(cfg, season, cal, gap, r, cal["lambda"])
        day = None
        if "day_fixed" in mistake:
            day = rng.choice([-1.0, 1.0], (g.size, 2)) * mistake["day_fixed"] / cal["kappa"]
        opts = options(cfg, turnover_extra=mistake.get("turnover", 0.0), late_clock=mistake.get("late_clock", 1.0))
        ev = simulate(pool, t, seed=np.random.SeedSequence([seed, season, i]).generate_state(1)[0], day=day, opts=opts, gap=g)
        stats.append(game_stats(ev).with_columns(sim=c("sim") + start * gap.size))
    pl.concat(stats).write_parquet(sim_path(spec, version, season, seed))


def run(specs: list[str], seasons: list[int], versions: list[str], seed: int = 0, workers: int = 10) -> None:
    jobs = [(sp, s, v, seed) for sp in specs for s in seasons for v in versions if not sim_path(sp, v, s, seed).exists()]
    if not jobs:
        return
    with Workers(workers) as w:
        w.map(calibrate, sorted({(j[0], j[1]) for j in jobs}), chunksize=1)
        w.map(run_season, jobs, chunksize=1)


def together(frames: list[pl.DataFrame]) -> pl.DataFrame:
    return pl.concat([f.with_columns(sim=c("sim").cast(pl.Int64) + i * 10_000_000) for i, f in enumerate(frames)])


def units(window: str) -> tuple[dict, dict]:
    """The real numbers of the window and each one's luck unit."""
    path = OUT / f"units_{window}.json"
    if path.exists():
        d = json.loads(path.read_text())
        return d["real"], d["unit"]
    rp = together([real_stats(s) for s in WINDOWS[window]])
    real = measures(rp)
    rng = np.random.default_rng(0)
    bs = [measures(rp[rng.integers(0, rp.height, rp.height)]) for _ in range(2000)]
    unit = {k: float(np.std([b[k] for b in bs])) or 0.0005 for k in real}
    OUT.mkdir(exist_ok=True)
    path.write_text(json.dumps({"games": rp.height, "real": real, "unit": unit}, indent=1))
    return real, unit


def summary(sim: dict, real: dict, unit: dict) -> dict:
    z = {m: (sim[m] - real[m]) / unit[m] for m in real}
    checks = {k: {"clear": int(sum(abs(z[m]) > 3 for m in ms)), "avg": float(np.mean([abs(z[m]) for m in ms]))} for k, ms in CHECKS.items()}
    return {"z": z, "checks": checks, "clear": sum(v["clear"] for v in checks.values()), "avg": float(np.mean([abs(v) for v in z.values()]))}


def score(window: str, spec: str, planted: bool, seed: int = 0) -> dict:
    seasons = WINDOWS[window]
    real, unit = units(window)
    games = together([pl.read_parquet(sim_path(spec, "clean", s, seed)) for s in seasons])
    sim = measures(games)
    out = {"spec": spec, "window": window, "seed": seed, "sim": sim, **summary(sim, real, unit)}
    out["extra"] = {
        "margin_sd": float(games["margin"].std()), "total_sd": float(games["total"].std()),
        "big_r": float(np.corrcoef(games["big_h"], games["big_a"])[0, 1]),
    }  # fmt: skip
    cals = [calibrate((spec, s)) for s in seasons]
    out["cal"] = {k: [round(x[k], 3) for x in cals] for k in ("k", "kappa", "lambda")}
    if planted:
        out["planted"] = {}
        for p in PLANTED:
            m = measures(together([pl.read_parquet(sim_path(spec, p, s, seed)) for s in seasons]))
            shift = {k: (m[k] - sim[k]) / unit[k] for k in real}
            out["planted"][p] = {ch: {"max": float(max(abs(shift[x]) for x in ms)), "measure": max(ms, key=lambda x: abs(shift[x]))} for ch, ms in CHECKS.items()}  # fmt: skip
        out["verdict"] = {}
        for ch in CHECKS:
            caught = out["planted"][CATCHES[ch]][ch]["max"] > 3
            out["verdict"][ch] = {"catches": bool(caught), "pass": bool(caught and out["checks"][ch]["clear"] == 0)}
    (OUT / f"{window}_{safe(spec)}{f'_s{seed}' if seed else ''}.json").write_text(json.dumps(out, indent=1))
    return out


def show(results: list[dict], window: str) -> None:
    real, unit = units(window)
    print(f"{'measure':22s}{'real':>9s}{'unit':>8s}" + "".join(f"{r['spec'][-22:]:>24s}" for r in results))
    for check, ms in CHECKS.items():
        print(f"{check:39s}" + "".join(f"{r['checks'][check]['clear']:>9d} clear, avg {r['checks'][check]['avg']:5.2f}" for r in results))
        for m in ms:
            print(f"  {m:20s}{real[m]:9.3f}{unit[m]:8.3f}" + "".join(f"{r['sim'][m]:13.3f}{r['z'][m]:8.1f}{' *' if abs(r['z'][m]) > 3 else '  '} " for r in results))  # fmt: skip
    for r in results:
        print(f"{r['spec']}: {r['clear']} clear misses of 40, average {r['avg']:.2f}; margin sd {r['extra']['margin_sd']:.2f}, total sd {r['extra']['total_sd']:.2f}, big-play r {r['extra']['big_r']:.3f}; lambda {r['cal']['lambda']}")
        if "planted" in r:
            for ch, v in r["verdict"].items():
                p = r["planted"][CATCHES[ch]][ch]
                print(f"   {ch:26s} catches {CATCHES[ch]:10s} {v['catches']!s:6s} ({p['max']:.1f} units on {p['measure']}); pass {v['pass']}")


def main() -> None:
    args = sys.argv[1:]
    seed = 0
    if "--seed" in args:
        i = args.index("--seed")
        seed = int(args[i + 1])
        del args[i : i + 2]
    planted = "--planted" in args
    args = [a for a in args if a != "--planted"]
    window, specs = args[0], args[1:]
    OUT.mkdir(exist_ok=True)
    run(specs, WINDOWS[window], ["clean", *PLANTED] if planted else ["clean"], seed)
    res = [score(window, s, planted, seed) for s in specs]
    show(res, window)


if __name__ == "__main__":
    main()
