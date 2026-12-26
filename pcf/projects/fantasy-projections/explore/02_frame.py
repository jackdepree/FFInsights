"""One row per rostered QB, RB, WR and TE game, 2019-2024, with every input known at the
Saturday run, the composed stat line (R1), and the actual half / PPR / standard points.

Point-in-time: expert outputs are read from their pinned walk-forward histories (registry
`history_runs`; the crude forecaster's published lasso runs); box-score features come from
games before the row's kickoff only (strict as-of joins); retrospective outputs (VOE, WAR,
roles) from the previous season. Closing lines and the WAR unit projection are known after
Saturday: their columns end in `_close` / `_kick` and only the flagged variants use them.
"""

from __future__ import annotations

import glob

import numpy as np
import polars as pl

from common import ALL_SEASONS, KEYS, POSITIONS, save
from pcf.config import get_config

c = pl.col
D = get_config().data_dir
OUT = D / "outputs"
PAST = list(range(2016, 2025))  # history read for features; 2025 is the vault


def table(name: str, seasons=PAST) -> pl.DataFrame:
    files = [f for s in seasons for f in glob.glob(f"{D}/tables/{name}/season={s}/*.parquet")]
    if not files:
        raise FileNotFoundError(f"{name}: no parts")
    return pl.concat([pl.read_parquet(f) for f in files], how="diagonal_relaxed")


def history(path: str, run: str) -> pl.DataFrame:
    h = pl.read_parquet(f"{OUT}/{path}/{run}/history.parquet")
    assert h.filter(c("train_end") > c("as_of")).height == 0, path  # the vintage rule
    return h


# ------------------------------------------------------------------ expert outputs
def experts(base: pl.DataFrame) -> pl.DataFrame:
    po = history("player-opportunity", "3eb90c49c3e6446b9cea9af222e5184b")
    keep = ["targets", "targets_if_plays", "carries", "carries_if_plays",
            "team_targets", "team_carries"]
    po = po.filter(c("quantity").is_in(keep)).pivot("quantity", index=KEYS, values="mean")
    po = po.rename({k: f"po_{k}" for k in po.columns if k not in KEYS})
    base = base.join(po, on=KEYS, how="left")

    def one(path, run, name, keys=KEYS):
        return history(path, run).select(*keys, c("mean").alias(name))

    for path, run, name in [
        ("td-expert/skill_next_volume_trees", "7b6321a205184bd99fa03e87c78b0a4d", "td_skill"),
        ("td-expert/thrown_next_chances", "63479e9abfa3484795ce80d7a31051d6", "td_thrown"),
        ("availability/next_logit", "83fd8f3892ab42de844773a7cf3b924c", "p_absent"),
        ("participation/active", "1a5406548afa4be181c2e88b9fa3b987", "p_active"),
    ]:
        base = base.join(one(path, run, name), on=KEYS, how="left")
    for folder, name in [("receiving_next_lasso", "cr_rec"), ("rushing_next_lasso", "cr_rush"),
                         ("passing_next_lasso", "cr_pass"), ("qb_rushing_next_lasso", "cr_qbr")]:
        (f,) = glob.glob(f"{OUT}/crude-forecaster/{folder}/*/history.parquet")
        h = pl.read_parquet(f).select(*KEYS, c("mean").alias(name))
        base = base.join(h, on=KEYS, how="left")

    # Elo (Saturday) and the team's implied points from it, the opening and closing lines
    sides = base.select("game_id", "team", "home").unique()
    m = history("elo/margin", "21082e26cec94ea1920081554197d201").select(
        "game_id", "mean", "home_offense", "home_defense", "away_offense", "away_defense")
    t = history("elo/total", "417b504c3ce84c748d0b541e4de3fcc4").select("game_id", total="mean")
    e = sides.join(m.join(t, on="game_id"), on="game_id", how="left").with_columns(
        elo_margin=pl.when(c("home")).then(c("mean")).otherwise(-c("mean")),
        elo_opp_def=pl.when(c("home")).then(c("away_defense")).otherwise(c("home_defense")),
    ).with_columns(elo_pts=(c("total") + c("elo_margin")) / 2)
    base = base.join(e.select("game_id", "team", "elo_pts", "elo_margin", "elo_opp_def"),
                     on=["game_id", "team"], how="left")
    pre = table("team_game/pregame", ALL_SEASONS).select(
        "game_id", "team", imp_close=(c("total_line") - c("spread")) / 2)
    opn = table("team_game/openers", [2023, 2024]).select(
        "game_id", "team", imp_open=(c("open_total") - c("open_spread")) / 2)
    base = base.join(pre, on=["game_id", "team"], how="left")
    base = base.join(opn, on=["game_id", "team"], how="left")

    eff = history("team-efficiency/off_next3_change", "0d6fc9fb783b4198aafb17dc3f730bf1")
    base = base.join(eff.select("game_id", "team", te_off="off_rating"),
                     on=["game_id", "team"], how="left")
    base = base.join(eff.select("game_id", opponent="team", te_def="def_rating",
                                te_def_pass="def_pass", te_def_run="def_run"),
                     on=["game_id", "opponent"], how="left")
    return base


