"""Beside A's scored run: what the brief asks once the gate holds (guaranteed money left), and two
reads made after the score.

1. **Guarantee left** (the brief's): A with the guaranteed money still unpaid, as a share of the
   deal's cap share. Ships by A's own rule over A without it; a tie goes to the simpler side.
2. **Against A** (after the score, changes nothing): does pay still add when the line also has
   last season's snap share, age and years in the league?
3. **H327's "pays"**: among veterans who slipped, does what was invested behind him add to the
   forecast?

    PYTHONPATH=src uv run python projects/team-capital/a_extra.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import h327 as H
import run_common as R
import score as S

from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import panel as P

c = pl.col


def guarantee_left() -> pl.DataFrame:
    """Per veteran and season, March and eve: unpaid guarantee over the deal's total, times its
    log-free cap share (0 where no deal is in force)."""
    gw, out = R.gateway(), []
    for year in R.A_YEARS:
        first = P.kickoff(year, gw).date()
        cash = D.cash(P.march(year, gw))
        row = []
        for name, view in (("m", P.march(year, gw)), ("e", P.eve(year, gw))):
            deals = P.veteran_deals(view)
            deals = deals.filter((c("season") < year) | ((c("season") == year) & (c("signed_on") < first)))
            force = P.in_force(deals, year)
            terms = deals.select("gsis_id", deal_season="season", apy="apy", deal_years="years")
            terms = terms.sort("apy").unique(["gsis_id", "deal_season"], keep="last")
            paid = (
                force.select("gsis_id", "deal_season")
                .join(cash.select("gsis_id", "season", "cash_paid"), on="gsis_id")
                .filter((c("season") >= c("deal_season")) & (c("season") < year))
                .group_by("gsis_id")
                .agg(paid=c("cash_paid").sum())
            )
            x = force.join(terms.select("gsis_id", "deal_season", "apy"),
                           on=["gsis_id", "deal_season"], how="left").join(paid, on="gsis_id", how="left")  # fmt: skip
            # money guaranteed and not yet paid, in years of the deal's average, at its cap share
            left = (c("guaranteed") - c("paid").fill_null(0)).clip(lower_bound=0) / c("apy")
            row.append(x.select("gsis_id", (left * c("cap_pct")).fill_nan(0).fill_null(0).alias(f"{name}_left")))
        both = row[1].join(row[0], on="gsis_id", how="left")
        out.append(both.with_columns(Y=pl.lit(year, pl.Int32)))
    return pl.concat(out)


def main() -> None:
    a = R.a_panel()
    a = a.join(R.cached("a_left", guarantee_left), on=["gsis_id", "Y"], how="left",
               maintain_order="left").with_columns(c("m_left", "e_left").fill_null(0.0))  # fmt: skip
    y = a["y"].to_numpy()
    season, ids, aging, m, e, keys = S.a_arrays(a)

    def walk(x):
        return F.ols_walk(x, y, season, S.A_TESTS)

    out = {}
    for name, pay, left in (("march", m, a["m_left"].to_numpy()), ("eve", e, a["e_left"].to_numpy())):
        base = walk(np.column_stack([aging, pay]))
        new = walk(np.column_stack([aging, pay, left]))
        real = F.gain(y, base, new, ids, season)
        fake = [
            F.gain(y, base, walk(np.column_stack([aging, pay, F.shuffle_within(left, keys, s)])),
                   ids, season, draws=2)["gain"]
            for s in range(F.COPIES)
        ]  # fmt: skip
        out[f"left_{name}"] = {**real, "copies_max": max(fake), "ships": S.a_ships(real, fake)}
        print("guarantee left", name, F.show(real), "copies", max(fake), S.a_ships(real, fake))

    more = np.column_stack([aging, a.select("prior_share", "age", "yrs").to_numpy().astype(float)])
    more = np.where(np.isnan(more), np.nanmean(more, 0), more)
    plain = walk(more)
    march = walk(np.column_stack([more, m]))
    eve = walk(np.column_stack([more, e]))
    out["fuller_march"] = F.gain(y, plain, march, ids, season)
    out["fuller_eve"] = F.gain(y, march, eve, ids, season)
    for k in ("fuller_march", "fuller_eve"):
        print(k, F.show(out[k]))

    s = R.cached("h327_slipped", lambda: H.build()[1]).filter(c("age").is_not_null())
    s = s.with_columns(behind=H.z_in(s, "behind_cap") + H.z_in(s, "behind_slot"))
    j = a.join(s.select("gsis_id", "behind", Y="season"), on=["gsis_id", "Y"], how="inner",
               maintain_order="left")  # fmt: skip
    season, ids, aging, m, e, keys = S.a_arrays(j)
    y = j["y"].to_numpy()
    tests = [t for t in S.A_TESTS if t >= 2020]
    behind = j["behind"].to_numpy()
    base = F.ols_walk(np.column_stack([aging, m]), y, season, tests)
    new = F.ols_walk(np.column_stack([aging, m, behind]), y, season, tests)
    real = F.gain(y, base, new, ids, season)
    cell = (j["Y"].cast(pl.String) + j["pos"]).to_numpy()
    fake = [
        F.gain(y, base, F.ols_walk(np.column_stack([aging, m, F.shuffle_within(behind, cell, k)]),
                                   y, season, tests), ids, season, draws=2)["gain"]
        for k in range(F.COPIES)
    ]  # fmt: skip
    out["h327_pays"] = {**real, "copies_max": max(fake)}
    print("h327 behind", F.show(real), "copies", max(fake))
    (Path(__file__).parent / "results" / "a_extra.json").write_text(
        json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
