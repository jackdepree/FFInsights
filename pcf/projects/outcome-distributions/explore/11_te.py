"""Round two, H285 / I1056, as fixed in EXPLORATION.md: tight end stacks against WR1 stacks, each
against its own matched swap, and the CEO's two reasons. Arguments: `power` (null and planted worlds
only), `real`, `reasons`."""

from __future__ import annotations

import copy
import importlib
import sys

import numpy as np
import od
import polars as pl
import ties

c = pl.col
m8 = importlib.import_module("08_main")
s9 = importlib.import_module("09_stacks")
ARMS = {"TE": "TE1", "WR": "WR1"}


def top(w, team: int, pos: str) -> int | None:
    """The team's highest-projected player at this position in the pool."""
    i = np.flatnonzero((w.team == team) & (w.pos == pos))
    return int(i[np.argmax(w.mean[i])]) if len(i) else None


def prepare(weeks) -> dict[str, list[dict]]:
    out = {arm: [] for arm in ARMS}
    for w in weeks:
        groups = {arm: [] for arm in ARMS}
        for q in w.idx["QB"]:
            got = {arm: top(w, w.team[q], arm) for arm in ARMS}
            if None not in got.values():
                for arm in ARMS:
                    groups[arm].append((q, got[arm]))
        field = m8.lineups(w.pos, w.price, np.random.default_rng([w.week, 1]))
        for arm in ARMS:
            rng = np.random.default_rng([w.week, 31])
            base = s9.build(w, "one", s9.BASES, rng, np.array(groups[arm]))
            base, sw, mask = s9.swap(w, base, [1])
            out[arm].append({"w": w, "base": base, "sw": sw, "mask": mask, "field": field,
                             "best": False, "n": len(base), "by_game": False,
                             "qbs": len(groups[arm]), "all_qbs": len(w.idx["QB"])})
    return out


def planted(prep: dict, seed: int, shock: float, tied: str) -> dict:
    """A null world, then a shock shared by each team's QB and its `tied` player, and a separate one
    of the same size on the other position's top player, so both spread equally."""
    other = "TE" if tied == "WR" else "WR"
    out = {arm: [] for arm in ARMS}
    for i, p in enumerate(prep["TE"]):
        w = p["w"]
        y = w.world(seed, 0.0)
        rng = np.random.default_rng([seed, w.week, 5])
        for team in range(w.team.max() + 1):
            e, own = rng.standard_normal(2) * shock
            qb = np.flatnonzero((w.team == team) & (w.pos == "QB"))
            y[qb] += e
            a, b = top(w, team, tied), top(w, team, other)
            if a is not None:
                y[a] += e
            if b is not None:
                y[b] += own
        moved = copy.copy(w)
        moved.y = y
        for arm in ARMS:
            out[arm].append(dict(prep[arm][i], w=moved))
    return out


def rel(s: dict, name: str, pick: np.ndarray) -> float:
    return 100 * (s[f"stack_{name}"] - s[f"swap_{name}"])[pick].mean() / s[f"swap_{name}"][pick].mean()


def difference(te: dict, wr: dict, name: str, keep: np.ndarray, reps: int = 1000) -> tuple:
    """TE1's relative effect minus WR1's, with a 90% interval resampling weeks."""
    rng = np.random.default_rng(0)
    i = np.flatnonzero(keep)
    draws = [rel(te, name, j) - rel(wr, name, j) for j in (rng.choice(i, len(i)) for _ in range(reps))]
    return rel(te, name, i) - rel(wr, name, i), *np.quantile(draws, [0.05, 0.95])


