"""Environment's build steps (the brief's plan; decision 0057): the totals ladder, the play-mix
ladder, ranges, the forecast against the observed weather, and the ideas (I194, I195, I210,
I56, H128). Each returns numbers for the report; `run.py` writes it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import numpy as np
import polars as pl

from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L

c = pl.col
TEST = tuple(range(2016, 2025))
EARLIER = tuple(range(2008, 2016))
FORECAST = (2022, 2023, 2024)
COPIES = 19
WEATHER_COLS = (
    "wind",
    "cold",
    "precip",
    "wx_temp",
    "obs_wind",
    "obs_temp",
    "obs_precip",
    "turf",
    "altitude",
    "primetime",
    "home_short",
    "away_short",
    "home_long",
    "away_long",
    "short_rest",
    "long_rest",
    "wx_source",
)
GAME_BANDS = tuple(k for k in D.GAME_X if k != "wind") + L.BAND_X
TEAM_BANDS = tuple(k for k in D.TEAM_X if k != "wind") + L.BAND_X


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}

    def __call__(self, *text: str) -> None:
        for t in text:
            self.lines.append(t)
            print(t, flush=True)

    def metric(self, name: str, value: float) -> None:
        if value is not None and np.isfinite(value):
            self.metrics[name] = float(value)


@dataclass
class Rung:
    name: str
    walk: pl.DataFrame
    vs: str
    gain: L.Gain
    bad: L.Gain | None = None
    copies: list[float] = field(default_factory=list)
    seasons: dict[int, float] = field(default_factory=dict)
    kept: bool = False


def fixed(x: pl.DataFrame, col: str, test: Sequence[int], y: str) -> pl.DataFrame:
    """A rung that is one column (the close, the implied points)."""
    keys = [k for k in ("game_id", "team") if k in x.columns]
    return x.filter(c("season").is_in(list(test))).select(
        *keys, "season", "week", y=c(y), mean=c(col), sd=pl.lit(float("nan"))
    )


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


# ---------------------------------------------------------------- shuffled copies
def game_copies(g: pl.DataFrame, seed: int, n: int = COPIES) -> list[pl.DataFrame]:
    cols = [k for k in WEATHER_COLS if k in g.columns]
    return [L.shuffle_conditions(g, cols, seed + 7000 + i) for i in range(n)]


def team_copy(t: pl.DataFrame, gcopy: pl.DataFrame) -> pl.DataFrame:
    """A team-game frame carrying a shuffled game's conditions, with its side's shuffled rest."""
    w = gcopy.select(
        "game_id",
        "home_team",
        "wind",
        "cold",
        "precip",
        "turf",
        "altitude",
        "primetime",
        "home_short",
        "away_short",
        "home_long",
        "away_long",
    )
    drop = [
        "wind",
        "cold",
        "precip",
        "turf",
        "altitude",
        "primetime",
        "short_rest",
        "long_rest",
        "opp_short_rest",
        "opp_long_rest",
    ]
    j = t.drop(drop).join(w, on="game_id", how="left")
    home = c("team") == c("home_team")
    return j.with_columns(
        short_rest=pl.when(home).then(c("home_short")).otherwise(c("away_short")),
        long_rest=pl.when(home).then(c("home_long")).otherwise(c("away_long")),
        opp_short_rest=pl.when(home).then(c("away_short")).otherwise(c("home_short")),
        opp_long_rest=pl.when(home).then(c("away_long")).otherwise(c("home_long")),
    ).drop("home_team", "home_short", "away_short", "home_long", "away_long")


# ---------------------------------------------------------------- the totals ladder
def totals_rows(g: pl.DataFrame) -> pl.DataFrame:
    x = g.filter(c("has_weather") & c("total").is_not_null() & c("close_total").is_not_null())
    return L.with_bands(x)


def ladder(
    x: pl.DataFrame,
    y: str,
    base: Callable[[Sequence[int]], pl.DataFrame],
    lin_cols: Sequence[str],
    band_cols: Sequence[str],
    test: Sequence[int],
    offset: str | None,
    bad_ids: pl.Series,
    copies: Sequence[pl.DataFrame],
    seed: int,
    tax_cols: Sequence[str] = (),
) -> dict[str, Rung]:
    """Baseline → linear tax → wind's shape → trees, each against the rung below (the trees
    against the best linear rung), with the shuffled copies on the linear rung."""
    r0 = base(test)
    lin = L.walk(x, y, lin_cols, test, offset=offset, tax_cols=tax_cols)
    out = {"baseline": Rung("baseline", r0, "", L.Gain(0, 0, 0, r0.height), kept=True)}
    g1 = L.gain(lin, r0, seed=seed)
    cp = []
    for k, xc in enumerate(copies):
        w = L.walk(xc, y, lin_cols, test, offset=offset)
        cp.append(L.gain(w, r0, seed=seed, draws=10).share)
        _ = k
    r1 = Rung(
        "linear", lin, "baseline", g1, L.gain(lin, r0, bad_ids, seed), cp, L.by_season(lin, r0)
    )
    r1.kept = g1.clear() and (not cp or g1.share > max(cp))
    out["linear"] = r1
    band_tax = [k for k in band_cols if k in tax_cols or k in L.BAND_X] if tax_cols else ()
    bands = L.walk(x, y, band_cols, test, offset=offset, tax_cols=band_tax)
    gb = L.gain(bands, lin, seed=seed)
    out["bands"] = Rung(
        "bands",
        bands,
        "linear",
        gb,
        L.gain(bands, lin, bad_ids, seed),
        seasons=L.by_season(bands, lin),
        kept=r1.kept and gb.clear(),
    )
    best = out["bands"] if out["bands"].kept else (r1 if r1.kept else out["baseline"])
    trees = L.walk(x, y, lin_cols, test, offset=offset, kind="trees", seed=seed)
    gt = L.gain(trees, best.walk, seed=seed)
    out["trees"] = Rung(
        "trees",
        trees,
        best.name,
        gt,
        L.gain(trees, best.walk, bad_ids, seed),
        seasons=L.by_season(trees, best.walk),
        kept=gt.clear(),
    )
    return out


def shipped(rungs: dict[str, Rung]) -> str:
    if rungs["trees"].kept:
        return "trees"
    if rungs["bands"].kept:
        return "bands"
    return "linear" if rungs["linear"].kept else "baseline"


def say_ladder(out: Report, title: str, rungs: dict[str, Rung], tag: str) -> None:
    out(f"\n== {title}")
    for name in ("linear", "bands", "trees"):
        r = rungs[name]
        extra = f"; copies' best {pct(max(r.copies))}" if r.copies else ""
        out(
            f"  {name} against {r.vs}: all {r.gain.fmt()}; bad weather {r.bad.fmt() if r.bad else '-'}"
            f"{extra}; kept: {r.kept}"
        )
        out("    by season: " + ", ".join(f"{s} {pct(v)}" for s, v in r.seasons.items()))
        out.metric(f"{tag}_{name}_gain", r.gain.share)
        out.metric(f"{tag}_{name}_lo", r.gain.lo)
        if r.bad:
            out.metric(f"{tag}_{name}_bad_gain", r.bad.share)
    out(f"  ships: {shipped(rungs)}")


# ---------------------------------------------------------------- the forecast's error
def error_draws(g: pl.DataFrame) -> np.ndarray:
    """The forecast's miss (forecast less observed) for wind, temperature and precipitation, on
    the outdoor games that have both (2022-2024)."""
    m = g.filter((c("wx_source") == "forecast") & c("obs_wind").is_not_null())
    return np.column_stack(
        [
            (m["wx_wind"] - m["obs_wind"]).to_numpy(),
            (m["wx_temp"] - m["obs_temp"]).to_numpy(),
            (m["wx_precip"] - m["obs_precip"]).to_numpy(),
        ]
    )


def with_error(err: np.ndarray, seed: int) -> Callable[[pl.DataFrame, int], pl.DataFrame]:
    """A transform for `walk`: adds a random forecast miss to outdoor stand-in rows (wind and
    precipitation floored at 0; cold recomputed), and the bands with them."""

    def f(te: pl.DataFrame, s: int) -> pl.DataFrame:
        rng = np.random.default_rng(seed + s)
        e = err[rng.integers(0, len(err), te.height)]
        out = ~te["dome"].to_numpy() & (te["wx_source"] == "observed_stand_in").to_numpy()
        wind = np.where(out, np.maximum(te["wind"].to_numpy() + e[:, 0], 0), te["wind"].to_numpy())
        temp = np.where(out, te["wx_temp"].to_numpy() + e[:, 1], te["wx_temp"].to_numpy())
        prec = np.where(
            out, np.maximum(te["precip"].to_numpy() + e[:, 2], 0), te["precip"].to_numpy()
        )
        cold = np.where(te["dome"].to_numpy(), 0.0, np.maximum(50 - temp, 0))
        te = te.with_columns(wind=pl.Series(wind), cold=pl.Series(cold), precip=pl.Series(prec))
        return L.with_bands(te)

    return f


def observed_conditions(g: pl.DataFrame) -> pl.DataFrame:
    """The same games with the observed weather in place of the forecast (rows without it
    dropped)."""
    x = D.with_conditions(g.filter(c("obs_ok")), "obs_")
    return L.with_bands(x)


# ---------------------------------------------------------------- the wind bet
def under_record(w: pl.DataFrame, line: str, edge: float = 1.5) -> dict:
    """Bets on the under where the forecast sits `edge`+ points under `line`: wins, losses and
    pushes, the win rate and a 90% (Wilson) interval."""
    b = w.filter(c("mean") <= c(line) - edge)
    wins = int((b["y"] < b[line]).sum())
    losses = int((b["y"] > b[line]).sum())
    n = wins + losses
    p = wins / n if n else float("nan")
    z = 1.645
    if n:
        mid = (p + z * z / (2 * n)) / (1 + z * z / n)
        half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    else:
        mid = half = float("nan")
    return {
        "bets": n,
        "wins": wins,
        "pushes": b.height - n,
        "rate": p,
        "lo": mid - half,
        "hi": mid + half,
    }


def leftover(
    x: pl.DataFrame, y: str, line: str, cols: Sequence[str]
) -> tuple[np.ndarray, np.ndarray]:
    """Coefficients and robust t of `y - line` on `cols`."""
    X = D.design(x, cols)
    r = (x[y] - x[line]).to_numpy()
    b = L.ols(X, r)
    V = L.robust_cov(X, r, b)
    return b, b / np.sqrt(np.diag(V))


# ---------------------------------------------------------------- one flag or a few terms beside a line
def terms_gain(
    x: pl.DataFrame,
    resid: str,
    cols: Sequence[str],
    test: Sequence[int],
    score: pl.Expr,
    seed: int,
    base_cols: Sequence[str] = (),
    copies: int = COPIES,
    shuffle: Sequence[str] = (),
) -> dict:
    """`resid` (an outcome less its line) on `base_cols` + `cols` against `base_cols` alone,
    walk-forward, scored on the `score` rows, with `copies` of `shuffle` permuted among rows."""
    ids = x.filter(score)["game_id"]
    b0 = L.walk(x, resid, list(base_cols), test)
    b1 = L.walk(x, resid, [*base_cols, *cols], test)
    g = L.gain(b1, b0, ids, seed)
    g_all = L.gain(b1, b0, None, seed)
    cp = []
    rng = np.random.default_rng(seed + 31)
    for _ in range(copies):
        perm = rng.permutation(x.height)
        xs = x.with_columns([x[k][perm].alias(k) for k in shuffle])
        cp.append(
            L.gain(L.walk(xs, resid, [*base_cols, *cols], test), b0, ids, seed, draws=10).share
        )
    return {
        "gain": g,
        "all": g_all,
        "copies_max": max(cp) if cp else float("nan"),
        "counts": g.clear() and (not cp or g.share > max(cp)),
        "seasons": L.by_season(b1, b0, ids),
    }


# ---------------------------------------------------------------- I195's flag
def cold_mix(g: pl.DataFrame) -> pl.DataFrame:
    """The cold mix (environment's exploration, H126's side): under 40°F outdoors, a home team
    whose stadium's late-season (Nov-Jan) mean is under 40°F, against a visitor whose home is a
    dome or whose late-season mean is 50°F or warmer. The climates come from earlier seasons."""
    late = g.filter(~c("dome") & c("month").is_in([11, 12, 1]) & c("wx_temp").is_not_null())
    homes = g.group_by("season", "home_team").agg(
        st=c("stadium_id").mode().first(), home_dome=c("dome").mean() > 0.5
    )
    rows = []
    for s in sorted(g["season"].unique().to_list()):
        clim = late.filter(c("season") < s).group_by("stadium_id").agg(t=c("wx_temp").mean())
        h = homes.filter(c("season") == s).join(
            clim, left_on="st", right_on="stadium_id", how="left"
        )
        rows.append(h.select("season", "home_team", "home_dome", late_t="t"))
    h = pl.concat(rows)
    gg = g.join(
        h.select("season", "home_team", h_late="late_t"), on=["season", "home_team"], how="left"
    ).join(
        h.select("season", away_team="home_team", away_dome="home_dome", a_late="late_t"),
        on=["season", "away_team"],
        how="left",
    )
    flag = (
        ~c("dome")
        & (c("wx_temp") < 40)
        & (c("h_late") < 40)
        & (c("away_dome") | (c("a_late") >= 50))
    )
    return gg.with_columns(cold_mix=flag.fill_null(False).cast(pl.Float64))
