"""dline-play's ladder features (BRIEF.md, "The ladder"; decision 0065, calls 21-34).

Every column is known before the row's kickoff:
- `o_<s>`, `d_<s>`: the offense's and the defense's adjusted effects (their previous 8 known games),
  pulled toward 0 by k; `draw_<s>`: the defense's unadjusted window with the same k (I260's
  comparison). k for season t comes from `stabilize.components` on team-seasons through t - 1; a
  source's first season borrows its own.
- `prior_p`, `prior_st` (rung 2): the defense's last completed season, participation's pressure
  (offense's habit out) and stuffs, each pulled by its own k. `prior_tb`, `prior_sk`: H156's
  variant, last season's pressure on throws read at the league's time-to-throw mix (four quartile
  bins, equal weight) and its sacks over expected.
- `ravg`, `rpow_<p>`, `star_out` (rung 3, 2019 on): the expected front's snap-weighted mean of its
  rushers' pulled pressures per pass snap (and power means), and whether the front's top rusher of
  its last 4 games is missing from it.
- `lp_press`, `lp_line`, `qb_tal` (rung 4): line-play's saved `pressure_next_game` and
  `line_pass_next_game` for the offense, and qb-talent's `talent_epa_per_dropback` for its starter.
"""

# ruff: noqa: E501

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.data.gateway import stored_outputs
from pcf.experts.dline_play import data as D
from pcf.experts.dline_play import frame as F
from pcf.experts.line_play import frame as LF
from pcf.validation import stabilize as st

c = pl.col
SIDES = tuple(F.SIDES)
POWERS = (2.0, 3.0, 4.0)
REGULAR = 0.40  # a regular plays 40%+ of the team's defensive snaps (the brief)
STAR_GAMES = 4


def _k(rows: pl.DataFrame, num: str, den: str, by: str, first: int) -> dict[int, float]:
    s, games = LF.season_rows(rows.select(c(by).alias("team"), "season", num, den), num, den)
    s, games = s.filter(c("season") >= first), games.filter(c("season") >= first)
    out = {}
    for t in sorted(s["season"].unique().to_list()):
        rr, gg = s.filter(c("season") <= t), games.filter(c("season") <= t)
        if rr.height >= 20:
            s2, t2 = st.components(rr, gg, key=("team", "season"))
            out[int(t)] = st.k_of(s2, t2)
    return out


def _kcol(ks: dict[int, float], lag: int = 1) -> pl.Expr:
    lo = min(ks) if ks else 0
    return c("season").map_elements(lambda t: ks.get(int(t) - lag, ks.get(int(t), np.nan) if int(t) <= lo + lag - 1 or int(t) == lo else np.nan), return_dtype=pl.Float64)  # fmt: skip


FIRSTS = {"sh": 2007, "sk": 2007, "pf": 2018, "st": 2007, "yb": 2018}


def pulls(g: pl.DataFrame) -> dict[str, dict[int, float]]:
    ks = {}
    for s, (_res, n, _known, _kh) in F.SIDES.items():
        ks[f"d_{s}"] = _k(g.filter(c(f"da_{s}").is_not_null()), f"da_{s}", n, "dft", FIRSTS[s])
        ks[f"o_{s}"] = _k(g.filter(c(f"oa_{s}").is_not_null()), f"oa_{s}", n, "team", FIRSTS[s])
    gp = g.filter(c("fpoe").is_not_null()).with_columns(fp=c("fpoe") * c("pn"))
    ks["fpoe"] = _k(gp, "fp", "pn", "dft", 2016)
    gs = g.filter(c("fst").is_not_null()).with_columns(fs=c("fst") * c("r"))
    ks["fst"] = _k(gs, "fs", "r", "dft", 2006)
    return ks