def power(prep: dict) -> None:
    print(f"rows: QB-weeks with both a TE1 and a WR1 in the pool "
          f"{sum(p['qbs'] for p in prep['TE'])} of {sum(p['all_qbs'] for p in prep['TE'])}")
    for arm in ARMS:
        print(f"   {ARMS[arm]}: {s9.gaps(prep[arm])}")
    for tied in ("WR", "TE"):
        for shock in (0, 2, 4, 6, 8):
            got = []
            for n in range(s9.WORLDS):
                x = planted(prep, 100 + n, shock, tied)
                te, wr = (s9.score(x[a], None) for a in ("TE", "WR"))
                got.append(difference(te, wr, "top1", np.ones(len(te["stack_top1"]), bool), 400))
            g = np.array(got)
            seen = (g[:, 2] < 0) if tied == "WR" else (g[:, 1] > 0)
            print(f"tied {ARMS[tied]}, shock {shock}: true TE1 minus WR1 {g[:, 0].mean():+6.1f} points; "
                  f"seen in {100 * seen.mean():3.0f}% of worlds; interval excludes zero in "
                  f"{100 * ((g[:, 2] < 0) | (g[:, 1] > 0)).mean():3.0f}%; half-width "
                  f"{((g[:, 2] - g[:, 1]) / 2).mean():.1f}", flush=True)


