# ruff: noqa: E501
"""H396: held long and thrown short is partly the quarterback's. Rules: RULES.md.
`python h396.py plant` runs only the planted checks (no real link is computed); it writes h396_plant.txt."""

from __future__ import annotations

import numpy as np
from common import (  # fmt: skip
    COPIES,
    SEED,
    Out,
    c,
    coaches,
    corr,
    long_throws,
    pl,
    plays,
    throws,
)

MIN_LONG = 30


def pairs(f: pl.DataFrame, wider: bool) -> pl.DataFrame:
    """One row a mover (or a QB in a new offense): his habit before and in the new season."""
    cal = coaches().with_columns(c("season").cast(pl.Int32)).select("team", "season", "caller")
    cell = f.group_by(q="passer", team="posteam", season="season").agg(
        n=pl.len(), s=c("short_oe").sum()
    )
    cell = cell.join(cal, on=["team", "season"], how="left")
    main = cell.sort(["q", "season", "n", "team"], descending=[False, False, True, False])
    main = main.group_by("q", "season", maintain_order=True).agg(
        team=c("team").first(), caller=c("caller").first()
    )
    qual = cell.group_by("q", "season").agg(total=c("n").sum()).filter(c("total") >= MIN_LONG)
    rows = []
    for q, season in qual.sort("q", "season").select("q", "season").iter_rows():
        earlier = qual.filter((c("q") == q) & (c("season") < season))
        if earlier.height == 0:
            continue
        last = earlier["season"].max()
        now = main.filter((c("q") == q) & (c("season") == season)).row(0, named=True)
        prev = main.filter((c("q") == q) & (c("season") == last)).row(0, named=True)
        new_team = now["team"] != prev["team"]
        new = new_team or (wider and now["caller"] != prev["caller"])
        if not new:
            continue
        mine = cell.filter(c("q") == q)
        after = mine.filter((c("season") == season) & (c("team") == now["team"]))
        old = mine.filter(c("season").is_between(season - 3, season - 1))
        old = old.filter(
            (c("team") != now["team"]) | ((c("caller") != now["caller"]) if wider else False)
        )
        if old["n"].sum() < MIN_LONG or after["n"].sum() < MIN_LONG:
            continue
        rows.append(
            (
                q,
                season,
                now["team"],
                old["s"].sum() / old["n"].sum(),
                after["s"].sum() / after["n"].sum(),
            )
        )
    return pl.DataFrame(rows, schema=["q", "season", "team", "before", "after"], orient="row")


def z(v):
    return (v - v.mean()) / v.std()


def rule(a: np.ndarray, b: np.ndarray, draws: list, g) -> bool:
    r = corr(a, b)
    lo = np.quantile([corr(a[i], b[i]) for i in draws], 0.05)
    return lo > 0 and all(r > corr(a, g.permutation(b)) for _ in range(COPIES))


def plant_link(p: pl.DataFrame, r: float, runs: int, g) -> float:
    a, b = p["before"].to_numpy(), p["after"].to_numpy()
    _, inv = np.unique(p["q"].to_numpy(), return_inverse=True)
    rows = [np.flatnonzero(inv == i) for i in range(inv.max() + 1)]
    held = 0
    for _ in range(runs):
        fake = b.mean() + b.std() * (r * z(a) + np.sqrt(1 - r**2) * z(g.permutation(b)))
        draws = [
            np.concatenate([rows[i] for i in g.integers(0, len(rows), len(rows))])
            for _ in range(1000)
        ]
        held += rule(a, fake, draws, g)
    return held / runs


def plant(p: pl.DataFrame, label: str, out: Out) -> float:
    out(
        f"\n== {label}: {p.height} QB-seasons, {p['q'].n_unique()} quarterbacks; planted link -> how often the rule passes"
    )
    at = None
    for r in (0.0, 0.15, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50):
        g = np.random.default_rng(SEED + 396 + int(1000 * r) + (7 if "wider" in label else 0))
        share = plant_link(p, r, 500, g)
        out(f"  {r:+.2f}: {100 * share:.0f}% of 500")
        if r == 0.15:
            at = share
    return at


# ---------------------------------------------------------------- the forecast
def forecast_frame(d: pl.DataFrame, f: pl.DataFrame) -> pl.DataFrame:
    """QB-season pairs (200+ dropbacks both years): next season's points a dropback, this one's, the habit."""
    db = d.filter((c("qb_dropback") == 1) & c("passer").is_not_null() & c("epa").is_not_null())
    db = db.with_columns(v=c("epa") - c("epa").mean().over("season"))
    r = (
        db.group_by(q="passer", season="season")
        .agg(n=pl.len(), v=c("v").mean())
        .filter(c("n") >= 200)
    )
    h = (
        f.group_by(q="passer", season="season")
        .agg(nl=pl.len(), habit=c("short_oe").mean())
        .filter(c("nl") >= MIN_LONG)
    )
    prior = r.join(h, on=["q", "season"]).with_columns(
        prior=c("v") * c("n") / (c("n") + 200), season=c("season") + 1
    )
    x = r.select("q", "season", y="v").join(
        prior.select("q", "season", "prior", "habit"), on=["q", "season"]
    )
    return x.sort("season", "q")


