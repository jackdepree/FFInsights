# ruff: noqa: E501, I001, B026
"""D9, I607: ESPN's QBR (last 8 games) beside qb-talent's forecast on the passing board (D9_bets.md).
The source: nflverse-data's `espn_data/qbr_week_level.parquet` (nflreadpy 0.1.5 has no loader),
saved once to <data>/raw/espn_qbr/ and filtered at the read. qb-talent's forecast is N14's rebuild
(n14_i495.py), copied.

Run from pcf/:  python projects/retro/batches/d9_i607.py > projects/retro/batches/d9_i607.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import urllib.request  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402
from pcf.validation import stabilize as st  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
SEED = get_config().seed
LAST = 2024
URL = "https://github.com/nflverse/nflverse-data/releases/download/espn_data/qbr_week_level.parquet"
seas = []


def qbr_games() -> pl.DataFrame:
    path = get_config().zone("raw") / "espn_qbr" / "qbr_week_level.parquet"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, path)
    q = pl.scan_parquet(path).filter((c("season") <= LAST) & (c("season_type") == "Regular")).select(
        "season", "week_num", "team_abb", "opp_abb", "player_id", "qbr_total", "qbr_raw", "qb_plays").collect()
    ids = pl.scan_csv(get_config().zone("raw") / "nflverse" / "player_ids" / "db_playerids.csv", infer_schema_length=0, null_values="NA").select("espn_id", "gsis_id").collect()
    ids = ids.drop_nulls().unique("espn_id")
    out = q.join(ids, left_on="player_id", right_on="espn_id", how="left")
    print(f"QBR rows 2006-2024 regular season: {out.height}; matched to a gsis_id {1 - out['gsis_id'].null_count() / out.height:.3f}; 2018-2024 {1 - out.filter(c('season') >= 2018)['gsis_id'].null_count() / out.filter(c('season') >= 2018).height:.3f}")
    return out.drop_nulls("gsis_id")


# ---------------------------------------------------------------- qb-talent's next-game forecast (n14_i495)
o = I.run_all()
g = D.qb_games()
s = D.qb_seasons(g)
pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
x = o["next"]
yf = np.where(x["scored"], x["y"], np.nan)
co = {}
for T, (dl, kd) in x["r2_pick"].items():
    X = np.column_stack([x["pools"][dl], x["opp"][kd]])
    ok = (x["season"] < T) & np.isfinite(yf) & np.isfinite(X).all(1)
    b = st.wls(X[ok], yf[ok], x["w"][ok])
    co[int(T)] = (float(dl), float(b[0]), float(b[1]), float(kd))
tg = D.load("team_games").select("season", "game_id", "team", "kickoff")
teams = tg.select("game_id", "team").join(tg.select("game_id", opp="team"), on="game_id").filter(c("team") != c("opp"))
dg = (g.filter(c("db") > 0).group_by("season", "game_id", "defteam").agg(ae=c("epa_x").sum(), an=c("db").sum(), kickoff=c("kickoff").min())
      .sort("kickoff", "game_id").with_columns(cae=c("ae").cum_sum().over("season", "defteam"), can=c("an").cum_sum().over("season", "defteam")))
dlast = dg.group_by("season", "defteam").agg(h_ae=c("ae").sum(), h_an=c("an").sum()).with_columns(c("season") + 1)


def forecast(rows: pl.DataFrame) -> pl.DataFrame:
    rows = rows.with_row_index("_i")
    rt = V.rate_at(rows.select("season", "id", "kickoff"), V.qb_clock(g, s), s, {k: (v[0], v[1], v[3]) for k, v in co.items()}, pull).sort("_r")
    j = rows.sort("kickoff").join_asof(dg.select("season", "defteam", "kickoff", "cae", "can").sort("kickoff"), on="kickoff", by=["season", "defteam"], strategy="backward", allow_exact_matches=False)
    j = j.join(dlast, on=["season", "defteam"], how="left").sort("_i").with_columns(c("cae", "can", "h_ae", "h_an").fill_null(0.0))
    sea = j["season"].to_numpy()
    kd = np.array([co.get(int(t), (0, np.nan, np.nan, np.nan))[3] for t in sea])
    bo = np.array([co.get(int(t), (0, np.nan, np.nan, np.nan))[2] for t in sea])
    opp = (j["cae"].to_numpy() + 0.5 * j["h_ae"].to_numpy()) / (j["can"].to_numpy() + 0.5 * j["h_an"].to_numpy() + kd)
    return j.with_columns(qb_next=pl.Series(rt["rate"].to_numpy() + bo * opp))


board = Y.load_board("passing", "next")
b = board.features.select(*board.keys, "team")
b = b.join(teams, on=["game_id", "team"], how="left").join(tg.select("game_id", "team", "season", "kickoff"), on=["game_id", "team"], how="left")
have = b.drop_nulls(["opp", "kickoff"])
f = forecast(have.select(c("gsis_id").alias("id"), "season", "kickoff", c("opp").alias("defteam"), "game_id"))
qbn = b.select(*board.keys).join(f.select("game_id", c("id").alias("gsis_id"), "qb_next"), on=board.keys, how="left").with_columns(c("qb_next").fill_nan(None))

# ---------------------------------------------------------------- QBR over his previous 8 games
q = qbr_games()
sched = M.schedule()
# the week numbers line up with nflverse's: the QBR row's opponent against the schedule's
moves = {"WSH": "WAS", "LAR": "LA", "OAK": "LV", "SD": "LAC", "STL": "LA"}
chk = q.filter(c("season") >= 2016).with_columns(team=c("team_abb").replace(moves), op=c("opp_abb").replace(moves), week=c("week_num").cast(pl.Int32), season=c("season").cast(pl.Int32))
sc = sched.filter(c("game_type") == "REG").with_columns(c("team", "opponent").replace(moves))
chk = chk.join(sc.select("season", "week", "team", "opponent"), on=["season", "week", "team"], how="left")
print(f"week alignment 2016-2024: the QBR row's opponent equals the schedule's for {(chk['op'] == chk['opponent']).fill_null(False).mean():.3f} of rows")
games = q.select(unit="gsis_id", season=c("season").cast(pl.Int32), week=c("week_num").cast(pl.Int32), num=c("qbr_total") * c("qb_plays"), den="qb_plays")
pos = M.positions_by_season()
pad = pos.join(games.select("unit", "season").unique(), on=["unit", "season"], how="anti").join(games.select("unit").unique(), on="unit", how="semi")
pad = pad.select("unit", "season", week=pl.lit(None, pl.Int32), num=pl.lit(None, pl.Float64), den=pl.lit(None, pl.Float64))
table = C.rolled(pl.concat([games, pad], how="vertical_relaxed"), window=8, least=1)
rows = C.board_rows(board, sched)
qbr = C.frame_for(C.Grid("qbr8", "player", table, positions=("QB",), groups=pos), rows, board.keys)
played = Y.played_rows()
for name, fr in (("qb_next", qbn), ("qbr8", qbr)):
    cv = Y.coverage_check(board, fr, played)
    print(f"{name}: coverage on rows he played / didn't {cv['columns'][name]}; leak flag {cv['leak']}")
feats = board.features.join(qbn, on=board.keys, how="left").join(qbr, on=board.keys, how="left")
feats = feats.with_columns(c("qb_next").fill_null(c("qb_next").median()), c("qbr8").fill_null(c("qbr8").median()))
both = feats.select("qb_next", "qbr8")
print(f"rows {feats.height}; correlation of QBR with qb-talent's forecast {np.corrcoef(both['qb_next'].to_numpy(), both['qbr8'].to_numpy())[0, 1]:+.2f}")


def one(label: str, beside: tuple, base_cols: list[str]) -> None:
    base = board.forecast(beside, extra=base_cols, feats=feats)
    new = board.forecast(beside, extra=[*base_cols, "qbr8"], feats=feats)
    gn = Y.gain(new, base, board.keys)
    cps = [Y.gain(board.forecast(beside, extra=[*base_cols, "qbr8"], feats=Y.shuffle_within_weeks(feats, ["qbr8"], SEED + 1000 + k)), base, board.keys).share for k in range(1, 20)]
    print(f"  {label}: {100 * gn.share:+.3f}% ({100 * gn.lo:+.3f} to {100 * gn.hi:+.3f}) range score {100 * gn.range_share:+.3f}% ({100 * gn.range_lo:+.3f} to {100 * gn.range_hi:+.3f}) copies' best {100 * max(cps):+.3f}% rows {gn.rows}", flush=True)
    wk = Y._weekly(new, base, board.keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum()).sort("season")
    by = {int(a_): float(100 * (1 - a / b_)) for a_, a, b_ in wk.iter_rows()}
    print("      by season: " + " ".join(f"{k % 100}:{v:+.2f}" for k, v in by.items()))
    seas.extend({"test": label, "season": k, "value": v, "unit": "gain_pct"} for k, v in by.items())


print("\n== QBR over the previous 8 games, passing board, next game")
one("PASS RULE: beside participation and qb-talent", ("participation",), ["qb_next"])
one("beside participation alone", ("participation",), [])
one("beside the crude forecast", (), [])
one("beside every expert and qb-talent", tuple(board.base.expert_groups()), ["qb_next"])
# added after the result: the headline QBR is opponent-adjusted and ESPN may re-state it after later
# games, which would be look-ahead. The same test on the unadjusted `qbr_raw`.
raw_games = q.select(unit="gsis_id", season=c("season").cast(pl.Int32), week=c("week_num").cast(pl.Int32), num=c("qbr_raw") * c("qb_plays"), den="qb_plays")
raw_table = C.rolled(pl.concat([raw_games, pad], how="vertical_relaxed"), window=8, least=1)
raw = C.frame_for(C.Grid("qbr8", "player", raw_table, positions=("QB",), groups=pos), rows, board.keys)
adjusted = feats
feats = feats.drop("qbr8").join(raw, on=board.keys, how="left").with_columns(c("qbr8").fill_null(c("qbr8").median()))
print(f"\n== [added after the result] unadjusted QBR (correlation with the adjusted input {np.corrcoef(adjusted.sort(board.keys)['qbr8'].to_numpy(), feats.sort(board.keys)['qbr8'].to_numpy())[0, 1]:+.3f})")
one("raw QBR beside participation and qb-talent", ("participation",), ["qb_next"])
one("raw QBR beside every expert and qb-talent", tuple(board.base.expert_groups()), ["qb_next"])
pl.DataFrame(seas).write_csv(HERE / "d9_i607_seasons.csv")
