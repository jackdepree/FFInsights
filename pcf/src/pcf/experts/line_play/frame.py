"""line-play's team-game frame (decision 0064, calls 6-16): every live input as it stood before each
kickoff, last season's retrospective prior, and the targets.

**Per team-game (the offense's line):**
- `n` dropbacks (play-by-play); `sh` dropbacks with a sack or a QB hit; `sacks`.
- **Sacks and hits over expected, live** (`sh_res`): `sh` less the league's rate in **last
  season's** cell (down x distance band x shotgun), so nothing from this season's later games
  enters. The opponent's habit (`sh_hab`, its previous 16 games' residual a dropback pulled by
  `K_HABIT` dropbacks, as it stood before that game) is taken out: `sh_adj = sh_res - n * sh_hab`.
- **PFR's pressures, live** (`pf_*`, 2018 on): the passers' `times_pressured`, less the league's
  rate known before the kickoff (`_league_live`: this season's known games plus last season's mean
  as 2,000 dropbacks), less the opponent's known habit. Known
  the Tuesday after the following week, so a game's PFR enters a forecast only when its
  `pfr_known_at` is before the kickoff.
- **Yards before contact, live** (`yb_*`, 2018 on): PFR's runner yards before contact over its
  carries, less the league's average a carry known before the kickoff (last season's as 1,600 carries), less the opponent's known habit. The same
  lag.
- **The rolling windows** (`*_p8`, `*_n8`): the sums over the line's **previous 8 games whose input
  was known before this kickoff** (across seasons), looking back at most 12 games.
- **The expected five** (2013 on, weekly snap counts): the previous game's five offensive linemen
  with the most snaps (ties by id). `five_snaps`: snaps they played together before this game
  (each earlier game of this team where all five played adds the fewest snaps among them, a
  stand-in for snaps on the field together). Snap counts are known a day after a game.

**Targets** (outcomes, so they may use the whole season):
- `poe` (2016 on): pressure (participation's flag, or a sack) less the league's rate in the same
  season x down x distance x pass rushers x shotgun cell, less the defense's season habit with
  this game left out (the exploration's measure).
- `sh_oe`: the same for sacks and hits (the earlier-seasons check's target, 2006 on).
- `yb_oe` (2018 on): yards before contact a carry less the season's league average.
"""

# ruff: noqa: E501

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.line_play import data as D

c = pl.col
K_HABIT = 300.0  # the opponent's habit: a pull worth 300 dropbacks (or carries x 1, see run)
K_HABIT_RUN = 150.0
WINDOW, LOOKBACK = 8, 12
HAB_WINDOW, HAB_LOOKBACK = 16, 20


def prior_window(rows: pl.DataFrame, by: str, sums: list[str], known: str, window: int = WINDOW,
                 lookback: int = LOOKBACK, suffix: str = "_p8") -> pl.DataFrame:  # fmt: skip
    """For each row (`by`, `game_id`, `kickoff`): the sums of `sums` over the `window` latest earlier
    rows of the same `by` whose `known` time is before this row's kickoff, looking back at most
    `lookback` rows. Returns `by`, `game_id`, each sum with `suffix`, `n_prior` and
    `known_max` (the latest known time among the rows used: always before the kickoff)."""
    r = rows.sort("kickoff", "game_id").with_columns(i=pl.int_range(pl.len()).over(by))
    base = r.select(by, "game_id", "kickoff", "i")
    past = r.select(by, "i", known, *sums).rename({"i": "j"})
    out = []
    for lag in range(1, lookback + 1):
        b = base.with_columns(j=c("i") - lag, lag=pl.lit(lag))
        out.append(b.join(past, on=[by, "j"], how="inner"))
    x = pl.concat(out).filter(c(known) < c("kickoff"))
    x = x.sort("lag").group_by(by, "game_id", maintain_order=True).head(window)
    agg = x.group_by(by, "game_id").agg(*[c(s).sum().alias(s + suffix) for s in sums],
                                         n_prior=pl.len(), known_max=c(known).max())  # fmt: skip
    return (
        base.select(by, "game_id")
        .join(agg, on=[by, "game_id"], how="left")
        .with_columns(*[c(s + suffix).fill_null(0.0) for s in sums], c("n_prior").fill_null(0))
    )


