"""coaching-choices kickoff (2026-12-11): a plain profile of the data for the menu. No ideas, no tests.

Run from pcf/:  python projects/coaching-choices/explore/data_menu.py > projects/coaching-choices/explore/data_menu.txt
"""

# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()

import polars as pl

from pcf.config import get_config
from pcf.data.sources import wikipedia_staff

c = pl.col
raw = get_config().zone("raw") / "nflverse"
cols = ["season", "game_id", "play_type", "down", "ydstogo", "yardline_100", "wp", "vegas_wp", "epa", "wpa",
        "two_point_attempt", "two_point_conv_result", "wind", "temp", "roof", "home_coach", "away_coach", "posteam",
        "fourth_down_converted", "fourth_down_failed", "xpass", "pass", "rush", "qb_kneel", "qb_spike", "penalty",
        "score_differential", "game_seconds_remaining", "season_type", "no_huddle", "shotgun"]
pbp = pl.scan_parquet(str(raw / "pbp" / "season=*" / "*.parquet")).filter(c("season") <= 2024).select(cols).collect()
reg = pbp.filter(c("season_type") == "REG")
print(f"plays 1999-2024: {pbp.height:,}; regular season {reg.height:,}")

f4 = reg.filter((c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"]))
f4 = f4.with_columns(go=c("play_type").is_in(["pass", "run"]))
print("\n== Fourth downs (regular season; pass, run, punt or field goal; penalties-only plays excluded) ==")
print(f"total {f4.height:,}; per season about {f4.height // 26:,}")
by = f4.group_by("season").agg(n=pl.len(), go=c("go").mean(), go_n=c("go").sum()).sort("season")
print("go rate by season:", {r["season"]: round(r["go"], 3) for r in by.iter_rows(named=True) if r["season"] % 3 == 0 or r["season"] == 2024})
s = f4.filter((c("ydstogo") <= 2) & c("yardline_100").is_between(30, 70) & (c("game_seconds_remaining") > 600))
print(f"4th and 1-2 between the 30s, before the last 10 minutes: {s.height:,} plays; go rate {s['go'].mean():.2f} (1999-2008 {s.filter(c('season') <= 2008)['go'].mean():.2f}, 2018-2024 {s.filter(c('season') >= 2018)['go'].mean():.2f})")
g = f4.filter(c("go"))
print(f"go attempts: {g.height:,}; converted {g['fourth_down_converted'].mean():.2f}; win probability (wp) present on {1 - g['wp'].null_count() / g.height:.2f}")

tp = reg.filter(c("two_point_attempt") == 1)
print("\n== Two-point tries ==")
print(f"total {tp.height:,} (1999-2024); 2015-2024 {tp.filter(c('season') >= 2015).height:,} (the extra point moved back in 2015); success {(tp['two_point_conv_result'] == 'success').mean():.2f}")
print("per season:", {r["season"]: r["len"] for r in tp.group_by("season").len().sort("season").iter_rows(named=True) if r["season"] % 3 == 0 or r["season"] == 2024})

print("\n== Pass rate and weather ==")
pr = reg.filter((c("pass") == 1) | (c("rush") == 1))
print(f"pass or run plays: {pr.height:,}; xpass (nflverse's expected pass rate) present from {pr.filter(c('xpass').is_not_null())['season'].min()}")
gm = reg.group_by("game_id").agg(c("season").first(), c("wind").first(), c("roof").first(), c("temp").first())
out = gm.filter(c("roof").is_in(["outdoors", "open"]))
print(f"games {gm.height:,}; outdoors or open roof {out.height:,}; with pbp wind {out['wind'].is_not_null().sum():,} (last season with wind: {out.filter(c('wind').is_not_null())['season'].max()})")
print(f"  pbp wind among outdoor games: median {out['wind'].median()}, 90th percentile {out['wind'].quantile(0.9)} mph; 15+ mph games {(out['wind'] >= 15).sum()}")
om = get_config().zone("raw") / "open_meteo"
print("  open_meteo archive files:", len(list((om / "archive").rglob("*"))), "; forecast files:", len(list((om / "forecast").rglob("*"))))

print("\n== Coaches ==")
hc = pl.concat([reg.select("season", "game_id", coach="home_coach"), reg.select("season", "game_id", coach="away_coach")]).unique()
print(f"head coaches named in pbp: {hc['coach'].n_unique()} (1999-2024)")
st = wikipedia_staff.table() if hasattr(wikipedia_staff, "table") else None
if st is not None:
    st = st.filter(c("season") <= 2024).sort("team", "season")
    print(f"staff table: {st.height} team-seasons, {st['season'].min()}-{st['season'].max()}; columns {st.columns[:12]}")
    for k in ("hc", "oc", "dc"):
        ch = st.with_columns(prev=c(f"{k}_open").shift(1).over("team")).filter(c("prev").is_not_null())
        print(f"  {k}: changed between seasons {(ch[f'{k}_open'] != ch['prev']).sum()} times; changed mid-season {st[f'{k}_changed'].sum()} team-seasons; null {st[f'{k}_open'].null_count()}")
