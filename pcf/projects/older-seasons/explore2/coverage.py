"""PLAN2 A1: share of plays with each field filled, by season. No repeat is computed here."""

from common2 import SEASONS, c, out, pl, read

PBP = ["season_type", "game_id", "play_id", "play_type", "pass_attempt", "sack", "qb_dropback", "qb_spike", "qb_kneel",
       "qb_scramble", "complete_pass", "interception", "pass_touchdown", "rush_attempt", "air_yards", "yards_after_catch",
       "cp", "cpoe", "xyac_mean_yardage", "qb_hit", "qb_hit_1_player_id", "receiver_player_id", "passer_player_id",
       "rusher_player_id", "tackled_for_loss", "tackle_for_loss_1_player_id", "pass_defense_1_player_id",
       "sack_player_id", "half_sack_1_player_id"]  # fmt: skip
rows = []
for s in SEASONS:
    p = read("pbp", s, PBP).filter(c("season_type") == "REG")
    att = p.filter((c("pass_attempt") == 1) & (c("sack") == 0))
    db = p.filter((c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) != 1) & (c("qb_kneel").fill_null(0) != 1))
    inc = att.filter((c("complete_pass") == 0) & (c("interception") == 0))
    comp = att.filter(c("complete_pass") == 1)
    run = p.filter((c("play_type") == "run") & c("rusher_player_id").is_not_null())
    sk = p.filter(c("sack") == 1)
    tfl = p.filter(c("tackled_for_loss") == 1)
    ex = read("ff_opportunity_rush", s, ["game_id", "play_id", "rushing_yards_exp"])
    exj = run.join(ex.with_columns(c("play_id").cast(p.schema["play_id"])), on=["game_id", "play_id"], how="left")
    f = lambda t, col: t[col].is_not_null().mean() if t.height else None
    rows.append({
        "season": s,
        "air_yards/att": f(att, "air_yards"), "cp/att": f(att, "cp"), "xyac/comp": f(comp, "xyac_mean_yardage"),
        "rec/comp": f(comp, "receiver_player_id"), "rec/incomp": f(inc, "receiver_player_id"),
        "rec/att": f(att, "receiver_player_id"), "passer/att": f(att, "passer_player_id"),
        "qbhit_rate/db": db["qb_hit"].mean(), "hit_named/hit": f(db.filter(c("qb_hit") == 1), "qb_hit_1_player_id"),
        "xrush/run": f(exj, "rushing_yards_exp"),
        "tfl_rate/run": run["tackled_for_loss"].mean(), "tfl_named/tfl": f(tfl, "tackle_for_loss_1_player_id"),
        "pd_named/incomp": f(inc, "pass_defense_1_player_id"),
        "sack_named/sack": sk.select((c("sack_player_id").is_not_null() | c("half_sack_1_player_id").is_not_null()).mean()).item(),
    })  # fmt: skip
t = pl.DataFrame(rows)
out("Share of plays with the field filled, regular season (rates named *_rate are event rates, not coverage)")
with pl.Config(tbl_rows=30, tbl_cols=20, float_precision=3, tbl_width_chars=250, tbl_hide_column_data_types=True):
    out(t)
out("\nsnap counts: seasons on disk from 2012 (nflverse); none before")
out("\nweekly rosters: rows per team-game by status")
for s in SEASONS:
    w = read("weekly_rosters", s).filter(c("game_type") == "REG")
    n = w.group_by("team", "week").len()["len"].mean()
    st = w.group_by("status").len().sort("len", descending=True).head(5)
    out(s, f"players/team-week {n:.1f};", ", ".join(f"{a} {b / w.height:.2f}" for a, b in st.iter_rows()),
        f"; gsis_id filled {w['gsis_id'].is_not_null().mean():.3f}")