def dropback_frame() -> pl.DataFrame:
    """Play-level dropbacks with the live residual and, 2016 on, the target's pressure over expected."""
    d = D.load("dropbacks")
    cell = ["down", "dist", "shotgun"]
    rates = d.group_by("season", *cell).agg(sh_cell=c("sh").mean())
    d = d.join(
        rates.with_columns(season=c("season") + 1).rename({"sh_cell": "sh_last"}),
        on=["season", *cell],
        how="left",
    )
    d = d.join(rates, on=["season", *cell], how="left")
    d = d.with_columns(sh_res=c("sh") - c("sh_last"), sh_res_t=c("sh") - c("sh_cell"))
    # the target: pressure = the flag or a sack (the flag is empty on every sack before 2023)
    d = d.with_columns(
        pres=pl.when(c("season") < D.RETRO_FIRST)
        .then(None)
        .when(c("sack") == 1)
        .then(1.0)
        .otherwise(c("was_pressure").cast(pl.Float64)),
        rush=pl.when(c("number_of_pass_rushers").is_null())
        .then(-1)
        .otherwise(c("number_of_pass_rushers").clip(3, 7)),
    )
    d = d.with_columns(p_exp=c("pres").mean().over("season", *cell, "rush"))
    return d.with_columns(p_res=c("pres") - c("p_exp"))


PRIOR_DB, PRIOR_CAR = 2000.0, 1600.0  # last season's mean counts as this many dropbacks (carries)


def _league_live(g: pl.DataFrame) -> pl.DataFrame:
    """The league's PFR pressure rate and yards before contact a carry as known before each
    kickoff: this season's games whose PFR was known by then, with last season's mean counted as
    `PRIOR_DB` dropbacks (`PRIOR_CAR` carries). PFR's first season (2018) has no last season and
    uses its known games alone (its own mean before any is known)."""
    lg = g.filter(c("pfr_known").is_not_null()).select(
        "season", "pfr_known", a=c("pf").fill_null(0.0), b=pl.when(c("pf").is_not_null()).then(c("n")).otherwise(0.0),
        y=c("ybc").fill_null(0.0), k=c("car").fill_null(0.0)).sort("pfr_known")  # fmt: skip
    lg = lg.with_columns(c("b").fill_null(0.0)).with_columns(
        ca=c("a").cum_sum().over("season"),
        cb=c("b").cum_sum().over("season"),
        cy=c("y").cum_sum().over("season"),
        ck=c("k").cum_sum().over("season"),
    )
    left = g.select(
        "game_id", "team", "season", "kickoff", "pf_mu", "yb_mu", "pf_mu_last", "yb_mu_last"
    ).sort("kickoff")
    j = left.join_asof(lg.select("season", "pfr_known", "ca", "cb", "cy", "ck"), left_on="kickoff",
                       right_on="pfr_known", by="season", strategy="backward", allow_exact_matches=False)  # fmt: skip
    first = c("pf_mu_last").is_null() | (c("season") == 2018)
    j = j.with_columns(c("ca", "cb", "cy", "ck").fill_null(0.0)).with_columns(
        pf_mu_live=pl.when(first).then(pl.when(c("cb") > 0).then(c("ca") / c("cb")).otherwise(c("pf_mu")))
        .otherwise((c("ca") + PRIOR_DB * c("pf_mu_last")) / (c("cb") + PRIOR_DB)),
        yb_mu_live=pl.when(first).then(pl.when(c("ck") > 0).then(c("cy") / c("ck")).otherwise(c("yb_mu")))
        .otherwise((c("cy") + PRIOR_CAR * c("yb_mu_last")) / (c("ck") + PRIOR_CAR)),
    )  # fmt: skip
    return j.select("game_id", "team", "pf_mu_live", "yb_mu_live")