def _time_binned() -> pl.DataFrame:
    """Per defense-season: pressure on throws at the league's time mix, and sacks over expected (H156)."""
    d = (
        LF.dropback_frame()
        .filter(c("season") >= D.RETRO_FIRST)
        .join(D.load("ttt"), on=["game_id", "play_id"], how="left")
    )
    t = d.filter(c("sack") == 0, c("time_to_throw").is_not_null(), c("pres").is_not_null())
    t = t.with_columns(
        b=c("time_to_throw").qcut(4, labels=["0", "1", "2", "3"]).over("season").cast(pl.Utf8)
    )
    t = t.with_columns(res=c("pres") - c("pres").mean().over("season", "b"))
    tb = (
        t.group_by("defteam", "season", "b")
        .agg(m=c("res").mean())
        .group_by("defteam", "season")
        .agg(tb=c("m").mean())
    )
    sk = (
        d.with_columns(sr=c("sack") - c("sack").mean().over("season", "down", "dist", "shotgun"))
        .group_by("defteam", "season")
        .agg(skr=c("sr").mean(), nn=pl.len())
    )
    return tb.join(sk, on=["defteam", "season"]).rename({"defteam": "dft"})


def front(g: pl.DataFrame) -> pl.DataFrame:
    """Rung 3: the expected front's rushers' average (and power means) and the star out, 2019 on.
    A rusher's rate: his PFR pressures over his pass snaps (defensive snaps x his team's dropback
    share that game) in every earlier game known before the kickoff, pulled toward the front's
    league mean by k pass snaps (fit on player-seasons through last season)."""
    pg = D.load("def_player_games").filter(c("season") >= D.PFR_FIRST)
    pg = pg.filter((c("position") == "DL") | c("depth_chart_position").is_in(list(D.FRONT)))
    share = g.select(
        "game_id", c("dft").alias("team"), sh_db=c("n") / (c("n") + c("r").fill_null(0.0))
    )
    team_snaps = (
        D.load("def_player_games").group_by("game_id", "team").agg(tsn=c("defense_snaps").max())
    )
    pg = pg.join(share, on=["game_id", "team"], how="left").join(
        team_snaps, on=["game_id", "team"], how="left"
    )
    pg = pg.with_columns(
        ps=c("defense_snaps") * c("sh_db").fill_null(0.6),
        pr=c("pfr_def_def_pressures").cast(pl.Float64),
    )
    has = pg.filter(c("pr").is_not_null(), c("pfr_known_at").is_not_null())
    # k per season, on player-seasons (pressures over pass snaps), fit through each season
    ps = (
        has.group_by("gsis_id", "season")
        .agg(num=c("pr").sum(), den=c("ps").sum(), n_games=pl.len())
        .filter(c("den") > 0)
    )
    ps = ps.with_columns(rate=c("num") / c("den")).with_columns(
        x=c("rate") - (c("num").sum() / c("den").sum()).over("season")
    )
    games = has.select("gsis_id", "season", num="pr", den="ps").join(
        ps.select("gsis_id", "season", "rate", "n_games"), on=["gsis_id", "season"]
    )
    kp = {}
    for t in sorted(ps["season"].unique().to_list()):
        s2, t2 = st.components(
            ps.filter(c("season") <= t), games.filter(c("season") <= t), key=("gsis_id", "season")
        )
        kp[int(t)] = st.k_of(s2, t2)
    # each player's running sums by when they became known
    cum = has.sort("pfr_known_at").with_columns(
        cpr=c("pr").cum_sum().over("gsis_id"), cps=c("ps").cum_sum().over("gsis_id")
    )
    lg = (
        has.sort("pfr_known_at")
        .with_columns(lpr=c("pr").cum_sum(), lps=c("ps").cum_sum())
        .select("pfr_known_at", "lpr", "lps")
    )
    # the expected front: the previous game's regulars, known before the kickoff
    t = (
        g.select("game_id", "dft", "season", "kickoff")
        .sort("kickoff")
        .with_columns(i=pl.int_range(pl.len()).over("dft"))
    )
    reg = pg.filter(c("defense_snaps") >= REGULAR * c("tsn")).select(
        "game_id", "team", "gsis_id", "defense_snaps", "snaps_known_at"
    )
    reg = reg.join(t.select("game_id", c("dft").alias("team"), "i"), on=["game_id", "team"])
    exp = t.join(
        reg.select(
            c("team").alias("dft"),
            (c("i") + 1).alias("i"),
            "gsis_id",
            "defense_snaps",
            "snaps_known_at",
        ),
        on=["dft", "i"],
    )
    exp = exp.filter(c("snaps_known_at") < c("kickoff")).sort("kickoff")
    exp = exp.join_asof(cum.select("gsis_id", "pfr_known_at", "cpr", "cps").sort("pfr_known_at"), left_on="kickoff", right_on="pfr_known_at",
                        by="gsis_id", strategy="backward", allow_exact_matches=False).drop("pfr_known_at")  # fmt: skip
    exp = exp.join_asof(
        lg.sort("pfr_known_at"),
        left_on="kickoff",
        right_on="pfr_known_at",
        strategy="backward",
        allow_exact_matches=False,
    )
    exp = exp.with_columns(c("cpr", "cps").fill_null(0.0), mu=c("lpr") / c("lps"),
                           k=c("season").map_elements(lambda s: kp.get(int(s) - 1, np.nan), return_dtype=pl.Float64))  # fmt: skip
    exp = exp.with_columns(rate=(c("cpr") + c("k") * c("mu")) / (c("cps") + c("k"))).filter(
        c("rate").is_not_null(), c("rate").is_finite()
    )
    aggs = [
        ((c("rate") * c("defense_snaps")).sum() / c("defense_snaps").sum()).alias("ravg"),
        pl.len().alias("front_n"),
    ]
    for p in POWERS:
        aggs.append(
            (((c("rate") ** p) * c("defense_snaps")).sum() / c("defense_snaps").sum())
            .pow(1 / p)
            .alias(f"rpow_{int(p)}")
        )
    fr = exp.group_by("game_id", "dft").agg(*aggs, ids=c("gsis_id"))
    # the star: the top pulled rate among the front's regulars in 2+ of its last 4 games
    lastk = []
    for lag in range(1, STAR_GAMES + 1):
        e = t.join(
            reg.select(
                c("team").alias("dft"),
                (c("i") + lag).alias("i"),
                "gsis_id",
                "snaps_known_at",
                season_r=pl.lit(None),
            ),
            on=["dft", "i"],
        )
        lastk.append(
            e.filter(c("snaps_known_at") < c("kickoff")).select(
                "game_id", "dft", "season", "kickoff", "gsis_id"
            )
        )
    sk = (
        pl.concat(lastk)
        .group_by("game_id", "dft", "season", "kickoff", "gsis_id")
        .agg(regs=pl.len())
        .filter(c("regs") >= 2)
        .drop("regs")
        .sort("kickoff")
    )  # a regular in 2+ of the last 4
    sk = sk.join_asof(cum.select("gsis_id", "pfr_known_at", "cpr", "cps").sort("pfr_known_at"), left_on="kickoff", right_on="pfr_known_at",
                      by="gsis_id", strategy="backward", allow_exact_matches=False).drop("pfr_known_at")  # fmt: skip
    sk = sk.join_asof(
        lg.sort("pfr_known_at"),
        left_on="kickoff",
        right_on="pfr_known_at",
        strategy="backward",
        allow_exact_matches=False,
    )
    sk = sk.with_columns(
        c("cpr", "cps").fill_null(0.0),
        k=c("season").map_elements(lambda s: kp.get(int(s) - 1, np.nan), return_dtype=pl.Float64),
    )
    sk = sk.with_columns(
        rate=(c("cpr") + c("k") * c("lpr") / c("lps")) / (c("cps") + c("k"))
    ).filter(c("rate").is_finite())
    star = (
        sk.sort("rate", descending=True)
        .group_by("game_id", "dft", maintain_order=True)
        .head(1)
        .select("game_id", "dft", star="gsis_id", star_rate="rate")
    )
    fr = fr.join(star, on=["game_id", "dft"], how="left").with_columns(
        star_out=pl.when(c("star").is_null())
        .then(0.0)
        .when(c("ids").list.contains(c("star")))
        .then(0.0)
        .otherwise(1.0)
    )
    (D.cache_dir() / "k_players.txt").write_text(repr(kp), encoding="utf-8")
    return fr.drop("ids", "star")