def real(prep: dict) -> None:
    te, wr = (s9.score(prep[a], None) for a in ("TE", "WR"))
    season = np.array([p["w"].week // 100 for p in prep["TE"]])
    for arm, s in (("TE", te), ("WR", wr)):
        print(f"\n{ARMS[arm]}: {s9.gaps(prep[arm])}")
        d = s["stack_pts"] - s["swap_pts"]
        print(f"   mean actual points {s['stack_pts'].mean():.2f} vs {s['swap_pts'].mean():.2f}; difference "
              f"{d.mean():+.2f}")
        nulls = [s9.score(prep[arm], seed) for seed in range(1, od.COPIES + 1)]
        for n in s9.TARGETS:
            e, a, b = s9.effect(s, n)
            null = [s9.effect(x, n)[0] for x in nulls]
            print(f"   {n:6s}: {100 * s[f'stack_{n}'].mean():.3f}% vs {100 * s[f'swap_{n}'].mean():.3f}%, "
                  f"relative {e:+.1f}% ({a:+.1f} to {b:+.1f}), beats {sum(e > v for v in null)}/{od.COPIES}")
    print("\nTE1 minus WR1, points of relative effect")
    for n in s9.TARGETS:
        print(f"   {n:6s}: " + "; ".join(
            "{}: {:+.1f} ({:+.1f} to {:+.1f})".format(label, *difference(te, wr, n, keep))
            for label, keep in (("all", season > 0), *((str(y), season == y) for y in od.TEST))))
    for n in s9.TARGETS:
        extra = [100 * (s[f"stack_{n}"] - s[f"swap_{n}"]).mean() for s in (te, wr)]
        print(f"   extra {n} rate from stacking: TE1 {extra[0]:+.3f} points of %, WR1 {extra[1]:+.3f}")


# ------------------------------------------------------------------ the two reasons
def team_games() -> pl.DataFrame:
    """One row per pool team-game with a QB, a TE1 and a WR1."""
    f = od.frame()
    z, _ = ties.marginals(f)
    d = m8.pool_table(f, z)
    st = od.table("player_game/stats").select(*od.KEYS, "receiving_tds", "rushing_tds", "passing_tds")
    d = d.join(st, on=od.KEYS, how="left").sort("mean", descending=True)
    d = d.with_columns(td=(c("receiving_tds") + c("rushing_tds")).fill_null(0))
    first = d.unique(["game_id", "team", "position"], keep="first", maintain_order=True)
    cols = ["game_id", "team", "week_id", "season", "mean", "y", "td", "receiving_tds", "passing_tds"]
    qb, te, wr = (first.filter(c("position") == p).select(cols) for p in ("QB", "TE", "WR"))
    keys = ["game_id", "team", "week_id", "season"]
    return qb.join(te, on=keys, suffix="_te").join(wr, on=keys, suffix="_wr").sort("week_id", "game_id", "team")


def boot(g: pl.DataFrame, stat, reps: int = 4000) -> tuple:
    """stat on the rows, with a 90% interval resampling weeks."""
    rng = np.random.default_rng(0)
    parts = [np.asarray(x) for x in
             g.with_row_index("i").group_by("week_id", maintain_order=True).agg("i")["i"].to_list()]
    draws = [stat(np.concatenate([parts[j] for j in rng.integers(0, len(parts), len(parts))]))
             for _ in range(reps)]
    return stat(np.arange(g.height)), *np.nanquantile(draws, [0.05, 0.95])


def reasons() -> None:
    g = team_games()
    print(f"\n== reason (a): touchdown share of points, {g.height} team-games")
    pts = {a: g[f"y_{a}"].to_numpy().astype(float) for a in ("te", "wr")}
    tds = {a: g[f"td_{a}"].to_numpy().astype(float) for a in ("te", "wr")}
    share = lambda a, i: 100 * 6 * tds[a][i].sum() / pts[a][i].sum()  # noqa: E731
    season = g["season"].to_numpy()
    for label, a in (("TE1", "te"), ("WR1", "wr")):
        print(f"   {label}: {share(a, np.arange(g.height)):.1f}% of points from touchdowns; "
              f"{pts[a].mean():.2f} points a game, {tds[a].mean():.3f} touchdowns")
    print("   TE1 minus WR1 share: {:+.2f} ({:+.2f} to {:+.2f})".format(
        *boot(g, lambda i: share("te", i) - share("wr", i))))
    print("   by season: " + "; ".join(
        f"{y}: {share('te', season == y) - share('wr', season == y):+.2f}" for y in od.TEST))

    print("\n== reason (b): the QB's points minus projection")
    te_scored = g["receiving_tds_te"].fill_null(0).to_numpy() > 0
    wr_scored = g["receiving_tds_wr"].fill_null(0).to_numpy() > 0
    kinds = {"only TE1": te_scored & ~wr_scored, "only WR1": wr_scored & ~te_scored,
             "both": te_scored & wr_scored, "neither": ~te_scored & ~wr_scored}
    miss = (g["y"] - g["mean"]).to_numpy().astype(float)
    caught = (g["receiving_tds_te"].fill_null(0) * pl.Series(te_scored.astype(int))
              + g["receiving_tds_wr"].fill_null(0) * pl.Series(wr_scored.astype(int))).to_numpy()
    caught = np.minimum(caught, g["passing_tds"].fill_null(0).to_numpy())
    for label, v in (("with all his points", miss), ("without the touchdown passes to them", miss - 4 * caught)):
        print(f"   {label}:")
        for k, m in kinds.items():
            print("      {:9s} n {:4d}: {:+.2f} ({:+.2f} to {:+.2f})".format(
                k, m.sum(), *boot(g, lambda i, m=m, v=v: v[i][m[i]].mean())))

        def gap(i, v=v, te=kinds["only TE1"], wr=kinds["only WR1"]):
            return v[i][te[i]].mean() - v[i][wr[i]].mean()

        real_gap, lo, hi = boot(g, gap)
        nulls = []
        for seed in range(1, od.COPIES + 1):
            rng = np.random.default_rng(seed)
            moved = v.copy()
            for y in od.TEST:
                j = np.flatnonzero(season == y)
                moved[j] = v[rng.permutation(j)]
            nulls.append(gap(np.arange(g.height), v=moved))
        print(f"      only TE1 minus only WR1: {real_gap:+.2f} ({lo:+.2f} to {hi:+.2f}); shuffled "
              f"{min(nulls):+.2f} to {max(nulls):+.2f}; by season "
              + "; ".join(f"{y}: {gap(np.flatnonzero(season == y)):+.2f}" for y in od.TEST))
        p, lo, hi = boot(g, lambda i, v=v + 3 * kinds["only TE1"]: gap(i, v=v))
        print(f"      planted +3 on only TE1: {p:+.2f} ({lo:+.2f} to {hi:+.2f}), expected {real_gap + 3:+.2f}; "
              f"smallest visible difference about {2.5 * (hi - lo) / 3.29:.2f} points")


def main() -> None:
    what = sys.argv[1]
    if what == "reasons":
        reasons()
        return
    prep = prepare(s9.pool())
    power(prep) if what == "power" else real(prep)


if __name__ == "__main__":
    main()
