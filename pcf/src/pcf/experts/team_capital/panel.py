"""The rows team-capital scores, built from what was known.

A view at 1 March of season Y sees deals signed in earlier years (a year-Y deal is dated like that
year's draft); a view at Y's first kickoff also sees Y's deals, of which only those the wire dates
before kickoff count. Player facts are always from seasons before Y, except the outcomes, which
are kept in columns starting `y`.
"""

from datetime import UTC, datetime

import polars as pl

from pcf.data.gateway import Gateway
from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import gate as G

c = pl.col
ELIGIBLE = ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB")
STATS = [
    "targets", "receiving_yards", "receiving_tds", "receiving_air_yards", "carries",
    "rushing_yards", "rushing_tds", "passing_yards", "passing_tds", "def_sacks", "def_qb_hits",
    "def_tackles_solo", "def_tackles_for_loss", "def_interceptions", "def_pass_defended",
]  # fmt: skip
INPUTS = {
    **D.TABLES,
    "draft_pick": ("pick",),
    "player_game": ("stats", "snaps"),
    "game": ("schedule",),
    "war": 7,
    "aging/next_share": 1,
}
VETERAN_SEASONS = 4  # completed seasons: a rookie contract is over


def march(year: int, gateway: Gateway):
    """The view at 1 March of season `year`."""
    return gateway.view(datetime(year, 3, 1, tzinfo=UTC), "offseason_events", INPUTS)


def kickoff(year: int, gateway: Gateway) -> datetime:
    """The season's first game."""
    return gateway.calendar.games.filter(c("season") == year)["kickoff"].min()


def eve(year: int, gateway: Gateway):
    return gateway.view(kickoff(year, gateway), "offseason_events", INPUTS)


def veteran_deals(view) -> pl.DataFrame:
    """Veteran deals known at the view's moment (dated where the wire says)."""
    return D.deals(view).filter("veteran")


def in_force(deals: pl.DataFrame, season: int) -> pl.DataFrame:
    """Each player's latest veteran deal that covers `season`, with its pay rank at the position
    group among the season's deals in force (1 = highest) and its age in seasons."""
    covering = deals.filter(
        (c("season") <= season) & (c("season") + c("years").fill_null(1) - 1 >= season)
    ).sort("gsis_id", "season", "signed_on", "apy", nulls_last=False)
    latest = covering.unique("gsis_id", keep="last", maintain_order=True)
    return latest.select(
        "gsis_id",
        "group",
        "cap_pct",
        "guaranteed",
        "team",
        deal_season="season",
        deal_years="years",
        deal_age=season - c("season"),
        payrank=c("cap_pct").rank("average").over("group") / c("cap_pct").count().over("group"),
    )


def war_values(view) -> pl.DataFrame:
    """WAR's saved player values by season: forward points, and their z within position group."""
    w = (
        view.output("war")
        .group_by("gsis_id", "season")
        .agg(
            war_fwd=c("forward_points").sum(),
            war_pts=c("points").sum(),
            war_group=c("group").sort_by("plays").last(),
        )
    )
    z = (c("war_fwd") - c("war_fwd").mean().over("war_group", "season")) / c("war_fwd").std().over(
        "war_group", "season"
    )
    return w.with_columns(war_z=z)


def box(view, seasons: list[int]) -> pl.DataFrame:
    """Season totals of the box score and of snaps (offence plus defence)."""
    x = view.table("player_game", seasons, ["gsis_id", "season", *STATS, "offense_snaps",
                                              "defense_snaps"])  # fmt: skip
    return x.group_by("gsis_id", "season").agg(
        *[c(s).sum() for s in STATS],
        snaps=(c("offense_snaps").fill_null(0) + c("defense_snaps").fill_null(0)).sum(),
        games=((c("offense_snaps").fill_null(0) + c("defense_snaps").fill_null(0)) > 0).sum(),
    )


def draft_slots(view) -> pl.DataFrame:
    return (
        view.table("draft_pick")
        .filter(c("gsis_id").is_not_null())
        .sort("season")
        .unique("gsis_id", keep="first", maintain_order=True)
        .select("gsis_id", draft_overall="pick")
    )


