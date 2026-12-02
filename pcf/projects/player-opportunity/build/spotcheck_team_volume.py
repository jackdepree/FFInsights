# ruff: noqa: E501
"""The CEO's spot-check (2026-12-01: "Yes, the spot checks should be those suggested for."):
rung 2's team volume, the opponent's last 8 allowed, the composite's biggest gain (F341).

1. The rows: what the team walk reads and makes for a few real team-games.
2. The point-in-time check: each window recomputed by hand from games with an earlier kickoff.
3. The weights each test season (football sense: more allowed by the opponent, more volume).
4. The alternative: the team walk with its own last 8 only (no opponent), at the team level and
   through rung 2 at the player level, so the opponent's own share of rung 2's +1.91% shows.
5. What would change the answer: by week of season (the windows cross seasons in weeks 1-8),
   and by season (W13).

Run from pcf/:  python projects/player-opportunity/build/spotcheck_team_volume.py > projects/player-opportunity/build/spotcheck_team_volume.txt
"""

from __future__ import annotations

import json

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import run as RUN

c = pl.col
OWN = ["team_targets_r", "team_carries_r"]


def gain_line(t, a, b, y, label, R):
    ea, eb = (t[a] - t[y]) ** 2, (t[b] - t[y]) ** 2
    g = M.gain(ea.to_numpy(), eb.to_numpy(), (t["team"] + t["season"].cast(pl.String)).to_numpy(), RUN.SEED)
    per = M.by_season(ea.to_numpy(), eb.to_numpy(), t["season"].to_numpy())
    R(f"  {label:60s} {RUN.pct(g[0])} (90% {RUN.pct(g[1])} to {RUN.pct(g[2])}) [{' '.join(f'{s % 100:02d}:{100 * v:+.1f}' for s, v in per.items())}] n={t.height:,}")
    return g


