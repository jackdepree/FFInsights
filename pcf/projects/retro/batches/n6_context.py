"""N6: I64 (refit context-live each week) and I72 (FTN's "0 pass rushers" as missing).

Walk-forward 2023-2024 on context-live's shipped rungs. Loads only the 2022-2024 play tables.
"""

import numpy as np
import polars as pl
from n6_common import Out, c, history, interval

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.context_live import models, plays, run
from pcf.experts.context_live.outcomes import OUTCOMES

seal()
out = Out("n6_context")
data = run.load([2022, 2023, 2024])
root = get_config().zone("outputs") / "context-live" / "70eeeeac16d24ae1aa4445aa10f4e695"
shipped = dict(
    pl.scan_parquet(root / "history.parquet")
    .filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= 2024)
    .select("quantity", "model_version")
    .unique()
    .collect()
    .iter_rows()
)
SEASONS = (2023, 2024)


def walk(frame_data, outcome, rung, transform=None):
    f, _ = run.walk(frame_data, outcome, SEASONS, [rung], transform=transform)
    return f


def known(rows, outcome):
    """When a row was known for this outcome. Only pressure and time to throw wait for
    participation (after the season); `run.known` applies that wait to every outcome, which is
    right for a season refit and would leave a weekly one with nothing new."""
    after_season = outcome.column in ("pressure_y", "time_to_throw_y")
    return run.known(rows) if after_season else c("known_at")


def weekly(outcome, rung):
    """Refit before each week on every earlier week whose rows were known by the week's first
    as_of."""
    parts, added = [], []
    fields = plays.FIELD_SETS[rung.fields] if rung.fields else []
    for s in run.test_seasons_for(outcome, SEASONS):
        season_rows = data.filter(c("season") == s)
        for w in sorted(season_rows["week"].unique()):
            now = season_rows.filter(c("week") == w)
            at = now["as_of"].min()
            past = outcome.rows(data.filter((c("season") < s) | ((c("season") == s) & (c("week") < w))))
            past = past.filter(known(past, outcome) <= at)
            added.append(past.filter(c("season") == s).height)
            test = outcome.rows(now)
            if test.is_empty():
                continue
            m = models.fit(run.with_weights(past, s), outcome, fields, rung.method,
                           calibrate=outcome.recalibrate)  # fmt: skip
            pred = run.losses(m.predict(test).with_columns(y=test["y"]), outcome.kind)
            parts.append(
                test.select(*plays.KEYS, "season", block=pl.format("{}-{}", c("season"), c("week")))
                .with_columns(loss=pred["loss"])
            )
    out(f"  {outcome.name}: current-season training rows added, mean {np.mean(added):.0f}, most {max(added)}")
    return pl.concat(parts)


def gain(new, old):
    j = old.join(new.select(*plays.KEYS, new="loss"), on=plays.KEYS)
    m, lo, hi = interval((j["loss"] - j["new"]).to_numpy(), j["block"].to_numpy())
    scale = 100 / j["loss"].mean()
    by = {
        s: float(100 * (1 - g["new"].sum() / g["loss"].sum()))
        for (s,), g in j.group_by("season", maintain_order=True)
    }
    return m * scale, lo * scale, hi * scale, by


def noise(outcome, rung, n=5):
    """The sd (percent) of the season refit's loss when its training games are resampled."""
    values = []
    for i in range(n):
        rng = np.random.default_rng(3000 + i)

        def resample(rows, rng=rng):
            games = rows["game_id"].unique().sort().to_numpy()
            pick = pl.DataFrame({"game_id": games[rng.integers(0, len(games), len(games))]})
            return pick.join(rows, on="game_id", how="inner")

        values.append(walk(data, outcome, rung, resample)[f"{rung.name}:loss"].mean())
    return float(100 * np.std(values, ddof=1) / np.mean(values))


# FTN's uncharted dropbacks: 0 pass rushers
odd = c("is_dropback") & (c("n_pass_rushers") == 0)
fixed = data.with_columns(
    [pl.when(odd).then(None).otherwise(c(x)).alias(x) for x in plays.DEFENSE_CALLS]
)
out("I72: dropbacks charted with 0 pass rushers")
for (s,), g in data.filter(c("is_dropback")).group_by("season", maintain_order=True):
    z = g.filter(c("n_pass_rushers") == 0)
    rest = g.filter(c("n_pass_rushers") > 0)
    out(f"  {s}: {z.height} of {g.height} ({z.height / g.height:.1%}); sacked {z['sack_y'].mean() or 0:.1%} against {rest['sack_y'].mean():.1%}; mean box {z['n_defense_box'].mean() or 0:.1f}")

for outcome in OUTCOMES:
    rung = run.BY_RUNG[shipped[outcome.name]]
    base = walk(data, outcome, rung)
    old = run.scored(base, rung.name).join(base.select(*plays.KEYS, "season"), on=plays.KEYS)
    sd = noise(outcome, rung)
    g, lo, hi, by = gain(weekly(outcome, rung), old)
    out(f"I64 {outcome.name} ({rung.name}): weekly refit {g:+.3f}% of loss ({lo:+.3f} to {hi:+.3f}); noise sd {sd:.3f}%; " + ", ".join(f"{s}: {v:+.3f}%" for s, v in by.items()))
    out.seasons += [{"idea": "I64", "outcome": outcome.name, "season": s, "gain_pct": v} for s, v in by.items()]
    calls = rung.fields in ("live", "traits", "defense")
    if outcome.population in ("dropback", "attempt") and calls:
        new = walk(fixed, outcome, rung)
        new_s = run.scored(new, rung.name)
        g, lo, hi, by = gain(new_s, old)
        moved = base.join(new, on=plays.KEYS, suffix="_n").join(
            data.filter(odd).select(plays.KEYS), on=plays.KEYS
        )
        shift = (moved[f"{rung.name}:mean"] - moved[f"{rung.name}:mean_n"]).abs().mean()
        out(f"I72 {outcome.name}: {g:+.3f}% of loss ({lo:+.3f} to {hi:+.3f}); noise sd {sd:.3f}%; mean forecast move on the {moved.height} odd plays {shift or 0:.4f}")
        out.seasons += [{"idea": "I72", "outcome": outcome.name, "season": s, "gain_pct": v} for s, v in by.items()]
out.save()
