"""N6: I1 (ECR's disagreement and range width) and I52 (substitution habit and range width)."""

import numpy as np
import polars as pl
from n6_common import Out, c, full_view, gap_interval, history, interval, range_score, widen_factor, widened

from pcf.baselines.common import target_points
from pcf.core.seal import seal
from pcf.experts.participation.common import SHARE
from pcf.experts.participation.features import INPUTS

seal()
out = Out("n6_ranges")
KEYS = ["gsis_id", "game_id"]


def by_third(d: pl.DataFrame, trait: str, by: list[str], first_test: int, label: str, idea: str):
    """Coverage by thirds of `trait` (cuts from earlier seasons, within `by`), then a width factor
    per third against one common factor, both fit on earlier seasons."""
    parts = []
    for s in sorted(d["season"].unique()):
        if s < first_test:
            continue
        past = d.filter(c("season") < s)
        cuts = past.group_by(by).agg(
            t1=c(trait).quantile(1 / 3), t2=c(trait).quantile(2 / 3)
        )
        third = (
            pl.when(c(trait) <= c("t1")).then(0).when(c(trait) <= c("t2")).then(1).otherwise(2)
        )
        past = past.join(cuts, on=by).with_columns(third=third)
        now = d.filter(c("season") == s).join(cuts, on=by).with_columns(third=third)
        cols = ("y", "q10", "q50", "q90")
        one = widen_factor(*[past[x].to_numpy() for x in cols])
        ks = {
            t: widen_factor(*[past.filter(c("third") == t)[x].to_numpy() for x in cols])
            for t in (0, 1, 2)
        }
        k = np.array([ks[t] for t in now["third"]])
        y, q10, q50, q90 = [now[x].to_numpy() for x in cols]
        a = widened(q10, q50, q90, k)
        b = widened(q10, q50, q90, one)
        parts.append(
            now.with_columns(
                loss_third=range_score(y, *a),
                loss_one=range_score(y, *b),
                cover=pl.Series((y >= q10) & (y <= q90)),
                cover_third=pl.Series((y >= a[0] - 1e-12) & (y <= a[2] + 1e-12)),
                cover_one=pl.Series((y >= b[0] - 1e-12) & (y <= b[2] + 1e-12)),
            )
        )
        out(f"  {s}: factors by third {[round(ks[t], 2) for t in (0, 1, 2)]}, one {one:.2f}")
    t = pl.concat(parts)
    block = (t["season"] * 100 + t["week"]).to_numpy()
    out(f"{label}: {t.height} rows")
    for col, name in (("cover", "as is"), ("cover_one", "one factor"), ("cover_third", "per third")):
        rates = t.group_by("third").agg(c(col).mean()).sort("third")[col].to_list()
        out(f"  coverage {name}, low / mid / high third: " + " / ".join(f"{r:.1%}" for r in rates))
    # top minus bottom coverage, whole weeks resampled
    th = t["third"].to_numpy()
    for col in ("cover", "cover_third"):
        v = t[col].to_numpy().astype(float)
        m, lo, hi = gap_interval(v, th, block)
        out(f"  high minus low ({col}): {100 * m:+.1f} points ({100 * lo:+.1f} to {100 * hi:+.1f})")
    diff = (t["loss_third"] - t["loss_one"]).to_numpy()
    m, lo, hi = interval(diff, block)
    base = t["loss_one"].mean()
    out(
        f"  range score, per third against one factor: {-100 * m / base:+.2f}% better "
        f"({-100 * hi / base:+.2f} to {-100 * lo / base:+.2f})"
    )
    for (s,), g in t.group_by("season", maintain_order=True):
        r = g.group_by("third").agg(c("cover").mean()).sort("third")["cover"].to_list()
        out.seasons.append(
            {"idea": idea, "season": s, "rows": g.height, "cover_low": r[0], "cover_high": r[-1],
             "range_score_gain_pct": 100 * (1 - g["loss_third"].sum() / g["loss_one"].sum())}
        )  # fmt: skip


# ---------------------------------------------------------------- I1
out("I1: ECR's q10-q90 by the experts' spread (ecr_sd), thirds within position and rank band")
view = full_view({"player_game": ("stats", "ecr")}, first=2021)
pg = view.table("player_game")
sd = pg.filter(c("ecr_sd").is_not_null()).select(*KEYS, "ecr_sd", "ecr_rank", pos="ecr_position")
out(f"ecr_sd is in the free data: {sd.height} ranked player-games 2021-2024")
bands = pl.when(c("ecr_rank") <= 12).then(1).when(c("ecr_rank") <= 24).then(2)
bands = bands.when(c("ecr_rank") <= 36).then(3).otherwise(4)
d = (
    history("baselines", "ecr")
    .join(sd.with_columns(band=bands), on=KEYS)
    .join(target_points(pg, "ppr", KEYS).select(*KEYS, "y"), on=KEYS)
    .drop_nulls(["y", "q10", "q90"])
)
by_third(d, "ecr_sd", ["pos", "band"], 2023, "I1 (test 2023-2024, cuts from earlier seasons)", "I1")
for b in (1, 2):
    sub = d.filter((c("band") == b) & (c("season") >= 2023))
    out(f"  rank band {b}: coverage {((c('y') >= c('q10')) & (c('y') <= c('q90'))).mean().pipe(sub.select).item():.1%} on {sub.height} rows")

# ---------------------------------------------------------------- I52
out("")
out("I52: participation's range for non-starters, by their team's substitution habit")
view = full_view(INPUTS, first=2014)
pg = view.table("player_game").with_columns(share=SHARE)
# a team's rotation: offensive players with 10% to 70% of snaps, averaged over its last 8 games
tg = (
    pg.group_by("team", "season", "week", "game_id")
    .agg(rot=c("offense_pct").is_between(0.10, 0.70).sum(), snaps=c("offense_snaps").count())
    .filter(c("snaps") > 0)
    .sort("team", "season", "week")
    .with_columns(habit=c("rot").shift(1).rolling_mean(8, min_samples=4).over("team"))
)
# a non-starter: under 50% of snaps on average over his last 3 games
who = (
    pg.filter(c("offense_snaps").is_not_null())
    .sort("gsis_id", "season", "week")
    .with_columns(last3=c("share").shift(1).rolling_mean(3, min_samples=1).over("gsis_id"))
    .select(*KEYS, "last3")
)
hist = history("participation", "trees_week", "2abc96bcab5047f5b7d505416f538b0f")
d = (
    hist.select(*KEYS, "season", "week", q10="if_nonzero_q10", q50="if_nonzero_q50", q90="if_nonzero_q90")
    .join(pg.select(*KEYS, "team", y="share"), on=KEYS)
    .join(tg.select("game_id", "team", "habit"), on=["game_id", "team"])
    .join(who, on=KEYS)
    .filter((c("last3") < 0.5) & (c("y") > 0))
    .drop_nulls(["habit", "q10", "q90"])
    .with_columns(all=pl.lit(1))
)
by_third(d, "habit", ["all"], 2017, "I52 (non-starters who played, test 2017-2024)", "I52")
out.save()
