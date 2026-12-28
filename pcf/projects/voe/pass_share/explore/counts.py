# ruff: noqa: E501
"""How much data each pass-sharing design has: counts only, no outcome compared between groups
(PLAN.md). Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR set. Writes
<data>/interim/voe_share_design/counts.txt.
"""

from __future__ import annotations

import polars as pl

from pcf.config import get_config

c = pl.col
interim = get_config().zone("interim")
tables = interim.parent / "tables"
out_dir = interim / "voe_share_design"
out_dir.mkdir(parents=True, exist_ok=True)
lines: list[str] = []


def say(title: str, f: pl.DataFrame | str) -> None:
    lines.append(f"\n== {title}\n{f}")


def read(t: str, lo: int = 2016) -> pl.DataFrame:
    fs = sorted((tables / t).glob("season=*/*.parquet")) or sorted((tables / t).rglob("*.parquet"))
    f = pl.concat([pl.read_parquet(x) for x in fs], how="diagonal_relaxed")
    return f.filter(c("season").is_between(lo, 2024))


def by(f: pl.DataFrame, col: str | None = None, val: pl.Expr | None = None) -> pl.DataFrame:
    """Rows (or `val`) by season, one column per value of `col`."""
    val = pl.len() if val is None else val
    if col is None:
        return f.group_by("season").agg(val.alias("n")).sort("season")
    t = f.group_by("season", col).agg(val.alias("n"))
    return t.pivot(on=col, index="season", values="n", sort_columns=True).sort("season")


plays = pl.read_parquet(interim / "voe" / "plays.parquet").filter(c("season") <= 2024)
week = read("roster_week")
pos = (
    week.drop_nulls("position")
    .group_by("gsis_id", "season")
    .agg(p=c("position").mode().sort().first())
    .with_columns(p=pl.when(c("p").is_in(["WR", "TE", "QB"])).then("p")
                  .when(c("p").is_in(["RB", "FB"])).then(pl.lit("RB")).otherwise(pl.lit("other")),
                  season=c("season").cast(pl.Int32))
)  # fmt: skip
passes = plays.filter((c("pass") == 1) & (c("season") >= 2016)).with_columns(c("season").cast(pl.Int32))
tg = passes.drop_nulls("receiver_player_id").join(
    pos, left_on=["receiver_player_id", "season"], right_on=["gsis_id", "season"], how="left"
).with_columns(c("p").fill_null("other"))

say("pass plays", passes.group_by("season").agg(
    pass_plays=pl.len(), targeted=c("receiver_player_id").is_not_null().sum(),
    sacks=(c("sack") == 1).sum(), no_target_no_sack=(c("receiver_player_id").is_null() & (c("sack") != 1)).sum()).sort("season"))  # fmt: skip
say("targets by receiver position", by(tg, "p"))
say("completions by receiver position", by(tg.filter(c("complete_pass") == 1), "p"))
say("interceptions on a target, by position", by(tg.filter(c("interception") == 1), "p"))
say("targets with 20+ air yards, by position", by(tg.filter(c("air_yards") >= 20), "p"))
say("completions under 10 air yards, by position (H406's plays)",
    by(tg.filter((c("complete_pass") == 1) & (c("air_yards") < 10)), "p"))
say("of those, gaining 30+ yards", by(tg.filter((c("complete_pass") == 1) & (c("air_yards") < 10) & (c("yards_gained") >= 30)), "p"))

ftn = read("play/ftn", 2022).select("game_id", c("play_id").cast(pl.Int64), "is_contested_ball", "is_catchable_ball", "is_drop")
charted = tg.filter(c("season") >= 2022).join(ftn, on=["game_id", "play_id"])
say("charted targets 2022-2024", by(charted, "p"))
say("contested targets with 20+ air yards (H405's plays)", by(charted.filter(c("is_contested_ball") & (c("air_yards") >= 20)), "p"))
say("charted drops", by(charted.filter(c("is_drop")), "p"))
say("completions: charted catchable or not", by(charted.filter(c("complete_pass") == 1), "is_catchable_ball"))

part = read("play/participation").select("game_id", c("play_id").cast(pl.Int64), "time_to_throw")
comp = tg.filter(c("complete_pass") == 1).join(part, on=["game_id", "play_id"], how="left")
say("completions with expected YAC and time to throw (I1627)", comp.group_by("season").agg(
    completions=pl.len(), with_xyac=c("pcf_xyac").count(), with_time=c("time_to_throw").count()).sort("season"))  # fmt: skip

# ------------------------------------------------------------ absences
inj = read("player_game/injury").select("gsis_id", "game_id", "report_status")
health = pl.concat([
    inj.filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id"),
    week.filter(c("status").is_in(["RES", "PUP", "RSN"])).select("gsis_id", "game_id"),
]).unique().with_columns(hurt=pl.lit(True))  # fmt: skip
games = passes.select("game_id", "season", "week", team="posteam").unique()

