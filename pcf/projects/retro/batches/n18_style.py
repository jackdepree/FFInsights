"""N18, H193: does a receiver's style travel across a team move? (N18_bets.md)

Run from pcf/:  python projects/retro/batches/n18_style.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.validation import owners  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from n17_common import Out  # noqa: E402

c = pl.col
FIRST, LAST = 2006, 2024
FLOOR, CONTESTED_FLOOR = 30, 5
HERE = Path(__file__).parent
# measure -> (numerator, denominator)
RATES = {"adot": ("air", "air_n"), "yac_share": ("yac", "rec_yds"), "td_rate": ("td", "targets"), "contested": ("ct_caught", "ct"), "contested_share": ("ct", "charted")}


def raw(table: str) -> Path:
    return get_config().zone("raw") / "nflverse" / table


def season_files(table: str, first: int) -> list[str]:
    """Only the open seasons' files: 2025 on is never opened."""
    return [str(f) for s in range(first, LAST + 1) for f in sorted((raw(table) / f"season={s}").glob("*.parquet"))]


def targets() -> pl.DataFrame:
    cols = ["game_id", "play_id", "season", "season_type", "posteam", "receiver_player_id", "pass_attempt", "two_point_attempt", "air_yards", "yards_after_catch", "yards_gained", "complete_pass", "pass_touchdown"]
    frames = [pl.scan_parquet(f).select(cols) for f in season_files("pbp", FIRST)]
    p = pl.concat(frames, how="vertical_relaxed").filter((c("season_type") == "REG") & (c("pass_attempt") == 1) & (c("two_point_attempt").fill_null(0) == 0) & c("receiver_player_id").is_not_null()).collect()
    caught = c("complete_pass") == 1
    return p.select(
        "game_id", c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), team="posteam", pid="receiver_player_id",
        targets=pl.lit(1.0),
        air=c("air_yards").fill_null(0).cast(pl.Float64), air_n=c("air_yards").is_not_null().cast(pl.Float64),
        yac=pl.when(caught & c("yards_after_catch").is_not_null()).then(c("yards_after_catch")).otherwise(0).cast(pl.Float64),
        rec_yds=pl.when(caught & c("yards_after_catch").is_not_null()).then(c("yards_gained")).otherwise(0).cast(pl.Float64),
        yds=pl.when(caught).then(c("yards_gained")).otherwise(0).cast(pl.Float64),
        caught=caught.cast(pl.Float64),
        td=c("pass_touchdown").fill_null(0).cast(pl.Float64),
    )  # fmt: skip


def charted(p: pl.DataFrame) -> pl.DataFrame:
    frames = [pl.scan_parquet(f).select("nflverse_game_id", "nflverse_play_id", "is_contested_ball") for f in season_files("ftn_charting", 2022)]
    f = pl.concat(frames, how="vertical_relaxed").collect()
    f = f.select(game_id="nflverse_game_id", play_id=c("nflverse_play_id").cast(pl.Int64), contested=c("is_contested_ball")).unique(["game_id", "play_id"])
    j = p.join(f, on=["game_id", "play_id"], how="left")
    ct = c("contested").fill_null(False)
    return j.with_columns(charted=c("contested").is_not_null().cast(pl.Float64), ct=ct.cast(pl.Float64), ct_caught=(ct & (c("caught") == 1)).cast(pl.Float64))


