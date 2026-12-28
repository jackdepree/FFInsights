"""Stacks on real DraftKings salaries 2014-2021 (bets: BUILD_BETS.md): the matched swap (QB and one
or two receivers) and H286 (cheap against expensive tight end). Round two's method
(`explore/09_stacks.py`), with real prices and the salary-test projection.

    uv run python projects/outcome-distributions/build/stacks.py power     # no real scores
    uv run python projects/outcome-distributions/build/stacks.py real
"""

from __future__ import annotations

import itertools
import sys

import common as C
import numpy as np
import polars as pl
import salary_data as S

from pcf.validation.compare import block_interval

c = pl.col
POOL = {"QB": 20, "RB": 40, "WR": 50, "TE": 20}
CAP, FLOOR = 47000, 42000
BASES, MATCHES, WORLDS, FIELD = 10000, 3, 200, 20000
BEST, DRAWN = 500, 20000  # H286: the best-projected of this many valid lineups per arm
SHOCKS = [0, 2, 4, 6, 8]
TARGETS = {"top1": 0.99, "top5": 0.95, "middle": 0.5}
RECEIVERS = ("WR", "TE")
COPIES = 19


class Week:
    def __init__(self, week: int, w: pl.DataFrame):
        self.week = week
        self.pos = w["position"].to_numpy()
        self.price = w["salary"].to_numpy()
        self.mean = w["proj"].to_numpy()
        self.y = w["points"].to_numpy().astype(float)
        self.team = np.unique(w["team"].to_numpy(), return_inverse=True)[1]
        self.game = np.unique(w["game_id"].to_numpy(), return_inverse=True)[1]
        self.group = np.unique(w["group"].to_numpy(), return_inverse=True)[1]
        self.receiver = np.isin(self.pos, RECEIVERS)
        self.idx = {p: np.flatnonzero(self.pos == p) for p in POOL}

    def world(self, seed: int, shock: float = 0.0) -> np.ndarray:
        """Every miss moved to another player of the same position and projection tier this week,
        then a shock shared by each team's QB and receivers."""
        rng = np.random.default_rng([seed, self.week])
        res = self.y - self.mean
        order = np.lexsort((rng.random(len(res)), self.group))
        slots = np.argsort(self.group, kind="stable")
        moved = np.empty_like(res)
        moved[slots] = res[order]
        e = rng.standard_normal(self.team.max() + 1) * shock
        return self.mean + moved + np.where(self.pos != "RB", e[self.team], 0.0)


def weeks() -> list[Week]:
    d, _ = S.table()
    d = d.filter(c("played") & c("proj").is_not_null() & c("proj").is_not_nan())
    d = d.sort("week_id", "position", "salary", "gid", descending=[False, False, True, False])
    d = d.with_columns(no=c("salary").cum_count().over("week_id", "position"))
    d = d.filter(c("no") <= c("position").replace_strict(POOL, return_dtype=pl.UInt32))
    rank = c("proj").rank("ordinal", descending=True).over("week_id", "position")
    tier = pl.when(rank <= 12).then(1).when(rank <= 30).then(2).otherwise(3)
    d = d.with_columns(group=c("position") + tier.cast(pl.String))
    out = []
    for week in sorted(d["week_id"].unique().to_list()):
        w = Week(week, d.filter(c("week_id") == week))
        if min(len(i) for i in w.idx.values()) >= 8:
            out.append(w)
    return out


def lineups(w: Week, rng, n: int = FIELD) -> np.ndarray:
    """n random valid lineups: QB, 2 RB, 3 WR, TE, FLEX."""
    flex = np.flatnonzero(np.isin(w.pos, ["RB", "WR", "TE"]))
    out = np.empty((0, 8), np.int16)
    for _ in range(100):
        m = 100000
        cand = np.column_stack(
            [rng.choice(w.idx["QB"], m)]
            + [rng.choice(w.idx["RB"], m) for _ in range(2)]
            + [rng.choice(w.idx["WR"], m) for _ in range(3)]
            + [rng.choice(w.idx["TE"], m), rng.choice(flex, m)]
        ).astype(np.int16)
        ok = (np.diff(np.sort(cand, axis=1), axis=1) > 0).all(axis=1)
        cost = w.price[cand].sum(axis=1)
        out = np.vstack([out, cand[ok & (cost <= CAP) & (cost >= FLOOR)]])
        if len(out) >= n:
            return out[:n]
    raise RuntimeError(f"week {w.week}: too few valid lineups")


def stacks(w: Week, kind: str) -> np.ndarray:
    out = []
    for q in w.idx["QB"]:
        mine = np.flatnonzero(w.receiver & (w.team == w.team[q]))
        if kind == "one":
            out += [(q, r) for r in mine]
        else:
            out += [(q, a, b) for a, b in itertools.combinations(mine, 2)]
    return np.array(out)


