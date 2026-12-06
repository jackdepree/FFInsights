"""G10: point-in-time checks on the second round's inputs and saved histories. Run from pcf/ -> leakage.txt"""
import polars as pl
from pcf.composites.player_opportunity import frame as F, season as S
from pcf.config import get_config
c = pl.col
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
r = d.filter(c("rest_as_of").is_not_null())
print(f"ROS: participation's rest forecast stamped at or after kickoff: {r.filter(c('rest_as_of') >= c('kickoff')).height} of {r.height:,} rows; train_end after as_of: {r.filter(c('rest_train_end') > c('rest_as_of')).height}")
print(f"ROS: the rest-of-season outcomes use rows of games on or after the row's game only (by construction); rows with ros_ok {d['ros_ok'].sum():,}")
x = S.frame(d)
a = S.aging_next().filter(c("season") <= 2024)
print(f"next season: aging's forecasts stamped after 1 March of the target season: {a.filter(c('ag_snap_asof') > pl.datetime(c('season'), 3, 1, time_zone='UTC')).height} of {a.height:,}")
r2 = S.roles()
print(f"next season: role rows stamped after 1 March of the season after their input season: {r2.filter(c('role_asof') > pl.datetime(c('season') + 1, 3, 1, time_zone='UTC')).height} of {r2.height:,}")
out = get_config().zone("outputs") / "player-opportunity"
import glob
for f in glob.glob(str(out / "ros" / "*" / "history.parquet")) + glob.glob(str(out / "next_season" / "*" / "history.parquet")):
    h = pl.read_parquet(f)
    print(f"saved {f.split('player-opportunity')[1]}: rows {h.height:,}, train_end after as_of: {h.filter(c('train_end') > c('as_of')).height}")
    if "game_id" in h.columns:
        k = h.join(d.select("gsis_id", "game_id", "kickoff"), on=["gsis_id", "game_id"])
        print(f"   as_of at or after kickoff: {k.filter(c('as_of') >= c('kickoff')).height} of {k.height:,}")
print("the 2025 vault: no reader above reads a season after 2024 (F.LAST; the frames stop there)")
