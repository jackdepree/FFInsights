"""scorekeeper kickoff (2026-12-08): the data menu's facts. Which charted columns exist, in which
seasons, how full they are, and how many stadiums and scorers there are to contrast. No ideas.

Run from pcf/:  python projects/scorekeeper/explore/data_menu.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
RAW = get_config().zone("raw") / "nflverse"
LINES = []


def out(s=""):
    print(s)
    LINES.append(s)


def scan(table, first, last, cols):
    fs = [str(f) for y in range(first, last + 1) for f in sorted((RAW / table / f"season={y}").glob("*.parquet"))]
    parts = []
    for f in fs:
        sc = pl.read_parquet_schema(f)
        parts.append(pl.scan_parquet(f).select([x for x in cols if x in sc]).with_columns(**{x: pl.lit(None) for x in cols if x not in sc}).select(cols))
    return pl.concat(parts, how="diagonal_relaxed")


PBP = ["game_id", "play_id", "season", "season_type", "play_type", "home_team", "posteam", "stadium_id", "game_stadium", "location", "roof",
       "pass_location", "pass_length", "air_yards", "yards_after_catch", "receiver_player_id", "complete_pass", "run_location", "run_gap",
       "qb_hit", "solo_tackle", "assist_tackle", "tackled_for_loss", "pass_defense_1_player_id", "sack"]  # fmt: skip
p = scan("pbp", 1999, 2024, PBP).filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"])).collect()
p = p.with_columns(season=c("season").cast(pl.Int32))
pa, ru = p.filter(c("play_type") == "pass"), p.filter(c("play_type") == "run")
inc = pa.filter((c("complete_pass") == 0) & (c("sack").fill_null(0) == 0))
cmp_ = pa.filter(c("complete_pass") == 1)
out("== play-by-play: share of plays with the column filled, by season (regular season)")
out("season | pass plays | pass_location | pass_length | air_yards | receiver on incompletions | YAC on catches | run plays | run_location | run_gap (outside runs) | qb_hit flagged | stadiums")
gap = ru.filter(c("run_location").is_in(["left", "right"]))
for y in range(1999, 2025):
    a, r, i, k, gg = (d.filter(c("season") == y) for d in (pa, ru, inc, cmp_, gap))
    st = p.filter(c("season") == y)["stadium_id"].n_unique()
    out(f"{y} | {a.height:,} | {a['pass_location'].is_not_null().mean():.2f} | {a['pass_length'].is_not_null().mean():.2f} | {a['air_yards'].is_not_null().mean():.2f} | {i['receiver_player_id'].is_not_null().mean():.2f} | {k['yards_after_catch'].is_not_null().mean():.2f} | {r.height:,} | {r['run_location'].is_not_null().mean():.2f} | {gg['run_gap'].is_not_null().mean():.2f} | {a['qb_hit'].fill_null(0).mean():.3f} | {st}")

g = p.select("game_id", "season", "home_team", "stadium_id", "game_stadium", "location").unique("game_id")
out(f"\n== games and stadiums, 1999-2024: games {g.height:,}; stadium ids {g['stadium_id'].n_unique()}; neutral-site games {g.filter(c('location') == 'Neutral').height}")
hs = g.filter(c("location") == "Home").group_by("home_team", "season").agg(n=c("stadium_id").n_unique())
out(f"team-seasons whose home games were in 2+ stadiums: {hs.filter(c('n') > 1).height} of {hs.height}")
per = g.group_by("stadium_id").agg(games=pl.len(), seasons=c("season").n_unique(), first=c("season").min(), last=c("season").max(), tenants=c("home_team").unique().sort().str.join("/"), name=c("game_stadium").mode().first())
out("stadiums with 40+ games (games, seasons, first-last, home teams):")
for row in per.filter(c("games") >= 40).sort("tenants").iter_rows(named=True):
    out(f"  {row['stadium_id']}  {row['name']}: {row['games']} games, {row['first']}-{row['last']}, {row['tenants']}")
two = per.filter(c("tenants").str.contains("/"))
out(f"stadiums shared by 2+ home teams: {two.height} ({', '.join(two['name'].cast(pl.Utf8).to_list())})")

PART = ["nflverse_game_id", "play_id", "time_to_throw", "was_pressure", "route", "defense_man_zone_type", "defense_coverage_type",
        "defenders_in_box", "number_of_pass_rushers", "ngs_air_yards", "offense_formation", "offense_personnel"]  # fmt: skip
q = scan("participation", 2016, 2024, PART).collect().rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Float64))
pp = pa.filter(c("season") >= 2016).select("game_id", "season", play_id=c("play_id").cast(pl.Float64)).join(q, on=["game_id", "play_id"], how="left")
out("\n== participation on pass plays: share filled by season ('' counts as empty)")
cols = PART[2:]
out("season | " + " | ".join(cols))
for y in range(2016, 2025):
    d = pp.filter(c("season") == y)
    out(f"{y} | " + " | ".join(f"{d.select((c(x).cast(pl.Utf8).fill_null('') != '').mean()).item():.2f}" for x in cols))

FTN = ["nflverse_game_id", "season", "starting_hash", "qb_location", "is_motion", "is_play_action", "is_screen_pass", "is_rpo", "is_qb_out_of_pocket",
       "is_interception_worthy", "is_throw_away", "read_thrown", "is_catchable_ball", "is_contested_ball", "is_created_reception", "is_drop", "n_blitzers", "n_pass_rushers", "n_defense_box"]  # fmt: skip
f = scan("ftn_charting", 2022, 2024, FTN).collect()
out(f"\n== FTN charting, 2022-2024: plays {f.height:,} ({', '.join(f'{a} {b:,}' for a, b in f.group_by('season').len().sort('season').rows())}); share filled:")
out("  " + "; ".join(f"{x} {f[x].is_not_null().mean():.2f}" for x in FTN[2:]))

o = pl.scan_parquet(RAW / "officials" / "officials.parquet").filter(c("season") <= 2024).select("season", "official_id", "position", games=c("game_id").cast(pl.Utf8).str.slice(-6)).collect()  # game_id is dated (Jan 2025 for 2024 week 18), so only its tail is kept
out(f"\n== officials, {o['season'].min()}-{o['season'].max()}: games about {o.select("season", "games").n_unique():,}; officials {o['official_id'].n_unique():,}; positions {sorted(o['position'].drop_nulls().unique().to_list())}")
(HERE / "data_menu.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