def features(refresh: bool = False, line: pl.DataFrame | None = None) -> pl.DataFrame:
    """`line`: line-play's rows to use for rung 4 instead of its saved history (a live run, which
    adds its own forecasts for the games due)."""
    path = D.cache_dir() / "features.parquet"
    if path.exists() and not refresh:
        return pl.read_parquet(path)
    g = F.team_games()
    ks = pulls(g)
    cols = []
    for s in SIDES:
        g = g.with_columns(
            _kcol(ks[f"d_{s}"]).alias(f"k_d_{s}"), _kcol(ks[f"o_{s}"]).alias(f"k_o_{s}")
        )
        cols += [(c(f"d_{s}_x8") / (c(f"d_{s}_n8") + c(f"k_d_{s}"))).alias(f"d_{s}"),
                 (c(f"draw_{s}_x8") / (c(f"draw_{s}_n8") + c(f"k_d_{s}"))).alias(f"draw_{s}"),
                 (c(f"o_{s}_x8") / (c(f"o_{s}_n8") + c(f"k_o_{s}"))).alias(f"o_{s}")]  # fmt: skip
    g = g.with_columns(cols)
    # rung 2: last completed season's retrospective ratings, pulled by the k known then
    kf, kst = ks["fpoe"], ks["fst"]
    ts = g.group_by("dft", "season").agg(
        fp=(c("fpoe") * c("pn")).sum(),
        pn_s=c("pn").sum(),
        fs=(c("fst") * c("r")).sum(),
        r_s=c("r").sum(),
    )
    ts = ts.with_columns(
        prior_p=pl.when(c("pn_s") > 0).then(c("fp") / (c("pn_s") + c("season").map_elements(lambda t: kf.get(int(t), np.nan), return_dtype=pl.Float64))),
        prior_st=pl.when(c("r_s") > 0).then(c("fs") / (c("r_s") + c("season").map_elements(lambda t: kst.get(int(t), np.nan), return_dtype=pl.Float64))),
    )  # fmt: skip
    tb = _time_binned().join(ts.select("dft", "season", "pn_s"), on=["dft", "season"], how="left").with_columns(
        kk=c("season").map_elements(lambda t: kf.get(int(t), np.nan), return_dtype=pl.Float64))  # fmt: skip
    tb = tb.with_columns(
        prior_tb=c("tb") * c("pn_s") / (c("pn_s") + c("kk")),
        prior_sk=c("skr") * c("nn") / (c("nn") + c("kk")),
    )
    g = g.join(
        ts.select("dft", season=c("season") + 1, prior_p="prior_p", prior_st="prior_st"),
        on=["dft", "season"],
        how="left",
    )
    g = g.join(
        tb.select("dft", season=c("season") + 1, prior_tb="prior_tb", prior_sk="prior_sk"),
        on=["dft", "season"],
        how="left",
    )
    # rung 3
    g = g.join(front(g), on=["game_id", "dft"], how="left")
    # rung 4: line-play's and qb-talent's saved histories (rule e)
    lp = (stored_outputs("line-play/in_season", 2) if line is None else line).filter(
        c("quantity").is_in(["pressure_next_game", "line_pass_next_game"])
    )
    lp = lp.pivot(on="quantity", index=["game_id", "team"], values="mean").rename(
        {"pressure_next_game": "lp_press", "line_pass_next_game": "lp_line"}
    )
    qt = stored_outputs("qb-talent/talent", 2).filter(c("quantity") == "talent_epa_per_dropback")
    qt = qt.select("game_id", c("posteam").alias("team"), qb_tal="mean").unique(["game_id", "team"])
    g = g.join(lp, on=["game_id", "team"], how="left").join(qt, on=["game_id", "team"], how="left")
    # rest-of-season targets (the front's own: the offense's habit out) and ids
    g = (
        g.sort("kickoff", "dft")
        .with_columns(
            rfp=(c("fpoe") * c("pn"))
            .fill_null(0.0)
            .reverse()
            .cum_sum()
            .reverse()
            .over("dft", "season"),
            rpn=c("pn").fill_null(0.0).reverse().cum_sum().reverse().over("dft", "season"),
            rfs=(c("fst") * c("r"))
            .fill_null(0.0)
            .reverse()
            .cum_sum()
            .reverse()
            .over("dft", "season"),
            rr=c("r").fill_null(0.0).reverse().cum_sum().reverse().over("dft", "season"),
        )
        .with_columns(
            fpoe_rest=pl.when(c("rpn") > 0).then(c("rfp") / c("rpn")),
            fst_rest=pl.when(c("rr") > 0).then(c("rfs") / c("rr")),
        )
    )
    g = g.with_columns(
        ts_id=c("dft") + c("season").cast(pl.Utf8),
        wk=c("season").cast(pl.Utf8) + "-" + c("week").cast(pl.Utf8),
    )
    g.write_parquet(path)
    (D.cache_dir() / "k.txt").write_text(repr(ks), encoding="utf-8")
    return g
