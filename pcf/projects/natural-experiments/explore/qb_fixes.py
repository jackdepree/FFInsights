# ruff: noqa: E501
"""QB benchings listed as injuries (METHOD2 §6). Reads no outcome.

Writes qb_fixes.csv (the rows moved, with the evidence), qb_doubtful.csv (healthy-looking but
left alone) and changes2.csv (stage 1's table with the fixes; stage 1's own file is not touched).
Run after events.py, from pcf/: python projects/natural-experiments/explore/qb_fixes.py
"""

from __future__ import annotations

import polars as pl

from common import HERE, c, part, team, team_games

tg = team_games(2012)
game = {(r["team"], r["season"], r["k"]): r for r in tg.iter_rows(named=True)}
x = pl.read_csv(HERE / "changes.csv", infer_schema_length=None).filter((c("kind") == "A") & (c("role") == "QB"))
inj = part("player_game", "injury", 2016)
status = part("roster_week", "status", 2016, ["gsis_id", "game_id", "status"])
gs = part("player_game", "game_status", 2019, ["gsis_id", "game_id", "status"])
hurt = set(part("player_game", "injured", 2016, ["gsis_id", "game_id"]).iter_rows())
sn = part("player_game", "snaps", 2016, ["gsis_id", "game_id", "offense_snaps", "offense_pct"])


def keyed(df: pl.DataFrame) -> dict:
    return {(r["gsis_id"], r["game_id"]): r for r in df.sort("gsis_id", "game_id").iter_rows(named=True)}


inj, status, gs, sn = keyed(inj), keyed(status), keyed(gs), keyed(sn)
cols = next(iter(inj.values())).keys()
rows = []
for r in x.sort("season", "week", "team").iter_rows(named=True):
    t, s, k, g = r["team"], r["season"], r["k"], r["who_id"]
    now, prev = game[(t, s, k)]["game_id"], game[(t, s, k - 1)]["game_id"]
    i = inj.get((g, now)) or {}
    rows.append({"season": s, "week": r["week"], "k": k, "team": t, "who_id": g, "who": r["who"], "graded": r["graded"],
                 "report_status": i.get("report_status"), "report_injury": i.get("report_primary_injury"), "practice_injury": i.get("practice_primary_injury"), "practice_status": i.get("practice_status"),
                 "on_report": bool(i), "roster": (status.get((g, now)) or {}).get("status"), "game_status": (gs.get((g, now)) or {}).get("status"),
                 "hurt_prev": (g, prev) in hurt, "prev_pct": (sn.get((g, prev)) or {}).get("offense_pct"), "now_snaps": (sn.get((g, now)) or {}).get("offense_snaps")})
d = pl.DataFrame(rows, infer_schema_length=None).filter(c("season") >= 2016)  # the graded years
text = ["report_status", "report_injury", "practice_injury", "practice_status"]
no_entry = pl.all_horizontal([c(k).is_null() for k in text])
no_reserve = (c("roster").fill_null("") != "RES") & (c("game_status").fill_null("") != "RES")
last = tg.group_by("team", "season").agg(last_week=c("week").max())
d = d.join(last, on=["team", "season"], how="left", maintain_order="left").with_columns(final_week=c("week") == c("last_week")).drop("last_week", "on_report")
fixes = d.filter(no_entry & no_reserve & ~c("hurt_prev"))
# looks healthy by some sign, but a report entry or a mention the week before keeps the label
doubt = d.filter(~(no_entry & no_reserve & ~c("hurt_prev")) & no_reserve & (no_entry | (c("report_status").is_null() & ~c("practice_status").fill_null("").str.starts_with("Did Not")) | c("practice_injury").fill_null("").str.starts_with("Not injury")))
fixes.write_csv(HERE / "qb_fixes.csv")
doubt.write_csv(HERE / "qb_doubtful.csv")

full = pl.read_csv(HERE / "changes.csv", infer_schema_length=None)
keys = {(r["team"], r["season"], r["k"], r["who_id"]) for r in fixes.iter_rows(named=True)}
hit = pl.Series("hit", [r["kind"] == "A" and r["role"] == "QB" and (r["team"], r["season"], r["k"], r["who_id"]) in keys for r in full.iter_rows(named=True)])
full = full.with_columns(kind=pl.when(hit).then(pl.lit("H")).otherwise(c("kind")), role=pl.when(hit).then(pl.lit("QB benched")).otherwise(c("role")), reason=pl.when(hit).then(pl.lit("benched")).otherwise(c("reason")))
full.write_csv(HERE / "changes2.csv")
assert int(hit.sum()) == fixes.height
print("QB health rows checked", d.height, "moved", fixes.height, "doubtful left", doubt.height)
for name, t in (("MOVED", fixes), ("LEFT", doubt)):
    for r in t.select("season", "week", "team", "who", "report_status", "practice_injury", "practice_status", "roster", "hurt_prev", "final_week").iter_rows():
        print(name, r)