# quarterbacks: a game's starter here is its top passer
top = (passes.drop_nulls("passer_player_id").group_by("game_id", "season", "week", team="posteam", gsis_id="passer_player_id")
       .len().sort(["len", "gsis_id"], descending=[True, False]).group_by("game_id", "team", maintain_order=True).first())  # fmt: skip
starter = (top.group_by("team", "season", "gsis_id").len().filter(c("len") >= 4)
           .sort(["len", "gsis_id"], descending=[True, False]).group_by("team", "season", maintain_order=True).first()
           .select("team", "season", s="gsis_id"))  # fmt: skip
threw = passes.drop_nulls("passer_player_id").select("game_id", s="passer_player_id").unique().with_columns(threw=pl.lit(True))
sg = games.join(starter, on=["team", "season"]).join(threw, on=["game_id", "s"], how="left").join(
    health, left_on=["s", "game_id"], right_on=["gsis_id", "game_id"], how="left")
miss = sg.filter(c("threw").is_null() & c("hurt").is_not_null()).join(top.select("game_id", "team", b="gsis_id"), on=["game_id", "team"])
say("team-seasons with a usual starting QB (4+ games as top passer)", by(starter))
say("games the usual QB missed: all, and of those for health", sg.filter(c("threw").is_null()).group_by("season").agg(
    missed=pl.len(), health=c("hurt").is_not_null().sum()).sort("season"))  # fmt: skip
say("team-seasons with a health absence", by(miss.select("team", "season").unique()))

# receivers of both passers
pt = passes.drop_nulls(["receiver_player_id", "passer_player_id"]).select(
    "game_id", "season", team="posteam", q="passer_player_id", r="receiver_player_id")
with_s = pt.join(starter, on=["team", "season"]).filter(c("q") == c("s")).group_by("team", "season", "s", "r").len("n_s")
with_b = (pt.join(miss.select("game_id", "team", "s", "b"), on=["game_id", "team"]).filter(c("q") == c("b"))
          .group_by("team", "season", "s", "b", "r").len("n_b"))  # fmt: skip
both = with_s.join(with_b, on=["team", "season", "s", "r"]).join(
    pos, left_on=["r", "season"], right_on=["gsis_id", "season"], how="left").with_columns(c("p").fill_null("other"))
for k in (3, 5, 10):
    x = both.filter((c("n_s") >= k) & (c("n_b") >= k))
    say(f"I1625 receiver x backup cells with {k}+ targets from each, by position", by(x, "p"))
    say(f"  their targets from the backup", by(x, "p", c("n_b").sum()))
x5 = both.filter((c("n_s") >= 5) & (c("n_b") >= 5))
say("I1625 episodes (team-season x backup) with such a cell", by(x5.select("team", "season", "b").unique()))
prior = pl.concat([
    plays.drop_nulls("passer_player_id").filter(c("season") < s).group_by(gsis_id="passer_player_id").len("before")
    .with_columns(season=pl.lit(s, pl.Int32)) for s in range(2016, 2025)])  # fmt: skip
ep = x5.select("team", "season", "b", "s").unique()
for who in ("s", "b"):
    ep = ep.join(prior.rename({"gsis_id": who, "before": f"before_{who}"}), on=[who, "season"], how="left")
say("I1625 episodes by dropbacks seen before the season", ep.group_by("season").agg(
    episodes=pl.len(), starter_100=(c("before_s") >= 100).sum(), backup_100=(c("before_b") >= 100).sum(),
    backup_none=c("before_b").is_null().sum()).sort("season"))  # fmt: skip

# usual receivers: 15%+ of team targets over 4+ earlier games he played
played = week.select("gsis_id", "game_id", "status", "team", season=c("season").cast(pl.Int32), week=c("week").cast(pl.Int32))
on = pl.read_parquet(interim / "voe" / "on_field.parquet").filter(c("side") == "offense")
onc = on.group_by("game_id", "gsis_id").len("snaps")
tgn = pt.group_by("game_id", "r").len("tg").rename({"r": "gsis_id"})
team_t = pt.group_by("game_id").len("x")  # both teams; replaced below
team_t = pt.group_by("game_id", "team").len("team_tg")
h = (played.join(games.select("game_id", "team"), on=["game_id", "team"])
     .join(onc, on=["game_id", "gsis_id"], how="left").join(tgn, on=["game_id", "gsis_id"], how="left")
     .join(team_t, on=["game_id", "team"], how="left")
     .with_columns(active=c("snaps").is_not_null(), tg=c("tg").fill_null(0))
     .sort("gsis_id", "team", "season", "week"))  # fmt: skip
key = ["gsis_id", "team", "season"]
h = h.with_columns(
    g_before=c("active").cast(pl.Int32).cum_sum().over(key) - c("active").cast(pl.Int32),
    t_before=(c("tg") * c("active")).cum_sum().over(key) - c("tg") * c("active"),
    tt_before=(c("team_tg") * c("active")).cum_sum().over(key) - c("team_tg") * c("active"),
)
usual = h.filter((c("g_before") >= 4) & (c("t_before") / c("tt_before") >= 0.15)).join(
    pos, on=["gsis_id", "season"], how="left").with_columns(c("p").fill_null("other"))
