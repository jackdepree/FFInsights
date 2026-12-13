"""Coach matchups: the two head coaches' cards from earlier seasons against the game (I751, the
plain twin), then the CEO's combination beside them (H225; decision 0097, call 7)."""

# ruff: noqa: E501
from __future__ import annotations

import numpy as np
import polars as pl

from pcf.validation.compare import block_interval

c = pl.col
FIT_LAST, FIRST = 2018, 2006
CARD = ("go_rate", "proe", "readability")
TWIN = ["aggr_home", "read_home", "aggr_away", "read_away"]
COPIES = 19


def games(p: pl.DataFrame, pr: pl.DataFrame, f4: pl.DataFrame) -> pl.DataFrame:
    """One row per regular-season game from 2006: the market, the result and the calls."""
    g = p.sort("game_id", "play_id").group_by("game_id", maintain_order=True).agg(
        c("season").first(), c("week").first(), c("home_team").first(), c("away_team").first(),
        c("home_coach").first(), c("away_coach").first(), c("home_score").first(),
        c("away_score").first(), c("spread_line").first(), c("total_line").first(),
        pwp=c("vegas_home_wp").drop_nulls().first(),
        plays=c("play_type").is_in(["pass", "run"]).sum().cast(pl.Float64),
    )  # fmt: skip
    go = f4.group_by("game_id").agg(fourth_goes=c("y").sum())
    proe = pr.group_by("game_id").agg(proe=(c("y") - c("p")).mean())
    return (
        g.join(go, on="game_id").join(proe, on="game_id")
        .filter((c("season") >= FIRST) & c("spread_line").is_not_null() & c("total_line").is_not_null())
        .with_columns(
            margin_res=c("home_score") - c("away_score") - c("spread_line"),
            total_res=c("home_score") + c("away_score") - c("total_line"),
            abs_spread=c("spread_line").abs(),
        )
        .sort("season", "week", "game_id")
    )  # fmt: skip


def with_cards(g: pl.DataFrame, hist: pl.DataFrame, person) -> pl.DataFrame:
    """`g` with each head coach's walk-forward card (coach-keyed): aggressiveness (go rate and
    pass rate over expected, in sds) and readability, z-scored on the fit seasons. A coach with
    no card sits at the league average (0)."""
    # against the league of its own time, so a league-wide trend isn't read as the coach
    wide = (
        hist.filter(c("measure").is_in(CARD))
        .with_columns(mean=c("mean") - c("league"))
        .pivot(on="measure", index=["season", "unit"], values="mean", aggregate_function="first")
    )
    seen = hist.filter((c("measure") == "go_rate") & c("seen")).select("season", "unit").unique()
    wide = wide.join(seen.with_columns(_seen=pl.lit(True)), on=["season", "unit"], how="left")
    ref = wide.filter(c("_seen") & (c("season") <= FIT_LAST))
    for m in CARD:
        sd = ref[m].std() or 1.0
        wide = wide.with_columns(pl.when(c("_seen")).then(c(m) / sd).otherwise(0.0).alias(m))
    wide = wide.with_columns(aggr=(c("go_rate") + c("proe")) / 2)
    out = g
    for side in ("home", "away"):
        key = c(f"{side}_coach").map_elements(person, return_dtype=pl.String)
        out = out.with_columns(key.alias("unit")).join(
            wide.select("season", "unit", **{f"aggr_{side}": "aggr", f"read_{side}": "readability"}),
            on=["season", "unit"], how="left", maintain_order="left",
        ).drop("unit")  # fmt: skip
    out = out.with_columns(c(TWIN).fill_null(0.0))
    a = c("aggr_home") - c("aggr_away")
    r = c("read_home") - c("read_away")
    return out.with_columns(
        combo=a.clip(lower_bound=0) * r.clip(lower_bound=0)
        - (-a).clip(lower_bound=0) * (-r).clip(lower_bound=0),
        combo_literal=a * r,
    )


def _fit(x, y, train):
    b = np.linalg.lstsq(x[train], y[train], rcond=None)[0]
    return x @ b, b