def _loo_habit(g: pl.DataFrame, res: str, n: str, out: str) -> pl.DataFrame:
    """The defense's season habit with this game left out (targets only)."""
    s = c(res).sum().over("defteam", "season")
    m = c(n).sum().over("defteam", "season")
    return g.with_columns(((s - c(res)) / (m - c(n))).fill_nan(0.0).fill_null(0.0).alias(out))


def _live_habit(g: pl.DataFrame, res: str, n: str, known: str, k: float, out: str) -> pl.DataFrame:
    """The defense's habit before each game: its previous 16 known games' residual over their count
    plus `k` (pulled toward 0)."""
    w = prior_window(
        g.rename({"defteam": "dteam"}), "dteam", [res, n], known, HAB_WINDOW, HAB_LOOKBACK, "_h"
    )
    w = w.with_columns((c(f"{res}_h") / (c(f"{n}_h") + k)).alias(out)).select(
        c("dteam").alias("defteam"), "game_id", out
    )
    return g.join(w, on=["defteam", "game_id"], how="left").with_columns(c(out).fill_null(0.0))


def team_games(refresh: bool = False) -> pl.DataFrame:
    path = D.cache_dir() / "team_frame.parquet"
    if path.exists() and not refresh:
        return pl.read_parquet(path)
    tg = D.load("team_games")
    g = derive(raw_inputs(tg)).join(fives(tg), on=["game_id", "team"], how="left")
    g = g.sort("kickoff", "team").with_columns(i_team=pl.int_range(pl.len()).over("team"))
    g.write_parquet(path)
    return g


def placeholders(tg: pl.DataFrame, due: pl.Series) -> pl.DataFrame:
    """An empty row for each team-game still to be played (a live run), so it gets its windows
    like any other. Its sums are 0 and it has no known time, so it adds nothing to any window,
    habit or league mean, its own included."""
    t = tg.filter(c("game_id").is_in(due.implode()))
    zeros = ("n", "sh", "sacks", "sh_res", "sh_res_t", "pn", "p_res", "pf", "car", "ybc")
    return t.select(
        "game_id", "team", "season", "week", "kickoff", "opponent", "qb_id",
        c("opponent").alias("defteam"), *[pl.lit(0.0).alias(x) for x in zeros],
    )  # fmt: skip


def raw_inputs(tg: pl.DataFrame) -> pl.DataFrame:
    """Each team-game's own sums (play-by-play and PFR), with the season means the targets use."""
    d = dropback_frame()
    g = d.group_by("game_id", "posteam", "defteam").agg(
        n=pl.len().cast(pl.Float64), sh=c("sh").sum(), sacks=c("sack").sum(),
        sh_res=c("sh_res").sum(), sh_res_t=c("sh_res_t").sum(),
        pn=c("pres").is_not_null().sum().cast(pl.Float64), p_res=c("p_res").sum(),
        db_known=c("known_at").max(),
    ).rename({"posteam": "team"})  # fmt: skip
    g = g.join(
        tg.select("game_id", "team", "season", "week", "kickoff", "opponent", "qb_id"),
        on=["game_id", "team"],
        how="inner",
    )
    # PFR: passers' pressures and runners' yards before contact, by the team they played for
    pg = D.load("player_games")
    pf = pg.filter(c("season") >= 2018).group_by("game_id", "team").agg(
        pf=c("pfr_pass_times_pressured").fill_null(0).sum().cast(pl.Float64),
        pf_has=c("pfr_pass_times_pressured").is_not_null().sum(),
        car=c("pfr_rush_carries").fill_null(0).sum().cast(pl.Float64),
        ybc=c("pfr_rush_rushing_yards_before_contact").fill_null(0).sum().cast(pl.Float64),
        pfr_known=c("pfr_known_at").max(),
    )  # fmt: skip
    g = g.join(pf, on=["game_id", "team"], how="left")
    g = g.with_columns(pf=pl.when(c("pf_has") > 0).then(c("pf"))).with_columns(
        car=pl.when(c("car") > 0).then(c("car")), ybc=pl.when(c("car") > 0).then(c("ybc"))
    )
    if D.DUE is not None:
        g = pl.concat([g, placeholders(tg, D.DUE["game_id"])], how="diagonal_relaxed")
    lg = g.group_by("season").agg(pf_mu=c("pf").sum() / c("n").filter(c("pf").is_not_null()).sum(),
                                  yb_mu=c("ybc").sum() / c("car").sum()).fill_nan(None)  # fmt: skip
    last = lg.with_columns(season=c("season") + 1).rename(
        {"pf_mu": "pf_mu_last", "yb_mu": "yb_mu_last"}
    )
    g = (
        g.join(lg, on="season", how="left")
        .join(last, on="season", how="left")
        .with_columns(pf_mu_last=c("pf_mu_last"), yb_mu_last=c("yb_mu_last"))
    )
    return g


