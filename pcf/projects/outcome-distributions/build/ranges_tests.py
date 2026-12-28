"""The range tests (bets: BUILD_BETS.md). `power` runs only planted and nothing-planted worlds and
reads no real score; `real` runs the tests.

    uv run python projects/outcome-distributions/build/ranges_tests.py power
    uv run python projects/outcome-distributions/build/ranges_tests.py real
"""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import polars as pl

from pcf.composites.outcome_distributions import allin, ranges, tail, ties

c = pl.col
KEYS = C.KEYS
TEST = [2020, 2021, 2022, 2023, 2024]
EARLY, LATE = [2020, 2021], [2022, 2023, 2024]
MODELS = ("lasso", "ecr_blend", "r1")
COPIES = 19


def say(text: str) -> None:
    print(text, flush=True)
    C.SHOWN.append(text)


def on(d: pl.DataFrame, keys: pl.DataFrame, seasons=None, tiers=None) -> pl.DataFrame:
    d = d.join(keys, on=KEYS, how="semi")
    if seasons:
        d = d.filter(c("season").is_in(seasons))
    if tiers:
        d = d.filter(c("tier").is_in(tiers))
    return d


def three(f: pl.DataFrame, model: str, target: str = "y") -> dict[str, pl.DataFrame]:
    p = C.prep(f, model, target)
    t = ranges.tier_ranges(p, TEST)
    s = ranges.smooth_ranges(p, TEST)
    s = s.join(t.select(KEYS), on=KEYS, how="semi")
    t = t.join(s.select(KEYS), on=KEYS, how="semi")
    return {
        "tiers": ranges.scored(t),
        "smooth": ranges.scored(s),
        "split": ranges.scored(ranges.split_ranges(t, s)),
    }


# ------------------------------------------------------------------ worlds
def swapped_misses(
    f: pl.DataFrame, model: str, seed: int, width: float = 0.0, below: bool = False
) -> pl.DataFrame:
    """Each played row's miss swapped with another's of the same week, position and tier (nothing
    planted). `width` > 0 then stretches it by exp(width * z), z the within-tier spread of the
    square root of the projection: an effect a smooth line can follow and tier steps can't."""
    rng = np.random.default_rng(seed)
    p = ranges.tiers(
        f.filter(c(model).is_not_null()).select(*KEYS, "position", "week_id", "y", mean=c(model))
    )
    p = p.filter(c("y").is_not_null()).with_columns(
        res=c("y") - c("mean"), _r=pl.Series(rng.random(p.filter(c("y").is_not_null()).height))
    )
    group = ["week_id", "position", "tier"]
    p = p.sort(*group, *KEYS)
    moved = p.sort(*group, "_r")["res"]
    p = p.with_columns(res=moved)
    root = c("mean").clip(0).sqrt()
    over = ["position", "tier"]
    z = ((root - root.mean().over(over)) / (root.std().over(over) + 1e-9)).clip(-3, 3)
    if below:
        z = pl.when(c("tier") > ranges.TOP).then(z).otherwise(0.0)
    p = p.with_columns(yy=c("mean") + c("res") * (width * z).exp())
    return (
        f.join(p.select(*KEYS, "yy"), on=KEYS, how="left", maintain_order="left")
        .with_columns(y=c("yy"))
        .drop("yy")
    )


def tied_world(f: pl.DataFrame, model: str, seed: int, size: float) -> pl.DataFrame:
    """A shock shared by both teams of a game, `size` of the position's miss sd."""
    rng = np.random.default_rng(seed)
    games = f.select("game_id").unique(maintain_order=True)
    games = games.with_columns(e=pl.Series(rng.standard_normal(games.height)))
    g = f.join(games, on="game_id", maintain_order="left")
    miss = c("y") - c(model)
    return g.with_columns(
        y=c(model) + miss * (1 - size**2) ** 0.5 + c("e") * size * miss.std().over("position")
    ).drop("e")