def walk(y, X, season) -> np.ndarray:
    """Squared error of each 2019-2024 row from a least-squares fit on earlier target seasons."""
    err = np.full(len(y), np.nan)
    for s in range(2019, 2025):
        tr, te = season < s, season == s
        b = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
        err[te] = (X[te] @ b - y[te]) ** 2
    return err[~np.isnan(err)]


def gain_rule(y, base, add, season, rows, g, draws: int = 1000) -> tuple[bool, float]:
    """Does adding `add` cut the walk-forward error: interval above 0 and all 19 copies beaten."""
    e0 = walk(y, base, season)
    e1 = walk(y, np.column_stack([base, add]), season)
    gain = 1 - e1.sum() / e0.sum()
    boot = []
    for _ in range(draws):
        i = np.concatenate([rows[j] for j in g.integers(0, len(rows), len(rows))])
        boot.append(1 - e1[i].sum() / e0[i].sum())
    if np.quantile(boot, 0.05) <= 0:
        return False, gain
    for _ in range(COPIES):
        shuffled = add.copy()
        for s in np.unique(season):
            j = np.flatnonzero(season == s)
            shuffled[j] = add[g.permutation(j)]
        if 1 - walk(y, np.column_stack([base, shuffled]), season).sum() / e0.sum() >= gain:
            return False, gain
    return True, gain


def scored_rows(q: np.ndarray, season: np.ndarray) -> list:
    _, inv = np.unique(q[season >= 2019], return_inverse=True)
    return [np.flatnonzero(inv == i) for i in range(inv.max() + 1)]


def plant_gain(y, base, extra, season, q, size: float, runs: int, g) -> tuple[float, float]:
    """Plants `size` of the error in the columns of `extra` (their sum) on shuffled leftovers."""
    fit = base @ np.linalg.lstsq(base, y, rcond=None)[0]
    res = y - fit
    s = ((extra - extra.mean(0)) / extra.std(0)).sum(1)
    s = s - base @ np.linalg.lstsq(base, s, rcond=None)[0]
    b = np.sqrt(size / (1 - size)) * res.std() / s.std()
    rows = scored_rows(q, season)
    held, gains = 0, []
    for _ in range(runs):
        noise = res.copy()
        for t in np.unique(season):
            j = np.flatnonzero(season == t)
            noise[j] = res[g.permutation(j)] - res[j].mean()
        ok, gain = gain_rule(fit + noise + b * s, base, extra, season, rows, g)
        held += ok
        gains.append(gain)
    return held / runs, float(np.mean(gains))


def main() -> None:
    d = plays()
    t = throws(d)
    f = long_throws(t, np.random.default_rng(SEED + 396))
    out = Out("h396_plant")
    cut = t.filter(c("long")).group_by("season").agg(sec=c("time_to_throw").min()).sort("season")
    out("long from (seconds), by season: " + " ".join(f"{s}:{v:.2f}" for s, v in cut.iter_rows()))
    out(
        f"throws {t.height}; long {f.height}, {100 * f.height / t.height:.1f}%; of long throws, short {100 * (f['air_yards'] < 5).mean():.1f}%, deep {100 * (f['air_yards'] >= 15).mean():.1f}%"
    )
    at = plant(pairs(f, False), "movers to a new team", out)
    if at < 0.6:
        out(
            f"movers find the planted +0.15 {100 * at:.0f}% of the time: under 60%, the wider sample is checked"
        )
        at2 = plant(pairs(f, True), "wider: new team or new play caller", out)
        out(f"wider sample finds the planted +0.15 {100 * at2:.0f}% of the time")

    x = forecast_frame(d, f)
    y, season, q = x["y"].to_numpy(), x["season"].to_numpy(), x["q"].to_numpy()
    base = np.column_stack([np.ones(len(y)), x["prior"].to_numpy()])
    out(
        f"\n== forecast: {x.height} QB-season pairs, {int((season >= 2019).sum())} scored (2019-2024); planted less squared error -> how often the rule passes"
    )
    for size in (0.0, 0.01, 0.02, 0.04, 0.08):
        g = np.random.default_rng(SEED + 396 + int(1000 * size))
        share, mean = plant_gain(y, base, x.select("habit").to_numpy(), season, q, size, 300, g)
        out(
            f"  {100 * size:.0f}%: passes {100 * share:.0f}% of 300 (mean gain measured {100 * mean:+.2f}%)"
        )
    out.save()


if __name__ == "__main__":
    main()
