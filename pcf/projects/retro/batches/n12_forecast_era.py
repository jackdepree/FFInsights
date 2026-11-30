# ruff: noqa: E501
"""Night batch N12, environment v2: a check written after I214's and I215's results (disclosed).

Environment's weather is the archived forecast from 2022 and the observed weather before (the
stand-in, F157's caveat: "2019-2021 rows read the observed weather ... a live gain likely nearer
+1%"). I215's passing gain is carried by 2019-2021 (+2.0% to +2.5%) and is about 0 on 2022-2024. So
the gains that graduated (I214's two parts on the team board, I215's taxes on the passing and receiving boards)
are split here by era: 2019-2021 (observed) and 2022-2024 (forecast), same forecasts, weeks
resampled within each. No new pass rule: it sizes the flag, and can't kill a graduate on its own
(a gain carried by some seasons stays graduated, flagged small: the CEO, 2026-11-28).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n12_forecast_era.py > projects/retro/batches/n12_forecast_era.txt
"""

from __future__ import annotations

import polars as pl
from n12_common import TEST, base_cols, load, mix_rows, pct

from pcf.baselines.crude import yardstick as Y
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L

c = pl.col
WEATHER = ["wind", "cold", "precip"]
SCHEDULE = [k for k in D.TEAM_X if k not in WEATHER]
ERAS = {"2019-2021 (observed weather)": [2019, 2020, 2021], "2022-2024 (forecast)": [2022, 2023, 2024]}


def taxes(t: pl.DataFrame, part: list[str], tag: str) -> pl.DataFrame:
    frame = None
    for o in D.MIX:
        w = L.walk(mix_rows(t, o), o, [*base_cols(o), *D.TEAM_X], TEST, tax_cols=part)
        w = w.select("game_id", "team", c("tax").alias(f"env_{o}_{tag}"))
        frame = w if frame is None else frame.join(w, on=["game_id", "team"], how="full", coalesce=True)
    return frame


def by_era(board, f: pl.DataFrame, beside=()) -> str:
    out = []
    for lab, ss in ERAS.items():
        rows = board.features.filter(c("season").is_in(ss)).select(board.keys)
        r = Y.score_input(board, f, "era", fill=0.0, rows=rows, beside=beside)
        out.append(f"{lab} {pct(r['alone'])} (90%: {pct(r['alone_lo'])} to {pct(r['alone_hi'])})")
    return "; ".join(out)


def main() -> None:
    _, t = load()
    print("The graduates' gains by weather era (a check after the result)\n")
    team = Y.load_board("team", "next")
    for tag, part in (("weather", WEATHER), ("schedule", SCHEDULE), ("all", [*WEATHER, *SCHEDULE])):
        f = taxes(t, part, tag).join(team.features.select("game_id", "team"), on=["game_id", "team"], how="semi")
        print(f"- team board, {tag}: {by_era(team, f)}", flush=True)
    tx = taxes(t, list(D.TEAM_X), "tax")
    for name in ("passing", "receiving"):
        p = Y.load_board(name, "next")
        f = p.features.select(*p.keys, "team").join(tx, on=["game_id", "team"], how="left").drop("team")
        print(f"- {name} board, the four taxes beside participation: {by_era(p, f, ('participation',))}", flush=True)


if __name__ == "__main__":
    main()