# ------------------------------------------------------------------ tests
def below_and_split(f: pl.DataFrame, label: str, keys: pl.DataFrame, models=MODELS) -> None:
    for model in models:
        r = three(f, model)
        for name, seasons in (("2020-21", EARLY), ("2022-24", LATE)):
            got = {k: on(v, keys, seasons) for k, v in r.items()}
            if not got["tiers"].height:
                continue
            C.show(
                f"  {label}{model} {name} split vs tiers, below top 30",
                C.gain(on(got["split"], keys, tiers=[3, 4]), on(got["tiers"], keys, tiers=[3, 4])),
                f", cover split {C.cover(on(got['split'], keys, tiers=[3, 4])):.3f}",
            )
            C.show(
                f"  {label}{model} {name} smooth vs tiers, top 30",
                C.gain(on(got["smooth"], keys, tiers=[1, 2]), on(got["tiers"], keys, tiers=[1, 2])),
            )
            C.show(
                f"  {label}{model} {name} I1031 split vs smooth, all rows",
                C.gain(got["split"], got["smooth"]),
                f", cover split {C.cover(got['split']):.3f} smooth {C.cover(got['smooth']):.3f} "
                f"tiers {C.cover(got['tiers']):.3f}",
            )


def listed_keys(f: pl.DataFrame) -> pl.DataFrame:
    return f.select(KEYS)


def allin_test(f: pl.DataFrame, label: str, model: str = "lasso", chance: str = "p_play") -> dict:
    p = C.prep(f, model, "y", extra=(chance,))
    got = allin.all_in(p, TEST, chance)
    # the baseline: position-and-tier ranges fit on the same listed rows, no-show = 0
    base = ranges.tier_ranges(C.prep(f, model, "y0"), TEST)
    got = got.with_columns(y=c("y").fill_null(0.0))
    got = ranges.scored(got.join(base.select(KEYS), on=KEYS, how="semi"))
    base = ranges.scored(base.join(got.select(KEYS), on=KEYS, how="semi"))
    out = {}
    for name, seasons in (("2020-21", EARLY), ("all", TEST)):
        a, b = got.filter(c("season").is_in(seasons)), base.filter(c("season").is_in(seasons))
        g = C.gain(a, b)
        out[name] = (g, C.cover(a))
        C.show(
            f"  {label}{model} {name} all-in vs tiers, every listed player",
            g,
            f", cover all-in {C.cover(a):.3f} tiers {C.cover(b):.3f}",
        )
    return out


def tdshare_test(f: pl.DataFrame, model: str, keys: pl.DataFrame, copies: int = COPIES) -> None:
    q = f.filter((c("position") == "QB") & c(model).is_not_null())
    p = C.prep(q, model, extra=("tdshare",))
    base = ranges.scored(ranges.smooth_ranges(p, TEST))
    add = ranges.scored(ranges.smooth_ranges(p, TEST, ("tdshare",)))
    k = keys.join(base.select(KEYS), on=KEYS, how="semi")
    for name, seasons in (("2020-21", EARLY), ("2022-24", LATE)):
        a, b = on(add, k, seasons), on(base, k, seasons)
        null = []
        for s in range(1, copies + 1):
            rng = np.random.default_rng(s)
            sh = p.with_columns(_r=pl.Series(rng.random(p.height))).with_row_index("_i")
            vals = sh.sort("week_id", "_r")["tdshare"]
            sh = sh.sort("week_id", "_i").with_columns(tdshare=vals)
            x = ranges.scored(ranges.smooth_ranges(sh.drop("_r", "_i"), TEST, ("tdshare",)))
            null.append(C.gain(on(x, k, seasons), b)["gain"])
        g = C.gain(a, b)
        C.show(
            f"  I1017 {model} QB {name} with touchdown share",
            g,
            f", beats {sum(g['gain'] > v for v in null)}/{copies} copies (largest {max(null):+.2f}%)",
        )


def pin(y, q, tau):
    return np.maximum(tau * (y - q), (tau - 1) * (y - q))


