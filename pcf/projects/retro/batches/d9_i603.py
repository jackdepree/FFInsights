# ruff: noqa: E501, I001, B026
"""D9, I603: a QB's or lead back's absence, matched on the team's form (D9_bets.md).

Run from pcf/:  python projects/retro/batches/d9_i603.py > projects/retro/batches/d9_i603.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import LAST, MOVE, Saver, boot, f3, lazy, src, team_games, with_ratings  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
CALIPER, MOST = 0.04, 8

tg = team_games(2015).with_columns(t=c("team").replace(MOVE)).sort("t", "season", "week")
# form: the offense's EPA a play over its previous 8 games (across seasons)
tg = tg.with_columns(
    form=c("eff_epa").shift(1).rolling_sum(8, min_samples=8).over("t") / c("eff_plays").shift(1).rolling_sum(8, min_samples=8).over("t"),
    k=pl.int_range(pl.len()).over("t", "season"),
)
st = lazy(src.part("player_game", "stats")).filter(c("game_id").str.slice(0, 4).cast(pl.Int32).is_between(2015, LAST)).select(
    "gsis_id", "game_id", "attempts", "sacks_suffered", "carries")
ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(2015, LAST)).select("gsis_id", "game_id", "team", "position").unique(["gsis_id", "game_id"])
sn = lazy(src.part("player_game", "snaps")).filter(c("season").is_between(2015, LAST)).select("gsis_id", "game_id", "offense_snaps")
st = st.join(ro, on=["gsis_id", "game_id"]).with_columns(db=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0), car=c("carries").fill_null(0))
order = tg.select("game_id", "team", "season", "k")
st = st.join(order, on=["game_id", "team"])
played = sn.filter(c("offense_snaps") > 0).select("gsis_id", "game_id").with_columns(played=pl.lit(True))

hurt = lazy(src.part("player_game", "injury")).filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").unique().with_columns(hurt=pl.lit(True))
onr = lazy(src.part("player_game", "roster")).filter(c("season").is_between(2015, LAST)).select("gsis_id", "game_id", "on_roster").unique(["gsis_id", "game_id"])


def absences(stat: str, pos: list[str]) -> pl.DataFrame:
    """game_id, team, absent: is the main man of the previous 3 games of this season (by `stat`) out
    of this one (no offensive snap)? Only games with 3 earlier ones."""
    p = st.filter(c("position").is_in(pos))
    w = pl.concat([p.with_columns(k=c("k") + j) for j in (1, 2, 3)]).group_by("team", "season", "k", "gsis_id").agg(s=c(stat).sum())
    w = w.filter(c("s") > 0).sort(["team", "season", "k", "s", "gsis_id"], descending=[False, False, False, True, False]).group_by("team", "season", "k", maintain_order=True).first()
    w = w.join(order, on=["team", "season", "k"]).filter(c("k") >= 3)
    w = w.join(played, on=["gsis_id", "game_id"], how="left").join(hurt, on=["gsis_id", "game_id"], how="left").join(onr, on=["gsis_id", "game_id"], how="left")
    # health: listed Out or Doubtful, or not on the game's roster (reserve)
    return w.select("game_id", "team", absent=c("played").is_null(), health=c("hurt").fill_null(False) | ~c("on_roster").fill_null(False), main="gsis_id")


save = Saver("d9_i603")
r = with_ratings(team_games(2016)).select("game_id", "team", "opp_def_rating")
for label, stat, pos in (("QB", "db", ["QB"]), ("lead back", "car", ["RB"])):
    d = tg.join(absences(stat, pos), on=["game_id", "team"]).filter(c("season") >= 2016).drop_nulls(["form", "off_epa"])
    d = d.join(r, on=["game_id", "team"], how="left")
    # the opponent adjustment: the slope of EPA a play on the opponent's defensive rating, all games
    ok = d.drop_nulls("opp_def_rating")
    b = float(np.polyfit(ok["opp_def_rating"].to_numpy(), ok["off_epa"].to_numpy(), 1)[0])
    d = d.with_columns(adj=c("off_epa") - b * (c("opp_def_rating") - c("opp_def_rating").mean()).fill_null(0.0))
    a, n = d.filter(c("absent")), d.filter(~c("absent"))
    pool = {k[0]: v for k, v in n.partition_by("t", as_dict=True).items()}
    out = []
    for row in a.iter_rows(named=True):
        p = pool[row["t"]]
        near = p.filter(((c("season") - row["season"]).abs() <= 1) & ((c("form") - row["form"]).abs() <= CALIPER))
        near = near.with_columns(gap=(c("form") - row["form"]).abs()).sort("gap", "game_id").head(MOST)
        if near.height == 0:
            continue
        out.append({"season": row["season"], "cl": f"{row['t']}_{row['season']}", "n": near.height,
                    "epa": row["off_epa"] - near["off_epa"].mean(), "margin": row["margin"] - near["margin"].mean(),
                    "adj": row["adj"] - near["adj"].mean(), "before": row["off_epa"] - row["form"],
                    "health": row["health"], "week": row["week"], "form_a": row["form"], "form_gap": row["form"] - near["form"].mean()})
    m = pl.DataFrame(out)
    one = np.ones(m.height)
    cl = m["cl"].to_numpy()
    print(f"\n== {label}: {a.height} absence games 2016-2024, {m.height} matched ({a.height - m.height} with no match), {m['n'].mean():.1f} matched games each")
    print(f"  form before the absence {m['form_a'].mean():+.3f} EPA a play (all games {d['form'].mean():+.3f}); form gap to the matches {m['form_gap'].mean():+.4f}")
    print(f"  PASS RULE: EPA a play less matched games': {f3(boot(m['epa'].to_numpy(), one, cl))}")
    save.add(f"{label}: matched EPA a play", {int(s): float(v) for s, v in m.group_by("season").agg(c("epa").mean()).sort("season").iter_rows()}, "epa_per_play")
    print(f"  SECOND: margin less matched games' (points): {f3(boot(m['margin'].to_numpy(), one, cl), 2)}")
    save.add(f"{label}: matched margin", {int(s): float(v) for s, v in m.group_by("season").agg(c("margin").mean()).sort("season").iter_rows()}, "points")
    print(f"  unmatched before and after (game less last-8 form): {f3(boot(m['before'].to_numpy(), one, cl))}")
    print(f"  matched, adjusted for the opponent's defense: {f3(boot(m['adj'].to_numpy(), one, cl))}")
    # added after the result: is it benchings or end-of-season rest rather than injury?
    for sub_label, keep in (("health absences only (Out, Doubtful or off the roster)", c("health")), ("health, weeks 1-16 only", c("health") & (c("week") <= 16)), ("other absences (benched, rested, healthy)", ~c("health"))):
        s_ = m.filter(keep)
        o_, cl_ = np.ones(s_.height), s_["cl"].to_numpy()
        print(f"  [added after] {sub_label} ({s_.height}): EPA a play {f3(boot(s_['epa'].to_numpy(), o_, cl_))}; margin {f3(boot(s_['margin'].to_numpy(), o_, cl_), 2)}")
save.write()
