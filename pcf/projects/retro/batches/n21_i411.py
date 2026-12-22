# ruff: noqa: E501
"""N21 I411: one shift table for every kind of change (N21_bets.md, commit ad2e39d, written before
this ran). Targets: team-efficiency's offense and defense (next 3), Elo's home margin. Forms: C2
(today's I54 and I41), C1 (a flat shift per kind, added), P (one pooled ridge).

Run from pcf/:  python projects/retro/batches/n21_i411.py > projects/retro/batches/n21_i411.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

from pcf.core.seal import seal

seal()

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n21_common as M  # noqa: E402

c = pl.col
KINDS = ["qb", "hc", "oc", "dc", "ol", "wr"]
ON = {"offense": ["qb", "hc", "oc", "ol", "wr"], "defense": ["hc", "dc"], "margin": KINDS}
GRID = [3, 10, 30, 100, 300, 1000, 3000]
PLANT = {"offense": 0.03, "margin": 2.0}
FORMS = ["none", "C2", "C1", "P"]
ROWS: list[dict] = []


def arrays(f: pl.DataFrame, kinds: list[str]) -> dict:
    """Flag arrays of a team-row frame: n (games since per kind, 0 if none, >8 dropped), the old
    graduated flags."""
    n = np.stack([f[f"n_{k}"].fill_null(0).to_numpy() for k in kinds], 1).astype(int)
    n[n > 8] = 0
    return {"n": n, "qb14": f["qb_change_1_4"].fill_null(False).to_numpy(), "hc14": f["coach_new_1_4"].fill_null(False).to_numpy()}


def design(n: np.ndarray) -> np.ndarray:
    on = (n > 0).astype(float)
    stage = [((n >= lo) & (n <= hi)).astype(float) for lo, hi in ((1, 2), (3, 4), (5, 8))]
    return np.column_stack([on.max(1), on] + stage)


def pooled(Xs: np.ndarray, miss: np.ndarray, season: np.ndarray, k: int, T: int) -> tuple[np.ndarray, tuple]:
    """Ridge on the earlier seasons' flagged rows, penalties by leaving one of those seasons out."""
    use = (season < T) & (Xs[:, 0] > 0)
    X, y, s = Xs[use], miss[use], season[use]
    seasons = np.unique(s)
    G = {t: (X[s == t].T @ X[s == t], X[s == t].T @ y[s == t]) for t in seasons}
    A, b = sum(g[0] for g in G.values()), sum(g[1] for g in G.values())

    def solve(a, v, l1, l2):
        pen = np.r_[1e-9, np.full(k, l1), np.full(3 * k, l2)]
        return np.linalg.solve(a + np.diag(pen), v)

    best = (np.inf, 300, 300)
    for l1 in GRID:
        for l2 in GRID:
            e = 0.0
            for t in seasons:
                beta = solve(A - G[t][0], b - G[t][1], l1, l2)
                e += ((y[s == t] - X[s == t] @ beta) ** 2).sum()
            if e < best[0]:
                best = (e, l1, l2)
    return solve(A, b, best[1], best[2]), best[1:]


def shifts(target: str, a: dict, miss: np.ndarray, season: np.ndarray, years: range, picked: dict | None = None) -> dict:
    """Each form's walk-forward shift per team row (0 outside `years`)."""
    kinds = ON[target]
    X = design(a["n"])
    out = {f: np.zeros(len(miss)) for f in FORMS}
    old = {"offense": a["qb14"], "defense": a["hc14"], "margin": None}[target]
    for T in years:
        now, past = season == T, season < T
        if old is not None and (old & past).sum() >= 10:
            out["C2"][now & old] = miss[old & past].mean()
        for j in range(len(kinds)):
            on = a["n"][:, j] > 0
            if (on & past).sum() >= 10:
                out["C1"][now & on] += miss[on & past].mean()
        beta, lam = pooled(X, miss, season, len(kinds), T)
        out["P"][now] = X[now] @ beta
        if picked is not None:
            picked[T] = lam
    return out