def build(w: Week, groups: np.ndarray, n: int, rng) -> np.ndarray:
    """n valid lineups holding one of `groups` (columns first), with no one else from the QB's
    game."""
    k = groups.shape[1]
    shapes: dict = {}
    for g_i, g in enumerate(groups):
        need = {"RB": 2, "WR": 3, "TE": 1}
        flex = 1
        for p in g[1:]:
            need[w.pos[p]] -= 1
        for p in need:
            if need[p] < 0:
                flex += need[p]
                need[p] = 0
        if flex >= 0:
            shapes.setdefault((need["RB"], need["WR"], need["TE"], flex), []).append(g_i)
    anyflex = np.flatnonzero(np.isin(w.pos, ["RB", "WR", "TE"]))
    valid = sum(len(v) for v in shapes.values())
    out = []
    for shape, members in shapes.items():
        want = int(np.ceil(n * len(members) / valid))
        got = np.empty((0, 8), np.int16)
        for _ in range(60):
            if len(got) >= want:
                break
            size = 60000
            head = groups[rng.choice(members, size)]
            cols = [head[:, i] for i in range(k)]
            for p, count in zip(("RB", "WR", "TE"), shape[:3], strict=True):
                cols += [rng.choice(w.idx[p], size) for _ in range(count)]
            cols += [rng.choice(anyflex, size) for _ in range(shape[3])]
            cand = np.column_stack(cols).astype(np.int16)
            ok = (w.game[cand[:, k:]] != w.game[head[:, 0]][:, None]).all(axis=1)
            ok &= (np.diff(np.sort(cand, axis=1), axis=1) > 0).all(axis=1)
            cost = w.price[cand].sum(axis=1)
            ok &= (cost <= CAP) & (cost >= FLOOR)
            got = np.vstack([got, cand[ok]])
        out.append(got[:want])
    out = np.vstack(out)
    return out[rng.permutation(len(out))[:n]]


def near(w: Week, p: int) -> list[tuple[float, int]]:
    """Stand-ins for p: same position, another game, price within $500, projection within 1.0."""
    ok = (w.pos == w.pos[p]) & (w.game != w.game[p])
    ok &= (np.abs(w.price - w.price[p]) <= 500) & (np.abs(w.mean - w.mean[p]) <= 1.0)
    i = np.flatnonzero(ok)
    dist = np.abs(w.price[i] - w.price[p]) / 500 + np.abs(w.mean[i] - w.mean[p])
    return [(float(d), int(j)) for d, j in sorted(zip(dist, i, strict=True))]


def swap(w: Week, lu: np.ndarray, cols: list[int]):
    """Up to MATCHES copies of each lineup with the players in `cols` replaced."""
    stand: dict = {}
    sw = np.zeros((len(lu), MATCHES, lu.shape[1]), np.int16)
    mask = np.zeros((len(lu), MATCHES), bool)
    price, game = w.price.tolist(), w.game.tolist()
    for i, row in enumerate(lu.tolist()):
        used = {game[p] for p in row}
        lists = []
        for col in cols:
            p = row[col]
            if p not in stand:
                stand[p] = near(w, p)
            lists.append([x for x in stand[p] if game[x[1]] not in used][:4])
        total = sum(price[p] for p in row)
        found = 0
        for combo in sorted(itertools.product(*lists), key=lambda t: sum(d for d, _ in t)):
            new = [j for _, j in combo]
            if len({game[j] for j in new}) < len(new):
                continue
            cost = total + sum(price[j] for j in new) - sum(price[row[col]] for col in cols)
            if not FLOOR <= cost <= CAP:
                continue
            copy = list(row)
            for col, j in zip(cols, new, strict=True):
                copy[col] = j
            sw[i, found] = copy
            mask[i, found] = True
            found += 1
            if found == MATCHES:
                break
    keep = mask.any(axis=1)
    return lu[keep], sw[keep], mask[keep]


def prepare(ws: list[Week], kind: str) -> list[dict]:
    out = []
    for w in ws:
        rng = np.random.default_rng([w.week, 11])
        base = build(w, stacks(w, kind), BASES, rng)
        base, sw, mask = swap(w, base, [1] if kind == "one" else [1, 2])
        field = lineups(w, np.random.default_rng([w.week, 1]))
        out.append({"w": w, "base": base, "sw": sw, "mask": mask, "field": field})
    return out