rm = usual.filter(~c("active")).join(health, on=["gsis_id", "game_id"])
say("I1626 health-missed games by a usual receiver, by position", by(rm, "p"))
say("I1626 receiver-seasons with such a game", by(rm.unique(key), "p"))
# same passer with and without
qg = pt.group_by("game_id", "team", "q").len("qn").filter(c("qn") >= 10)
pres = usual.select(key + ["p"]).unique().join(h.select(key + ["game_id", "active"]), on=key).join(
    health, on=["gsis_id", "game_id"], how="left").join(qg, on=["game_id", "team"])
cells = pres.group_by(key + ["p", "q"]).agg(with_=c("active").sum(), without=((~c("active")) & c("hurt").is_not_null()).sum())
for k in (1, 2, 4):
    x = cells.filter((c("with_") >= 4) & (c("without") >= k))
    say(f"I1626 receiver x passer cells, 4+ games with him and {k}+ without for health", by(x, "p"))
    say("  games without", by(x, "p", c("without").sum()))

# ------------------------------------------------------------ in-game exits (I1650)
hurt_in = read("player_game/injured").select("gsis_id", "game_id", "injured_play")
pp = passes.drop_nulls("passer_player_id").select("game_id", "season", "play_id", team="posteam", q="passer_player_id").sort("game_id", "team", "play_id")
first_q = pp.group_by("game_id", "team", maintain_order=True).first().select("game_id", "season", "team", s="q")
span = pp.join(first_q.select("game_id", "team", "s"), on=["game_id", "team"]).group_by("game_id", "season", "team", "s").agg(
    last_s=c("play_id").filter(c("q") == c("s")).max())
after = pp.join(span, on=["game_id", "season", "team"]).filter(c("play_id") > c("last_s")).group_by("game_id", "season", "team", "s").agg(
    after=pl.len(), before=c("last_s").first())
next_out = games.sort("team", "season", "week").with_columns(nxt=c("game_id").shift(-1).over("team", "season"))
ex = after.filter(c("after") >= 10).join(next_out.select("game_id", "team", "nxt"), on=["game_id", "team"]).join(
    hurt_in.rename({"gsis_id": "s"}), on=["game_id", "s"], how="left").join(
    health.rename({"gsis_id": "s", "game_id": "nxt", "hurt": "out_next"}), on=["s", "nxt"], how="left")
ex = ex.filter(c("injured_play").is_not_null() | c("out_next").is_not_null())
say("I1650 QB exits: first passer gone, 10+ pass plays after, named injured or out next week", by(ex))
say("  dropbacks after the exit", by(ex, None, c("after").sum()))
last_on = on.group_by("game_id", "gsis_id").agg(last_on=c("play_id").max())
rex = usual.filter(c("active")).join(hurt_in, on=["gsis_id", "game_id"]).join(last_on, on=["gsis_id", "game_id"]).filter(
    c("last_on") <= c("injured_play"))
say("I1650 usual-receiver exits: hurt and not on the field again, by position", by(rex, "p"))

# ------------------------------------------------------------ controls
pfr = read("player_game/pfr")
say("player-games with rushing yards before contact (I1625's zero check)",
    by(pfr.filter(c("pfr_rush_rushing_yards_before_contact").is_not_null())))

# ------------------------------------------------------------ the deciding test: pair-seasons
pairs = pt.group_by("season", "q", "r").len("n")
last = pairs.select(season=c("season") + 1, q="q", r="r", together=pl.lit(True))
seen_q = pairs.group_by("season", "q").agg(c("n").sum()).select(season=c("season") + 1, q="q", q_before="n")
seen_r = pairs.group_by("season", "r").agg(c("n").sum()).select(season=c("season") + 1, r="r", r_before="n")
moved = pt.group_by("season", "r", "team").len().sort("len", descending=True).group_by("season", "r", maintain_order=True).first()
prev_team = moved.select(season=c("season") + 1, r="r", team0="team")
d = (pairs.filter(c("season") >= 2019).join(last, on=["season", "q", "r"], how="left")
     .join(seen_q, on=["season", "q"]).join(seen_r, on=["season", "r"])
     .join(moved.select("season", "r", "team"), on=["season", "r"]).join(prev_team, on=["season", "r"], how="left")
     .join(pos, left_on=["r", "season"], right_on=["gsis_id", "season"], how="left").with_columns(c("p").fill_null("other")))  # fmt: skip
for label, f in (("all pairs seen before", d), ("new pairs (not together last season)", d.filter(c("together").is_null())),
                 ("receiver changed teams", d.filter(c("team") != c("team0")))):  # fmt: skip
    say(f"deciding test, {label}: pairs, by position", by(f, "p"))
    say("  targets", by(f, "p", c("n").sum()))

(out_dir / "counts.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