class Target:
    def __init__(self, name: str, flags: pl.DataFrame):
        self.name = name
        if name == "margin":
            h = M.walk("elo", "margin").select("game_id", "season", "week", "mean", "y")
            h = h.join(flags.filter(c("home")).drop("season", "week"), on="game_id").sort("game_id")
            away = flags.filter(~c("home")).drop("season", "week")
            away = h.select("game_id").join(away, on="game_id", how="left", maintain_order="left")
            g = h.height
            self.f = pl.concat([h.drop("mean", "y", "season", "week"), away], how="diagonal_relaxed")
            self.season = np.r_[h["season"], h["season"]].astype(int)
            self.mean, self.y, self.week = h["mean"].to_numpy(), h["y"].to_numpy(), h["week"].to_numpy()
            self.gseason = h["season"].to_numpy()
            self.sign = np.r_[np.ones(g), -np.ones(g)]
        else:
            variant = {"offense": "off_next3_ridge", "defense": "def_next3_ridge"}[name]
            h = M.walk("team-efficiency", variant).select("game_id", "team", "mean", "y")
            h = h.join(flags, on=["game_id", "team"], how="inner").sort("game_id", "team")
            self.f = h
            self.season = h["season"].to_numpy()
            self.mean, self.y, self.week = h["mean"].to_numpy(), h["y"].to_numpy(), h["week"].to_numpy()
            self.gseason = self.season
            self.sign = np.ones(h.height)
        self.a = arrays(self.f, ON[name])
        self.key = self.gseason * 100 + self.week

    def team_miss(self, y: np.ndarray) -> np.ndarray:
        m = y - self.mean
        return self.sign * (np.r_[m, m] if self.name == "margin" else m)

    def apply(self, shift: np.ndarray) -> np.ndarray:
        if self.name == "margin":
            g = len(self.mean)
            return self.mean + shift[:g] - shift[g:]
        return self.mean + shift

    def forecasts(self, a: dict, y: np.ndarray, years: range, picked: dict | None = None) -> tuple[dict, dict]:
        s = shifts(self.name, a, self.team_miss(y), self.season, years, picked)
        return {f: self.apply(v) for f, v in s.items()}, s

    def shuffled(self, seed: int) -> dict:
        """Every flag moved together to other team rows of the same season."""
        rng = np.random.default_rng(seed)
        perm = np.arange(len(self.season))
        for t in np.unique(self.season):
            i = np.where(self.season == t)[0]
            perm[i] = rng.permutation(i)
        return {k: v[perm] for k, v in self.a.items()}

    def rows_of(self, j: int) -> np.ndarray:
        on = self.a["n"][:, j] > 0
        if self.name == "margin":
            g = len(self.mean)
            return on[:g] | on[g:]
        return on


PAIRS = [("C2", "none"), ("C1", "none"), ("P", "none"), ("C1", "C2"), ("P", "C1"), ("P", "C2")]


def run(t: Target) -> None:
    print(f"\n=== {t.name} ===")
    for label, years in (("test 2016-2024", M.TEST), ("earlier 2011-2015", M.EARLIER)):
        picked: dict = {}
        fc, _ = t.forecasts(t.a, t.y, years, picked)
        m = np.isin(t.gseason, list(years))
        y, key = t.y[m], t.key[m]
        print(f"\n{label}: {m.sum():,} rows; penalties picked (kind, kind x stage) {sorted(set(picked.values()))}")
        copies = {p: [] for p in PAIRS}
        for k in range(M.COPIES):
            cf, _ = t.forecasts(t.shuffled(1000 + k), t.y, years)
            for p in PAIRS:
                a, b = (cf[f] for f in p)
                copies[p].append(1 - ((a[m] - y) ** 2).sum() / ((b[m] - y) ** 2).sum())
        for p in PAIRS:
            a, b = fc[p[0]][m], fc[p[1]][m]
            g = M.gain(a, b, y, key)
            print(f"  {p[0]:>2} over {p[1]:<4} every row {M.fmt(g)}; copies' best {100 * max(copies[p]):+.2f}%; beats all copies {g[0] > max(copies[p])}")
            ROWS.extend(M.season_rows("I411", f"{t.name} {p[0]} over {p[1]} ({label})", t.gseason[m], a, b, y, g))
        print("  own rows per kind (rows; C1 over none; P over none; P over C1):")
        for j, k in enumerate(ON[t.name]):
            r = t.rows_of(j) & m
            if r.sum() < 30:
                print(f"    {k}: {r.sum()} rows, not scored")
                continue
            yy, kk = t.y[r], t.key[r]
            c1, p, n = fc["C1"][r], fc["P"][r], fc["none"][r]
            print(f"    {k}: {r.sum():,}; {M.fmt(M.gain(c1, n, yy, kk))}; {M.fmt(M.gain(p, n, yy, kk))}; {M.fmt(M.gain(p, c1, yy, kk))} [top {100 * M.gain(p, c1, yy, kk)[2]:+.4f}]")


