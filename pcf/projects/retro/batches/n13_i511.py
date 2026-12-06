# ruff: noqa: E501
"""N13 / I511: is the 2021 shift in a DL's absence a change in the pressure measure? N8b's absence frame
(team-season fixed effect, every absence at once) on outcomes outside the context model: sack rate and PFR's
pressures a dropback. The step is the extra cost per missing starter from 2021 (one fit, an xs x late term; 90% from
resampled team-seasons). Pass rule: N13_bets.md (committed 5fd02f4). Run from pcf/."""

from __future__ import annotations

import sys

from pcf.core.seal import seal

seal()

import polars as pl  # noqa: E402

sys.path.insert(0, "projects/retro/batches")
import n8b_lib as L  # noqa: E402  (calls seal() too; reads filter at the read)

c = pl.col
OUT: list[str] = []


def say(s=""):
    print(s)
    OUT.append(s)


f, _, _ = L.build("defense")
sk = L.db.group_by("game_id", team="defteam").agg(sacks=c("sack").sum(), pres=c("pres").sum(), pres_n=c("pres").count())
pfr = (
    L.rd(L.B + "interim/dline_play_build/def_player_games.parquet")
    .group_by("game_id", "team")
    .agg(pfr=c("pfr_def_def_pressures").sum(), have=c("pfr_def_def_pressures").count())
    .filter(c("have") > 0)
)
f = f.rename({"y": "poe_rate"}).join(sk, on=["game_id", "team"], how="left").join(pfr, on=["game_id", "team"], how="left")
OUTCOMES = {
    "pressure over expected (the original)": c("poe_rate"),
    "participation's raw pressure rate": c("pres") / c("pres_n"),
    "sack rate": c("sacks") / c("n"),
    "PFR pressures a dropback (2018 on)": pl.when(c("season") >= 2018).then(c("pfr") / c("n")),
}
rows = []
for name, expr in OUTCOMES.items():
    d = f.with_columns(y=expr).filter(c("y").is_finite()).with_columns(late=(c("season") >= 2021).cast(pl.Float64))
    d = d.with_columns(xs_late=c("xs") * c("late"))
    first = int(d["season"].min())
    say(f"== {name}: {d.height:,} team-games, mean {100 * (d['y'] * d['n']).sum() / d['n'].sum():.2f} points")
    for lab, q in ((f"{first}-2020", d.filter(c("season") <= 2020)), ("2021-2024", d.filter(c("season") >= 2021))):
        b, lo, hi, _ = L.wfit(q, ["xs"])
        say(f"  a missing DL starter, {lab}: {100 * b[0]:+.2f} points ({100 * lo[0]:+.2f} to {100 * hi[0]:+.2f})")
        rows.append({"outcome": name, "term": "xs", "season": lab, "pts": 100 * b[0], "lo": 100 * lo[0], "hi": 100 * hi[0]})
    b, lo, hi, _ = L.wfit(d, ["xs", "xs_late"], nboot=2000)
    say(f"  the step from 2021: {100 * b[1]:+.2f} points ({100 * lo[1]:+.2f} to {100 * hi[1]:+.2f})")
    rows.append({"outcome": name, "term": "step", "season": "pooled", "pts": 100 * b[1], "lo": 100 * lo[1], "hi": 100 * hi[1]})
    per = []
    for s in range(first, 2025):
        b, lo, hi, _ = L.wfit(d.filter(c("season") == s), ["xs"], nboot=300)
        per.append(f"{s} {100 * b[0]:+.2f}")
        rows.append({"outcome": name, "term": "xs", "season": str(s), "pts": 100 * b[0], "lo": 100 * lo[0], "hi": 100 * hi[0]})
    say("  by season: " + ", ".join(per))
say("== added after the result (not in the odds): the same games, participation's rate less PFR's, 2018 on")
both = f.filter(c("season") >= 2018, c("pfr").is_not_null(), c("pres_n") > 0)
level = (both["pres"].sum() / both["pres_n"].sum()) / (both["pfr"].sum() / both["n"].sum())
for name, k in (("participation less PFR", 1.0), (f"participation less PFR x {level:.2f} (matched levels)", level)):
    d = both.with_columns(y=c("pres") / c("pres_n") - k * c("pfr") / c("n"), late=(c("season") >= 2021).cast(pl.Float64))
    d = d.with_columns(xs_late=c("xs") * c("late"))
    b, lo, hi, _ = L.wfit(d, ["xs", "xs_late"], nboot=2000)
    say(f"  {name}: the step from 2021 {100 * b[1]:+.2f} points ({100 * lo[1]:+.2f} to {100 * hi[1]:+.2f}); 2018-2020 gap {100 * b[0]:+.2f} ({100 * lo[0]:+.2f} to {100 * hi[0]:+.2f})")
    rows.append({"outcome": name, "term": "step", "season": "pooled", "pts": 100 * b[1], "lo": 100 * lo[1], "hi": 100 * hi[1]})
pl.DataFrame(rows).write_csv("projects/retro/batches/n13_i511_seasons.csv")
open("projects/retro/batches/n13_i511.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