def derive(g: pl.DataFrame) -> pl.DataFrame:
    """From the team-games' own sums: the league's live means, the residuals, the opponents'
    habits, the targets and the windows. Every live column of a row reads only rows known before
    its kickoff (the future-deletion check recomputes this on truncated rows)."""
    g = g.join(_league_live(g), on=["game_id", "team"], how="left")
    g = g.with_columns(
        pf_res=c("pf") - c("n") * c("pf_mu_live"),
        pf_n=pl.when(c("pf").is_not_null()).then(c("n")),
        yb_res=c("ybc") - c("car") * c("yb_mu_live"),
        yb_oe=c("ybc") / c("car") - c("yb_mu"),
    )
    # the opponents' habits before each game (live), and the targets' leave-one-out habits
    g = g.with_columns(c("sh_res").fill_null(0.0))
    g = _live_habit(g, "sh_res", "n", "db_known", K_HABIT, "sh_hab")
    gp = g.filter(c("pf_res").is_not_null())
    gp = _live_habit(gp, "pf_res", "pf_n", "pfr_known", K_HABIT, "pf_hab").select(
        "game_id", "team", "pf_hab"
    )
    gy = g.filter(c("yb_res").is_not_null())
    gy = _live_habit(gy, "yb_res", "car", "pfr_known", K_HABIT_RUN, "yb_hab").select(
        "game_id", "team", "yb_hab"
    )
    g = g.join(gp, on=["game_id", "team"], how="left").join(gy, on=["game_id", "team"], how="left")
    g = _loo_habit(g, "sh_res_t", "n", "sh_loo")
    g = _loo_habit(
        g.with_columns(p_res=pl.when(c("pn") > 0).then(c("p_res"))), "p_res", "pn", "p_loo"
    )
    gyc = g.filter(c("car").is_not_null()).with_columns(yb_r=c("ybc") - c("car") * c("yb_mu"))
    gyc = _loo_habit(gyc, "yb_r", "car", "yb_loo").select("game_id", "team", "yb_loo")
    g = g.join(gyc, on=["game_id", "team"], how="left")
    g = g.with_columns(
        sh_adj=c("sh_res") - c("n") * c("sh_hab"),
        pf_adj=c("pf_res") - c("pf_n") * c("pf_hab"),
        yb_adj=c("yb_res") - c("car") * c("yb_hab"),
        # targets, a dropback (a carry)
        sh_oe=c("sh_res_t") / c("n") - c("sh_loo"),
        poe=pl.when(c("pn") > 0).then(c("p_res") / c("pn") - c("p_loo")),
        yb_oe=c("yb_oe") - c("yb_loo"),
        sack_rate=c("sacks") / c("n"),
    )
    # the windows: the line's previous 8 known games of each live input
    w1 = prior_window(
        g.with_columns(c("sh_adj").fill_null(0.0)), "team", ["sh_adj", "n"], "db_known"
    )
    w2 = prior_window(
        g.filter(c("pf_adj").is_not_null()).with_columns(pf_nn=c("pf_n")),
        "team",
        ["pf_adj", "pf_nn"],
        "pfr_known",
    )
    w3 = prior_window(g.filter(c("yb_adj").is_not_null()), "team", ["yb_adj", "car"], "pfr_known")
    g = g.join(
        w1.rename({"n_prior": "sh_games", "known_max": "sh_known_max"}),
        on=["team", "game_id"],
        how="left",
    )
    return g.join(_on_all(g, w2, "pf"), on=["team", "game_id"], how="left").join(
        _on_all(g, w3, "yb"), on=["team", "game_id"], how="left"
    )