def table(t: Target) -> None:
    """The fitted table as it stands after 2024 (all seasons' flagged rows), and each kind's mean miss."""
    kinds = ON[t.name]
    miss = t.team_miss(t.y)
    X = design(t.a["n"])
    beta, lam = pooled(X, miss, t.season, len(kinds), 2025)
    print(f"\n{t.name}: pooled table fit on 2009-2024 (penalties {lam}); any change {beta[0]:+.4f}")
    print("  kind: flagged team rows, flat mean miss (90%), pooled shift at games 1-2 / 3-4 / 5-8 (one change alone)")
    wk = np.r_[t.key, t.key] if t.name == "margin" else t.key
    for j, k in enumerate(kinds):
        on = t.a["n"][:, j] > 0
        mc = M.N.mean_ci(miss[on], wk[on]) if on.sum() else (0, 0, 0)
        base = beta[0] + beta[1 + j]
        st = [base + beta[1 + len(kinds) * (s + 1) + j] for s in range(3)]
        print(f"  {k}: {on.sum():,}; {mc[0]:+.4f} ({mc[1]:+.4f} to {mc[2]:+.4f}); " + " / ".join(f"{v:+.4f}" for v in st))
    if "qb" in kinds:
        on = t.a["n"][:, kinds.index("qb")] > 0
        forced = t.f["forced"].fill_null(False).to_numpy()
        for name, sel in (("forced", on & forced), ("not forced", on & ~forced)):
            mc = M.N.mean_ci(miss[sel], wk[sel])
            print(f"  qb {name}: {sel.sum():,}; mean miss {mc[0]:+.4f} ({mc[1]:+.4f} to {mc[2]:+.4f})")


def planted(t: Target) -> None:
    """A known effect added to the wr-flagged rows' outcome: how far the pooled shift on them moves."""
    add = PLANT[t.name]
    j = ON[t.name].index("wr")
    on = t.a["n"][:, j] > 0
    y2 = t.y.copy()
    if t.name == "margin":
        g = len(t.y)
        y2 = t.y + add * (on[:g].astype(float) - on[g:].astype(float))
    else:
        y2 = t.y + add * on
    test = np.isin(t.season, list(M.TEST))
    _, s0 = t.forecasts(t.a, t.y, M.TEST)
    _, s1 = t.forecasts(t.a, y2, M.TEST)
    move = (s1["P"] - s0["P"])[on & test].mean()
    null = []
    for k in range(M.COPIES):
        a = t.shuffled(2000 + k)
        sel = (a["n"][:, j] > 0) & test
        _, z0 = t.forecasts(a, t.y, M.TEST)
        _, z1 = t.forecasts(a, y2, M.TEST)
        null.append((z1["P"] - z0["P"])[sel].mean())
    print(f"  planted {add} on wr rows ({t.name}): pooled shift on them moves {move:+.4f} ({move / add:.0%} of it); with the flags shuffled (nothing there to find) {np.mean(null):+.4f} ({np.mean(null) / add:.0%})")


def saturday(flags: pl.DataFrame) -> None:
    """[added after the result] The margin table without what only kickoff tells: a change of starter
    in its first game counts only when the old starter was Out, Doubtful or off the roster."""
    hidden = (c("n_qb") == 1) & ~c("forced").fill_null(False)
    t = Target("margin", flags.with_columns(n_qb=pl.when(hidden).then(None).otherwise(c("n_qb"))))
    print(f"\n[added after] margin with Saturday-known flags only ({int(flags.select(hidden.sum()).item())} unannounced first games dropped)")
    for label, years in (("test 2016-2024", M.TEST), ("earlier 2011-2015", M.EARLIER)):
        fc, _ = t.forecasts(t.a, t.y, years)
        m = np.isin(t.gseason, list(years))
        copies = []
        for k in range(M.COPIES):
            cf, _ = t.forecasts(t.shuffled(1000 + k), t.y, years)
            copies.append(1 - ((cf["C1"][m] - t.y[m]) ** 2).sum() / ((cf["C2"][m] - t.y[m]) ** 2).sum())
        g = M.gain(fc["C1"][m], fc["C2"][m], t.y[m], t.key[m])
        print(f"  {label}: C1 over C2 {M.fmt(g)}; copies' best {100 * max(copies):+.2f}%")


def main() -> None:
    flags = M.flags()
    print("team-games 2009-2024:", flags.height)
    print("flagged (change at most 8 games old):", {k: int(flags[f"n_{k}"].is_between(1, 8).sum()) for k in KINDS})
    targets = [Target(n, flags) for n in ON]
    for t in targets:
        run(t)
    for t in targets:
        table(t)
    print("\nPlanted-effect check")
    for t in targets:
        if t.name in PLANT:
            planted(t)
    saturday(flags)
    pl.DataFrame(ROWS).write_csv(M.HERE / "n21_i411_seasons.csv")


if __name__ == "__main__":
    main()
