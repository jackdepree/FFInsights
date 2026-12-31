"""Experiment C (I1880, RULES_C.md): does VOE's method find the worth we know is true?

Run: python experiment_c.py time | truth SETTING BATCH | combine SETTING | leagues SETTING N | equal N | planted N     SETTING: now, 103, 93
Each writes c_<what>.json. Nothing of VOE's is read or written: its method is restated here.
"""

from __future__ import annotations

import json
import sys
from math import exp, floor, sqrt
from multiprocessing import Pool
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr
from scipy.stats import spearmanr

import back as back_module
import search
import world
from back import run_play
from world import draws

HERE = Path(__file__).parent
REAL = json.loads((HERE / "league_numbers.json").read_text())
TEAMS, SEASONS, GAMES, RUNS = 32, 4, 17, round(REAL["runs_per_team"])
BOXES = (6, 7, 8), (0.45, 0.40, 0.15)
LINE, FRONT4 = ("LT", "LG", "C", "RG", "RT"), ("LE", "NT", "DT", "RE")
OTHER_OFF = ("TE", "WL", "WR", "SL", "TE2", "FB")
OTHER_DEF = ("LLB", "MLB", "RLB", "SS", "FS", "S2", "LCB", "RCB", "NB")
SPOTS = (*LINE, *OTHER_OFF, *FRONT4, *OTHER_DEF, "RB")
OFFENSE = {*LINE, *OTHER_OFF, "RB"}
GROUP = {**dict.fromkeys((*LINE, *OTHER_OFF), "OL"), **dict.fromkeys((*FRONT4, *OTHER_DEF), "DL"), "RB": "RB"}
BACK_TOP, BACK_EYE = 0.3, 0.5  # per sd of a back's strength: yd/s of top speed, and lane noise x exp(-this)
LEVELS = (-2.5, -1.25, 0.0, 1.25, 2.5)  # in sds of the fixed part
SCORED = (*LINE, *FRONT4, "RB")
METHODS = ("VOE", "team average", "with or without", "ridge", "VOE unit (not in total)")
ALPHAS = (100.0, 300.0, 1000.0, 3000.0, 10000.0)


def setting(name: str) -> dict:
    if name == "now":
        return search.NOW
    return json.loads((HERE / "search_kept.json").read_text())["settings"][name]


def one(job: tuple) -> tuple:
    """One play: (box, run, dice seed, play number, the fixed strength at each spot, the back's strength)."""
    box, run, seed, i, fixed, z = job
    dice = draws(seed, i)
    half = sqrt(0.5)
    dice["strength"] = {n: (fixed[n] + half * v if n in fixed else v) for n, v in dice["strength"].items()}
    noise = back_module.NOISE
    back_module.NOISE = noise * exp(-BACK_EYE * z)

    def fast(play, _):
        if play.t == 0:
            play.men["RB"].top = world.TOP["back"] + BACK_TOP * z

    play, _ = run_play(run, box, dice, "smart", fast)
    back_module.NOISE = noise
    who = play.end.split(":")[1] if play.end.startswith("tackle") else None
    return floor(play.yards + 0.5), who, tuple(play.men)


def start(name: str) -> None:
    search.apply(setting(name))


def pool_for(name: str):
    return Pool(4, initializer=start, initargs=(name,))


