"""The shipped rungs on the seasons before the test window (W14), and whether team-capital's new
measures repeat (CONSISTENCY.md).

    PYTHONPATH=src uv run python projects/team-capital/earlier.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R
import score as S

from pcf.experts.team_capital import fit as F

c = pl.col


def repeats(df: pl.DataFrame, key: str, value: str, season: str) -> tuple[float, int]:
    """Correlation of a value with the same key's value the season before."""
    j = df.join(df.select(key, value, (c(season) + 1).alias(season)), on=[key, season], suffix="_1")
    return round(float(np.corrcoef(j[value], j[f"{value}_1"])[0, 1]), 2), j.height


def main() -> None:
    out = {}
    a = R.a_panel()
    y = a["y"].to_numpy()
    season, ids, aging, m, e, _ = S.a_arrays(a)
    early = (2017,)  # the panel starts in 2016, so 2017 is the first season with one before it
    line = F.ols_walk(aging[:, None], y, season, early)
    march = F.ols_walk(np.column_stack([aging, m]), y, season, early)
    eve = F.ols_walk(np.column_stack([aging, e]), y, season, early)
    out["A_march_vs_line"] = F.gain(y, line, march, ids, season)
    out["A_eve_vs_march"] = F.gain(y, march, eve, ids, season)
    b = S.b_frame(R.b_panel().filter(c("between")))
    yb = b["y"].to_numpy()
    cols = [k for k in S.B_COLS if k not in S.WEAR]
    pred = F.trees_walk(S.filled(b, cols), yb, b["Y"].to_numpy(), [2019])
    plain = S.comps(b, yb, tests=[2019])
    line = F.ols_walk(S.line_x(b), yb, b["Y"].to_numpy(), [2019])
    out["B_2019_vs_comps"] = F.gain(yb, plain, pred, b["gsis_id"].to_numpy(), b["Y"].to_numpy())
    out["B_2019_vs_line"] = F.gain(yb, line, pred, b["gsis_id"].to_numpy(), b["Y"].to_numpy())
    for k, v in out.items():
        print(k, F.show(v))

    # measures: A's gain over aging per player, B's paid-minus-fair per team
    sc = pl.read_parquet(R.OUT / "a_scored.parquet")
    lift = sc.filter(c("quantity").str.ends_with("march")).with_columns(lift=c("mean") - c("aging"))
    out["pay_lift_repeats"] = repeats(lift, "gsis_id", "lift", "season")
    p = pl.read_parquet(R.PCF / "data" / "outputs" / "team-capital" / "v1" / "b_ship.parquet")
    p = p.filter(c("Y") >= 2020).with_columns(gap=c("y") - c("star"))
    out["player_gap_repeats"] = repeats(p.unique(["gsis_id", "Y"]), "gsis_id", "gap", "Y")
    from pcf.experts.team_capital import data as D
    from pcf.experts.team_capital import panel as P

    names = D.deals(R.gateway().view(R.END, "offseason_events", P.INPUTS)).filter("veteran")
    teams = names.sort("apy").unique(["gsis_id", "season"], keep="last").select(
        "gsis_id", Y="season", team=c("team").str.split("/").list.first()
    )
    by_team = p.join(teams, on=["gsis_id", "Y"]).group_by("team", "Y").agg(gap=c("gap").mean())
    out["team_gap_repeats"] = repeats(by_team, "team", "gap", "Y")
    for k in ("pay_lift_repeats", "player_gap_repeats", "team_gap_repeats"):
        print(k, out[k])
    (Path(__file__).parent / "results" / "earlier.json").write_text(
        json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
