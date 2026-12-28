"""Round two, the DFS stacking test, as fixed in EXPLORATION.md ("Round two"). Arguments:
`power` (null and planted worlds only; reads no real result), `real`, `bestpower`, `bestreal`,
`pick` (step 4). Receivers (WR and TE) are pooled everywhere: nothing is split by which (I1056)."""

from __future__ import annotations

import importlib
import itertools
import sys

import numpy as np
import od
import polars as pl
import ties

from pcf.validation.compare import block_interval

c = pl.col
m8 = importlib.import_module("08_main")
BASES, MATCHES, WORLDS = 10000, 3, 200
SHOCKS = [0, 2, 4, 6, 8]
TARGETS = {"top1": 0.99, "top5": 0.95, "middle": 0.5}
ROSTER = {"QB": 2, "RB": 4, "WR": 5, "TE": 2}
RECEIVERS = ("WR", "TE")


class Week:
    def __init__(self, week: int, w: pl.DataFrame):
        self.week = week
        self.pos = w["position"].to_numpy()
        self.price = w["price"].to_numpy()
        self.mean = w["mean"].to_numpy()
        self.y = w["y"].to_numpy().astype(float)
        self.team = np.unique(w["team"].to_numpy(), return_inverse=True)[1]
        games = w["game_id"].to_numpy()
        self.game = np.unique(games, return_inverse=True)[1]
        self.group = np.unique(w["group"].to_numpy(), return_inverse=True)[1]
        self.receiver = np.isin(self.pos, RECEIVERS)
        self.idx = {p: np.flatnonzero(self.pos == p) for p in m8.POOL}

    def world(self, seed: int, shock: float, by_game: bool = False) -> np.ndarray:
        """Every miss moved to another player of the same position and tier this week, then a shock
        shared by each team's QB and receivers (by_game: by both teams' of a game, for I1057)."""
        rng = np.random.default_rng([seed, self.week])
        res = self.y - self.mean
        order = np.lexsort((rng.random(len(res)), self.group))
        slots = np.argsort(self.group, kind="stable")
        moved = np.empty_like(res)
        moved[slots] = res[order]
        unit = self.game if by_game else self.team
        e = rng.standard_normal(unit.max() + 1) * shock
        return self.mean + moved + np.where(self.pos != "RB", e[unit], 0.0)


def pool() -> list[Week]:
    f = od.frame()
    z, _ = ties.marginals(f)
    d = m8.pool_table(f, z)
    out = []
    for week in sorted(d["week_id"].unique().to_list()):
        w = Week(week, d.filter(c("week_id") == week))
        if min(len(i) for i in w.idx.values()) >= 6:
            out.append(w)
    return out


# ------------------------------------------------------------------ lineups holding a stack
def stacks(w: Week, kind: str) -> np.ndarray:
    """Every (QB, stacked receivers...) group of this kind; the last member of `opp` is the other
    team's receiver."""
    out = []
    for q in w.idx["QB"]:
        mine = np.flatnonzero(w.receiver & (w.team == w.team[q]))
        theirs = np.flatnonzero(w.receiver & (w.game == w.game[q]) & (w.team != w.team[q]))
        if kind == "none":
            out.append((q,))
        elif kind == "one":
            out += [(q, r) for r in mine]
        elif kind == "two":
            out += [(q, a, b) for a, b in itertools.combinations(mine, 2)]
        else:
            out += [(q, r, o) for r in mine for o in theirs]
    return np.array(out)


def build(w: Week, kind: str, n: int, rng, groups: np.ndarray | None = None) -> np.ndarray:
    """n valid lineups (column 0 the QB, then the stacked receivers) with no one else from the QB's
    game; kind `none` only bars the QB's own teammates."""
    groups = stacks(w, kind) if groups is None else groups
    k = groups.shape[1]
    out = np.empty((0, 8), int)
    shapes = {}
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
    per_shape = {s: int(np.ceil(n * len(v) / valid)) for s, v in shapes.items()}
    for shape, members in shapes.items():
        got = np.empty((0, 8), int)
        for _ in range(60):
            if len(got) >= per_shape[shape]:
                break
            size = 60000
            head = groups[rng.choice(members, size)]
            cols = [head[:, i] for i in range(k)]
            for p, count in zip(("RB", "WR", "TE"), shape[:3], strict=True):
                cols += [rng.choice(w.idx[p], size) for _ in range(count)]
            cols += [rng.choice(anyflex, size) for _ in range(shape[3])]
            cand = np.column_stack(cols)
            q = head[:, 0][:, None]
            rest = cand[:, k:]
            if kind == "none":
                ok = (w.team[rest] != w.team[q]).all(axis=1)
            else:
                ok = (w.game[rest] != w.game[q]).all(axis=1)
            ok &= (np.diff(np.sort(cand, axis=1), axis=1) > 0).all(axis=1)
            cost = w.price[cand].sum(axis=1)
            ok &= (cost <= m8.CAP) & (cost >= m8.FLOOR)
            got = np.vstack([got, cand[ok]])
        out = np.vstack([out, got[: per_shape[shape]]])
    return out[rng.permutation(len(out))[:n]]


