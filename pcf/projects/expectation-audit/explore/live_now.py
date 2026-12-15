# ruff: noqa: E501, E731
"""expectation-audit, the live-now check (2026-12-15; the CEO's decision: "use the next day play by play data").
context-live's own walk (2023-2024, trained on earlier seasons) with three field sets:
  situation   the situation alone (shipped for some outcomes)
  now         the situation plus the calls in next-day play-by-play: shotgun and no-huddle
  live        the shipped calls (FTN's, known 14 days after the game)
For each, the better of linear and trees on the test seasons (as the build's ladder did); the share of the
calls' gain that 'now' keeps = (situation - now) / (situation - live), in main loss.
Expected before the run (BRIEF, "What we expect"): now keeps about a third of the gain (80% none to two thirds)
for time to throw and depth of target.
Run from pcf/:  uv run python -u projects/expectation-audit/explore/live_now.py > projects/expectation-audit/explore/live_now.txt
"""

from pcf.core.seal import seal

seal()

import polars as pl

from pcf.experts.context_live import plays, run
from pcf.experts.context_live.outcomes import OUTCOMES

c = pl.col
plays.FIELD_SETS["now"] = plays.SITUATION + ["shotgun", "no_huddle"]
RUNGS = [run.Rung("0-base", None, "base")] + [run.Rung(f"{f}-{m}", f, m) for f in ("situation", "now", "live") for m in ("linear", "trees")]
data = run.load([2022, 2023, 2024])
rows = []
for o in OUTCOMES:
    if o.situation_only:
        continue
    frame, _ = run.walk(data, o, [2023, 2024], RUNGS)
    best = {}
    for f in ("situation", "now", "live"):
        a, b = f"{f}-linear", f"{f}-trees"
        best[f] = b if frame[f"{b}:loss"].sum() <= frame[f"{a}:loss"].sum() else a
    L = {f: frame[f"{best[f]}:loss"].sum() for f in best}
    gain_live = 100 * (1 - L["live"] / L["situation"])
    gain_now = 100 * (1 - L["now"] / L["situation"])
    cmp = run.paired(frame, best["now"], best["situation"])
    rows.append(dict(outcome=o.name, n=frame.height, sit_r2=run.share_removed(frame, best["situation"]), now_r2=run.share_removed(frame, best["now"]),
                     live_r2=run.share_removed(frame, best["live"]), live_gain=gain_live, now_gain=gain_now,
                     kept=(gain_now / gain_live if gain_live > 0 else None), now_beats_sit=cmp.beats, now_rung=best["now"]))
    print(rows[-1], flush=True)
with pl.Config(tbl_rows=30, tbl_cols=12, float_precision=2, tbl_width_chars=250):
    print(pl.DataFrame(rows))
