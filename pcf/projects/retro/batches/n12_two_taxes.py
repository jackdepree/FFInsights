# ruff: noqa: E501
"""Night batch N12, environment v2: I214, two taxes, the weather's and the schedule's
(environment#F157: the schedule facts carry about a third of the yardstick gain).

The play-mix taxes (environment's linear rung for dropbacks, runs, pass rate over expected and
yards a play, fit walk-forward on every earlier season) split into two parts of the same fit:
- **weather:** wind, cold and precipitation;
- **schedule:** dome, turf, short and long rest (both sides), altitude and prime time.
Because the parts come from one linear fit, the two taxes add up to the whole tax exactly; their
*gains* needn't add, and the check says by how much they overlap.

Two places, each part alone and the whole:
1. **The yardstick's team yards board** (next game, 2019-2024), `score_input` with 19 copies, as
   environment's build did. **Disclosed: this half was already seen** (`environment/explore/
   env_build_yardstick.txt`, written after the build's result: weather +1.98%, schedule +0.86%,
   both +2.16%); the row's odds (2026-11-27) were written after it. It's rerun to confirm and to
   add the earlier season (2018, W14); only the earlier season is new.
2. **Pace's play-mix forecasts** (dropbacks and runs, `outputs/pace/*_full` walk-forward history,
   2016-2024): pace's forecast plus a slope times the part's tax, the slope fit walk-forward (no
   intercept) on the earlier seasons of pace's history, so 2017-2024 are scored. Against pace's
   forecast. Weeks resampled (1,000 draws). Copies: 19, the conditions shuffled among games of the
   same month and roof (environment's `game_copies`, the build's null), the taxes refit and the
   slope rewalked. Also the slope fixed at 1 (the tax added as it is, no fit) on 2016-2024.
   No earlier seasons: pace's history starts in 2016.

Discovery only. Gains per season (W13) to `n12_two_taxes_seasons.csv`. The 2025 vault is never read.

Odds (the row's, written 2026-11-27 before this test; not changed here): 75% both parts count on
the team board; 40% the schedule part adds nothing beside pace's own forecast (pace already reads
rest).

Pass rule (written before the run, 2026-11-29): a part **counts** on a board if its 90% interval
clears 0 and it beats all 19 copies. I214 graduates (the split ships as two saved taxes) if both
parts count on the team board. "The schedule part adds nothing beside pace" holds if the schedule
part counts for neither dropbacks nor runs beside pace (slope form). A part whose 2018 interval
sits below 0 is flagged (W14 as amended).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n12_two_taxes.py > projects/retro/batches/n12_two_taxes.txt
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import polars as pl
from n12_common import SEED, TEST, base_cols, board_seasons, load, mix_rows, pct

from pcf.baselines.crude import yardstick as Y
from pcf.config import get_config
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
OUT = Path(__file__).with_name("n12_two_taxes_seasons.csv")
WEATHER = ["wind", "cold", "precip"]
SCHEDULE = [k for k in D.TEAM_X if k not in WEATHER]
PARTS = {"weather": WEATHER, "schedule": SCHEDULE, "all": [*WEATHER, *SCHEDULE]}
PACE = {"dropbacks": "dropbacks_full", "runs": "runs_full"}


def tax(t: pl.DataFrame, o: str, part: list[str]) -> pl.DataFrame:
    x = mix_rows(t, o)
    w = L.walk(x, o, [*base_cols(o), *D.TEAM_X], TEST, tax_cols=part)
    return w.select("game_id", "team", "tax")


def taxes(t: pl.DataFrame, part: list[str], tag: str) -> pl.DataFrame:
    frame = None
    for o in D.MIX:
        w = tax(t, o, part).rename({"tax": f"env_{o}_{tag}"})
        frame = w if frame is None else frame.join(w, on=["game_id", "team"], how="full", coalesce=True)
    return frame


def pace_history(o: str) -> pl.DataFrame:
    root = Path(get_config().data_dir) / "outputs" / "pace" / PACE[o]
    (path,) = list(root.glob("*/history.parquet"))
    return pl.read_parquet(path).select("game_id", "team", pace="mean")


def with_slope(j: pl.DataFrame, fixed: bool = False) -> pl.DataFrame:
    """pace + b * tax, b fit (no intercept) on earlier seasons of the same frame."""
    out = []
    for s in sorted(j["season"].unique()):
        te = j.filter(c("season") == s)
        if fixed:
            b = 1.0
        else:
            tr = j.filter(c("season") < s)
            if tr.is_empty():
                continue
            r, z = (tr["y"] - tr["pace"]).to_numpy(), tr["tax"].to_numpy()
            b = float(z @ r / (z @ z))
        out.append(te.with_columns(mean=c("pace") + b * c("tax"), b=pl.lit(b)))
    return pl.concat(out)


def pace_frame(t: pl.DataFrame, o: str, part: list[str], hist: pl.DataFrame) -> pl.DataFrame:
    y = t.select("game_id", "team", "season", "week", y=c(o))
    return hist.join(tax(t, o, part), on=["game_id", "team"], how="inner").join(y, on=["game_id", "team"], how="inner").drop_nulls(["pace", "tax", "y"])


def main() -> None:
    g, t = load()
    per = []
    print("I214: the play-mix tax split into a weather part and a schedule part\n")
    print(f"weather: {', '.join(WEATHER)}; schedule: {', '.join(SCHEDULE)}\n")
    # 1. the team yards board
    print("## 1. The yardstick's team yards board (next game; disclosed: 2019-2024 already seen in environment's build)")
    board = Y.load_board("team", "next")
    early = dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})
    team = {}
    for tag, part in PARTS.items():
        f = taxes(t, part, tag).join(board.features.select("game_id", "team"), on=["game_id", "team"], how="semi")
        r = Y.score_input(board, f, f"environment {tag}", fill=0.0, copies=S.COPIES, seed=2026)
        e = Y.score_input(early, f, f"environment {tag} 2018", fill=0.0)
        team[tag] = (r, e)
        flag = "  EARLIER REVERSES" if r["counts"] and e["alone_hi"] < 0 else ""
        print(f"- {tag}: 2019-2024 {pct(r['alone'])} (90%: {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; 2018 {pct(e['alone'])} (90%: {pct(e['alone_lo'])} to {pct(e['alone_hi'])}){flag}", flush=True)
        for s, v in board_seasons(board, f, fill=0.0).items():
            per.append({"board": "team", "part": tag, "season": s, "gain": v})
    w, s_, a = (team[k][0]["alone"] for k in ("weather", "schedule", "all"))
    print(f"  the parts' gains add to {pct(w + s_)} against the whole's {pct(a)}: overlap {100 * (w + s_ - a):+.2f} points")
    # 2. beside pace
    print("\n## 2. Beside pace's own forecast (pace + slope x tax; slope walk-forward, 2017-2024; weeks resampled)")
    gcopies = S.game_copies(g, SEED)
    tcopies = [S.team_copy(t, k) for k in gcopies]
    pace_res = {}
    for o in PACE:
        hist = pace_history(o)
        for tag, part in PARTS.items():
            j = pace_frame(t, o, part, hist)
            new = with_slope(j)
            base = new.with_columns(mean=c("pace"))
            gg = L.gain(new, base, seed=SEED)
            fx = with_slope(j, fixed=True)
            gf = L.gain(fx, fx.with_columns(mean=c("pace")), seed=SEED)
            cp = []
            for tc in tcopies:
                jc = pace_frame(tc, o, part, hist)
                nc = with_slope(jc)
                cp.append(L.gain(nc, nc.with_columns(mean=c("pace")), seed=SEED, draws=10).share)
            counts = gg.clear() and gg.share > max(cp)
            pace_res[(o, tag)] = (gg, counts)
            bs = new.group_by("season").agg(c("b").first()).sort("season")["b"].to_list()
            print(f"- {D.LABEL[o]}, {tag}: {gg.fmt()}; copies' best {pct(max(cp))}; counts {counts}; slope {np.mean(bs):.2f} ({min(bs):.2f} to {max(bs):.2f}); the tax as it is (slope 1, 2016-2024) {gf.fmt()}", flush=True)
            for s, v in L.by_season(new, base).items():
                per.append({"board": f"pace {o}", "part": tag, "season": s, "gain": v})
        w, s_, a = (pace_res[(o, k)][0].share for k in ("weather", "schedule", "all"))
        print(f"  the parts' gains add to {pct(w + s_)} against the whole's {pct(a)}")
    pl.DataFrame(per).write_csv(OUT)
    both = team["weather"][0]["counts"] and team["schedule"][0]["counts"]
    nothing = not any(pace_res[(o, "schedule")][1] for o in PACE)
    print(f"\n== both parts count on the team board: {both} -> {'GRADUATES' if both else 'killed'}")
    print(f"== the schedule part adds nothing beside pace (counts for neither dropbacks nor runs): {nothing}")


if __name__ == "__main__":
    main()