def te_arms(ws: list[Week]) -> dict[str, list[dict]]:
    """H286: per week the BEST best-projected of DRAWN valid lineups holding a QB and his own
    cheap (bottom half of pool TE salaries) or expensive (top five) tight end."""
    out: dict[str, list] = {"cheap": [], "expensive": []}
    for w in ws:
        te = w.idx["TE"]
        order = te[np.argsort(-w.price[te], kind="stable")]
        sets = {
            "expensive": set(order[:5]),
            "cheap": set(te[w.price[te] <= np.median(w.price[te])]),
        }
        pairs = {
            arm: np.array(
                [(q, t) for q in w.idx["QB"] for t in sorted(s) if w.team[t] == w.team[q]]
            )
            for arm, s in sets.items()
        }
        if any(len(p) == 0 for p in pairs.values()):
            continue
        field = lineups(w, np.random.default_rng([w.week, 1]))
        arms = {}
        for arm, groups in pairs.items():
            lu = build(w, groups, DRAWN, np.random.default_rng([w.week, 31]))
            lu = lu[np.argsort(-w.mean[lu].sum(axis=1), kind="stable")[:BEST]]
            matched, sw, mask = swap(w, lu, [1])
            arms[arm] = {
                "w": w,
                "best": lu,
                "base": matched,
                "sw": sw,
                "mask": mask,
                "field": field,
                "tes": sets[arm],
            }
        for arm in out:
            out[arm].append(arms[arm])
    return out


def score(prep: list[dict], ys: list[np.ndarray], matched: bool = True) -> dict[str, np.ndarray]:
    """One value per week; `ys` each week's points."""
    out: dict[str, list] = {}
    for p, y in zip(prep, ys, strict=True):
        field = y[p["field"]].sum(axis=1)
        base = y[p["base"]].sum(axis=1)
        other = y[p["sw"].reshape(-1, p["sw"].shape[2])].sum(axis=1).reshape(len(base), MATCHES)
        mask = p["mask"]
        k = mask.sum(axis=1)
        for name, q in TARGETS.items():
            bar = np.quantile(field, q)
            hit = (lambda t, b=bar: t > b) if name == "middle" else (lambda t, b=bar: t >= b)
            out.setdefault(f"stack_{name}", []).append(hit(base).mean())
            out.setdefault(f"swap_{name}", []).append(((hit(other) & mask).sum(axis=1) / k).mean())
            if "best" in p:
                out.setdefault(f"best_{name}", []).append(hit(y[p["best"]].sum(axis=1)).mean())
        out.setdefault("stack_pts", []).append(base.mean())
        out.setdefault("swap_pts", []).append(((other * mask).sum(axis=1) / k).mean())
    return {k: np.array(v) for k, v in out.items()}


def relative(d: np.ndarray, base: float) -> tuple[float, float, float]:
    lo, hi = block_interval(d, np.ones(len(d)), seed=0)
    return 100 * d.mean() / base, 100 * lo / base, 100 * hi / base


def effect(s: dict, name: str, pick=slice(None)) -> tuple[float, float, float]:
    """Against the matched swap; a week whose lineups found no stand-in is left out."""
    stack, swapped = s[f"stack_{name}"][pick], s[f"swap_{name}"][pick]
    ok = ~np.isnan(swapped)
    return relative(stack[ok] - swapped[ok], swapped[ok].mean())


def arms_effect(cheap: dict, dear: dict, name: str, pick=slice(None)):
    """H286: best-projected cheap minus expensive, relative to expensive."""
    b = dear[f"best_{name}"][pick]
    return relative(cheap[f"best_{name}"][pick] - b, b.mean())


def te_world(prep: dict, seed: int, shock: float) -> list[np.ndarray]:
    """A null world, then a shock shared by each team's QB and its cheap tight end, and one of the
    same size of his own on every expensive one (equal spread)."""
    out = []
    for p in prep["cheap"]:
        w = p["w"]
        y = w.world(seed)
        rng = np.random.default_rng([seed, w.week, 5])
        shared, own = rng.standard_normal((2, w.team.max() + 1)) * shock
        y[w.idx["QB"]] += shared[w.team[w.idx["QB"]]]
        for t in w.idx["TE"]:
            y[t] += shared[w.team[t]] if t in p["tes"] else own[w.team[t]]
        out.append(y)
    return out


def power_line(name: str, shock: float, x: np.ndarray) -> str:
    return (
        f"  {name} shock {shock}: true effect {x[:, 0].mean():+6.1f}%, interval above zero in "
        f"{100 * (x[:, 1] > 0).mean():3.0f}% of worlds, below in {100 * (x[:, 2] < 0).mean():3.0f}%, "
        f"half-width {((x[:, 2] - x[:, 1]) / 2).mean():.1f}%"
    )


def say(text: str) -> None:
    print(text, flush=True)
    C.SHOWN.append(text)