def _on_all(g: pl.DataFrame, w: pl.DataFrame, tag: str) -> pl.DataFrame:
    """A PFR window (computed over the team-games that have the input) with its count and latest
    known time renamed for `tag`. A team-game with no PFR row of its own gets no window."""
    return w.rename({"n_prior": f"{tag}_games", "known_max": f"{tag}_known_max"})


def fives(tg: pl.DataFrame) -> pl.DataFrame:
    """The expected five (the previous game's top five linemen by snaps), their ids and their snaps
    together before this game (2013 on)."""
    pg = D.load("player_games").filter(c("position").is_in(list(D.OL)), c("offense_snaps") > 0)
    pg = pg.join(tg.select("game_id", "team", "kickoff"), on=["game_id", "team"], how="inner")
    five = (
        pg.sort(["offense_snaps", "gsis_id"], descending=[True, False])
        .group_by("game_id", "team", maintain_order=True)
        .head(5)
    )
    five = five.group_by("game_id", "team").agg(ids=c("gsis_id").sort(), k=pl.len(), kick=c("kickoff").first(),
                                                 sk=c("snaps_known_at").max()).filter(c("k") == 5)  # fmt: skip
    t = (
        tg.select("game_id", "team", "kickoff")
        .sort("kickoff", "game_id")
        .with_columns(i=pl.int_range(pl.len()).over("team"))
    )
    five = five.join(t.select("game_id", "team", "i"), on=["game_id", "team"])
    exp = t.join(
        five.select("team", c("i") + 1, "ids", five_known="sk"), on=["team", "i"], how="inner"
    )
    exp = exp.filter(c("five_known") < c("kickoff"))
    # snaps together before this game
    e = (
        exp.select("game_id", "team", "kickoff", "ids")
        .explode("ids")
        .rename({"ids": "gsis_id", "game_id": "tgame", "kickoff": "tkick"})
    )
    p = pg.select("gsis_id", "team", "game_id", "kickoff", "offense_snaps", "snaps_known_at")
    j = e.join(p, on=["gsis_id", "team"], how="inner").filter(c("snaps_known_at") < c("tkick"))
    both = (
        j.group_by("tgame", "team", "game_id")
        .agg(k=pl.len(), m=c("offense_snaps").min())
        .filter(c("k") == 5)
    )
    st = both.group_by("tgame", "team").agg(
        five_snaps=c("m").sum().cast(pl.Float64), five_games=pl.len()
    )
    out = exp.select("game_id", "team", five_ids="ids", five_known="five_known").join(
        st.rename({"tgame": "game_id"}), on=["game_id", "team"], how="left"
    )
    return out.with_columns(c("five_snaps").fill_null(0.0), c("five_games").fill_null(0))


def season_rows(g: pl.DataFrame, num: str, den: str) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Team-season rows (`den`, `x`) and their games (`num`, `den`, `rate`, `n_games`) for
    `stabilize.components`, the rate centred at each season's mean."""
    gg = g.filter(c(num).is_not_null(), c(den) > 0).select("team", "season", num=c(num), den=c(den))
    s = gg.group_by("team", "season").agg(num=c("num").sum(), den=c("den").sum(), n_games=pl.len())
    s = s.with_columns(rate=c("num") / c("den")).with_columns(
        x=c("rate") - (c("num").sum() / c("den").sum()).over("season")
    )
    games = gg.join(s.select("team", "season", "rate", "n_games"), on=["team", "season"])
    return s, games


def as_array(g: pl.DataFrame, col: str) -> np.ndarray:
    return g[col].cast(pl.Float64).to_numpy()