# ------------------------------------------------------------------ box-score history
def decayed(num: np.ndarray, den: np.ndarray, groups: np.ndarray, half_life: float):
    """Running decayed sums of num and den per group (rows in time order within group)."""
    keep = 0.5 ** (1 / half_life)
    a, b = np.empty_like(num), np.empty_like(den)
    sa = sb = 0.0
    prev = None
    for i, g in enumerate(groups):
        if g != prev:
            sa = sb = 0.0
            prev = g
        sa = sa * keep + num[i]
        sb = sb * keep + den[i]
        a[i], b[i] = sa, sb
    return a, b


RATES = {  # name: (numerator, denominator, shrinkage k in denominator units, half-life in games)
    "catch": ("receptions", "targets", 30, 16),
    "ypt": ("receiving_yards", "targets", 50, 16),
    "ypc": ("rushing_yards", "carries", 50, 16),
    "ypa": ("passing_yards", "attempts", 150, 16),
    "intr": ("passing_interceptions", "attempts", 300, 24),
    "fumr": ("fum_lost", "touches", 300, 24),
    "two": ("two_pt", "one", 30, 24),
    "att": ("attempts", "one", 1, 4),
    "qcar": ("carries", "one", 1, 4),
    "tdpt": ("td_all", "touches", 80, 16),
    "yps": ("scrim_yards", "snaps", 150, 16),
    "pps": ("half", "snaps", 150, 16),
    "tgt_pp": ("targets", "team_pass", 100, 8),
    "car_pr": ("carries", "team_run", 100, 8),
    "tgt_pd": ("targets", "team_drives", 30, 8),
    "car_pd": ("carries", "team_drives", 30, 8),
    "yds_pd": ("scrim_yards", "team_drives", 30, 8),
}


def player_history(stats: pl.DataFrame) -> pl.DataFrame:
    """Features after each played game, to be joined strictly before a later kickoff."""
    priors = stats.filter(c("season") <= 2018).group_by("position").agg(
        [(c(n).sum() / c(d).sum()).alias(r) for r, (n, d, _, _) in RATES.items()])
    g = stats.sort("gsis_id", "kickoff")
    out = g.select("gsis_id", "kickoff", "season", "team", "position", "half", "vol",
                   "snap_share", "opps_share")
    ids = g["gsis_id"].to_numpy()
    for r, (n, d, k, hl) in RATES.items():
        prior = g.join(priors.select("position", p=r), on="position", how="left",
                       maintain_order="left")["p"].fill_null(0).to_numpy()
        a, b = decayed(g[n].fill_null(0).to_numpy().astype(float),
                       g[d].fill_null(0).to_numpy().astype(float), ids, hl)
        out = out.with_columns(pl.Series(r, (a + k * prior) / (b + k)))
    over = "gsis_id"
    eff = c("half") / c("vol").clip(1)
    out = out.with_columns(
        l4_pts=c("half").rolling_mean(4, min_samples=1).over(over),
        l4_vol=c("vol").rolling_mean(4, min_samples=1).over(over),
        szn_pts=(c("half").cum_sum() / pl.int_range(1, pl.len() + 1)).over(over, "season"),
        std_pts=c("half").rolling_std(10, min_samples=4).over(over),
        n_games=pl.int_range(1, pl.len() + 1).over(over),
        # this game against the four before it (H270, I994)
        last_pts=c("half"),
        base_pts=c("half").shift(1).rolling_mean(4, min_samples=2).over(over),
        last_vol=c("vol"),
        base_vol=c("vol").shift(1).rolling_mean(4, min_samples=2).over(over),
        base_eff=(c("half").shift(1).rolling_sum(4, min_samples=2)
                  / c("vol").shift(1).rolling_sum(4, min_samples=2).clip(1)).over(over),
        last_eff=eff,
        snap_l2=c("snap_share").rolling_mean(2, min_samples=1).over(over),
        snap_p4=c("snap_share").shift(2).rolling_mean(4, min_samples=1).over(over),
    ).with_columns(
        sur=c("last_pts") - c("base_pts"),
        sur_vol=(c("last_vol") - c("base_vol")) * c("base_eff"),
        sur_eff=c("last_vol") * (c("last_eff") - c("base_eff")),
    )
    return out.drop("half", "vol", "snap_share", "opps_share", "season", "position",
                    "last_vol", "last_eff").rename({"team": "prev_team", "kickoff": "at"})