def a_rows(shares: pl.DataFrame, gateway: Gateway, years: range) -> pl.DataFrame:
    """One row per veteran and target season Y: aging's forecast, the share that followed
    (`y`, 0 if he left the league) and pay in force in March and on the eve of the season.

    `shares`: aging's own frame (`frame.base_rows(seasons, "snap")`): season s, `u`, `yraw`.
    """
    out = []
    for year in years:
        early, late = march(year, gateway), eve(year, gateway)
        old = veteran_deals(early)
        new = veteran_deals(late)
        dated = new.filter((c("season") == year) & (c("signed_on") < kickoff(year, gateway).date()))
        march_force = in_force(old.filter(c("season") < year), year)
        eve_force = in_force(pl.concat([old.filter(c("season") < year), dated]), year)
        fc = (
            early.output("aging/next_share")
            .filter((c("quantity") == "snap_share_next_season") & (c("season") == year))
            .select("gsis_id", "pos", aging="mean")
        )
        prior = shares.filter(c("season") == year - 1).select(
            "gsis_id", "yrs", prior_share="u", age="age", y="yraw"
        )
        signed_before = old.filter(c("season") < year).select("gsis_id").unique()
        rows = fc.join(prior, on="gsis_id", how="inner").filter(c("pos").is_in(list(ELIGIBLE)))
        rows = rows.filter(
            (c("yrs") >= VETERAN_SEASONS - 1)
            | c("gsis_id").is_in(signed_before["gsis_id"].implode())
        )
        for name, force in (("m", march_force), ("e", eve_force)):
            rows = rows.join(
                force.select(
                    "gsis_id",
                    **{
                        f"{name}_has": pl.lit(1.0),
                        f"{name}_lpay": c("cap_pct").clip(lower_bound=0.1).log(),
                        f"{name}_rank": c("payrank"),
                        f"{name}_age": c("deal_age").cast(pl.Float64),
                    },
                ),
                on="gsis_id",
                how="left",
            )
        cuts = [f"{n}_{k}" for n in "me" for k in ("has", "lpay", "rank", "age")]
        rows = rows.with_columns(c(cuts).fill_null(0.0), Y=pl.lit(year, pl.Int32))
        undated = new.filter((c("season") == year) & c("signed_on").is_null())
        rows = rows.with_columns(
            undated_new=c("gsis_id").is_in(undated["gsis_id"].implode()),
        )
        out.append(rows)
    return pl.concat(out)


