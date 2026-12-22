# ruff: noqa: E501
"""N27, I631: the scorecard's interval drawn by whole seasons, on the 2026 replay. Rules: N27_B_bets.md.
Run from pcf/ with PCF_DATA_DIR pointing at a COPY of the data: PYTHONPATH=src python projects/retro/batches/n27_i631.py <card before the change>"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

from pcf.core.seal import seal

seal()

from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway  # noqa: E402
from pcf.validation import ledger_score as L  # noqa: E402

c = pl.col
HERE = Path(__file__).resolve().parent
FIVE = ["vacated-live/snap_share", "vacated-live/carry_share", "line-play/line_run_next_game",
        "dline-play/front_run_next_game", "dline-play/matchup_stuff_next_game"]  # fmt: skip
lines: list[str] = []


def out(text: str = "") -> None:
    print(text, flush=True)
    lines.append(text)
    (HERE / "n27_i631.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


data = get_config().data_dir
assert data.resolve() != Path(__file__).resolve().parents[6] / "data"
cards = {
    "replay": L.scorecard("replay", data / "ledger" / "trial"),
    "live": L.scorecard("live", data / "pcf-data"),
}
out("== N27, I631: nothing else in the scorecard moves (before the change against after)")
week = ["interval_lo_x100", "interval_hi_x100"]
for name, card in cards.items():
    old = pl.read_parquet(Path(sys.argv[1]) / f"card_{name}_before.parquet").sort("model")
    new = card.sort("model").select(old.columns)
    rel = max(((new[k] - old[k]).abs() / old[k].abs()).max() for k in week)
    other = [k for k in old.columns if k not in week]
    num = [k for k in other if old[k].dtype.is_float()]
    drift = max(
        ((new[k] - old[k]).abs() / old[k].abs().clip(1e-12)).fill_null(0).max() for k in num
    )
    exact = [k for k in other if k not in num]
    same = new.select(exact).equals(old.select(exact)) and all(
        new[k].is_null().equals(old[k].is_null()) for k in num
    )
    out(
        f"  {name}: {card.height} models; names, counts and flags identical: {same}; other numbers differ by at most {drift:.0e} (float summing order); "
        f"week interval moved by up to {rel:.2%}"
    )
gw = Gateway()
spread = []
for m in FIVE:
    bt = L.backtest_weeks(m, gw)
    lows = [
        L.interval(L.backtest_weeks(m, gw), list(range(1, 14)), get_config().seed)[0]
        for _ in range(8)
    ]
    sorted_ = L.season_interval(bt, list(range(1, 14)), get_config().seed)
    again = [
        L.season_interval(L.backtest_weeks(m, gw), list(range(1, 14)), get_config().seed)
        for _ in range(8)
    ]
    spread.append(
        (
            m,
            len(set(lows)),
            (max(lows) - min(lows)) / min(lows),
            all(abs(u / v - 1) < 1e-9 for x in again for u, v in zip(x, sorted_, strict=True)),
        )
    )
out(
    "  why: backtest_weeks groups without keeping order, so `interval` (not touched here) draws differently each call. Eight calls, unchanged code:"
)
for m, n, r_, same in spread:
    out(
        f"    {m:<38} week low end: {n} different values, spread {r_:.2%} | season interval the same every time (to 1e-9): {same}"
    )

r = cards["replay"]
r.write_csv(HERE / "n27_i631_replay.csv")
out("\n== the five below their week interval (ROUND2, 2026-12-08), on today's outcomes")
inside = 0
for m in FIVE:
    x = r.filter(c("model") == m).row(0, named=True)
    ok = x["score_x100"] >= x["season_interval_lo_x100"]
    inside += ok
    out(
        f"  {m:<38} score {x['score_x100']:.4f} | weeks {x['interval_lo_x100']:.4f}-{x['interval_hi_x100']:.4f} "
        f"({'below' if x['score_x100'] < x['interval_lo_x100'] else 'inside'}) | seasons {x['season_interval_lo_x100']:.4f}-{x['season_interval_hi_x100']:.4f} "
        f"({'inside or above' if ok else 'below'})"
    )
out(
    f"  RULE: {inside} of 5 at or above the season interval's low end (at least 3) -> {'PASS' if inside >= 3 else 'FAIL'}"
)

for name, card in cards.items():
    s, lo, hi = c("score_x100"), c("interval_lo_x100"), c("interval_hi_x100")
    a, b = c("season_interval_lo_x100"), c("season_interval_hi_x100")
    n = card.select(
        below_w=(s < lo).sum(),
        above_w=(s > hi).sum(),
        below_s=(s < a).sum(),
        above_s=(s > b).sum(),
        width=((b - a) / (hi - lo)).median(),
    ).row(0, named=True)
    out(
        f"\n  {name}, all {card.height}: outside the week interval {n['below_w']} below, {n['above_w']} above; outside the season one "
        f"{n['below_s']} below, {n['above_s']} above; season interval {n['width']:.2f}x as wide at the median"
    )

out(
    "\n== reading: each backtest season's own score against the interval built from the other seasons (weeks 1-13, 2016-2024)"
)
gateway, seed = Gateway(), get_config().seed
hit = {"week": [], "season": []}
for m in r["model"]:
    bt = L.backtest_weeks(m, gateway).filter(c("week") <= 13)
    for t in sorted(bt["season"].unique().to_list()):
        own, rest = bt.filter(c("season") == t), bt.filter(c("season") != t)
        live = sorted(own["week"].unique().to_list())
        if rest["season"].n_unique() < 2 or rest.filter(c("week").is_in(live)).is_empty():
            continue
        score = own["loss"].sum() / own["rows"].sum()
        for name, f in (("week", L.interval), ("season", L.season_interval)):
            lo_, hi_ = f(rest, live, seed)
            hit[name].append(lo_ <= score <= hi_)
for name, h in hit.items():
    out(
        f"  {name} interval holds a left-out season {sum(h) / len(h):.1%} of {len(h)} model-seasons (90% nominal)"
    )
