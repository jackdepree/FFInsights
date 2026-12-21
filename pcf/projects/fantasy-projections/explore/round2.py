"""Shared pieces of round 2 (where ECR beats us): the news and newness flags, R1's stat parts, the
ECR bar, shuffled-copy tests and the planted-effect check.

Flags are for slicing misses and choosing rows, never model inputs. Some are only settled at the
inactive list (about 90 minutes before kickoff): who is newly out, who is back.
"""

from __future__ import annotations

import importlib

import numpy as np
import polars as pl

from common import KEYS, POSITIONS, TEST, compare, fmt, load, save, season_gains, with_loss
from engine import on_rows, ranges, walk

c = pl.col
fr = importlib.import_module("02_frame")
ladder = importlib.import_module("03_ladder")
shuffled = importlib.import_module("05_tests").shuffled
COPIES = 19
GROUP = ["game_id", "team", "position"]
REGULAR = 0.4  # mean snap share over his last four played games
LONG = 3  # team games missed for a "return"


def bar_rows() -> pl.DataFrame:
    """The ECR bar (the lasso fit, round 1's winner) on the yardstick rows."""
    bars = load("bars")
    meta = load("model_frame").select(*KEYS, "position", "season", "week_id")
    b = bars.filter((c("variant") == "ecr_lasso_half") & c("y").is_not_null())
    rows = bars.filter((c("variant") == "ecr_iso_half") & c("y").is_not_null()).select(KEYS)
    b = b.join(rows, on=KEYS, how="semi").drop("position", "season", "week_id", strict=False)
    return with_loss(b.join(meta, on=KEYS)).filter(c("season").is_in(TEST))


def parts(f: pl.DataFrame) -> pl.DataFrame:
    """R1's anchored stat line (03_ladder.anchored, on Elo's points), part by part (m_*)."""
    keys = ["game_id", "team"]
    teams = f.group_by(*keys, "season").agg(
        td=c("a_td").sum(), ptd=c("a_pass_td").sum(),
        yds=(c("a_rec_yds") + c("a_rush_yds")).sum(), imp=c("elo_pts").first())
    fits = []
    for season in range(2020, 2025):
        past = teams.filter((c("season") < season) & c("imp").is_not_null() & (c("yds") > 0))
        if past.height < 100:
            continue
        row = {"season": season}
        for col in ("td", "ptd", "yds"):
            row[f"slope_{col}"], row[f"icpt_{col}"] = np.polyfit(
                past["imp"].to_numpy(), past[col].to_numpy().astype(float), 1)
        fits.append(row)
    fits = pl.DataFrame(fits).with_columns(c("season").cast(f["season"].dtype))
    x = f.join(fits, on="season", how="left", maintain_order="left")
    yds = (c("l_rec_yds") + c("l_rush_yds")) * c("p_active").fill_null(0)
    x = x.with_columns(_yds=yds).with_columns(
        s_td=c("td_skill").sum().over(keys), s_ptd=c("td_thrown").sum().over(keys),
        s_yds=c("_yds").sum().over(keys))
    has = c("elo_pts").is_not_null() & c("slope_td").is_not_null()
    scale = pl.when(has).then(
        ((c("icpt_yds") + c("slope_yds") * c("elo_pts")) / c("s_yds")).clip(0.7, 1.3)
    ).otherwise(1.0)
    x = x.with_columns(
        m_td=pl.when(has).then(c("l_td") / c("s_td") * (c("icpt_td") + c("slope_td") * c("elo_pts")))
        .otherwise(c("l_td")),
        m_pass_td=pl.when(has & (c("l_pass_td") > 0))
        .then(c("l_pass_td") / c("s_ptd") * (c("icpt_ptd") + c("slope_ptd") * c("elo_pts")))
        .otherwise(c("l_pass_td")),
        m_rec_yds=c("l_rec_yds") * scale, m_rush_yds=c("l_rush_yds") * scale,
        m_pass_yds=c("l_pass_yds") * scale, m_rec=c("l_rec"), m_int=c("l_int"),
        m_fum=c("l_fum"), m_two=c("l_two"),
        imp_td=c("icpt_td") + c("slope_td") * c("elo_pts"), s_ptd=c("s_ptd"))
    err = (x.select(ladder.line_points("m_", 0.5).alias("p"))["p"] - x["r1"]).abs().max()
    assert err < 1e-6, f"parts do not add back to r1: {err}"
    return x.select(*f.columns, "m_td", "m_pass_td", "m_rec_yds", "m_rush_yds", "m_pass_yds",
                    "m_rec", "m_int", "m_fum", "m_two", "imp_td", "s_ptd")