# ---- true worth ----
def truth(name: str, batch: int = 0, n: int = 10000) -> None:
    """One independent batch of plays for every position and level. ``combine`` averages the batches."""
    start(name)
    sd = world.SPREAD * sqrt(0.5)
    boxes = np.random.default_rng(8950 + 10 * batch).choice(BOXES[0], size=n, p=BOXES[1])
    out: dict = {}
    with pool_for(name) as pool:
        for spot in SCORED:
            ys = []
            for level in LEVELS:
                back = spot == "RB"
                jobs = [(int(boxes[i]), ("zone", "gap")[i % 2], 8951 + 1000 * batch, i, {} if back else {spot: level * sd},
                         level if back else 0.0) for i in range(n)]
                ys.append(np.array([r[0] for r in pool.map(one, jobs, chunksize=100)], float))
            sign = -1.0 if spot in FRONT4 else 1.0
            out[spot] = dict(worth=[sign * float((y - ys[2]).mean()) for y in ys])
            print(spot, " ".join(f"{w:+.2f}" for w in out[spot]["worth"]), flush=True)
    (HERE / f"c_truth_{name}_{batch}.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


def noise(batches: list) -> dict:
    """How far the order of men would repeat: the correlation between batches, then for their mean."""
    z = np.random.default_rng(0).standard_normal((len(SCORED), 20000))
    men = [{s: np.interp(z[i], LEVELS, b[s]["worth"]) for i, s in enumerate(SCORED)} for b in batches]
    out, k = {}, len(batches)
    for g, spots in (("linemen", LINE), ("front", FRONT4), ("backs", ("RB",))):
        v = [np.concatenate([m[s] for s in spots]) for m in men]
        r = float(np.mean([spearmanr(v[i], v[j]).statistic for i in range(k) for j in range(i + 1, k)]))
        out[g] = dict(one_batch=r, combined=k * r / (1 + (k - 1) * r))
    return out


def combine(name: str) -> None:
    files = sorted(HERE.glob(f"c_truth_{name}_[0-9].json"))
    batches = [json.loads(f.read_text()) for f in files]
    out = {s: dict(worth=[float(v) for v in np.mean([b[s]["worth"] for b in batches], axis=0)]) for s in SCORED}
    (HERE / f"c_truth_{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    said = noise(batches)
    (HERE / f"c_noise_{name}.json").write_text(json.dumps(said, indent=1), encoding="utf-8", newline="\n")
    print(len(batches), "batches", {g: round(v["combined"], 2) for g, v in said.items()})


# ---- the league ----
class League:
    """Men, their fixed strengths, who is on which team each season."""

    def __init__(self, number: int, sd: float, plant: float = 0.0):
        g = np.random.default_rng([9000, number])
        self.g, self.number, self.sd, self.z, self.spot = g, number, sd, [], []
        rosters = [{s: [self.new(s) for _ in range(3 if s == "RB" else 2)] for s in SPOTS} for _ in range(TEAMS)]
        self.planted = rosters[0]["C"][0]
        if plant:
            self.z[self.planted] = plant
        self.rosters = [rosters]
        for _ in range(SEASONS - 1):
            rosters = [{s: list(v) for s, v in t.items()} for t in self.rosters[-1]]
            for s in SPOTS:
                for slot in range(3 if s == "RB" else 2):
                    kind = GROUP[s]
                    gone = g.random(TEAMS) < REAL[f"{kind}_gone"]
                    movers = [t for t in range(TEAMS) if not gone[t] and g.random() < REAL[f"{kind}_moved"]]
                    men = [rosters[t][s][slot] for t in movers]
                    if len(men) > 1:  # round a shuffled ring, so every mover changes team
                        ring = g.permutation(len(men))
                        for a, b in zip(ring, np.roll(ring, 1), strict=True):
                            rosters[movers[a]][s][slot] = men[b]
                    for t in np.flatnonzero(gone):
                        rosters[t][s][slot] = self.new(s)
            self.rosters.append(rosters)

    def new(self, spot: str) -> int:
        self.z.append(float(self.g.standard_normal()) if self.sd else 0.0)
        self.spot.append(spot)
        return len(self.z) - 1

    def jobs(self, season: int) -> tuple[list, list]:
        """Every run of one season: the job for ``one``, and (week, offense, defense, man at each spot, back)."""
        g = np.random.default_rng([9000, self.number, season])
        jobs, facts = [], []
        counts = [RUNS // GAMES + (w < RUNS % GAMES) for w in range(GAMES)]
        for week in range(GAMES):
            order = g.permutation(TEAMS)
            out = {(t, s): g.random() < REAL[f"{GROUP[s]}_game_missed"] for t in range(TEAMS) for s in SPOTS}
            for a, b in zip(order[::2], order[1::2], strict=True):
                for off, de in ((int(a), int(b)), (int(b), int(a))):
                    for _ in range(counts[week]):
                        men = {}
                        for s in SPOTS:
                            if s == "RB":
                                continue
                            t = off if s in OFFENSE else de
                            rest = REAL["OL_off_field"] if s in LINE else REAL["DL_off_field"] if s in FRONT4 else 0.0
                            sits = out[t, s] or g.random() < rest
                            men[s] = self.rosters[season][t][s][int(sits)]
                        backs = self.rosters[season][off]["RB"]
                        share = np.array(REAL["back_shares"])
                        if out[off, "RB"]:
                            share[0] = 0.0
                        men["RB"] = backs[int(g.choice(3, p=share / share.sum()))]
                        box = int(g.choice(BOXES[0], p=BOXES[1]))
                        run = ("zone", "gap")[int(g.integers(2))]
                        fixed = {s: self.z[m] * self.sd for s, m in men.items() if s != "RB"}
                        i = len(jobs)
                        jobs.append((box, run, 100000 + 100 * self.number + season, i, fixed, self.z[men["RB"]] if self.sd else 0.0))
                        facts.append((week, off, de, men))
        return jobs, facts


def play_season(pool, league: League, season: int) -> dict:
    jobs, facts = league.jobs(season)
    got = pool.map(one, jobs, chunksize=100)
    n = len(jobs)
    on = np.full((n, len(SPOTS)), -1)
    tackler = np.full(n, -1)
    for k, ((_, _, _, men), (_, who, present)) in enumerate(zip(facts, got, strict=True)):
        for j, s in enumerate(SPOTS):
            if s in present:
                on[k, j] = men[s]
        if who:
            tackler[k] = men[who]
    y = np.array([r[0] for r in got], float)
    box = np.array([j[0] for j in jobs])
    resid = y - np.array([y[box == b].mean() if (box == b).any() else 0.0 for b in range(9)])[box]
    return dict(on=on, y=y, resid=resid, tackler=tackler, week=np.array([f[0] for f in facts]),
                off=np.array([f[1] for f in facts]), de=np.array([f[2] for f in facts]))


# ---- the methods: each returns (value, chances) by man ----
SIGN = np.array([1.0 if s in OFFENSE else -1.0 for s in SPOTS])


def design(d: dict, men: int) -> sp.csr_matrix:
    r, j = np.nonzero(d["on"] >= 0)
    return sp.csr_matrix((SIGN[j], (r, d["on"][r, j])), shape=(len(d["y"]), men))


def solve(x, y, alpha: float, prior=None) -> np.ndarray:
    b0 = np.zeros(x.shape[1]) if prior is None else prior
    return lsqr(x, y - y.mean() - x @ b0, damp=sqrt(alpha), atol=1e-8, btol=1e-8, iter_lim=3000)[0] + b0


def ridge(d: dict, men: int) -> np.ndarray:
    x, y = design(d, men), d["resid"]
    fold = np.random.default_rng(1).integers(2, size=len(y))
    miss = []
    for a in ALPHAS:
        total = 0.0
        for k in (0, 1):
            train, test = fold != k, fold == k
            b = solve(x[train], y[train], a)
            total += float(((y[test] - y[train].mean() - x[test] @ b) ** 2).sum())
        miss.append(total)
    return solve(x, y, ALPHAS[int(np.argmin(miss))])


def snaps(d: dict, men: int) -> np.ndarray:
    return np.bincount(d["on"][d["on"] >= 0], minlength=men).astype(float)


def methods(d: dict, league: League, prior=None) -> dict:
    """One stretch of one season's plays (or a part of it)."""
    men = len(league.z)
    spot = np.array(league.spot)
    front = np.isin(spot, FRONT4)
    on, resid = d["on"], d["resid"]
    n = snaps(d, men)
    rows, cols = np.nonzero(on >= 0)
    ids = on[rows, cols]
    total = np.bincount(ids, weights=resid[rows], minlength=men)
    line = np.isin(spot, LINE)
    backs = spot == "RB"
    voe = np.zeros(men)
    voe[line] = 0.2 * total[line] / (0.2 * n[line] + 150.0)
    voe[backs] = total[backs] / (n[backs] + 100.0)
    lost = (d["tackler"] >= 0) & (d["y"] < 0)
    tfl = np.bincount(d["tackler"][lost], minlength=men).astype(float)
    rate = tfl[front].sum() / max(n[front].sum(), 1.0)
    voe[front] = (tfl[front] - rate * n[front]) / (n[front] + 300.0)

    team_mean, with_out = np.zeros(men), np.zeros(men)
    weight = np.zeros(men)
    for side, sign in (("off", 1.0), ("de", -1.0)):
        cols_side = np.flatnonzero(SIGN == sign)
        for t in range(TEAMS):
            plays = d[side] == t
            if not plays.any():
                continue
            here = on[plays][:, cols_side]
            r = resid[plays]
            ids_t = here[here >= 0]
            sums = np.bincount(ids_t, weights=np.repeat(r, (here >= 0).sum(1)), minlength=men)
            count = np.bincount(ids_t, minlength=men)
            who = np.flatnonzero(count)
            # team average: the whole team's mean, for every man seen on it
            team_mean[who] = sign * r.mean()
            weight[who] = count[who]
            out = len(r) - count[who]
            ok = (count[who] >= 20) & (out >= 20)
            diff = sums[who] / count[who] - (r.sum() - sums[who]) / np.maximum(out, 1)
            with_out[who] = sign * np.where(ok, diff, 0.0)

    x = design(d, men)
    unit = solve(x, resid, 10000.0, None if prior is None else 0.5 * prior)
    values = {"VOE": voe, "team average": team_mean, "with or without": with_out, "ridge": ridge(d, men),
              "VOE unit (not in total)": unit}
    return dict(values=values, n=n)


def whole(seasons: list, league: League) -> dict:
    """Four seasons: each season's value averaged by chances; the ridge is one fit on all the plays."""
    men = len(league.z)
    per, prior = [], None
    for d in seasons:
        m = methods(d, league, prior)
        prior = m["values"]["VOE unit (not in total)"]
        per.append(m)
    n = sum(m["n"] for m in per)
    values = {k: sum(m["values"][k] * m["n"] for m in per) / np.maximum(n, 1) for k in METHODS}
    joined = {k: np.concatenate([d[k] for d in seasons]) for k in seasons[0]}
    values["ridge"] = ridge(joined, men)
    return dict(values=values, n=n, per=per)


# ---- scoring ----
def saved(name: str) -> list:
    """Leagues already finished, so a run that stopped carries on where it was."""
    path = HERE / name
    return json.loads(path.read_text()) if path.exists() else []


def within(a: np.ndarray, b: np.ndarray, league: League, use: np.ndarray) -> float:
    """Rank correlation inside each front position, averaged."""
    out = []
    for s in FRONT4:
        m = use & (np.array(league.spot) == s)
        if m.sum() > 2 and np.ptp(a[m]) > 0 and np.ptp(b[m]) > 0:
            out.append(spearmanr(a[m], b[m]).statistic)
    return float(np.mean(out)) if out else 0.0

def true_worth(league: League, curves: dict) -> np.ndarray:
    return np.array([np.interp(z, LEVELS, curves[s]["worth"]) if s in curves else 0.0
                     for s, z in zip(league.spot, league.z, strict=True)])


def groups(league: League) -> dict:
    spot = np.array(league.spot)
    return {"linemen": (np.isin(spot, LINE), 100), "backs": (spot == "RB", 30), "front": (np.isin(spot, FRONT4), 100)}


def orders(m: dict, league: League, worth: np.ndarray) -> dict:
    out = {}
    for g, (mask, floor_) in groups(league).items():
        use = mask & (m["n"] >= floor_)
        for k in METHODS:
            v = m["values"][k][use]
            out[f"{g}|{k}"] = float(spearmanr(v, worth[use]).statistic) if len(v) > 2 and np.ptp(v) > 0 else 0.0
            if g == "front":
                out[f"front within position|{k}"] = within(m["values"][k], worth, league, mask & (m["n"] >= floor_))
    return out


def pairs(m: dict, league: League, worth: np.ndarray, season: int) -> dict:
    """Share of same-team starting linemen pairs put in the right order (ties half)."""
    hit, count = dict.fromkeys(METHODS, 0.0), 0
    for team in league.rosters[season]:
        ids = [team[s][0] for s in LINE if m["n"][team[s][0]] >= 100]
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                count += 1
                for k in METHODS:
                    d = (m["values"][k][a] - m["values"][k][b]) * (worth[a] - worth[b])
                    hit[k] += 1.0 if d > 0 else 0.5 if abs(m["values"][k][a] - m["values"][k][b]) < 1e-12 else 0.0
    return {f"pairs|{k}": hit[k] / max(count, 1) for k in METHODS}


def leagues(name: str, count: int) -> None:
    start(name)
    curves = json.loads((HERE / f"c_truth_{name}.json").read_text())
    sd = world.SPREAD * sqrt(0.5)
    results, t0 = saved(f"c_leagues_{name}.json"), perf_counter()
    with pool_for(name) as pool:
        for number in range(len(results), count):
            league = League(number, sd)
            seasons = [play_season(pool, league, s) for s in range(SEASONS)]
            four = whole(seasons, league)
            worth = true_worth(league, curves)
            single = [orders(m, league, worth) | pairs(m, league, worth, s) for s, m in enumerate(four["per"])]
            results.append(dict(
                one={k: float(np.mean([r[k] for r in single])) for k in single[0]},
                four=orders(four, league, worth) | pairs(four, league, worth, 0),
                spread={g: float(np.std(worth[mask])) for g, (mask, _) in groups(league).items()},
                yards=float(np.concatenate([d["y"] for d in seasons]).mean())))
            (HERE / f"c_leagues_{name}.json").write_text(json.dumps(results), encoding="utf-8", newline="\n")
            print(f"league {number + 1}/{count} {(perf_counter() - t0) / 60:.1f} min", flush=True)


def equal(count: int) -> None:
    """Every man the same: does any method's value repeat from odd games to even games?"""
    start("now")
    results = saved("c_equal.json")
    with pool_for("now") as pool:
        for number in range(len(results), count):
            league = League(100 + number, 0.0)
            seasons = [play_season(pool, league, s) for s in range(SEASONS)]
            halves = [whole([{k: v[d["week"] % 2 == h] for k, v in d.items()} for d in seasons], league) for h in (0, 1)]
            out = {}
            for g, (mask, floor_) in groups(league).items():
                use = mask & (halves[0]["n"] >= floor_ / 2) & (halves[1]["n"] >= floor_ / 2)
                for k in METHODS:
                    a, b = (h["values"][k][use] for h in halves)
                    out[f"{g}|{k}"] = float(spearmanr(a, b).statistic) if len(a) > 2 and np.ptp(a) > 0 and np.ptp(b) > 0 else 0.0
                    if g == "front":
                        out[f"front within position|{k}"] = within(*(h["values"][k] for h in halves), league, use)
            results.append(out)
            (HERE / "c_equal.json").write_text(json.dumps(results), encoding="utf-8", newline="\n")
            print(f"equal league {number + 1}/{count}", flush=True)


def planted(count: int) -> None:
    """One center 5 sds better than average: where does each method put him among the linemen?"""
    start("now")
    sd = world.SPREAD * sqrt(0.5)
    results = saved("c_planted.json")
    with pool_for("now") as pool:
        for number in range(len(results), count):
            league = League(200 + number, sd, plant=5.0)
            seasons = [play_season(pool, league, s) for s in range(SEASONS)]
            four = whole(seasons, league)
            mask, floor_ = groups(league)["linemen"]
            out = {}
            for label, m in (("one", four["per"][0]), ("four", four)):
                use = np.flatnonzero(mask & (m["n"] >= floor_))
                for k in METHODS:
                    v = m["values"][k]
                    out[f"{label}|{k}"] = int((v[use] > v[league.planted]).sum()) + 1
                out[f"{label}|men"] = len(use)
            results.append(out)
            (HERE / "c_planted.json").write_text(json.dumps(results), encoding="utf-8", newline="\n")
            print(f"planted league {number + 1}/{count}", flush=True)


def timing() -> None:
    start("now")
    league = League(999, world.SPREAD * sqrt(0.5))
    with pool_for("now") as pool:
        t0 = perf_counter()
        d = play_season(pool, league, 0)
        t1 = perf_counter()
        methods(d, league)
        print(f"one season: {len(d['y'])} runs played in {t1 - t0:.0f} s, scored in {perf_counter() - t1:.0f} s; "
              f"mean {d['y'].mean():.2f} yd; {len(league.z)} men in season 1's league")


if __name__ == "__main__":
    what, args = sys.argv[1], sys.argv[2:]
    dict(time=timing, truth=lambda: truth(args[0], int(args[1])), combine=lambda: combine(args[0]), leagues=lambda: leagues(args[0], int(args[1])),
         equal=lambda: equal(int(args[0])), planted=lambda: planted(int(args[0])))[what]()