def test(g: pl.DataFrame, target: str, base: list[str], add: list[str], seed: int = 751) -> dict:
    """Held-out (2019-2024) squared-error gain of `add` beside `base`, fit 2006-2018, with its 90%
    interval (weeks resampled) and the best of 19 copies (`add` shuffled within season, whole
    rows together)."""
    rng = np.random.default_rng(seed)
    d = g.drop_nulls([target])
    y = d[target].to_numpy().astype(float)
    season, week = d["season"].to_numpy(), d["week"].to_numpy()
    train, held = season <= FIT_LAST, season > FIT_LAST
    one = np.ones((len(y), 1))
    x0 = np.column_stack([one] + [d[k].to_numpy().astype(float) for k in base])
    xa = np.column_stack([d[k].to_numpy().astype(float) for k in add])
    e0 = (y - _fit(x0, y, train)[0]) ** 2
    pred, b = _fit(np.column_stack([x0, xa]), y, train)
    e1 = (y - pred) ** 2
    _, idx = np.unique(season[held] * 100 + week[held], return_inverse=True)
    lo, hi = block_interval(np.bincount(idx, (e0 - e1)[held]),
                            np.bincount(idx).astype(float), 2000, 0)  # fmt: skip
    ref = e0[held].mean()
    copies = []
    for _ in range(COPIES):
        order = np.arange(len(y))
        for s in np.unique(season):
            i = np.flatnonzero(season == s)
            order[i] = rng.permutation(i)
        pc, _ = _fit(np.column_stack([x0, xa[order]]), y, train)
        copies.append(100 * (e0[held] - (y - pc)[held] ** 2).mean() / ref)
    gain = 100 * (e0 - e1)[held].mean() / ref
    per = {int(s): float(100 * (e0 - e1)[season == s].sum() / e0[season == s].sum())
           for s in np.unique(season[held])}  # fmt: skip
    return {"target": target, "pct": float(gain), "lo": float(100 * lo / ref),
            "hi": float(100 * hi / ref), "copies_max": float(max(copies)),
            "slopes": [float(v) for v in b[-len(add):]], "per_season": per,
            "holds": bool(lo > 0 and gain > max(copies))}  # fmt: skip


def league_level(g: pl.DataFrame) -> pl.DataFrame:
    """`g` with the league's mean of each call target in the season before (`last_<target>`)."""
    targets = ("fourth_goes", "proe", "plays")
    last = g.group_by("season").agg([c(t).mean().alias(f"last_{t}") for t in targets])
    out = g.join(last.with_columns(season=c("season") + 1), on="season", how="left",
                 maintain_order="left")  # fmt: skip
    return out.with_columns([c(f"last_{t}").fill_null(c(t).mean()) for t in targets])


def expected_calls(g: pl.DataFrame) -> pl.DataFrame:
    """Each game's expected calls from the two cards, fit on earlier seasons only (`g` through
    `league_level`)."""
    base = ["abs_spread", "total_line"]
    out = []
    for s in sorted(g["season"].unique().to_list()):
        tr, te = g.filter(c("season") < s), g.filter(c("season") == s)
        if tr["season"].n_unique() < 3:
            continue
        cols = {}
        for target in ("fourth_goes", "proe", "plays"):

            def mat(d, cols_=[*base, f"last_{target}", *TWIN]):  # noqa: B006
                return np.column_stack(
                    [np.ones(d.height)] + [d[k].to_numpy().astype(float) for k in cols_]
                )

            b = np.linalg.lstsq(mat(tr), tr[target].to_numpy().astype(float), rcond=None)[0]
            err = tr[target].to_numpy() - mat(tr) @ b
            mean = mat(te) @ b
            cols[target] = pl.Series(mean)
            cols[f"{target}_q10"] = pl.Series(mean + np.quantile(err, 0.1))
            cols[f"{target}_q90"] = pl.Series(mean + np.quantile(err, 0.9))
        out.append(te.select("game_id", "season", "week").with_columns(**cols))
    return pl.concat(out)
