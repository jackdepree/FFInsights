"""Environment's build, a check written after the result (disclosed): the play-mix tax added +2.16%
on the yardstick's team yards board, about ten times the expected +0.2%. Where does it come from?

The same walk-forward fits (the linear rung for each play-mix outcome), with the tax split in two:
- **weather:** wind, cold and precipitation (from the forecast, or its stand-in);
- **schedule facts:** dome, turf, short and long rest (both sides), altitude and prime time,
  all known when the schedule is released.
Each scored alone on the team yards board (next game, 2019-2024), 19 shuffled copies.

Run from pcf/:  python projects/environment/explore/env_build_yardstick.py   (writes env_build_yardstick.txt)
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
OUT = Path(__file__).with_suffix(".txt")
WEATHER = ["wind", "cold", "precip"]
FACTS = [k for k in D.TEAM_X if k not in WEATHER]


def taxes(t: pl.DataFrame, part: list[str], tag: str) -> pl.DataFrame:
    frame = None
    for o in D.MIX:
        basec = [f"{o}_prior", f"{o}_opp", "spread", "total_line"]
        x = t.filter(c("has_weather") & c(o).is_not_null() & c(o).is_finite()).drop_nulls(basec)
        w = L.walk(x, o, [*basec, *D.TEAM_X], S.TEST, tax_cols=part)
        w = w.select("game_id", "team", c("tax").alias(f"env_{o}_{tag}"))
        frame = w if frame is None else frame.join(w, on=["game_id", "team"], how="full", coalesce=True)
    return frame


def main() -> None:
    v = D.view()
    g = D.games(v)
    t = D.team_games(v, g)
    board = Y.load_board("team", "next")
    say = ["# The play-mix tax on the team yards board, split (next game, 2019-2024)", ""]
    for part, tag in ((WEATHER, "weather"), (FACTS, "facts"), ([*WEATHER, *FACTS], "all")):
        f = taxes(t, part, tag).join(board.features.select("game_id", "team"), on=["game_id", "team"], how="semi")
        r = Y.score_input(board, f, f"environment {tag}", fill=0.0, copies=S.COPIES, seed=2026)
        say.append(f"- {tag} ({', '.join(part)}): {S.pct(r['alone'])} (90%: {S.pct(r['alone_lo'])} to "
                   f"{S.pct(r['alone_hi'])}); copies' best {S.pct(r['copies_max'])}; counts {r['counts']}")  # fmt: skip
        print(say[-1], flush=True)
    # the board's own inputs: does it know the dome or the opponent's defense?
    say.append("")
    say.append("Board columns: " + ", ".join(board.features.columns))
    OUT.write_text("\n".join(say) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
