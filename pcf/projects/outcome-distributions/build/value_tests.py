"""H287, I1061, I1078 and the salary model on real salaries 2014-2021 (bets: BUILD_BETS.md).

uv run python projects/outcome-distributions/build/value_tests.py power
uv run python projects/outcome-distributions/build/value_tests.py real
"""

from __future__ import annotations

import sys

import common as C
import numpy as np
import polars as pl
import salary_data as S

from pcf.composites.outcome_distributions.ranges import LEVELS, fit_q

c = pl.col
COPIES = 19
CURVE = {
    "QB": (8000, 5000, 10),
    "RB": (9000, 4000, 12),
    "WR": (9000, 3500, 18),
    "TE": (7000, 3000, 8),
}


def say(text: str) -> None:
    print(text, flush=True)
    C.SHOWN.append(text)


def boot(stat, groups: np.ndarray, reps: int = 2000) -> tuple[float, float]:
    """90% interval of stat(row indices), resampling whole groups."""
    rng = np.random.default_rng(0)
    ids = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    got = [
        stat(np.concatenate([ids[i] for i in rng.integers(len(ids), size=len(ids))]))
        for _ in range(reps)
    ]
    return tuple(np.quantile(got, [0.05, 0.95]))


# ------------------------------------------------------------------ quarterbacks
def qbs(d: pl.DataFrame, players: pl.DataFrame) -> pl.DataFrame:
    """One row per team-week's dearest quarterback who played and had at least 3 earlier games
    this season: the flag, its parts and what his salary implied."""
    allowed = players.group_by("season", "week", "opponent").agg(yards=c("passing_yards").sum())
    allowed = allowed.sort("opponent", "season", "week").with_columns(
        to_date=(c("yards").cum_sum().shift(1) / (c("yards").cum_count() - 1)).over(
            "opponent", "season"
        )
    )
    allowed = allowed.with_columns(
        place=c("to_date").rank("ordinal", descending=True).over("season", "week")
    )
    q = d.filter((c("position") == "QB") & c("played")).sort("gid", "season", "week")
    over = ["gid", "season"]
    q = q.with_columns(
        games=(c("points").cum_count().over(over) - 1),
        season_avg=(c("points").cum_sum().shift(1) / (c("points").cum_count() - 1)).over(over),
        last3=c("points").shift(1).rolling_mean(3).over(over),
        before=c("salary").shift(3).over(over),
    )
    q = q.join(
        allowed.select("season", "week", "opponent", "place"),
        left_on=["season", "week", "opp"],
        right_on=["season", "week", "opponent"],
        how="left",
    )
    q = q.sort("salary", "gid", descending=[True, False]).unique(["week_id", "team"], keep="first")
    q = q.filter(c("games") >= 3).sort("week_id", "gid")
    q = q.with_columns(
        hot=((c("last3") - c("season_avg")) >= 4).fill_null(False),
        soft=(c("place") <= 7).fill_null(False),
        lag=((c("salary") - c("before")) <= 1000).fill_null(False),
    )
    q = q.with_columns(flag=c("hot") & c("soft") & c("lag"))
    return q.with_columns(resid=pl.Series(walk_resid(q, ["ksal"])))


def walk_resid(q: pl.DataFrame, cols: list[str]) -> np.ndarray:
    """Points minus a fit on `cols` from earlier weeks' rows (NaN until 100 of them)."""
    x = np.column_stack([np.ones(q.height)] + [q[n].to_numpy().astype(float) for n in cols])
    y, week = q["points"].to_numpy().astype(float), q["week_id"].to_numpy()
    out = np.full(q.height, np.nan)
    for step in np.unique(week):
        past, now = week < step, week == step
        if past.sum() >= 100:
            out[now] = y[now] - x[now] @ np.linalg.lstsq(x[past], y[past], rcond=None)[0]
    return out


def flag_gap(q: pl.DataFrame, flag: np.ndarray, resid: np.ndarray) -> tuple:
    """Mean residual of flagged QB-weeks minus the others', with its interval over weeks."""
    ok = ~np.isnan(resid)
    r, f, w = resid[ok], flag[ok], q["week_id"].to_numpy()[ok]

    def stat(i):
        return r[i][f[i]].mean() - r[i][~f[i]].mean() if f[i].any() else 0.0

    lo, hi = boot(stat, w)
    return stat(np.arange(len(r))), lo, hi, int(f.sum()), int((~f).sum())


def shuffled(values: np.ndarray, week: np.ndarray, seed: int) -> np.ndarray:
    """`values` moved among the rows of its own week."""
    rng = np.random.default_rng(seed)
    order = np.lexsort((rng.random(len(values)), week))
    slots = np.argsort(week, kind="stable")
    out = values.copy()
    out[slots] = values[order]
    return out


