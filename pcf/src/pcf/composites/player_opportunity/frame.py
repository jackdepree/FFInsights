"""player-opportunity's rows and states (decision 0066, calls 1-9).

- `player_games()`: one row per **rostered** running back (fullbacks included), wide receiver and
  tight end per regular-season game, 2013-2024, whether or not he played: targets, carries,
  designed and undesigned targets (FTN's read, 2022 on), his offense snaps and snap share, the
  team's targets and carries, his report status. Read through the gateway's in-season view.
- `team_games()`: per team-game, its targets and carries, the opponent's, the line, and the
  states before the game (its last 8, the opponent's last 8 allowed).
- `states()`: every rostered row gets the player's state after his last game played **before**
  that game (never the game itself): last-8 means, recency-weighted opportunities per snap, the
  designed and undesigned history with FTN's two-week lag.

The 2025 vault is never read: every reader stops at `LAST`.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
FIRST, LAST = 2013, 2024  # snap counts start in 2013; 2025 is the vault
FTN_FIRST = 2022
POS = {"RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE"}
DESIGNED = ("1", "DES")
UNDESIGNED = ("2", "CHK", "SD")
INPUTS = {
    "player_game": ("roster", "snaps", "game_status", "injury"),
    "team_game": ("schedule", "pregame"),
    "play": ("pbp", "ftn"),
}
WINDOW = 8  # the last-8 window (a = 0)
LONG = 16  # the recency-weighted window (a > 0)
ALPHAS = (0.0, 0.1, 0.2, 0.3)


def cache_dir():
    d = get_config().zone("interim") / "player-opportunity-build"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _season(season: int, at=END_OF_TIME):
    return Gateway(TableSource(seasons=[season])).view(at, "in_season", INPUTS)


def _one_season(season: int, at=END_OF_TIME) -> tuple[pl.DataFrame, pl.DataFrame]:
    """A season's rostered rows and team-games, as known `at` (a live run's moment)."""
    v = _season(season, at)
    pbp = v.table("play", seasons=[season]).filter(
        (c("season_type") == "REG") & (c("two_point_attempt").fill_null(0) == 0)
    )
    has_ftn = "read_thrown" in pbp.columns
    read = c("read_thrown").cast(pl.String).str.strip_chars() if has_ftn else pl.lit(None, pl.String)
    p = pbp.select(
        "game_id", "posteam", "pass_attempt", "rush_attempt", "receiver_player_id",
        "rusher_player_id", read=read,
    ).with_columns(  # fmt: skip
        tgt=(c("pass_attempt") == 1) & c("receiver_player_id").is_not_null(),
        car=(c("rush_attempt") == 1) & c("rusher_player_id").is_not_null(),
        des=c("read").is_in(list(DESIGNED)),
        und=c("read").is_in(list(UNDESIGNED)),
    )
    tg = p.filter(c("tgt")).group_by("game_id", gsis_id="receiver_player_id").agg(
        targets=pl.len(), des=c("des").sum(), und=c("und").sum()
    )
    ca = p.filter(c("car")).group_by("game_id", gsis_id="rusher_player_id").agg(carries=pl.len())
    team = p.group_by("game_id", team="posteam").agg(
        team_targets=c("tgt").sum(), team_carries=c("car").sum(),
        team_des=(c("tgt") & c("des")).sum(), team_und=(c("tgt") & c("und")).sum(),
    )  # fmt: skip
    pg = v.table("player_game", seasons=[season])
    sched = v.table("team_game", seasons=[season]).filter(c("game_type") == "REG")
    reg = sched.select("game_id").unique()
    snaps_all = pg.filter(c("game_id").is_in(reg["game_id"].implode()))
    team_snaps = snaps_all.group_by("game_id", "team").agg(team_snaps=c("offense_snaps").max())
    ro = (
        snaps_all.filter(c("position").is_in(list(POS)))
        .with_columns(pos=c("position").replace_strict(POS))
        .unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
        .select(
            "gsis_id", "game_id", "season", "week", "team", "pos", "status", "report_status",
            "practice_status", "years_exp", "rookie_year",
            offense_snaps=c("offense_snaps").fill_null(0),
        )  # fmt: skip
    )
    rows = (
        ro.join(team_snaps, on=["game_id", "team"], how="left")
        .join(team, on=["game_id", "team"], how="left")
        .join(tg, on=["game_id", "gsis_id"], how="left")
        .join(ca, on=["game_id", "gsis_id"], how="left")
        .with_columns(
            c("targets", "carries", "des", "und").fill_null(0),
            c("team_targets", "team_carries", "team_des", "team_und").fill_null(0),
        )
        .with_columns(
            played=c("offense_snaps") > 0,
            snap_share=pl.when(c("team_snaps") > 0)
            .then(c("offense_snaps") / c("team_snaps"))
            .otherwise(0.0),
            ftn=pl.lit(has_ftn and season >= FTN_FIRST),
        )
    )
    tgames = sched.select(
        "game_id", "season", "week", "team", "opponent", "home", "kickoff", "rest",
        "spread", "total_line",
    ).join(team.drop("team_des", "team_und"), on=["game_id", "team"], how="left")  # fmt: skip
    return rows, tgames


def player_games(seasons: Sequence[int] = range(FIRST, LAST + 1), refresh: bool = False):
    """The rostered rows and the team-games, cached in interim/player-opportunity-build/."""
    pp, tp = cache_dir() / "player_games.parquet", cache_dir() / "team_games_raw.parquet"
    if pp.exists() and tp.exists() and not refresh:
        return pl.read_parquet(pp), pl.read_parquet(tp)
    if max(seasons) > LAST:
        raise ValueError("the 2025 vault stays closed")
    parts = [_one_season(s) for s in seasons]
    pg = pl.concat([a for a, _ in parts], how="diagonal_relaxed")
    tg = pl.concat([b for _, b in parts], how="diagonal_relaxed")
    weeks = week_index(tg)
    pg = pg.join(weeks, on=["season", "week"]).sort("gsis_id", "gw")
    tg = tg.join(weeks, on=["season", "week"]).sort("team", "gw")
    pg.write_parquet(pp)
    tg.write_parquet(tp)
    return pg, tg


def week_index(tg: pl.DataFrame) -> pl.DataFrame:
    """The global week order: week 1 of a season follows the last week of the one before."""
    w = tg.select("season", "week").unique().sort("season", "week")
    return w.with_row_index("gw").with_columns(c("gw").cast(pl.Int64))


# ---------------------------------------------------------------- team-games
def team_games(tg: pl.DataFrame, n: int = WINDOW) -> pl.DataFrame:
    """Each team-game with its own last-n means (targets, carries) and the opponent's last-n
    allowed, from games before it only; the line as given (known at kickoff)."""
    t = tg.filter(c("team_targets").is_not_null()).sort("team", "gw")
    allowed = t.select("game_id", team="opponent", a_targets="team_targets", a_carries="team_carries")
    t = t.join(allowed, on=["game_id", "team"], how="left")
    for x in ("team_targets", "team_carries", "a_targets", "a_carries"):
        t = t.with_columns(c(x).shift(1).rolling_mean(n, min_samples=1).over("team").alias(f"{x}_r"))
    t = t.with_columns(t_hist=pl.int_range(pl.len()).over("team"))
    opp = t.select("game_id", opponent="team", o_a_targets_r="a_targets_r", o_a_carries_r="a_carries_r")
    t = t.join(opp, on=["game_id", "opponent"], how="left")
    return t.with_columns(
        spread=c("spread").fill_null(0.0),
        total_line=c("total_line").fill_null(c("total_line").mean()),
        trend=(c("season") - 2012) / 10,
    )


# ---------------------------------------------------------------- the player's state
def _weighted(pl_games: pl.DataFrame, alpha: float, cols: Sequence[str]) -> pl.DataFrame:
    """Recency-weighted sums over each player's games played, through each game (inclusive):
    a = 0 is the plain last-8 (equal weights); a > 0 weighs game j back by (1-a)^j over 16."""
    g = pl_games.sort("gsis_id", "gw")
    n = WINDOW if alpha == 0 else LONG
    w = [(1 - alpha) ** j for j in range(n)]
    return g.select(
        "rid",
        *[
            pl.sum_horizontal(
                [w[j] * c(x).shift(j).over("gsis_id").fill_null(0.0) for j in range(n)]
            ).alias(f"{x}_w{alpha:g}")
            for x in cols
        ],
    )


def states(pg: pl.DataFrame, alphas: Sequence[float] = ALPHAS) -> pl.DataFrame:
    """For every rostered row: his state after his last game played strictly before this game.
    Columns: hist (games played before, capped at 8), the last-8 means, and for each alpha the
    weighted sums of target share, carry share and snap share (`t_sh_w{a}`, `c_sh_w{a}`,
    `snap_share_w{a}`). The FTN state (designed and undesigned shares) uses only games known
    14 days before the run (`ftn_states`)."""
    played = pg.filter(c("played")).sort("gsis_id", "gw").with_row_index("rid")
    played = played.with_columns(
        t_sh=pl.when(c("team_targets") > 0).then(c("targets") / c("team_targets")).otherwise(0.0),
        c_sh=pl.when(c("team_carries") > 0).then(c("carries") / c("team_carries")).otherwise(0.0),
        k=pl.int_range(pl.len()).over("gsis_id"),
    )
    base = played.select(
        "rid", "gsis_id", gw_last="gw",
        hist=(c("k") + 1).clip(0, WINDOW),
        targets_r8=c("targets").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        carries_r8=c("carries").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        snap_r8=c("snap_share").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        t_sh_r8=c("t_sh").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        c_sh_r8=c("c_sh").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        snap_last=c("snap_share"),
        season_last="season",
        games_played=c("k") + 1,
    )  # fmt: skip
    for a in alphas:
        base = base.join(_weighted(played, a, ("t_sh", "c_sh", "snap_share")), on="rid")
    rows = pg.select("gsis_id", "game_id", "gw").sort("gw")
    st = rows.join_asof(
        base.sort("gw_last"), left_on="gw", right_on="gw_last", by="gsis_id",
        strategy="backward", allow_exact_matches=False,
    )  # fmt: skip
    return st.drop("rid", "gw")


def ftn_cut(tg: pl.DataFrame) -> pl.DataFrame:
    """Per league week: the first global week whose games are NOT yet known by FTN's rule (14
    days after kickoff) at that week's run. Week 1: every earlier season is known; week 2: the
    last week isn't; week 3 on: the last two weeks aren't."""
    w = week_index(tg)
    return w.with_columns(
        cut=pl.when(c("week") == 1)
        .then(c("gw"))
        .when(c("week") == 2)
        .then(c("gw") - 1)
        .otherwise(c("gw") - 2)
    )


def ftn_states(pg: pl.DataFrame, tg: pl.DataFrame, lag: bool = True) -> pl.DataFrame:
    """Designed and undesigned target shares per snap over his last 8 FTN-charted games played
    that are known by the run (`lag`; `lag=False` is the leak used only to price the lag)."""
    played = pg.filter(c("played") & c("ftn")).sort("gsis_id", "gw")
    played = played.with_columns(
        d_sh=pl.when(c("team_targets") > 0).then(c("des") / c("team_targets")).otherwise(0.0),
        u_sh=pl.when(c("team_targets") > 0).then(c("und") / c("team_targets")).otherwise(0.0),
    )
    st = played.select(
        "gsis_id", gw_f="gw",
        d_sh_r8=c("d_sh").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        u_sh_r8=c("u_sh").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        snap_f8=c("snap_share").rolling_mean(WINDOW, min_samples=1).over("gsis_id"),
        f_hist=(pl.int_range(pl.len()).over("gsis_id") + 1).clip(0, WINDOW),
    )  # fmt: skip
    cut = ftn_cut(tg).select("gw", "cut")
    rows = pg.filter(c("ftn")).select("gsis_id", "game_id", "gw").join(cut, on="gw")
    rows = rows.with_columns(key=(c("cut") if lag else c("gw")) - 1).sort("key")
    out = rows.join_asof(
        st.sort("gw_f"), left_on="key", right_on="gw_f", by="gsis_id", strategy="backward"
    )
    return out.select("gsis_id", "game_id", "d_sh_r8", "u_sh_r8", "snap_f8", "f_hist")


__all__ = [
    "ALPHAS", "FIRST", "FTN_FIRST", "LAST", "POS", "cache_dir", "ftn_cut", "ftn_states",
    "player_games", "states", "team_games", "week_index",
]  # fmt: skip