def power_swap(ws, kind: str) -> None:
    prep = prepare(ws, kind)
    say(f"matched swap, QB + {kind}: {len(prep)} weeks, {WORLDS} worlds per shock")
    for shock in SHOCKS:
        got = [
            effect(score(prep, [p["w"].world(100 + i, shock) for p in prep]), "top1")
            for i in range(WORLDS)
        ]
        say(power_line(f"QB+{kind} top1", shock, np.array(got)))


def power_te(ws) -> None:
    prep = te_arms(ws)
    say(f"H286: {len(prep['cheap'])} weeks, {WORLDS} worlds per shock")
    for shock in SHOCKS:
        between, own = [], []
        for i in range(WORLDS):
            ys = te_world(prep, 100 + i, shock)
            a, b = score(prep["cheap"], ys), score(prep["expensive"], ys)
            between.append(arms_effect(a, b, "top1"))
            own.append(effect(a, "top1"))
        say(power_line("H286 cheap minus expensive", shock, np.array(between)))
        say(power_line("H286 cheap against its own swap", shock, np.array(own)))


def real_swap(ws, kind: str) -> None:
    prep = prepare(ws, kind)
    real_y = [p["w"].y for p in prep]
    s = score(prep, real_y)
    nulls = [score(prep, [p["w"].world(seed) for p in prep]) for seed in range(1, COPIES + 1)]
    season = np.array([p["w"].week // 100 for p in prep])
    say(
        f"matched swap, QB + {kind}: {len(prep)} weeks, lineups with a match "
        f"{100 * np.mean([len(p['base']) / BASES for p in prep]):.0f}%"
    )
    d = s["stack_pts"] - s["swap_pts"]
    lo, hi = block_interval(d, np.ones(len(d)), seed=0)
    say(
        f"  mean points {s['stack_pts'].mean():.2f} vs {s['swap_pts'].mean():.2f}: {d.mean():+.2f} "
        f"({lo:+.2f} to {hi:+.2f})"
    )
    for name in TARGETS:
        e, a, b = effect(s, name)
        null = [effect(x, name)[0] for x in nulls]
        say(
            f"  {name}: {100 * s[f'stack_{name}'].mean():.3f}% vs "
            f"{100 * s[f'swap_{name}'].mean():.3f}%, relative {e:+.1f}% ({a:+.1f} to {b:+.1f}), "
            f"above {sum(e > v for v in null)}/{COPIES} null worlds (largest {max(null):+.1f}%)"
        )
        say(
            "    by season: "
            + ", ".join(f"{y} {effect(s, name, season == y)[0]:+.0f}%" for y in np.unique(season))
        )


def real_te(ws) -> None:
    prep = te_arms(ws)
    ys = [p["w"].y for p in prep["cheap"]]
    a, b = score(prep["cheap"], ys), score(prep["expensive"], ys)
    season = np.array([p["w"].week // 100 for p in prep["cheap"]])
    say(f"H286: {len(season)} weeks")
    for name in TARGETS:
        e, lo, hi = arms_effect(a, b, name)
        say(
            f"  {name}: cheap {100 * a[f'best_{name}'].mean():.3f}% vs expensive "
            f"{100 * b[f'best_{name}'].mean():.3f}%, cheap minus expensive {e:+.1f}% relative "
            f"({lo:+.1f} to {hi:+.1f})"
        )
        say(
            "    by season: "
            + ", ".join(
                f"{y} {arms_effect(a, b, name, season == y)[0]:+.0f}%" for y in np.unique(season)
            )
        )
        for arm, s in (("cheap", a), ("expensive", b)):
            e, lo, hi = effect(s, name)
            say(f"    {arm} against its own matched swap: {e:+.1f}% ({lo:+.1f} to {hi:+.1f})")
    d = a["best_top1"]
    pts = [p["w"].mean[p["best"]].sum(axis=1).mean() for p in prep["cheap"]]
    pts2 = [p["w"].mean[p["best"]].sum(axis=1).mean() for p in prep["expensive"]]
    say(
        f"  projected points of the best lineups: cheap {np.mean(pts):.2f}, expensive "
        f"{np.mean(pts2):.2f} ({len(d)} weeks)"
    )


if __name__ == "__main__":
    what, which = sys.argv[1], sys.argv[2:] or ["te", "one", "two"]
    ws = weeks()
    for part in which:
        if part == "te":
            (power_te if what == "power" else real_te)(ws)
        else:
            (power_swap if what == "power" else real_swap)(ws, part)
    (C.OUT / f"stacks_{what}_{'_'.join(which)}.txt").write_text("\n".join(C.SHOWN) + "\n", "utf8")