def defense(stats: pl.DataFrame) -> pl.DataFrame:
    """What each defense allowed, after each of its games: per target (WR, TE, RB), per carry
    (RB), per attempt (QB), touchdowns and half points per game by position; decayed (8 games)
    and shrunk (4 games) to the league mean of 2016-2018."""
    g = stats.group_by("opponent", "game_id", "kickoff", "position").agg(
        [c(x).sum() for x in ("receiving_yards", "targets", "rushing_yards", "carries",
                              "passing_yards", "attempts", "td_all", "passing_tds", "half")])
    wide = g.select("opponent", "game_id", "kickoff").unique()
    specs = []
    for p in ("WR", "TE", "RB"):
        specs.append((f"d_ypt_{p}", p, "receiving_yards", "targets", 25))
    specs += [("d_ypc_RB", "RB", "rushing_yards", "carries", 80),
              ("d_ypa_QB", "QB", "passing_yards", "attempts", 120),
              ("d_ptd_QB", "QB", "passing_tds", None, 4)]
    for p in POSITIONS:
        specs.append((f"d_pts_{p}", p, "half", None, 4))
        specs.append((f"d_td_{p}", p, "td_all", None, 4))
    for name, pos, num, den, k in specs:
        part = g.filter(c("position") == pos).select(
            "opponent", "game_id", num=c(num), den=c(den) if den else pl.lit(1.0))
        x = wide.join(part, on=["opponent", "game_id"], how="left").sort("opponent", "kickoff")
        early = part.join(wide.filter(c("kickoff").dt.year() <= 2018), on=["opponent", "game_id"],
                          how="semi")
        prior = early["num"].sum() / early["den"].sum()
        a, b = decayed(x["num"].fill_null(0).to_numpy().astype(float),
                       x["den"].fill_null(0).to_numpy().astype(float),
                       x["opponent"].to_numpy(), 8)
        wide = x.drop("num", "den").with_columns(pl.Series(name, (a + k * prior) / (b + k)))
    return wide.drop("game_id").rename({"kickoff": "at"})


def before(left: pl.DataFrame, right: pl.DataFrame, by_left: str, by_right: str) -> pl.DataFrame:
    """Each left row with the latest right row strictly before its kickoff."""
    out = left.with_columns(_t=c("kickoff") - pl.duration(seconds=1)).sort("_t")
    return out.join_asof(right.sort("at"), left_on="_t", right_on="at", by_left=by_left,
                         by_right=by_right, strategy="backward").drop("_t", "at", strict=False)