def range_loss(q: pl.DataFrame, y: np.ndarray, part: np.ndarray | None) -> np.ndarray:
    """Range score of q10/q50/q90 lines of points on salary (and `part`), each season from earlier
    seasons; NaN for 2014."""
    x = np.column_stack(
        [np.ones(q.height), q["ksal"].to_numpy()] + ([] if part is None else [part.astype(float)])
    )
    season = q["season"].to_numpy()
    out = np.full(q.height, np.nan)
    for s in np.unique(season)[1:]:
        past, now = season < s, season == s
        loss = 0
        for tau in LEVELS:
            beta = fit_q(x[past], y[past], np.ones(past.sum()), tau, iters=200)
            r = y[now] - x[now] @ beta
            loss = loss + np.maximum(tau * r, (tau - 1) * r)
        out[now] = loss / 3
    return out


def part_gain(q: pl.DataFrame, y: np.ndarray, part: np.ndarray, base: np.ndarray) -> tuple:
    add = range_loss(q, y, part)
    ok = ~np.isnan(base)
    d, b, w = base[ok] - add[ok], base[ok], q["week_id"].to_numpy()[ok]

    def stat(i):
        return 100 * d[i].sum() / b[i].sum()

    lo, hi = boot(stat, w, 1000)
    return stat(np.arange(len(d))), lo, hi