# ------------------------------------------------------------------ news and newness
def flags() -> pl.DataFrame:
    """One row per frame row: the week's news for the player and his position group."""
    f = load("model_frame")
    base = f.select(*KEYS, "position", "season", "week", "team", "kickoff", "part_share")
    snaps = fr.table("player_game/snaps", range(2016, 2025)).select(
        *KEYS, snaps="offense_snaps", share="offense_pct")
    sched = fr.table("team_game/schedule").select("game_id", "team", "season", "kickoff")
    sched = sched.sort("team", "kickoff").with_columns(
        no=pl.int_range(pl.len()).over("team", "season"))
    played = snaps.filter(c("snaps") > 0).join(
        fr.table("team_game/schedule").select("game_id", "kickoff", "season").unique("game_id"),
        on="game_id").sort("gsis_id", "kickoff")
    roster = fr.table("player_game/roster").select(*KEYS, "team", "rookie_year")
    played = played.join(roster.select(*KEYS, "team"), on=KEYS, how="left").with_columns(
        l4=c("share").rolling_mean(4, min_samples=1).over("gsis_id"),
        best=c("share").cum_max().over("gsis_id"))
    state = played.select("gsis_id", at="kickoff", l4="l4", best="best", last_season="season",
                          last_team="team")
    x = base.join(sched.select("game_id", "team", "no"), on=["game_id", "team"], how="left")
    x = fr.before(x, state, "gsis_id", "gsis_id")
    # the team game number of his last played game this season, with this team
    last = played.join(sched.select("game_id", "team", "no"), on=["game_id", "team"], how="inner")
    x = fr.before(x, last.select("gsis_id", "season", "team", at="kickoff", last_no="no"),
                  ["gsis_id", "season", "team"], ["gsis_id", "season", "team"])
    x = x.with_columns(missed=pl.when(c("last_no").is_not_null())
                       .then(c("no") - c("last_no") - 1).otherwise(c("no")))
    x = x.join(snaps.select(*KEYS, "snaps"), on=KEYS, how="left")
    x = x.with_columns(plays=c("snaps").fill_null(0) > 0,
                       regular=(c("l4") >= REGULAR).fill_null(False))

    inj = fr.table("player_game/injury", range(2019, 2025)).select(*KEYS, "report_status", "known_at")
    inj = inj.join(base.select(*KEYS, "kickoff"), on=KEYS).filter(c("known_at") <= c("kickoff"))
    x = x.join(inj.select(*KEYS, "report_status").unique(KEYS), on=KEYS, how="left")
    x = x.with_columns(
        on_report=c("report_status").is_in(["Questionable", "Doubtful", "Out"]).fill_null(False))

    # the player's previous team game: did he play it (for "newly out")
    prev = sched.with_columns(prev_game=c("game_id").shift(1).over("team", "season"))
    x = x.join(prev.select("game_id", "team", "prev_game"), on=["game_id", "team"], how="left")
    x = x.join(snaps.select("gsis_id", prev_game="game_id", prev_snaps="snaps"),
               on=["gsis_id", "prev_game"], how="left")
    x = x.with_columns(
        newly_out=c("regular") & ~c("plays") & (c("prev_snaps").fill_null(0) > 0),
        returned=c("regular") & c("plays") & (c("missed") >= LONG),
        mate_report=c("on_report") & c("regular"),
        first_start=((c("part_share") >= 0.5) & (c("best").fill_null(0) < 0.5)).fill_null(False))
    # position-group sums, the player himself removed
    for n in ("newly_out", "returned", "mate_report"):
        x = x.with_columns((c(n).cast(pl.Int32).sum().over(GROUP) - c(n).cast(pl.Int32)).alias(f"t_{n}"))
    x = x.with_columns(
        g_return=c("returned").any().over(GROUP), g_depart=c("newly_out").any().over(GROUP))
    info = fr.table("player_game/roster").select(*KEYS, "rookie_year")
    x = x.join(info, on=KEYS, how="left")
    x = x.with_columns(
        rookie=(c("rookie_year") == c("season")).fill_null(False),
        mover=((c("last_season") < c("season")) & (c("last_team") != c("team"))).fill_null(False))
    # a move is a fact of the season, not only of his first game
    x = x.with_columns(mover=c("mover").any().over("gsis_id", "season", "team"))
    x = x.with_columns(
        news=c("on_report") | (c("t_mate_report") > 0) | c("first_start") | c("returned")
        | (c("t_newly_out") > 0))
    return x.select(*KEYS, "on_report", c("t_mate_report").gt(0).alias("mate_report"),
                    "first_start", "returned", c("t_newly_out").gt(0).alias("mate_out"),
                    "news", "rookie", "mover", "g_return", "g_depart", "regular", "plays")