def b_rows(
    shares: pl.DataFrame, birth: pl.DataFrame, gateway: Gateway, years: range,
    end: datetime | None = None, players: pl.DataFrame | None = None,
) -> pl.DataFrame:  # fmt: skip
    """One row per veteran deal signed in year Y (the largest if a player signed twice), with
    what was known on 1 March Y. `y`: the deal's cap share. `between`: dated before Y's first
    game. `inseason`: dated on or after it.

    With `players` (gsis_id, position, group, Y) the rows are those players instead, signed or
    not, and nothing after 1 March is read."""
    if players is None:
        final = veteran_deals(gateway.view(end, "offseason_events", INPUTS))
    out = []
    for year in years:
        view = march(year, gateway)
        first = kickoff(year, gateway).date()
        if players is None:
            signed = final.filter(c("season") == year).sort("gsis_id", "apy", "signed_on")
            signed = signed.unique("gsis_id", keep="last", maintain_order=True).select(
                "gsis_id",
                "position",
                "group",
                y=c("cap_pct"),
                signed_on="signed_on",
                between=(c("signed_on") < first).fill_null(False),
                inseason=(c("signed_on") >= first).fill_null(False),
            )
        else:
            signed = players.filter(c("Y") == year).drop("Y")
        prior = D.deals(view).filter((c("season") < year) & (c("contract_type") != "Practice"))
        last = (
            prior.sort("gsis_id", "season", "apy")
            .group_by("gsis_id", maintain_order=True)
            .agg(last_cap=c("cap_pct").last(), n_deals=pl.len())
        )
        seasons = [s for s in range(year - 3, year) if s >= 2013]
        stats = box(view, seasons)
        rows = signed.join(last, on="gsis_id", how="left")
        rows = rows.join(draft_slots(view), on="gsis_id", how="left")
        rows = rows.join(birth, on="gsis_id", how="left")
        rows = rows.with_columns(
            age=(pl.date(year, 3, 1) - c("birth")).dt.total_days() / 365.25,
            years_in=(year - c("entry")).cast(pl.Float64),
        ).drop("birth", "entry")
        for back in (1, 2):
            s = shares.filter(c("season") == year - back).select(
                "gsis_id", **{f"share_{back}": c("u")}
            )
            rows = rows.join(s, on="gsis_id", how="left")
            values = war_values(view).filter(c("season") == year - back)
            # his place at the position among every player WAR valued: 0 worst, 1 best
            place = c("war_z").rank("average").over("war_group") / c("war_z").count().over(
                "war_group"
            )
            w = values.with_columns(war_rank=place).select(
                "gsis_id", **{f"war_z_{back}": c("war_z"), f"war_fwd_{back}": c("war_fwd"),
                              f"war_rank_{back}": c("war_rank")}
            )  # fmt: skip
            rows = rows.join(w, on="gsis_id", how="left")
            st = stats.filter(c("season") == year - back).drop("season")
            if back == 1:
                rows = rows.join(st, on="gsis_id", how="left")
            else:
                rows = rows.join(
                    st.select("gsis_id", snaps_2="snaps", games_2="games"), on="gsis_id", how="left"
                )
        career = box(view, [s for s in range(2013, year)]).group_by("gsis_id").agg(
            career_snaps=c("snaps").sum(), career_games=c("games").sum(),
            career_touches=(c("carries") + c("targets")).sum(),
        )  # fmt: skip
        three = stats.group_by("gsis_id").agg(
            snaps_3=c("snaps").sum(), games_3=c("games").sum(),
            touches_3=(c("carries") + c("targets")).sum(),
        )  # fmt: skip
        rows = rows.join(career, on="gsis_id", how="left").join(three, on="gsis_id", how="left")
        # the position's market the year before: the mean of its three biggest new deals
        top = (
            prior.filter(c("veteran") & c("season").is_between(year - 2, year - 1))
            .group_by("group")
            .agg(top3=c("cap_pct").top_k(3).mean())
        )
        rows = rows.join(top, on="group", how="left").with_columns(Y=pl.lit(year, pl.Int32))
        out.append(rows)
    return pl.concat(out, how="diagonal_relaxed")


def gate_rows(
    shares: pl.DataFrame, team_shares: pl.DataFrame, birth: pl.DataFrame, gateway: Gateway,
    years: range,
) -> pl.DataFrame:  # fmt: skip
    """The gate's rows for each season t: treated and control deals with what was known on
    1 March of t, and the outcomes `y_team` (share with the deal's team, 0 off it) and `y_any`.

    `team_shares`: gsis_id, season, team, u (snap share by team).
    """
    out = []
    for year in years:
        view = march(year, gateway)
        live = G.standing(veteran_deals(view), D.cash(view), year)
        rows = live.join(
            shares.filter(c("season") == year - 1).select(
                "gsis_id", "pos", share_1="u", own_team="team", y_any="yraw"
            ),
            on="gsis_id",
        ).filter(c("team").str.split("/").list.contains(c("own_team")))
        for back in (2, 3):
            s = shares.filter(c("season") == year - back).select(
                "gsis_id", **{f"share_{back}": c("u")}
            )
            rows = rows.join(s, on="gsis_id", how="left")
        for back in (1, 2):
            w = (
                war_values(view)
                .filter(c("season") == year - back)
                .select("gsis_id", **{f"war_{back}": c("war_z")})
            )
            rows = rows.join(w, on="gsis_id", how="left")
        rows = rows.join(
            team_shares.filter(c("season") == year).select("gsis_id", own_team="team", y_team="u"),
            on=["gsis_id", "own_team"],
            how="left",
        ).with_columns(c("y_team").fill_null(0.0))
        rows = rows.join(birth, on="gsis_id", how="left").with_columns(
            age=(pl.date(year, 3, 1) - c("birth")).dt.total_days() / 365.25,
            lpay=c("cap_pct").clip(lower_bound=0.1).log(),
        )
        out.append(rows.drop("birth", "entry"))
    return pl.concat(out)