def near(w: Week, p: int) -> list[tuple[float, int]]:
    """Stand-ins for player p: same position, another game, close price and projection."""
    ok = (w.pos == w.pos[p]) & (w.game != w.game[p])
    ok &= (np.abs(w.price - w.price[p]) <= 500) & (np.abs(w.mean - w.mean[p]) <= 1.0)
    i = np.flatnonzero(ok)
    dist = np.abs(w.price[i] - w.price[p]) / 500 + np.abs(w.mean[i] - w.mean[p])
    return [(float(d), int(j)) for d, j in sorted(zip(dist, i, strict=True))]


def swap(w: Week, lu: np.ndarray, cols: list[int], cost_rule: bool = True):
    """For each lineup, up to MATCHES copies with the players in `cols` replaced. Returns the kept
    lineups, their swapped copies (n, MATCHES, size) and which copies exist."""
    stand = {}
    sw = np.zeros((len(lu), MATCHES, lu.shape[1]), int)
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
            if cost_rule and not m8.FLOOR <= cost <= m8.CAP:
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


# ------------------------------------------------------------------ best-ball rosters
def rosters(w: Week, n: int, rng, stacked: bool) -> np.ndarray:
    """(n, 13) rosters: 2 QB, 4 RB, 5 WR, 2 TE. Stacked: column 0 a QB, column 1 his only receiver
    on the roster."""
    out = []
    pairs = stacks(w, "one")
    while len(out) < n:
        if stacked:
            q, r = pairs[rng.integers(len(pairs))]
            need = dict(ROSTER)
            need["QB"] -= 1
            need[w.pos[r]] -= 1
            rest = []
            for p, k in need.items():
                open_ = w.idx[p][w.game[w.idx[p]] != w.game[q]]
                rest += rng.choice(open_, k, replace=False).tolist()
            out.append([q, r, *rest])
        else:
            out.append([j for p, k in ROSTER.items() for j in rng.choice(w.idx[p], k, replace=False)])
    return np.array(out)


def best_score(w: Week, y: np.ndarray, ro: np.ndarray) -> np.ndarray:
    """The best weekly lineup of each roster."""
    pos = w.pos[ro]
    vals = y[ro]
    s = {p: -np.sort(-np.where(pos == p, vals, -1e9), axis=1)[:, : ROSTER[p]] for p in ROSTER}
    flex = np.maximum.reduce([s["RB"][:, 2], s["WR"][:, 3], s["TE"][:, 1]])
    return s["QB"][:, 0] + s["RB"][:, :2].sum(1) + s["WR"][:, :3].sum(1) + s["TE"][:, 0] + flex


# ------------------------------------------------------------------ scoring
def prepare(weeks: list[Week], kind: str, best: bool = False) -> list[dict]:
    out = []
    for w in weeks:
        rng = np.random.default_rng([w.week, 11])
        if best:
            base = rosters(w, BASES, rng, True)
            base, sw, mask = swap(w, base, [1], cost_rule=False)
            field = rosters(w, m8.LINEUPS, np.random.default_rng([w.week, 1]), False)
        else:
            base = build(w, kind, BASES, rng)
            cols = {"one": [1], "two": [1, 2], "opp": [2]}[kind]
            base, sw, mask = swap(w, base, cols)
            field = m8.lineups(w.pos, w.price, np.random.default_rng([w.week, 1]))
        out.append({"w": w, "base": base, "sw": sw, "mask": mask, "field": field, "best": best,
                    "n": len(base), "by_game": kind == "opp"})
    return out


def score(prep: list[dict], seed: int | None, shock: float = 0.0) -> dict[str, np.ndarray]:
    """One value per week. seed None: the real scores."""
    out: dict[str, list] = {}
    for p in prep:
        w = p["w"]
        y = w.y if seed is None else w.world(seed, shock, p["by_game"])
        total = (lambda lu: best_score(w, y, lu)) if p["best"] else (lambda lu: y[lu].sum(axis=1))
        field = total(p["field"])
        base = total(p["base"])
        flat = p["sw"].reshape(-1, p["sw"].shape[2])
        other = total(flat).reshape(len(base), MATCHES)
        mask = p["mask"]
        k = mask.sum(axis=1)
        for name, q in TARGETS.items():
            bar = np.quantile(field, q)
            hit = (lambda t: t > bar) if name == "middle" else (lambda t: t >= bar)
            out.setdefault(f"stack_{name}", []).append(hit(base).mean())
            out.setdefault(f"swap_{name}", []).append(((hit(other) & mask).sum(axis=1) / k).mean())
        out.setdefault("stack_pts", []).append(base.mean())
        out.setdefault("swap_pts", []).append(((other * mask).sum(axis=1) / k).mean())
    return {k: np.array(v) for k, v in out.items()}