def tail_test(f: pl.DataFrame, model: str, keys: pl.DataFrame) -> None:
    d = tail.tail_ranges(C.prep(f, model), TEST)
    d = d.join(keys, on=KEYS, how="semi").filter(c("y").is_not_null())
    y = d["y"].to_numpy()
    for name, a, b in (("fitted", "q95", "q99"), ("counted", "q95c", "q99c")):
        d = d.with_columns(
            pl.Series(
                f"l_{name}", (pin(y, d[a].to_numpy(), 0.95) + pin(y, d[b].to_numpy(), 0.99)) / 2
            )
        )
    for name, seasons in (("2020-21", EARLY), ("2022-24", LATE)):
        x = d.filter(c("season").is_in(seasons))
        share = [float(np.mean(x["y"].to_numpy() <= x[n].to_numpy())) for n in ("q95", "q99")]
        C.show(
            f"  I1018 {model} {name} fitted tail vs counted (q95+q99)",
            C.gain(x.rename({"l_fitted": "loss"}), x.rename({"l_counted": "loss"})),
            f", share at or below q95 {share[0]:.3f}, q99 {share[1]:.3f}",
        )
    dud = d.filter(c("season").is_in(TEST))
    say(
        f"  dud/boom {model}: mean predicted dud {dud['p_dud'].mean():.3f}, boom "
        f"{dud['p_boom'].mean():.3f}"
    )


def pair_inputs(f: pl.DataFrame, model: str):
    g = f.filter(c(model).is_not_null()).with_columns(mean=c(model))
    z, grids = ties.marginals(g)
    roles = ties.depth_roles(g)
    pairs = ties.pair_table(z, roles)
    weeks = sorted(z.filter(c("season").is_in(TEST))["week_id"].unique().to_list())
    return z, grids, roles, pairs, weeks


COMBOS = {
    "QB+WR1": [("QB1", 0), ("WR1", 0)],
    "QB+WR1+WR2": [("QB1", 0), ("WR1", 0), ("WR2", 0)],
}
OPPONENTS = {"QB+oppQB": [("QB1", 0), ("QB1", 1)], "QB+oppWR1": [("QB1", 0), ("WR1", 1)]}


def q90_loss(d: pl.DataFrame) -> pl.DataFrame:
    y = d["y"].to_numpy()
    return d.with_columns(loss=pl.Series(pin(y, d["q90"].to_numpy(), 0.9)))


def totals_test(f: pl.DataFrame, model: str, keys: pl.DataFrame) -> None:
    z, grids, roles, pairs, weeks = pair_inputs(f, model)
    us = ties.units(z, roles, COMBOS, keys)
    rho = ties.rho_by_week(pairs, weeks)
    tied, indep = ties.draw_sums(us, grids, rho), ties.draw_sums(us, grids, None)
    for name, seasons in (("2020-21", EARLY), ("2022-24", LATE)):
        a = ranges.scored(tied.filter(c("season").is_in(seasons)).with_columns(season=c("season")))
        b = ranges.scored(indep.filter(c("season").is_in(seasons)))
        C.show(
            f"  totals {model} {name} QB+receivers tied vs independent",
            C.gain(a, b),
            f", cover tied {C.cover(a):.3f} independent {C.cover(b):.3f}",
        )


def ceiling_test(
    f: pl.DataFrame, model: str, keys: pl.DataFrame, copies: int = COPIES, label: str = ""
) -> None:
    z, grids, roles, pairs, weeks = pair_inputs(f, model)
    us = ties.units(z, roles, OPPONENTS, keys)
    indep = ties.draw_sums(us, grids, None)
    tied = ties.draw_sums(us, grids, ties.rho_by_week(pairs, weeks))
    for name, seasons in (("2020-21", EARLY), ("2022-24", LATE)):

        def pick(d):
            return q90_loss(d.filter(c("season").is_in(seasons)))

        a, b = pick(tied), pick(indep)
        null = []
        for s in range(1, copies + 1):
            r = ties.rho_by_week(ties.shuffle_partner(pairs, s), weeks)
            null.append(C.gain(pick(ties.draw_sums(us, grids, r)), b)["gain"])
        g = C.gain(a, b)
        tail_ = (
            f", beats {sum(g['gain'] > v for v in null)}/{copies} (largest {max(null):+.2f}%)"
            if null
            else ""
        )
        C.show(f"  {label}I1032 {model} {name} opponents tied at the ceiling (q90)", g, tail_)