def positions() -> pl.DataFrame:
    """pid, season, position: the season's roster position."""
    frames = [pl.scan_parquet(f).select("season", "gsis_id", "position") for f in season_files("rosters", FIRST)]
    r = pl.concat(frames, how="vertical_relaxed").collect().drop_nulls()
    r = r.sort("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return r.select(pid="gsis_id", season=c("season").cast(pl.Int32), position=c("position").replace({"FB": "RB", "HB": "RB"}))


def teams_of(p: pl.DataFrame) -> pl.DataFrame:
    """The team he drew the most targets for; ties alphabetical."""
    n = p.group_by("pid", "season", "team").len()
    return n.sort(["pid", "season", "len", "team"], descending=[False, False, True, False]).unique(["pid", "season"], keep="first", maintain_order=True).drop("len")


def season_sums(p: pl.DataFrame) -> pl.DataFrame:
    keys = ["targets", "air", "air_n", "yac", "rec_yds", "yds", "caught", "td", "charted", "ct", "ct_caught"]
    return p.group_by("pid", "season").agg(*[c(k).sum() for k in keys], games=c("game_id").n_unique())


def pairs(s: pl.DataFrame, teams: pl.DataFrame, m: str) -> pl.DataFrame:
    """Season pairs for one measure, floors applied to both seasons."""
    num, den = RATES[m]
    s = s.filter((c("targets") >= FLOOR) & (c(den) > 0))
    if m == "contested":
        s = s.filter(c("ct") >= CONTESTED_FLOOR)
    if m in ("contested", "contested_share"):
        s = s.filter(c("season") >= 2022)
    p = owners.season_pairs(s, [num, den], den, 0.0, {m: (num, den)}, teams)
    return p.filter(c(m).is_finite() & c(f"{m}_n").is_finite())


def demeaned(p: pl.DataFrame, m: str, by: list[str]) -> pl.DataFrame:
    n = f"{m}_n"
    return p.with_columns(c(m) - c(m).mean().over(by), c(n) - c(n).mean().over(by))


def read(p: pl.DataFrame, m: str) -> dict:
    """Stayers' and movers' repeat, each one's 90% interval, share kept and its interval."""
    k = owners.kept(p, m, seed=0, draws=2000)
    d = demeaned(p, m, ["season"])
    for name, part in (("st", d.filter(~c("moved"))), ("mv", d.filter(c("moved")))):
        k[f"{name}_lo"], k[f"{name}_hi"] = owners._boot(part, m, f"{m}_n", 0, 2000)
        k[f"{name}_n"] = part.height
        k[f"{name}_players"] = part["pid"].n_unique()
    k["kept_lo"], k["kept_hi"] = owners.kept_interval(p, m, seed=0, draws=2000)
    k["travels"] = bool(k["stayers"] >= owners.REPEAT_BAR and k["share_kept"] >= owners.KEPT_BAR and k["mv_lo"] > 0)
    k["as_much"] = bool(k["travels"] and k["share_kept"] >= 0.8)
    return k


def text(k: dict) -> str:
    return (
        f"stayers {k['st_n']} pairs r {k['stayers']:+.2f} ({k['st_lo']:+.2f} to {k['st_hi']:+.2f}); "
        f"movers {k['mv_n']} pairs ({k['mv_players']} players) r {k['movers_r']:+.2f} ({k['mv_lo']:+.2f} to {k['mv_hi']:+.2f}); "
        f"kept {100 * k['share_kept']:.0f}% (90% {100 * k['kept_lo']:.0f} to {100 * k['kept_hi']:.0f}); "
        f"travels: {'YES' if k['travels'] else 'no'}; as much as a stayer: {'yes' if k['as_much'] else 'no'}"
    )


def per_season(p: pl.DataFrame, m: str, who: str) -> list[dict]:
    d = demeaned(p, m, ["season"])
    rows = []
    for s in sorted(d["season"].unique().to_list()):
        a = d.filter(c("season") == s)
        st, mv = a.filter(~c("moved")), a.filter(c("moved"))
        rs, rm = owners.r(st[m], st[f"{m}_n"]), owners.r(mv[m], mv[f"{m}_n"])
        rows.append({"who": who, "measure": m, "season": s, "next_season": s + 1, "stayers": st.height, "movers": mv.height, "stayers_r": rs, "movers_r": rm, "kept": rm / rs if np.isfinite(rs) and rs else None})
    return rows


def named_incompletions() -> list[tuple]:
    cols = ["season", "season_type", "pass_attempt", "two_point_attempt", "sack", "incomplete_pass", "receiver_player_id"]
    p = pl.concat([pl.scan_parquet(f).select(cols) for f in season_files("pbp", FIRST)], how="vertical_relaxed")
    p = p.filter((c("season_type") == "REG") & (c("incomplete_pass") == 1) & (c("two_point_attempt").fill_null(0) == 0))
    return p.group_by("season").agg(v=c("receiver_player_id").is_not_null().mean()).sort("season").collect().rows()


def main() -> None:
    out = Out("n18_style")
    p = charted(targets())
    pos = positions()
    teams = teams_of(p)
    s = season_sums(p).join(pos, on=["pid", "season"], how="left")
    cov = p.group_by("season").agg(targets=pl.len(), air=c("air_n").mean(), charted=c("charted").mean(), contested=c("ct").sum() / c("charted").sum()).sort("season")
    out("coverage: season, targets, share with air yards, share charted by FTN, contested share of charted")
    for row in cov.iter_rows():
        out(f"  {row[0]} {row[1]:6d} {row[2]:.3f} {row[3]:.3f} {'' if row[4] is None or not np.isfinite(row[4]) else f'{row[4]:.3f}'}")
    out(f"teams in the data: {p['team'].n_unique()}; player-seasons with no roster position: {s.filter(c('position').is_null() & (c('targets') >= FLOOR)).height} (of {s.filter(c('targets') >= FLOOR).height} with {FLOOR}+ targets)")

    wr = s.filter(c("position") == "WR")
    skill = s.filter(c("position").is_in(["WR", "TE", "RB"]))
    seasons: list[dict] = []
    out(f"\n== wide receivers (scores the bets): {FLOOR}+ targets both seasons; contested also {CONTESTED_FLOOR}+ contested targets")
    for m in RATES:
        pr = pairs(wr, teams, m)
        out(f"{m}{' (side reading, not in the bets)' if m == 'contested_share' else ''}: {text(read(pr, m))}")
        mv = pr.filter(c("moved"))
        out(f"    means, movers: {mv[m].mean():.3f} then {mv[f'{m}_n'].mean():.3f}; stayers: {pr.filter(~c('moved'))[m].mean():.3f} then {pr.filter(~c('moved'))[f'{m}_n'].mean():.3f}")
        seasons += per_season(pr, m, "WR")

    out("\n== WR, TE and RB together, each season's position average out (beside it)")
    for m in RATES:
        if m == "contested_share":
            continue
        pr = pairs(skill, teams, m).join(pos, on=["pid", "season"])
        pr = demeaned(pr, m, ["season", "position"])
        out(f"{m}: {text(read(pr, m))}")
        seasons += per_season(pr, m, "WR+TE+RB")

    pl.DataFrame(seasons).write_csv(HERE / "n18_style_seasons.csv")

    out("\n== how many season pairs read movers keeping half or more (WR, pairs with 8+ movers)")
    t = pl.DataFrame(seasons).filter((c("who") == "WR") & (c("movers") >= 8))
    for m in ("adot", "yac_share", "td_rate", "contested"):
        a = t.filter(c("measure") == m)
        out(f"{m}: {a.filter(c('kept') >= 0.5).height} of {a.height}; movers' r above 0 in {a.filter(c('movers_r') > 0).height} of {a.height}")
    # added after the first run: 2006-2008 name a receiver on far fewer incompletions
    out("")
    out("== added after the first run: share of incomplete passes with a named receiver")
    out("  " + ", ".join(f"{y} {v:.2f}" for y, v in named_incompletions()))
    out("== added after the first run: wide receivers, 2009-2024 only")
    for m in ("adot", "yac_share", "td_rate"):
        pr = pairs(wr.filter(c("season") >= 2009), teams, m)
        out(f"{m}: {text(read(pr, m))}")
    out.save()


if __name__ == "__main__":
    main()