def effect(s: dict, name: str, pick: np.ndarray | None = None) -> tuple[float, float, float]:
    """Relative effect in percent, with its 90% interval (weeks resampled)."""
    pick = np.ones(len(s["stack_top1"]), bool) if pick is None else pick
    d = (s[f"stack_{name}"] - s[f"swap_{name}"])[pick]
    base = s[f"swap_{name}"][pick].mean()
    lo, hi = block_interval(d, np.ones(len(d)), seed=0)
    return 100 * d.mean() / base, 100 * lo / base, 100 * hi / base


def power(prep: list[dict], label: str) -> None:
    print(f"\n== power, {label}: {len(prep)} weeks, {WORLDS} null or planted worlds per shock")
    for shock in SHOCKS:
        got = {n: [] for n in TARGETS}
        for i in range(WORLDS):
            s = score(prep, 100 + i, shock)
            for n in TARGETS:
                got[n].append(effect(s, n))
        for n in TARGETS:
            x = np.array(got[n])
            print(f"   shock {shock} pts, {n:6s}: true effect {x[:, 0].mean():+6.1f}%  interval above "
                  f"zero in {100 * (x[:, 1] > 0).mean():3.0f}% of worlds, below in "
                  f"{100 * (x[:, 2] < 0).mean():3.0f}%  half-width {((x[:, 2] - x[:, 1]) / 2).mean():.1f}%")
        sys.stdout.flush()


def gaps(prep: list[dict]) -> str:
    """Price and projection gaps between a stack and its swap, and how many lineups were dropped."""
    price, mean, kept = [], [], []
    for p in prep:
        w, mask = p["w"], p["mask"]
        for values, got in ((w.price, price), (w.mean, mean)):
            a = values[p["base"]].sum(axis=1)
            b = (values[p["sw"]].sum(axis=2) * mask).sum(axis=1) / mask.sum(axis=1)
            got.append((a - b).mean())
        kept.append(p["n"] / BASES)
    return (f"stack minus swap: price {np.mean(price):+.0f}, projection {np.mean(mean):+.3f} points; "
            f"lineups with a match {100 * np.mean(kept):.0f}%")


def real(prep: list[dict], label: str) -> None:
    s = score(prep, None)
    nulls = [score(prep, seed) for seed in range(1, od.COPIES + 1)]
    season = np.array([p["w"].week // 100 for p in prep])
    print(f"\n== {label}: {gaps(prep)}")
    d = s["stack_pts"] - s["swap_pts"]
    lo, hi = block_interval(d, np.ones(len(d)), seed=0)
    print(f"   mean actual points {s['stack_pts'].mean():.2f} vs {s['swap_pts'].mean():.2f}: "
          f"{d.mean():+.2f} ({lo:+.2f} to {hi:+.2f})")
    for n in TARGETS:
        e, a, b = effect(s, n)
        null = [effect(x, n)[0] for x in nulls]
        print(f"   {n:6s}: {100 * s[f'stack_{n}'].mean():.3f}% vs {100 * s[f'swap_{n}'].mean():.3f}%, "
              f"relative {e:+.1f}% ({a:+.1f} to {b:+.1f}), beats {sum(e > v for v in null)}/{od.COPIES} "
              f"(null {min(null):+.1f} to {max(null):+.1f})")
        for y in od.TEST:
            e, a, b = effect(s, n, season == y)
            print(f"      {y}: {e:+.1f}% ({a:+.1f} to {b:+.1f})")


def main() -> None:
    what = sys.argv[1]
    weeks = pool()
    if what in ("power", "real"):
        for kind, label in (("one", "QB + 1 receiver (I1055)"), ("two", "QB + 2 receivers"),
                            ("opp", "stack + opposing receiver (I1057)")):
            if len(sys.argv) > 2 and kind not in sys.argv[2:]:
                continue
            prep = prepare(weeks, kind)
            if what == "power":
                print(f"\n{label}: {gaps(prep)}")
                power(prep, label)
            else:
                real(prep, label)
    elif what in ("bestpower", "bestreal"):
        prep = prepare(weeks, "one", best=True)
        if what == "bestpower":
            print(f"\nbest ball: {gaps(prep)}")
            power(prep, "best ball")
        else:
            real(prep, "best ball: QB + 1 receiver on the roster")


if __name__ == "__main__":
    main()