def gpd_synthetic() -> None:
    rng = np.random.default_rng(1)
    taus = (0.95, 0.99)
    for n in (150, 600):
        err = {"counted": [], "gpd": []}
        for _ in range(500):
            s = rng.gamma(2.0, 4.0, n)
            true = 4.0 * np.array([4.7439, 6.6384])
            err["counted"].append(tail.wq(s, np.ones(n), taus) - true)
            err["gpd"].append(tail.gpd_tail(s, np.ones(n), taus) - true)
        say(
            f"  I1018 known tail, n {n}: rmse q95/q99 counted "
            f"{np.sqrt(np.mean(np.square(err['counted']), 0)).round(2)}, fitted "
            f"{np.sqrt(np.mean(np.square(err['gpd']), 0)).round(2)}"
        )


# ------------------------------------------------------------------ runs
def power(f: pl.DataFrame) -> None:
    keys = C.scoring_keys(f)
    say("== nothing planted (misses swapped within week, position and tier), lasso")
    for seed in (1, 2, 3):
        below_and_split(swapped_misses(f, "lasso", seed), f"null {seed} ", keys, ("lasso",))
    say("== planted: widths follow sqrt(projection) within tier")
    for width in (0.10, 0.15, 0.20):
        below_and_split(swapped_misses(f, "lasso", 1, width), f"planted {width} ", keys, ("lasso",))
    say("== I1031 planted for the split: widths follow the projection below the top 30 only")
    for width in (0.15, 0.3):
        below_and_split(
            swapped_misses(f, "lasso", 1, width, below=True), f"below {width} ", keys, ("lasso",)
        )
    say("== all-in: nothing planted (chance of playing shuffled within week and position)")
    rng = np.random.default_rng(1)
    sh = f.with_columns(_r=pl.Series(rng.random(f.height))).with_row_index("_i")
    vals = sh.sort("week_id", "position", "_r")["p_play"]
    sh = sh.sort("week_id", "position", "_i").with_columns(p_play=vals).drop("_r", "_i")
    allin_test(sh, "null ")
    say("== all-in: planted (played with the stated chance, else zero; misses swapped)")
    w = swapped_misses(f, "lasso", 5)
    world = (
        w.with_columns(_u=pl.Series(np.random.default_rng(7).random(w.height)))
        .with_columns(
            y=pl.when(c("_u") < c("p_play")).then(pl.coalesce("y", c("lasso"))).otherwise(None)
        )
        .with_columns(y0=c("y").fill_null(0.0))
        .drop("_u")
    )
    allin_test(world, "planted ")
    say("== I1017: planted width effect on the touchdown share")
    z = (c("tdshare") - c("tdshare").mean().over("position")) / c("tdshare").std().over("position")
    g = swapped_misses(f, "lasso", 2).with_columns(
        y=c("lasso") + (c("y") - c("lasso")) * (0.15 * z.clip(-3, 3).fill_nan(0)).exp()
    )
    tdshare_test(g, "lasso", keys, copies=5)
    say("== I1017: nothing planted")
    tdshare_test(swapped_misses(f, "lasso", 2), "lasso", keys, copies=5)
    say("== I1018: made-up data with a known tail")
    gpd_synthetic()
    say("== I1032: planted shared shock per game")
    for size in (0.0, 0.3, 0.5):
        ceiling_test(
            tied_world(swapped_misses(f, "lasso", 3), "lasso", 3, size),
            "lasso",
            keys,
            copies=0,
            label=f"planted {size} ",
        )


def real(f: pl.DataFrame) -> None:
    keys = C.scoring_keys(f)
    say("== ranges: split, smooth, tiers")
    below_and_split(f, "", keys)
    say("== I1029 all-in")
    for model in MODELS[:2]:
        allin_test(f, "", model)
    say("== I1017")
    tdshare_test(f, "lasso", keys)
    tdshare_test(f, "ecr_blend", keys)
    say("== I1018")
    for model in MODELS[:2]:
        tail_test(f, model, keys)
    say("== QB-receiver totals")
    for model in MODELS[:2]:
        totals_test(f, model, keys)
    say("== I1032")
    ceiling_test(f, "lasso", keys)
    ceiling_test(f, "ecr_blend", keys)


if __name__ == "__main__":
    what = sys.argv[1]
    frame = C.frame()
    (power if what == "power" else real)(frame)
    (C.OUT / f"ranges_{what}.json").write_text(json.dumps(C.SHOWN, indent=1), encoding="utf8")
