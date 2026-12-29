"""I1679 (RULES.md): half-seasons for the plain comparison, offense-games for the absences."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "same_drive"))
from common import Z90, pbp, read  # noqa: E402
from sd import YEARS, effects, plays  # noqa: E402

__all__ = ["YEARS", "Z90", "absences", "effects", "halves", "load"]

# target columns shared by both directions
TARGETS = [
    "third_dist", "drop_dist", "early", "moved", "epa", "dist", "box_x", "pa_x", "pa_gain",
    "opp_third", "opp_moved", "open_moved",
]
SPECS = {
    "deciding": ("franchise", "run_rate", "first_pass"),
    "no run rate": ("franchise", "first_pass"),
    "first downs not held": ("franchise", "run_rate"),
    "franchise not held": ("run_rate", "first_pass"),
}


def load() -> pd.DataFrame:
    d = plays()
    d["over20"] = d.over.clip(upper=20)
    d["offense"] = d.season.astype(str) + "_" + d.posteam
    d["drop_moved"] = d.moved.where(d["drop"])
    d["beyond"] = d.drop_moved - d.dist  # what the situation alone would not give
    ran = d.run.groupby([d.game_id, d.posteam]).cumsum()
    d["opening"] = d["drop"] & (ran == 0)
    return d


def series_early(d: pd.DataFrame) -> pd.DataFrame:
    """Each series that had a first down: did it gain the chains before any third down?"""
    s = d.groupby(["offense", "game_id", "series"]).agg(
        first=("down", "min"), last=("down", "max"), got=("moved", "max")
    )
    s = s[s["first"] == 1]
    s["early"] = ((s["last"] < 3) & (s.got == 1)).astype(float)
    return s.reset_index()


def measures(d: pd.DataFrame, s: pd.DataFrame, key: list[str]) -> pd.DataFrame:
    """Every passing and third-down number for the groups in key."""
    drop = d[d["drop"]]
    out = drop.groupby(key).agg(
        moved=("moved", "mean"), epa=("epa", "mean"), dist=("dist", "mean"),
        box_x=("box_x", "mean"), pa_x=("pa_x", "mean"), pa_rate=("pa_raw", "count"),
    )
    out["pa_rate"] = drop.assign(f=drop.is_play_action.astype(float)).groupby(key).f.mean()
    by_fake = drop.groupby([*key, drop.is_play_action.astype(float)]).beyond.mean().unstack()
    out["pa_gain"] = by_fake.get(1.0) - by_fake.get(0.0)
    out["third_dist"] = d[d.down == 3].groupby(key).ydstogo.mean()
    out["drop_dist"] = drop[drop.down >= 2].groupby(key).ydstogo.mean()
    out["early"] = s.groupby(key).early.mean()
    out["open_moved"] = drop[drop.opening].groupby(key).moved.mean()
    early = d[d.down.isin([1, 2]) & (d.run | d["drop"])]
    out["run_rate"] = early.groupby(key).run.mean()
    out["run_over"] = d[d.run].groupby(key).over20.mean()
    out["run_epa"] = d[d.run].groupby(key).epa.mean()
    out["first_epa"] = drop[drop.down == 1].groupby(key).epa.mean()
    return out


def game_table(d: pd.DataFrame, s: pd.DataFrame) -> pd.DataFrame:
    """One row an offense-game, with the opponent and how good its defense was elsewhere."""
    key = ["offense", "game_id"]
    g = measures(d, s, key).reset_index()
    who = d.groupby(key)[["season", "posteam", "defteam", "week", "home_team", "game"]].first()
    g = g.join(who, on=key)
    # the defense's season so far as the other games show it
    drop = d[d["drop"]]
    for col, frame, value in (
        ("def_pass", drop, "moved"), ("def_run", d[d.run], "over20")
    ):
        per = frame.groupby(["season", "defteam", "game_id"])[value].agg(["sum", "size"])
        tot = per.groupby(level=[0, 1]).transform("sum")
        rest = ((tot["sum"] - per["sum"]) / (tot["size"] - per["size"])).rename(col)
        g = g.join(rest, on=["season", "defteam", "game_id"])
    them = g[["game_id", "posteam", "third_dist", "moved"]].rename(
        columns={"posteam": "defteam", "third_dist": "opp_third", "moved": "opp_moved"}
    )
    g = g.merge(them, on=["game_id", "defteam"], how="left")
    g = g.sort_values(["offense", "week"]).reset_index(drop=True)
    g["half"] = g.groupby("offense").cumcount() % 2
    return g


def halves(d: pd.DataFrame) -> list[pd.DataFrame]:
    """Two frames, one a direction: run quality from one half, everything read from the other."""
    s = series_early(d)
    g = game_table(d, s)
    half_of = g.set_index(["offense", "game_id"]).half
    d = d.join(half_of, on=["offense", "game_id"])
    s = s.join(half_of, on=["offense", "game_id"])
    m = measures(d, s, ["offense", "half"])
    faced = g.groupby(["offense", "half"])[["def_pass", "def_run", "opp_third", "opp_moved"]].mean()
    m = m.join(faced)
    out = []
    for k in (0, 1):
        x = m.xs(k, level="half")
        y = m.xs(1 - k, level="half").copy()
        y["x"] = x.run_over
        y["first_pass"] = x.first_epa
        y = y.reset_index()
        y["season"] = y.offense.str[:4].astype(int)
        y["franchise"] = y.offense.str[5:]
        y["x"] = (y.x - y.x.mean()) / y.x.std()
        out.append(y)
    return out


def controls(y: pd.DataFrame, spec: str) -> np.ndarray:
    held = SPECS[spec]
    parts = [np.ones((len(y), 1)), pd.get_dummies(y.season, drop_first=True).to_numpy(float)]
    if "franchise" in held:
        parts.append(pd.get_dummies(y.franchise, drop_first=True).to_numpy(float))
    cols = [c for c in ("run_rate", "first_pass") if c in held] + ["def_pass", "def_run"]
    parts.append(y[cols].to_numpy(float))
    return np.hstack(parts)


# ------------------------------------------------------------------------------ absences


def absences(d: pd.DataFrame) -> pd.DataFrame:
    """Offense-games from the third week on, with the lead back and the line marked."""
    s = series_early(d)
    g = game_table(d, s)
    ids = pbp(YEARS, ["passer_player_id", "rusher_player_id"])
    d = d.merge(ids[["game_id", "play_id", "passer_player_id", "rusher_player_id"]],
                on=["game_id", "play_id"], how="left")
    part = read("participation", "pbp_participation", YEARS,
                ["nflverse_game_id", "play_id", "offense_players"])
    part = part.rename(columns={"nflverse_game_id": "game_id"})
    part["play_id"] = part.play_id.astype("int64")
    on = d[["offense", "game_id", "play_id"]].merge(part, on=["game_id", "play_id"])
    on = on[on.offense_players.notna() & (on.offense_players != "")]
    on = on.assign(pid=on.offense_players.str.split(";")).explode("pid")
    snaps = on.groupby(["offense", "game_id", "pid"]).size()

    roster = read("rosters", "roster", YEARS, ["season", "gsis_id", "position"]).dropna()
    pos = dict(zip(zip(roster.season, roster.gsis_id, strict=True), roster.position, strict=True))

    def is_pos(season, pid, kinds):
        return pos.get((season, pid)) in kinds

    carries = d[d.run].groupby(["offense", "game_id", "rusher_player_id"]).size()
    qb = d[d["drop"]].assign(q=lambda x: x.passer_player_id.fillna(x.rusher_player_id))
    qb = qb.groupby(["offense", "game_id"]).q.agg(lambda v: v.value_counts().index[0])

    rows = []
    for offense, games in g.groupby("offense", sort=False):
        season = int(offense[:4])
        seen_games = []
        for game in games.sort_values("week").game_id:
            if (offense, game) not in snaps.index.droplevel("pid"):
                continue
            here = set(snaps.loc[(offense, game)].index)
            if len(seen_games) >= 2:
                car = pd.concat([carries.loc[(offense, x)] for x in seen_games
                                 if (offense, x) in carries.index.droplevel(2)])
                car = car.groupby(level=0).sum()
                backs = car[[is_pos(season, p, ("RB", "FB", "HB")) for p in car.index]]
                line = pd.concat([snaps.loc[(offense, x)] for x in seen_games[-4:]])
                line = line.groupby(level=0).sum()
                line = line[[is_pos(season, p, ("T", "G", "C", "OL", "OT", "OG"))
                             for p in line.index]]
                if len(backs) and len(line) >= 5:
                    rows.append(
                        {
                            "offense": offense,
                            "game_id": game,
                            "lead_out": float(backs.idxmax() not in here),
                            "line_out": float(sum(p not in here for p in line.nlargest(5).index)),
                            "qb": qb.get((offense, game)),
                        }
                    )
            seen_games.append(game)
    out = pd.DataFrame(rows).merge(g, on=["offense", "game_id"])
    out["home"] = (out.posteam == out.home_team).astype(float)
    out["group"] = out.offense + "_" + out.qb.astype(str)
    return out
