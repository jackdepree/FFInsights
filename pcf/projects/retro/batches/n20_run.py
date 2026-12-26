"""N20: the scored runs of I709 (leftover columns) and I700 (NGS separation). Rules: N20_bets.md."""

# ruff: noqa: E501, E702, E731, I001, N806
from __future__ import annotations

import numpy as np
import polars as pl

import n20_common as N

c = pl.col
COPIES = 19


def show(label: str, ship: pl.DataFrame, new: pl.DataFrame) -> dict:
    g = N.gain(ship, new)
    print(f"  {label}: {N.fmt(g)}")
    return g


def table(ship: pl.DataFrame, new: pl.DataFrame) -> None:
    """Per season and per target."""
    for by in ("t", "target"):
        for key in ship[by].unique().sort().to_list():
            a, b = ship.filter(c(by) == key), new.filter(c(by) == key)
            g = N.gain(a, b, draws=0)
            print(f"      {key}: {100 * g['gain']:+.2f}% ({g['n']} rows)")


def test(s, new_cols: list[str], sets: dict, sep: bool, copy_groups: list[list[str]]) -> None:
    names = [*N.D.RN, *new_cols]
    real = {}
    for label, tg in sets.items():
        print(f"\n {label}")
        ship, new = N.errors(s, N.D.RN, tg, N.TEST), N.errors(s, names, tg, N.TEST, sep=sep)
        real[label] = show("2021-2024", ship, new)["gain"]
        table(ship, new)
        show("earlier 2018-2020", N.errors(s, N.D.RN, tg, N.EARLIER), N.errors(s, names, tg, N.EARLIER, sep=sep))
        for alpha in (1.0, 100.0):
            N.ALPHA = alpha
            g = N.gain(N.errors(s, N.D.RN, tg, N.TEST), N.errors(s, names, tg, N.TEST, sep=sep), draws=0)
            print(f"  ridge strength {alpha:g} (not deciding): {100 * g['gain']:+.2f}%")
        N.ALPHA = 10.0
    fake = {k: [] for k in sets}
    ships = {k: N.errors(s, N.D.RN, tg, N.TEST) for k, tg in sets.items()}
    for i in range(COPIES):
        sh = N.shuffled(s, copy_groups, 1000 + i)
        for label, tg in sets.items():
            fake[label].append(N.gain(ships[label], N.errors(sh, names, tg, N.TEST, sep=sep), draws=0)["gain"])
    for label, f in fake.items():
        print(f" copies, {label}: real {100 * real[label]:+.2f}%, beats {sum(real[label] > x for x in f)}/{COPIES}; copies median {100 * np.median(f):+.2f}%, best {100 * max(f):+.2f}%")


def survivors(s) -> None:
    a = s.filter(c("pos").is_in(N.PASSCATCH) & (c("n_targets") >= 30) & c("season").is_between(2020, 2023))
    nxt = s.select("gsis_id", season=c("season") - 1, team_n=c("team"), t_n=c("n_targets"))
    j = a.join(nxt, on=["gsis_id", "season"], how="left")
    kept = j.filter(c("t_n") >= 30)
    print(f"\nwho is left out: of {a.height} pass-catcher seasons with 30+ targets (2020-2023), {kept.height} had 30+ again "
          f"({kept.filter(c('team') != c('team_n')).height} on a new team); {a.height - kept.height} did not and are not scored")


def main() -> None:
    s = N.load()
    survivors(s)
    ut, mt = N.usage_targets(s), N.mover_targets(s)

    print("\n=== I709: version 2's space with the four leftover columns")
    new = list(N.LEFTOVERS)
    test(s, new, {"no-noise target": ut, "movers' usage": mt, "movers' receiving yards (reported)": N.yard_target(s)},
         False, [[k, f"e_{k}"] for k in new])

    print("\n=== I700: version 2's space with NGS separation, depth of target held in both arms")
    test(s, N.SEP_COLS, {"all pass-catchers' yards": N.yard_target(s, movers=False), "movers' yards": N.yard_target(s),
                         "movers' usage, depth held (reported)": N.mover_targets(s, depth=True), "no-noise target (reported)": ut},
         True, [["sep_sum", "ngs_n"]])

    # the plain check beside the space: separation next to depth in the ridge itself
    print("\n=== I700 reported: raw separation beside the shipped codes and depth (not through the space)")
    sep = s.with_columns(sv=pl.when(c("ngs_n") > 0).then(c("sep_sum") / c("ngs_n"))).select("gsis_id", "season", "sv")
    for label, movers in (("all pass-catchers", False), ("movers", True)):
        tg = N.yard_target(s, movers)[0]
        p = tg.p.join(sep, on=["gsis_id", "season"], how="left", maintain_order="left")
        p = p.with_columns(has=c("sv").is_not_null().cast(pl.Float64), sv=c("sv").fill_null(c("sv").mean()))
        base = N.Target(tg.name, p, tg.fixed, movers)
        plus = N.Target(tg.name, p, [*tg.fixed, "sv", "has"], movers)
        show(label, N.errors(s, N.D.RN, [base], N.TEST), N.errors(s, N.D.RN, [plus], N.TEST))
        print(f"      rows with a separation figure: {int(p['has'].sum())}/{p.height}")


if __name__ == "__main__":
    main()
