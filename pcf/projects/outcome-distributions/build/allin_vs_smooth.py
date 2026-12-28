"""Added after the score (not in BUILD_BETS.md): the all-in ranges against smooth ranges fit on the
same listed rows with a no-show scored as 0. Smooth is what ships below I1031's tie, so it is the
fairer baseline than the pre-registered position-and-tier one."""

import common as C

from pcf.composites.outcome_distributions import allin, ranges

f, c = C.frame(), C.c
for model in ("lasso", "ecr_blend"):
    p = C.prep(f, model, "y", extra=("p_play",))
    got = allin.all_in(p, [2020, 2021, 2022, 2023, 2024]).with_columns(y=c("y").fill_null(0.0))
    base = ranges.smooth_ranges(C.prep(f, model, "y0"), [2020, 2021, 2022, 2023, 2024])
    got = ranges.scored(got.join(base.select(C.KEYS), on=C.KEYS, how="semi"))
    base = ranges.scored(base.join(got.select(C.KEYS), on=C.KEYS, how="semi"))
    for name, seasons in (("2020-21", [2020, 2021]), ("all", [2020, 2021, 2022, 2023, 2024])):
        a, b = got.filter(c("season").is_in(seasons)), base.filter(c("season").is_in(seasons))
        C.show(
            f"{model} {name} all-in vs smooth, every listed player",
            C.gain(a, b),
            f", cover all-in {C.cover(a):.3f} smooth {C.cover(b):.3f}",
        )
(C.OUT / "allin_vs_smooth.txt").write_text("\n".join(C.SHOWN) + "\n", encoding="utf8")