def main():
    sched = table("team_game/schedule").select(
        "game_id", "team", "opponent", "home", "week", "season", "kickoff", "game_type")
    roster = table("player_game/roster").select(
        "gsis_id", "game_id", "season", "team", "position", "full_name")
    st = table("player_game/stats")
    zero = lambda *x: pl.sum_horizontal(c(n).fill_null(0) for n in x)  # noqa: E731
    st = st.with_columns(
        half=(c("fantasy_points") + c("fantasy_points_ppr")) / 2,
        fum_lost=zero("rushing_fumbles_lost", "receiving_fumbles_lost", "sack_fumbles_lost"),
        two_pt=zero("passing_2pt_conversions", "rushing_2pt_conversions",
                    "receiving_2pt_conversions"),
        td_all=zero("rushing_tds", "receiving_tds"),
        scrim_yards=zero("rushing_yards", "receiving_yards"),
        one=pl.lit(1.0),
    )
    st = st.join(roster.select(*KEYS, "team", "position"), on=KEYS, how="inner").filter(
        c("position").is_in(POSITIONS))
    st = st.join(sched.select("game_id", "team", "opponent", "kickoff"), on=["game_id", "team"],
                 how="inner")
    st = st.with_columns(
        vol=pl.when(c("position") == "QB").then(zero("attempts", "carries"))
        .otherwise(zero("targets", "carries")),
        touches=zero("receptions", "carries", "attempts"),
    )
    snaps = table("player_game/snaps", range(2016, 2025)).select(
        *KEYS, snaps="offense_snaps", snap_share="offense_pct")
    team_pass = table("team_game/stats").select(
        "game_id", "team", team_pass=c("attempts"), team_run=c("carries"))
    drives = table("drive/summary").group_by("game_id", team="posteam").agg(team_drives=pl.len())
    st = st.join(snaps, on=KEYS, how="left").join(team_pass, on=["game_id", "team"], how="left")
    st = st.join(drives, on=["game_id", "team"], how="left").with_columns(
        opps_share=pl.lit(None, pl.Float64))

    # base rows: every rostered skill player the participation expert forecast
    part = history("participation/trees_week", "2abc96bcab5047f5b7d505416f538b0f").select(
        *KEYS, "as_of", part_share="if_nonzero_mean")
    base = part.join(roster, on=KEYS, how="inner").filter(
        c("position").is_in(POSITIONS) & c("season").is_in(ALL_SEASONS))
    base = base.join(sched.drop("season"), on=["game_id", "team"], how="inner").filter(
        c("game_type") == "REG")
    base = experts(base)
    base = before(base, player_history(st), "gsis_id", "gsis_id")
    base = before(base, defense(st), "opponent", "opponent")

    base = retro(base)
    base = ecr_inputs(base)

    actual = st.select(
        *KEYS, y="half", y_ppr=c("fantasy_points_ppr"), y_std=c("fantasy_points"),
        a_targets="targets", a_carries="carries", a_attempts="attempts", a_rec="receptions",
        a_rec_yds="receiving_yards", a_rush_yds="rushing_yards", a_pass_yds="passing_yards",
        a_td=c("td_all"), a_pass_td="passing_tds", a_int="passing_interceptions",
        a_fum="fum_lost", a_two="two_pt", a_vol="vol")
    base = base.join(actual, on=KEYS, how="left")
    base = compose(base)
    base = base.with_columns(week_id=c("season") * 100 + c("week"))
    assert base.select(KEYS).is_duplicated().sum() == 0
    save(base, "frame")
    print(base.shape, "played rows", base["y"].is_not_null().sum())


def retro(base: pl.DataFrame) -> pl.DataFrame:
    """Last season's VOE, WAR and role table; this week's team WAR unit projections."""
    voe = pl.read_parquet(f"{OUT}/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet")
    voe = voe.filter(c("job").is_in(["qb", "back", "receiver"])).group_by(
        "gsis_id", "use_in", "job").agg(
        v=(c("value") * c("chances")).sum() / c("chances").sum(), n=c("chances").sum())
    for job in ("qb", "back", "receiver"):
        j = voe.filter(c("job") == job).select(
            "gsis_id", season=c("use_in").cast(pl.Int32), **{f"voe_{job}": c("v")},
            **{f"voe_{job}_n": c("n")})
        base = base.join(j, on=["gsis_id", "season"], how="left")
    war = pl.read_parquet(f"{OUT}/war/a8774897749247efa568f2b4e8a69108/history.parquet")
    war = war.sort("plays").group_by("gsis_id", "season").last().select(
        "gsis_id", season=(c("season") + 1).cast(pl.Int32), war_next="mean",
        war_points="points", war_rate="rate")
    base = base.join(war, on=["gsis_id", "season"], how="left")

    u = pl.read_parquet(f"{OUT}/war/a8774897749247efa568f2b4e8a69108/units.parquet")
    sched = table("team_game/schedule").select("game_id", "team", "kickoff")
    u = u.join(sched, on=["game_id", "team"])
    now_o = u.filter(c("side") == "o").select("game_id", "team", warunit_o_kick="mean")
    now_d = u.filter(c("side") == "d").select("game_id", opponent="team", warunit_d_kick="mean")
    base = base.join(now_o, on=["game_id", "team"], how="left")
    base = base.join(now_d, on=["game_id", "opponent"], how="left")
    # Saturday-safe form: the unit's projection for its previous game
    for side, by, name in (("o", "team", "warunit_o_prev"), ("d", "opponent", "warunit_d_prev")):
        prev = u.filter(c("side") == side).select(c("team").alias(by), at="kickoff",
                                                  **{name: c("mean")})
        base = before(base, prev, by, by)

    r = pl.read_parquet(f"{OUT}/roles-archetypes/696a3f0b827f48549dfc9e3393655df1/history.parquet")
    r = r.filter(c("side") == "offense").sort("snaps").group_by("gsis_id", "season").last()
    r = r.select("gsis_id", season=(c("season") + 1).cast(pl.Int32), role="coarse",
                 **{f"z{i}": c(f"z{i}") for i in range(6)})
    return base.join(r, on=["gsis_id", "season"], how="left")


