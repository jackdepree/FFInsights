"""Configurations, calibration, runs over seasons and seeds, and scoring.

A configuration is a spec string: `A` (round one, no teams), `base` (round one, two teams) or
comma-joined settings, e.g. `late=10,decay=0.4,rate=shared:1,strip=elo:1,h1=240,deep=1`:
late=N plays needed in a late cell; decay=h weight a season back; rate=shared:g offense and defense
ratings; strip=elo:s or elorate:s take the copied game's own strength out; soft=1 a softer team tilt;
latestrip=0 leaves the strength in on late plays; half=a:b the pull-back after halftime; h1=N seconds of the first half drawn by the exact clock;
deep=1 a cell of its own inside the own 5."""

# ruff: noqa: E501, B023

from __future__ import annotations

import os

os.environ.setdefault("POLARS_MAX_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from dataclasses import dataclass, replace  # noqa: E402
from functools import cache  # noqa: E402
from multiprocessing import Pool as Workers  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.composites.game_simulator import store  # noqa: E402
from pcf.composites.game_simulator.engine import Options, Pool, simulate  # noqa: E402
from pcf.composites.game_simulator.measures import (  # noqa: E402
    CHECKS,
    epa_home,
    game_stats,
    give_back,
    measures,
)
from pcf.composites.game_simulator.ratings import surplus, team_games  # noqa: E402
from pcf.composites.game_simulator.records import PASS, PEN, RUN  # noqa: E402
from pcf.composites.game_simulator.store import Data  # noqa: E402

c = pl.col
WINDOWS = {
    "build": list(range(2012, 2019)),
    "fresh": list(range(2006, 2012)),
    "final": list(range(2019, 2025)),
    "all": list(range(2006, 2025)),
    "vault": [2025],
}
REPS = 200  # games per matchup
CHUNK = 25
CAL_GAMES = 100_000
UNIT_DRAWS = 2000
CLEAR = 3.0  # luck units past which a measure is a clear miss
TOTAL_MEASURES = sum(len(v) for v in CHECKS.values())
# the setup fromhere, the fake games and the vault command use: the one frozen on 2012-2018
FINAL_SPEC = "late=10,decay=0.4,rate=shared:1"
CATCHES = {
    "Scores": "day0.05", "Comebacks": "day0.05", "Drives": "turnovers",
    "Big plays and turnovers": "turnovers", "Late game": "lateclock", "Halftime": "day0.05",
}  # fmt: skip


@dataclass(frozen=True)
class Config:
    tilt: bool = True
    late: int = 0
    decay: float = 1.0
    rate: float | None = None
    deep: bool = False
    soft: bool = False
    half: tuple[float, float] = (0.0, 0.0)
    strip: tuple[str, float] | None = None
    h1: int = 120
    latestrip: bool = True


def parse(spec: str) -> Config:
    cfg = Config(tilt=spec != "A")
    for part in spec.split(","):
        if part in ("base", "A"):
            continue
        k, v = part.split("=")
        if k in ("late", "h1"):
            cfg = replace(cfg, **{k: int(v)})
        elif k == "decay":
            cfg = replace(cfg, decay=float(v))
        elif k in ("soft", "deep", "latestrip"):
            cfg = replace(cfg, **{k: v == "1"})
        elif k == "rate":
            form, g = v.split(":")
            assert form == "shared", "only the shared form is kept (round two)"
            cfg = replace(cfg, rate=float(g))
        elif k == "strip":
            mode, s = v.split(":")
            assert mode in ("elo", "elorate")
            cfg = replace(cfg, strip=(mode, float(s)))
        else:
            assert k == "half", k
            a, b = v.split(":")
            cfg = replace(cfg, half=(float(a), float(b)))
    return cfg


def safe(spec: str) -> str:
    return spec.replace(":", "-").replace("=", "").replace(",", "_")


def data(season: int) -> tuple[Data, bool]:
    vault = season == 2025
    return store.inputs(vault), vault


def season_games(d: Data, season: int) -> pl.DataFrame:
    return d.games.filter(c("season") == season).sort("game_id")


@cache
def _team_table(vault: bool, season: int, ep_season: int) -> pl.DataFrame:
    """`season`'s and the one before's team-game values, at the points-value table of `ep_season`."""
    d = store.inputs(vault)
    r = d.records.filter(c("season").is_in([season - 1, season]))
    return team_games(r, d.games, d.ep(ep_season))


def rating_surplus(d: Data, season: int, ep_season: int, vault: bool) -> np.ndarray:
    return surplus(_team_table(vault, season, ep_season), d.games, season)


def source_strength(d: Data, cfg: Config, season: int, cal: dict, vault: bool) -> np.ndarray | None:
    """For each record of the season's pool, the strength the play already carries, in tilt units
    from the offense's side: the copied game's Elo gap (and, for `elorate`, its ratings)."""
    if cfg.strip is None:
        return None
    mode, strength = cfg.strip
    pool = d.records.filter(c("season").is_between(season - 6, season - 1)).select(
        "game_id", "season", "off"
    )
    per_game = d.games.select("game_id", "gap")
    if mode == "elorate":
        parts = []
        for s in range(season - 6, season):
            u = rating_surplus(d, s, season, vault)
            ids = season_games(d, s).select("game_id")
            parts.append(ids.with_columns(u=pl.Series(u.mean(1))))
        per_game = per_game.join(pl.concat(parts), on="game_id", how="left")
    else:
        per_game = per_game.with_columns(u=pl.lit(0.0))
    x = pool.join(per_game, on="game_id", how="left", maintain_order="left")
    sign = 1 - 2 * x["off"].to_numpy().astype(float)
    gap = x["gap"].fill_null(0.0).to_numpy()
    src = sign * gap / cal["k"]
    if mode == "elorate":
        src = src + cfg.rate * x["u"].fill_null(0.0).to_numpy() / cal["kappa"]
    return strength * src


def make_pool(d: Data, cfg: Config, season: int, src: np.ndarray | None = None) -> Pool:
    return Pool(
        d.records, season, d.ep(season), decay=cfg.decay, late=cfg.late > 0, deep=cfg.deep,
        h1_window=cfg.h1, src=src, late_src=cfg.latestrip,
    )  # fmt: skip


def options(cfg: Config, **extra) -> Options:
    return Options(late_min=cfg.late or 25, halftime=cfg.half, **extra)


def tilts(
    d: Data, cfg: Config, season: int, cal: dict, reps: int, lam: float, vault: bool = False
) -> np.ndarray:
    """(games, 2): each side's tilt for `reps` copies of the season's matchups."""
    gap = season_games(d, season)["gap"].to_numpy()
    if not cfg.tilt:
        return np.zeros((gap.size * reps, 2))
    base = lam * gap / cal["k"]
    rate = 0.0
    if cfg.rate:
        u = rating_surplus(d, season, season, vault)
        rate = cfg.rate * np.repeat(u.mean(1, keepdims=True), 2, 1) / cal["kappa"]
    one = np.clip(np.column_stack([base, -base]) + rate, -1, 1)
    return np.tile(one, (reps, 1))


def sim_margin(ev: pl.DataFrame, n: int) -> np.ndarray:
    pts = (ev["pts_off"].to_numpy().astype(float) - ev["pts_def"].to_numpy()) * np.where(
        ev["off"].to_numpy() == 0, 1, -1
    )
    return np.bincount(ev["sim"].to_numpy(), weights=pts, minlength=n)


def calibrate(spec: str, season: int) -> dict:
    """k (margin points per unit of tilt), kappa (points-value a snap per unit) and, for a softer
    tilt, lambda. All from simulations of the season's own pool: no result of the season."""
    d, vault = data(season)
    name = f"cal_{safe(spec)}_{season}.json"
    if (got := store.saved_json(name, vault)) is not None:
        return got
    cfg = parse(spec)
    # the unit sizes are measured with no strength taken out, and no pull-back
    plain = replace(cfg, strip=None, half=(0.0, 0.0), soft=False)
    pool = make_pool(d, plain, season)
    out = {}
    for label, t in (("zero", 0.0), ("up", 0.1)):
        ev = simulate(
            pool, np.full(CAL_GAMES, t), seed=10_000 + season, opts=Options(late_min=cfg.late or 25)
        )
        v = epa_home(ev, d.ep(season))
        live = ev["kind"].is_in([RUN, PASS, PEN]).to_numpy()
        off = ev["off"].to_numpy()
        out[label] = {
            "margin": float(sim_margin(ev, CAL_GAMES).mean()),
            "home": float(v[live & (off == 0)].mean()),
            "away": float((-v)[live & (off == 1)].mean()),
        }
    res = {
        "k": (out["up"]["margin"] - out["zero"]["margin"]) / 0.1,
        "kappa": ((out["up"]["home"] - out["zero"]["home"]) - (out["up"]["away"] - out["zero"]["away"])) / 2 / 0.1,
        "lambda": 1.0,
    }  # fmt: skip
    if cfg.soft:
        pool = make_pool(d, cfg, season, source_strength(d, cfg, season, res, vault))
        gap = season_games(d, season)["gap"].to_numpy()
        reps = CAL_GAMES // gap.size
        var = []
        for lam in (0.0, 1.0):
            t = tilts(d, cfg, season, res, reps, lam, vault)
            ev = simulate(pool, t, seed=20_000 + season, opts=options(cfg), gap=np.tile(gap, reps))
            var.append(sim_margin(ev, t.shape[0]).var())
        past = d.games.filter(c("season").is_between(season - 6, season - 1))
        target = float((past["home_score"] - past["away_score"]).to_numpy().std())
        lam = float(np.sqrt(np.clip((target**2 - var[0]) / (var[1] - var[0]), 0, 1)))
        res |= {"target_sd": target, "v0": var[0], "v1": var[1], "lambda": lam}
    store.write_json(name, res, vault)
    return res


# --- runs ---------------------------------------------------------------------------------------

PLANTS = {"turnovers": {"turnover": 0.2}, "lateclock": {"late_clock": 0.85}}


def planted(version: str) -> dict:
    """`clean`, `turnovers`, `lateclock` or `dayX` (a good or bad day of X points-value a play)."""
    if version.startswith("day"):
        return {"day": float(version[3:])}
    return PLANTS.get(version, {})


def sim_name(spec: str, version: str, season: int, seed: int) -> str:
    return f"sim_{safe(spec)}_{version}_{season}_{seed}.parquet"


def season_events(spec: str, season: int, seed: int, reps: int, mistake: dict | None = None):
    """Yield (events, gap by sim, matchups) for `reps` copies of the season, a chunk at a time."""
    d, vault = data(season)
    cfg = parse(spec)
    cal = calibrate(spec, season)
    pool = make_pool(d, cfg, season, source_strength(d, cfg, season, cal, vault))
    gap = season_games(d, season)["gap"].to_numpy()
    mistake = mistake or {}
    for i, start in enumerate(range(0, reps, CHUNK)):
        r = min(CHUNK, reps - start)
        g = np.tile(gap, r)
        rng = np.random.default_rng([seed, season, i, 7])
        t = tilts(d, cfg, season, cal, r, cal["lambda"], vault)
        day = None
        if "day" in mistake:
            day = rng.choice([-1.0, 1.0], (g.size, 2)) * mistake["day"] / cal["kappa"]
        opts = options(
            cfg,
            turnover_extra=mistake.get("turnover", 0.0),
            late_clock=mistake.get("late_clock", 1.0),
        )
        ev = simulate(
            pool, t, seed=np.random.SeedSequence([seed, season, i]).generate_state(1)[0],
            day=day, opts=opts, gap=g,
        )  # fmt: skip
        yield ev, g, start * gap.size


def run_season(job: tuple) -> None:
    """(spec, season, version, seed): saves one row a fake game."""
    spec, season, version, seed = job
    _, vault = data(season)
    stats = []
    for ev, g, first in season_events(spec, season, seed, REPS, planted(version)):
        s = game_stats(ev)
        stats.append(s.with_columns(sim=c("sim") + first, gap=pl.Series(g[s["sim"].to_numpy()])))
    store.write_frame(sim_name(spec, version, season, seed), pl.concat(stats), vault)


def run(
    specs: list[str], seasons: list[int], versions=("clean",), seeds=(0,), workers: int = 5
) -> None:
    jobs = [
        (sp, s, v, seed)
        for sp in specs for s in seasons for v in versions for seed in seeds
        if not store.exists(sim_name(sp, v, s, seed), s == 2025)
    ]  # fmt: skip
    if not jobs:
        return
    cals = sorted(
        {
            (j[0], j[1])
            for j in jobs
            if not store.exists(f"cal_{safe(j[0])}_{j[1]}.json", j[1] == 2025)
        }
    )
    with Workers(workers) as w:
        w.starmap(calibrate, cals, chunksize=1)
        w.map(run_season, jobs, chunksize=1)


# --- scoring ------------------------------------------------------------------------------------


def real_stats(season: int) -> pl.DataFrame:
    d, _ = data(season)
    r = d.records.filter(c("season") == season).with_columns(
        sim=c("game_id").rank("dense").cast(pl.Int32) - 1
    )
    gap = season_games(d, season)["gap"].to_numpy()  # games sorted by id, as the dense rank is
    return game_stats(r).with_columns(gap=pl.Series(gap))


def together(frames: list[pl.DataFrame]) -> pl.DataFrame:
    return pl.concat(
        [f.with_columns(sim=c("sim").cast(pl.Int64) + i * 10_000_000) for i, f in enumerate(frames)]
    )


def real_window(window: str) -> pl.DataFrame:
    return together([real_stats(s) for s in WINDOWS[window]])


def units(window: str) -> tuple[dict, dict]:
    """The real numbers of the window and each one's luck unit."""
    vault = window == "vault"
    name = f"units_{window}.json"
    if (d := store.saved_json(name, vault)) is not None:
        return d["real"], d["unit"]
    rp = real_window(window)
    real = measures(rp)
    rng = np.random.default_rng(0)
    bs = [measures(rp[rng.integers(0, rp.height, rp.height)]) for _ in range(UNIT_DRAWS)]
    unit = {k: float(np.std([b[k] for b in bs])) or 0.0005 for k in real}
    store.write_json(name, {"games": rp.height, "real": real, "unit": unit}, vault)
    return real, unit


def summary(sim: dict, real: dict, unit: dict) -> dict:
    z = {m: (sim[m] - real[m]) / unit[m] for m in real}
    checks = {
        k: {"clear": int(sum(abs(z[m]) > CLEAR for m in ms)), "avg": float(np.mean([abs(z[m]) for m in ms]))}
        for k, ms in CHECKS.items()
    }  # fmt: skip
    return {
        "z": z, "checks": checks, "clear": sum(v["clear"] for v in checks.values()),
        "avg": float(np.mean([abs(v) for v in z.values()])),
    }  # fmt: skip


def fake_games(spec: str, window: str, version: str, seed: int) -> pl.DataFrame:
    vault = window == "vault"
    return together(
        [store.saved_frame(sim_name(spec, version, s, seed), vault) for s in WINDOWS[window]]
    )


def score(window: str, spec: str, seeds=(0,)) -> dict:
    """The mean over seeds of each seed's clear misses and average miss, by check."""
    real, unit = units(window)
    per = []
    for seed in seeds:
        g = fake_games(spec, window, "clean", seed)
        sim = measures(g)
        per.append({"seed": seed, "sim": sim, **summary(sim, real, unit), "give": give_back({k: g[k].to_numpy().astype(float) for k in g.columns}),
                    "margin_sd": float(g["margin"].std()), "total_sd": float(g["total"].std())})  # fmt: skip
    mean = lambda f: float(np.mean([f(p) for p in per]))  # noqa: E731
    return {
        "spec": spec,
        "window": window,
        "seeds": list(seeds),
        "clear": mean(lambda p: p["clear"]),
        "clear_by_seed": [p["clear"] for p in per],
        "avg": mean(lambda p: p["avg"]),
        "checks": {k: {"clear": mean(lambda p: p["checks"][k]["clear"]), "avg": mean(lambda p: p["checks"][k]["avg"])} for k in CHECKS},
        "sim": {m: mean(lambda p: p["sim"][m]) for m in real},
        "z": {m: mean(lambda p: p["z"][m]) for m in real},
        "give": {k: mean(lambda p: p["give"][k]) for k in ("total", "lead", "allow")},
        "margin_sd": mean(lambda p: p["margin_sd"]),
        "total_sd": mean(lambda p: p["total_sd"]),
    }  # fmt: skip


def keep(new: dict, old: dict) -> tuple[bool, str]:
    """Round two's keep rule on the mean over seeds (BUILD_RULES.md): fewer clear misses (by 0.5 or
    more), or level and the average miss down 0.10; and no check worse."""
    worse = [
        k for k in CHECKS
        if new["checks"][k]["clear"] - old["checks"][k]["clear"] >= 0.5
        or new["checks"][k]["avg"] - old["checks"][k]["avg"] > 0.25
    ]  # fmt: skip
    drop = old["clear"] - new["clear"]
    better = drop >= 0.5 or (abs(drop) < 0.5 and old["avg"] - new["avg"] >= 0.10)
    why = (
        f"clear {old['clear']:.1f} -> {new['clear']:.1f}, avg {old['avg']:.2f} -> {new['avg']:.2f}"
        + (f"; worse: {', '.join(worse)}" if worse else "")
    )
    return better and not worse, why


def show(results: list[dict]) -> str:
    real, unit = units(results[0]["window"])
    lines = [
        f"{'measure':20s}{'real':>9s}{'unit':>8s}"
        + "".join(f"{r['spec'][-24:]:>26s}" for r in results)
    ]
    for check, ms in CHECKS.items():
        lines.append(
            f"{check:37s}"
            + "".join(
                f"{r['checks'][check]['clear']:>10.1f} clear, avg {r['checks'][check]['avg']:5.2f}"
                for r in results
            )
        )
        for m in ms:
            lines.append(f"  {m:18s}{real[m]:9.3f}{unit[m]:8.3f}" + "".join(f"{r['sim'][m]:14.3f}{r['z'][m]:8.1f}{' *' if abs(r['z'][m]) > CLEAR else '  '}  " for r in results))  # fmt: skip
    for r in results:
        lines.append(
            f"{r['spec']}: {r['clear']:.1f} clear of {TOTAL_MEASURES} by seed {r['clear_by_seed']}, avg {r['avg']:.2f}; margin sd {r['margin_sd']:.2f}, total sd {r['total_sd']:.2f}; give-back {r['give']['total']:.3f}"
        )
    return "\n".join(lines)