# ------------------------------------------------------------------ FanDuel
def band(q: pl.DataFrame) -> np.ndarray:
    return (
        q.select(pl.struct("week_id", "position", (c("salary") // 500)).rank("dense"))
        .to_series()
        .to_numpy()
    )


def gap(q: pl.DataFrame) -> np.ndarray:
    """FanDuel's price beyond what DraftKings' says, in DraftKings dollars, per position."""
    out = np.zeros(q.height)
    for pos in C.POSITIONS:
        at = q["position"].to_numpy() == pos
        dk, fd = q["salary"].to_numpy()[at], q["fd"].to_numpy()[at]
        slope, inter = np.polyfit(dk, fd, 1)
        out[at] = (fd - inter) / slope - dk
    return out


def sq_gain(
    q: pl.DataFrame, base_cols: list[str], add_cols: list[str], y: np.ndarray, seasons
) -> tuple:
    g = q.with_columns(points=pl.Series(y))
    a, b = S.walk_ols(g, base_cols), S.walk_ols(g, add_cols)
    ok = np.isin(g["season"].to_numpy(), list(seasons)) & ~np.isnan(a) & ~np.isnan(b)
    ea, eb, who = (y[ok] - a[ok]) ** 2, (y[ok] - b[ok]) ** 2, g["gid"].to_numpy()[ok]

    def stat(i):
        return 100 * (ea[i].sum() - eb[i].sum()) / ea[i].sum()

    lo, hi = boot(stat, who, 500)
    return stat(np.arange(len(ea))), lo, hi, int(ok.sum())


def gap_coefficient(q: pl.DataFrame, y: np.ndarray, g: np.ndarray) -> float:
    """Points per $500 of the gap beside the base inputs, all seasons, by position, averaged by
    rows."""
    out, n = 0.0, 0
    for pos in C.POSITIONS:
        at = (q["position"].to_numpy() == pos) & q["team_total"].is_not_null().to_numpy()
        x = np.column_stack(
            [np.ones(at.sum())] + [q[k].fill_null(0).to_numpy()[at] for k in BASE] + [g[at] / 500]
        )
        out += np.linalg.lstsq(x, y[at], rcond=None)[0][-1] * at.sum()
        n += at.sum()
    return out / n


BASE = ["ksal", "last8", "new", "team_total"]


def fd_rows(d: pl.DataFrame) -> pl.DataFrame:
    return (
        d.filter(c("played") & (c("fd") > 0))
        .with_columns(kfd=c("fd") / 1000)
        .sort("week_id", "gid")
    )


def moved_fd(q: pl.DataFrame, seed: int) -> np.ndarray:
    return shuffled(q["kfd"].to_numpy(), band(q), seed)


# ------------------------------------------------------------------ salary model
def salary_frame(d: pl.DataFrame) -> pl.DataFrame:
    """Listed rows (played or not: a price is set before the game)."""
    d = d.sort("gid", "season", "week").with_columns(
        earlier=(c("gid").cum_count().over("gid") - 1).clip(0, 32).cast(pl.Float64)
    )
    d = d.with_columns(
        lrank=c("last8").rank("ordinal", descending=True).over("week_id", "position"),
        erank=c("ecr_rank").rank("ordinal").over("week_id", "position"),
    )
    return d.with_columns(
        llast=c("lrank").log().fill_null(5.0),
        lecr=c("erank").cast(pl.Float64).log().fill_null(0.0),
        eexp=(-c("erank").cast(pl.Float64) / 12).exp().fill_null(0.0),
        no_ecr=c("erank").is_null().cast(pl.Float64),
        last8=c("last8").fill_null(0.0),
        team_total=c("team_total").fill_null(23.0),
        spread=c("spread").fill_null(0.0),
    ).sort("week_id", "gid")


FEATURES = ["last8", "new", "llast", "earlier", "team_total", "spread", "lecr", "eexp", "no_ecr"]


def salary_model(d: pl.DataFrame) -> None:
    from sklearn.linear_model import LassoCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    s = salary_frame(d)
    pred = np.full(s.height, np.nan)
    for pos in C.POSITIONS:
        at = s["position"].to_numpy() == pos
        train = at & (s["season"].to_numpy() <= 2020)
        x = s.select(FEATURES).to_numpy().astype(float)
        m = make_pipeline(StandardScaler(), LassoCV(cv=5, max_iter=20000))
        m.fit(x[train], s["salary"].to_numpy()[train])
        test = at & (s["season"].to_numpy() == 2021)
        pred[test] = m.predict(x[test])
    price = pl.lit(None, dtype=pl.Float64)
    for p, (top, floor, k) in CURVE.items():
        price = (
            pl.when(c("position") == p)
            .then(floor + (top - floor) * (-(c("erank").cast(pl.Float64) - 1) / k).exp())
            .otherwise(price)
        )
    got = s.with_columns(model=pl.Series(pred), curve=price).filter(
        (c("season") == 2021) & c("erank").is_not_null() & c("model").is_not_nan()
    )
    y = got["salary"].to_numpy()
    a, b = (np.abs(got[n].to_numpy() - y) for n in ("curve", "model"))
    w = got["week_id"].to_numpy()

    def stat(i):
        return 100 * (a[i].sum() - b[i].sum()) / a[i].sum()

    lo, hi = boot(stat, w)
    say(
        f"salary model, 2021, {got.height} listed players with an ECR rank: mean miss curve "
        f"${a.mean():.0f}, lasso ${b.mean():.0f}; lasso misses by {stat(np.arange(len(a))):.1f}% less "
        f"({lo:.1f} to {hi:.1f})"
    )
    say(
        "  by position: "
        + ", ".join(
            f"{p} ${a[got['position'].to_numpy() == p].mean():.0f} vs "
            f"${b[got['position'].to_numpy() == p].mean():.0f}"
            for p in C.POSITIONS
        )
    )


# ------------------------------------------------------------------ runs
def power(d, players) -> None:
    q = qbs(d, players)
    say(
        f"H287: {q.height} QB-weeks, {int(q['flag'].sum())} flagged; parts hot "
        f"{int(q['hot'].sum())}, soft {int(q['soft'].sum())}, lag {int(q['lag'].sum())}"
    )
    flag, resid = q["flag"].to_numpy(), q["resid"].to_numpy()
    week = q["week_id"].to_numpy()
    for plant in (0.0, 1.0, 2.0, 3.0):
        got = []
        for seed in range(100):
            f = shuffled(flag, week, seed)
            got.append(flag_gap(q, f, resid + plant * f)[:3])
        x = np.array(got)
        say(
            f"  planted +{plant} on shuffled flags: mean gap {x[:, 0].mean():+.2f}, interval above "
            f"zero in {100 * (x[:, 1] > 0).mean():.0f}% of 100 worlds"
        )
    say("I1061: a part planted +3 points, shuffled within week")
    pts = q["points"].to_numpy()
    base_world = shuffled(pts, week, 3)
    for name in ("hot", "soft", "lag"):
        part = q[name].to_numpy()
        for plant in (0.0, 1.5, 3.0):
            y = base_world + plant * part
            g, lo, hi = part_gain(q, y, part, range_loss(q, y, None))
            say(f"  {name} planted +{plant}: gain {g:+.2f}% ({lo:+.2f} to {hi:+.2f})")
    f = fd_rows(d)
    say(f"I1078: {f.height} rows")
    fake = f.with_columns(kfd=pl.Series(moved_fd(f, 1))).with_columns(fd=c("kfd") * 1000)
    g = gap(fake)
    y = f["points"].to_numpy().astype(float)
    say(
        f"  nothing planted (FanDuel swapped): {gap_coefficient(fake, y, g):+.3f} points per $500; "
        "gain {:+.2f}% ({:+.2f} to {:+.2f})".format(
            *sq_gain(fake, BASE, [*BASE, "kfd"], y, range(2016, 2022))[:3]
        )
    )
    planted = y + 0.4 * g / 500
    say(
        f"  planted +0.4 per $500: {gap_coefficient(fake, planted, g):+.3f} points per $500; gain "
        "{:+.2f}% ({:+.2f} to {:+.2f})".format(
            *sq_gain(fake, BASE, [*BASE, "kfd"], planted, range(2016, 2022))[:3]
        )
    )


def real(d, players) -> None:
    q = qbs(d, players)
    flag, resid = q["flag"].to_numpy(), q["resid"].to_numpy()
    week = q["week_id"].to_numpy()
    g, lo, hi, n, m = flag_gap(q, flag, resid)
    say(
        f"H287: flagged QB-weeks {n}, others {m}: {g:+.2f} points against what salary implies "
        f"({lo:+.2f} to {hi:+.2f}); flagged mean {np.nanmean(resid[flag]):+.2f}"
    )
    say(
        "  by season: "
        + ", ".join(
            f"{s} {np.nanmean(resid[flag & (q['season'].to_numpy() == s)]):+.1f} (n "
            f"{int((flag & (q['season'].to_numpy() == s)).sum())})"
            for s in np.unique(q["season"].to_numpy())
        )
    )
    null = [flag_gap(q, shuffled(flag, week, s), resid)[0] for s in range(1, COPIES + 1)]
    say(f"  above {sum(g > v for v in null)}/{COPIES} shuffled flags (largest {max(null):+.2f})")
    lasso = C.frame().select("gsis_id", "game_id", "lasso")
    mine = q.join(lasso, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    mine = mine.filter(c("lasso").is_not_null())
    mine = mine.with_columns(resid=pl.Series(walk_resid(mine, ["ksal", "lasso"])))
    g, lo, hi, n, m = flag_gap(mine, mine["flag"].to_numpy(), mine["resid"].to_numpy())
    say(f"  beside our projection, 2020-21: {g:+.2f} ({lo:+.2f} to {hi:+.2f}), flagged {n}")

    say("I1061: each part added to salary alone, range score of QB points, 2015-2021")
    pts = q["points"].to_numpy()
    base = range_loss(q, pts, None)
    for name in ("hot", "soft", "lag"):
        part = q[name].to_numpy()
        g, lo, hi = part_gain(q, pts, part, base)
        null = []
        for s in range(1, COPIES + 1):
            x = range_loss(q, pts, shuffled(part, week, s))
            null.append(100 * np.nansum(base - x) / np.nansum(base))
        say(
            f"  {name}: {g:+.2f}% ({lo:+.2f} to {hi:+.2f}), above {sum(g > v for v in null)}/"
            f"{COPIES} shuffled (largest {max(null):+.2f}%)"
        )

    f = fd_rows(d)
    y = f["points"].to_numpy().astype(float)
    cols = [*BASE, "kfd"]
    g, lo, hi, n = sq_gain(f, BASE, cols, y, range(2016, 2022))
    null = [
        sq_gain(f.with_columns(kfd=pl.Series(moved_fd(f, s))), BASE, cols, y, range(2016, 2022))[0]
        for s in range(1, COPIES + 1)
    ]
    say(
        f"I1078: FanDuel added, squared error 2016-2021: {g:+.2f}% ({lo:+.2f} to {hi:+.2f}), rows "
        f"{n}, above {sum(g > v for v in null)}/{COPIES} swaps (largest {max(null):+.2f}%)"
    )
    say(
        "  by season: "
        + ", ".join(f"{s} {sq_gain(f, BASE, cols, y, [s])[0]:+.2f}%" for s in range(2016, 2022))
    )
    ours = f.join(lasso, on=["gsis_id", "game_id"], how="inner", maintain_order="left").filter(
        c("lasso").is_not_null()
    )
    y = ours["points"].to_numpy().astype(float)
    g, lo, hi, n = sq_gain(ours, [*BASE, "lasso"], [*cols, "lasso"], y, [2020, 2021])
    say(f"  beside our projection 2020-21: {g:+.2f}% ({lo:+.2f} to {hi:+.2f}), rows {n}")

    salary_model(d)


if __name__ == "__main__":
    what = sys.argv[1]
    data, nfl = S.table()
    (power if what == "power" else real)(data, nfl)
    (C.OUT / f"value_{what}.txt").write_text("\n".join(C.SHOWN) + "\n", encoding="utf8")