def main() -> None:
    R = RUN.Report()
    d, t = B.rows()
    test = B.TEST
    R("# Spot-check: rung 2's team volume (the opponent's last 8 allowed), 2019-2024")
    # 1. the rows
    sat = {y: B.team_walk(t, y, B.TEAM_BASE[y], test) for y in ("team_targets", "team_carries")}
    own = {y: B.team_walk(t, y, OWN, test).rename({f"{y}_hat": f"{y}_own"}) for y in ("team_targets", "team_carries")}
    tt = t.filter(c("season").is_in(test))
    for y in ("team_targets", "team_carries"):
        tt = tt.join(sat[y], on=["game_id", "team"], how="left").join(own[y], on=["game_id", "team"], how="left")
    ex = tt.filter(c("season") == 2023, c("week") == 10).sort("team").head(4)
    R("\n## 1. The rows (2023 week 10, first four teams): own last 8, the opponent's last 8 allowed, the forecast, the outcome")
    for r in ex.iter_rows(named=True):
        R(f"  {r['team']} v {r['opponent']}: targets own {r['team_targets_r']:.1f}, opp allowed {r['o_a_targets_r']:.1f} -> {r['team_targets_hat']:.1f} (own only {r['team_targets_own']:.1f}); actual {r['team_targets']:.0f} | carries own {r['team_carries_r']:.1f}, opp allowed {r['o_a_carries_r']:.1f} -> {r['team_carries_hat']:.1f} (own only {r['team_carries_own']:.1f}); actual {r['team_carries']:.0f}")
    # 2. point in time: recompute by hand from earlier kickoffs
    R("\n## 2. Point in time: each window recomputed from games with an earlier kickoff (500 random test team-games)")
    base = t.select("game_id", "team", "opponent", "kickoff", "team_targets", "team_carries")
    allowed = base.select("game_id", team="opponent", a_targets="team_targets")
    base = base.join(allowed, on=["game_id", "team"], how="left")
    smp = tt.sample(500, seed=RUN.SEED)
    bad = 0
    for r in smp.iter_rows(named=True):
        mine = base.filter(c("team") == r["team"], c("kickoff") < r["kickoff"]).sort("kickoff").tail(8)
        opp = base.filter(c("team") == r["opponent"], c("kickoff") < r["kickoff"]).sort("kickoff").tail(8)
        ok1 = abs(mine["team_targets"].mean() - r["team_targets_r"]) < 1e-6
        ok2 = abs(opp["a_targets"].mean() - r["o_a_targets_r"]) < 1e-6
        bad += not (ok1 and ok2)
    R(f"  mismatches: {bad} of 500 (0 means every window holds only games before kickoff, the last 8 of each side)")
    # 3. the weights
    R("\n## 3. The weights each test season (least squares on every earlier season from 2013, with an intercept)")
    for y in ("team_targets", "team_carries"):
        for s in test:
            tr = t.drop_nulls([*B.TEAM_BASE[y], y]).filter(c("season").is_between(F.FIRST, s - 1))
            X = np.column_stack([np.ones(tr.height), tr.select(B.TEAM_BASE[y]).to_numpy().astype(float)])
            b = np.linalg.lstsq(X, tr[y].to_numpy().astype(float), rcond=None)[0]
            R(f"  {y:13s} {s}: intercept {b[0]:+.2f}; own targets {b[1]:+.3f}, own carries {b[2]:+.3f}, opp allowed targets {b[3]:+.3f}, opp allowed carries {b[4]:+.3f}")
    # 4. the alternative at the team level
    R("\n## 4. The alternative: own last 8 only (no opponent). Team level, share of own-only's squared error removed")
    for y in ("team_targets", "team_carries"):
        x = tt.drop_nulls([f"{y}_hat", f"{y}_own", y])
        gain_line(x, f"{y}_hat", f"{y}_own", y, f"{y}: with the opponent against own only", R)
        x = x.with_columns(prev=c(f"{y}_r"))
        gain_line(x, f"{y}_own", "prev", y, f"{y}: own only (fit) against the raw last-8 mean", R)
    # ... and at the player level, through rung 2
    R("\n  Player level, rung 2 Saturday (shipped) against rung 2 with own-only team volume, games he played 2019-2024:")
    a = json.loads((F.cache_dir() / "picks.json").read_text(encoding="utf-8"))["a_mode"]
    dh = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    # own-only team volume (with_team_hat always adds the opponent's columns, so built here)
    for yv in ("team_targets", "team_carries"):
        w = B.team_walk(t, yv, OWN, list(range(2014, 2025))).rename({f"{yv}_hat": f"{yv}_own"})
        dh = dh.join(w, on=["game_id", "team"], how="left").with_columns(c(f"{yv}_own").fill_null(c(f"{yv}_r")))
    chk = dh.filter(c("season").is_in(test)).select((c("team_targets_own") - c("team_targets_sat")).abs().mean()).item()
    R(f"  (check: own-only and shipped team targets differ by {chk:.2f} a game on average)")
    y = dh.select(*B.KEYS, "season", "played", "targets", "carries", "opps", "team_season")
    r2s = B.rung_preds(dh, 1, a, test, 2016, team="_sat")
    r2o = B.rung_preds(dh, 1, a, test, 2016, team="_own")
    r1 = B.rung_preds(dh, 1, a, test, 2016)
    played = c("played") & c("season").is_in(test)
    RUN.compare(r2s, r2o, y, played, "rung 2 Saturday against rung 2 own-only volume", R)
    RUN.compare(r2o, r1, y, played, "rung 2 own-only volume against rung 1", R)
    RUN.compare(r2s, r1, y, played, "rung 2 Saturday against rung 1 (the shipped gain)", R)
    # 5. by week of season
    R("\n## 5. By week of season (the windows reach into last season through week 8): the opponent's part at the team level")
    for lo, hi in ((1, 4), (5, 8), (9, 13), (14, 22)):
        for yv in ("team_targets", "team_carries"):
            x = tt.filter(c("week").is_between(lo, hi)).drop_nulls([f"{yv}_hat", f"{yv}_own", yv])
            gain_line(x, f"{yv}_hat", f"{yv}_own", yv, f"weeks {lo}-{hi}, {yv}", R)
    print("\n(the Report's per-season rows are not saved: this is a reading)")


if __name__ == "__main__":
    main()