def ecr_inputs(base: pl.DataFrame) -> pl.DataFrame:
    """This week's ECR, last week's, the 3-week mean and the season's running ecr_sd."""
    e = table("player_game/ecr", range(2021, 2025)).select(
        *KEYS, "season", "ecr_rank", "ecr_sd", "ecr_best", "ecr_worst", "ecr_position",
        "known_at")
    sched = table("team_game/schedule").select("game_id", "week", "kickoff").unique()
    e = e.join(sched, on="game_id").sort("gsis_id", "kickoff")
    e = e.with_columns(
        ecr_prev=c("ecr_rank").shift(1).over("gsis_id", "season"),
        ecr_prev3=c("ecr_rank").shift(1).rolling_mean(3, min_samples=1).over("gsis_id", "season"),
        sd_prev=c("ecr_sd").shift(1).over("gsis_id", "season"),
        sd_sum=c("ecr_sd").shift(1).cum_sum().over("gsis_id", "season"),
        sd_mean_past=(c("ecr_sd").shift(1).cum_sum()
                      / c("ecr_sd").shift(1).cum_count()).over("gsis_id", "season"),
    )
    base = base.join(e.drop("season", "week", "kickoff"), on=KEYS, how="left")
    bad = base.filter(c("known_at") > c("kickoff")).height
    assert bad == 0, f"{bad} ECR snapshots after kickoff"
    return base.drop("known_at")


def compose(f: pl.DataFrame) -> pl.DataFrame:
    """R1: the stat line, conditional on playing, then scored. No fitting here."""
    qb = c("position") == "QB"
    z = lambda x: c(x).fill_null(0.0)  # noqa: E731
    tgt = pl.when(qb).then(0.0).otherwise(c("po_targets_if_plays").fill_null(0.0))
    car = pl.when(qb).then(z("qcar")).otherwise(c("po_carries_if_plays").fill_null(0.0))
    att = pl.when(qb).then(z("att")).otherwise(0.0)
    f = f.with_columns(l_targets=tgt, l_carries=car, l_att=att)
    f = f.with_columns(
        l_rec=c("l_targets") * z("catch"),
        l_rec_yds=pl.when(qb).then(0.0).otherwise(c("cr_rec").fill_null(c("l_targets") * z("ypt"))),
        l_rush_yds=pl.when(qb).then(c("cr_qbr").fill_null(c("l_carries") * z("ypc")))
        .otherwise(c("cr_rush").fill_null(c("l_carries") * z("ypc"))),
        l_pass_yds=pl.when(qb).then(c("cr_pass").fill_null(c("l_att") * z("ypa"))).otherwise(0.0),
        l_td=z("td_skill"),
        l_pass_td=pl.when(qb).then(z("td_thrown")).otherwise(0.0),
        l_int=c("l_att") * z("intr"),
        l_two=z("two"),
    )
    f = f.with_columns(l_fum=(c("l_rec") + c("l_carries") + c("l_att")) * z("fumr"))
    return f.with_columns(r1=line_points("l_", 0.5))


def line_points(p: str, per_catch: float) -> pl.Expr:
    return (0.1 * (c(f"{p}rec_yds") + c(f"{p}rush_yds")) + 0.04 * c(f"{p}pass_yds")
            + 6 * c(f"{p}td") + 4 * c(f"{p}pass_td") + per_catch * c(f"{p}rec")
            - 2 * (c(f"{p}int") + c(f"{p}fum")) + 2 * c(f"{p}two"))


if __name__ == "__main__":
    main()