# ------------------------------------------------------------------ tests
def run_walk(f: pl.DataFrame, cols: list[str], rows: pl.DataFrame | None = None) -> pl.DataFrame:
    """Walk, range and keep the yardstick rows (and `rows`, keys)."""
    d = on_rows(ranges(walk(f, cols), f), f)
    return d if rows is None else d.join(rows.select(KEYS), on=KEYS, how="semi")


def input_test(name: str, f: pl.DataFrame, base: list[str], added: list[str],
               rows: pl.DataFrame | None = None, copies: int = COPIES, bar: pl.DataFrame | None = None,
               verbose: bool = True) -> dict:
    """`added` beside `base`, against the same without them and `copies` shuffled copies."""
    b, w = run_walk(f, base, rows), run_walk(f, base + added, rows)
    cmp = compare(w, b)
    nulls = [compare(run_walk(shuffled(f, added, s), base + added, rows), b)["gain"]
             for s in range(1, copies + 1)]
    out = {"name": name, **cmp, "copy_max": max(nulls) if nulls else np.nan,
           "beaten": sum(cmp["gain"] > n for n in nulls), "seasons": season_gains(w, b),
           "with": w, "base": b}
    if verbose:
        print(f"{name}\n   gain {fmt(cmp)} rows {cmp['rows']}  largest of {copies} shuffled "
              f"{out['copy_max']:+.2f}%  copies beaten {out['beaten']}/{copies}\n   by season "
              f"{out['seasons']}  by position "
              f"{ {p: round(compare(w.filter(c('position') == p), b)['gain'], 2) for p in POSITIONS if w.filter(c('position') == p).height} }",
              flush=True)
        if bar is not None:
            for n, d in (("base", b), ("with", w)):
                print(f"   {n} vs ECR bar {fmt(compare(d, bar))}  {season_gains(d, bar)}")
    return out


def planted(label: str, f: pl.DataFrame, base: list[str], added: list[str], size: float,
            rows: pl.DataFrame | None = None, copies: int = COPIES) -> None:
    """A known effect of `size` points per standard deviation of the first added column, planted in
    the real outcomes, must be found above the shuffled copies (W37)."""
    x = c(added[0]).fill_null(0)
    sd = f.select(x.std()).item()
    g = f.with_columns(y=c("y") + size * (x - x.mean()) / sd)
    out = input_test(f"planted {size:+.1f} pt per sd: {label}", g, base, added, rows, copies,
                     verbose=False)
    print(f"planted {size:+.1f} points per sd, {label}: gain {fmt(out)}, largest shuffled "
          f"{out['copy_max']:+.2f}%, copies beaten {out['beaten']}/{copies}", flush=True)


# ------------------------------------------------------------------ the passing-TD split
def starter() -> pl.Expr:
    """The team's expected starting QB: the highest Saturday forecast of snap share x active."""
    w = pl.when(c("position") == "QB").then(
        c("part_share").fill_null(0) * c("p_active").fill_null(0)).otherwise(0.0)
    return (c("position") == "QB") & (w > 0) & (w == w.max().over("game_id", "team"))


def fixed_r1(f: pl.DataFrame) -> pl.DataFrame:
    """R1 with the expected starter given the team's implied passing TDs times his forecast snap
    share, in place of a split by every rostered QB's conditional rate (which starved him).
    Backups keep their line. Adds `r1_fix`."""
    p = parts(f).with_columns(st=starter())
    ptd = c("m_pass_td") * c("s_ptd") / c("l_pass_td")  # the team's implied passing TDs
    new = pl.when(c("st") & (c("l_pass_td") > 0)).then(ptd * c("part_share")).otherwise(c("m_pass_td"))
    return f.with_columns(p.select(r1_fix=c("r1") + 4 * (new - c("m_pass_td")))["r1_fix"])
