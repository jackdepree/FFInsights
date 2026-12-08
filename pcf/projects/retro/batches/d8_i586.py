"""D8, I586: in-season trades as cleaner movers for pass rush and receivers (D8_bets.md).

Run from pcf/:  python projects/retro/batches/d8_i586.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import run as R  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402
from pcf.validation import owners  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import d8_common as C  # noqa: E402

c = pl.col
FLOORS = {"rush": (200, 100), "receiver": (30, 15), "receiver_yac": (30, 15)}  # before, after
out = C.Out("d8_i586")


def trades() -> pl.DataFrame:
    """gsis_id, season of every in-season player trade (September through the deadline)."""
    raw = get_config().zone("raw") / "nflverse"
    t = pl.scan_parquet(raw / "trades" / "*.parquet").filter(c("season") <= C.LAST).select("season", "trade_date", "pfr_id").collect()
    t = t.filter((c("season") >= 2017) & c("pfr_id").is_not_null() & (c("pfr_id") != ""))
    first = C.margins().join(C.part("team_game", "schedule").select("game_id", "kickoff").unique("game_id"), on="game_id").group_by("season").agg(start=c("kickoff").min().dt.date())
    t = t.join(first.with_columns(c("season").cast(t["season"].dtype)), on="season")
    t = t.filter((c("trade_date") > c("start")) & (c("trade_date") <= pl.date(c("season"), 11, 10)))
    ids = pl.read_parquet(raw / "players" / "players.parquet", columns=["gsis_id", "pfr_id"]).drop_nulls().unique("pfr_id")
    j = t.join(ids, on="pfr_id")
    out(f"in-season trade rows with a player, 2017-2024: {t.height}; matched to a gsis id: {j.height}")
    return j.select("gsis_id", c("season").cast(pl.Int32)).unique()


def weekly(p: pl.DataFrame, on: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """job -> gsis_id, season, week, team, x, n."""
    info = V.player_info(on)
    cr = pl.concat([p.select("game_id", "play_id", gsis_id=c(k), cr=pl.lit(float(w))) for k, w in zip(D.RUSH_IDS, D.RUSH_W, strict=True)]).drop_nulls("gsis_id").group_by("game_id", "play_id", "gsis_id").agg(cr=c("cr").sum())
    d = on.filter((c("side") == "defense") & (c("play_type") == "pass")).select("game_id", "play_id", "gsis_id", "season", "week", "team")
    d = d.join(cr, on=["game_id", "play_id", "gsis_id"], how="left").with_columns(c("cr").fill_null(0.0))
    d = d.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left")
    d = d.with_columns(x=c("cr") - c("cr").mean().over("season", "group"))
    rush = d.group_by("gsis_id", "season", "week", "team").agg(x=c("x").sum(), n=pl.len().cast(pl.Float64))
    rec = p.filter((c("pass") == 1) & c("receiver_player_id").is_not_null()).group_by(gsis_id=c("receiver_player_id"), season=c("season"), week=c("week"), team=c("posteam")).agg(x=c("sresid").sum(), n=pl.len().cast(pl.Float64))
    # side reading, added after the first run: F442's own receiver value (yards after the catch over expected)
    yac = p.filter((c("pass") == 1) & c("receiver_player_id").is_not_null() & c("yacoe").is_not_null()).group_by(gsis_id=c("receiver_player_id"), season=c("season"), week=c("week"), team=c("posteam")).agg(x=c("yacoe").sum(), n=pl.len().cast(pl.Float64))
    return {"rush": rush, "receiver": rec, "receiver_yac": yac}


def pairs(w: pl.DataFrame, split: pl.DataFrame, floor: tuple[int, int]) -> pl.DataFrame:
    """For each (player, season s) with a split week: before = season s-1 plus s's earlier weeks,
    after = s from the split. Teams: the one with the most chances in each window."""
    cur = w.join(split, on=["gsis_id", "season"])
    prev = w.with_columns(season=c("season") + 1).join(split, on=["gsis_id", "season"])
    before = pl.concat([prev, cur.filter(c("week") < c("split"))])
    after = cur.filter(c("week") >= c("split"))

    def window(f: pl.DataFrame) -> pl.DataFrame:
        return f.group_by("gsis_id", "season").agg(x=c("x").sum(), n=c("n").sum())

    b, a = window(before), window(after)
    # before's team: where he was latest (this season's early weeks if any, else last season)
    tb = pl.concat([prev.with_columns(o=c("week")), cur.filter(c("week") < c("split")).with_columns(o=c("week") + 100)]).sort(["gsis_id", "season", "o"]).group_by("gsis_id", "season", maintain_order=True).agg(team_b=c("team").last())
    ta = after.sort(["gsis_id", "season", "week"]).group_by("gsis_id", "season", maintain_order=True).agg(team_a=c("team").first(), teams_a=c("team").n_unique())
    # last season's team (his latest game then): what makes an offseason mover
    tp = prev.sort(["gsis_id", "season", "week"]).group_by("gsis_id", "season", maintain_order=True).agg(team_prev=c("team").last())
    j = b.filter(c("n") >= floor[0]).join(a.filter(c("n") >= floor[1]), on=["gsis_id", "season"], suffix="_a").join(tb, on=["gsis_id", "season"]).join(ta, on=["gsis_id", "season"]).join(tp, on=["gsis_id", "season"], how="left")
    return j.select(pid="gsis_id", season="season", rate=c("x") / c("n"), rate_n=c("x_a") / c("n_a"), moved=c("team_a") != c("team_b"), offseason=c("team_prev") != c("team_a"), one_team=c("team_a") == c("team_b"))


def gap_interval(a: pl.DataFrame, b: pl.DataFrame, draws: int = 2000, seed: int = 0) -> tuple[float, float]:
    """The 90% interval of (kept in `a`) - (kept in `b`), players resampled across both."""
    def demean(p):
        return p.with_columns(c("rate") - c("rate").mean().over("season"), c("rate_n") - c("rate_n").mean().over("season"))

    frames = [demean(a), demean(b)]
    ids = np.unique(np.concatenate([f["pid"].to_numpy().astype(str) for f in frames]))
    arrs = [(np.searchsorted(ids, f["pid"].to_numpy().astype(str)), f["rate"].to_numpy(), f["rate_n"].to_numpy(), f["moved"].to_numpy()) for f in frames]
    rng = np.random.default_rng(seed)
    got = []
    for _ in range(draws):
        count = np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids))
        shares = []
        for pid, x, y, mv in arrs:
            i = np.repeat(np.arange(len(pid)), count[pid])
            m = mv[i]
            shares.append(np.corrcoef(x[i][m], y[i][m])[0, 1] / np.corrcoef(x[i][~m], y[i][~m])[0, 1])
        got.append(shares[0] - shares[1])
    lo, hi = np.nanpercentile(got, [5, 95])
    return float(lo), float(hi)


def main() -> None:
    p, on_field = C.voe_plays()
    on = V.on_with_plays(p, on_field)
    tr = trades()
    w = weekly(p, on)
    ok = []
    for job, t in w.items():
        # the split week of a traded player: his first game for the new team
        first = t.join(tr, on=["gsis_id", "season"]).sort("gsis_id", "season", "week")
        # his old team: the first one he appears for this season (a trade before his first
        # snap for the old team leaves no split, and drops out)
        opener = first.group_by("gsis_id", "season", maintain_order=True).agg(old=c("team").first())
        sp = first.join(opener, on=["gsis_id", "season"])
        # first week on a team other than the one he started the season with
        sp = sp.filter(c("team") != c("old")).group_by("gsis_id", "season").agg(split=c("week").min())
        med = int(sp["split"].median())
        inside = pairs(t, sp, FLOORS[job])
        in_mv = inside.filter(c("moved"))
        everyone = t.select("gsis_id", "season").unique().join(tr, on=["gsis_id", "season"], how="anti").with_columns(split=pl.lit(med).cast(sp["split"].dtype))
        other = pairs(t, everyone, FLOORS[job]).filter(c("season") >= 2017)
        # not traded, and on one team on both sides of the split: stayers kept last season's team,
        # offseason movers didn't (fixed after the first run, see D8.md)
        other = other.filter(c("one_team") & c("offseason").is_not_null())
        stay = other.filter(~c("offseason"))
        off = other.filter(c("offseason")).with_columns(moved=pl.lit(True))
        a, b = pl.concat([stay, in_mv]), pl.concat([stay, off])
        ka, kb = owners.kept(a, "rate", seed=0, draws=500), owners.kept(b, "rate", seed=0, draws=500)
        gap = 100 * (ka["share_kept"] - kb["share_kept"])
        out(f"\n== {job} (floors {FLOORS[job][0]} before, {FLOORS[job][1]} after; median split week {med})")
        out(f"  in-season trades with a new team in the data: {sp.height}; movers clearing the floors: {in_mv.height}")
        out(f"  stayers {stay.height} pairs, r {ka['stayers']:+.2f}")
        out(f"  in-season movers {in_mv.height}: r {ka['movers_r']:+.2f}, kept {100 * ka['share_kept']:.0f}%")
        out(f"  offseason movers {off.height}: r {kb['movers_r']:+.2f}, kept {100 * kb['share_kept']:.0f}%")
        if in_mv.height >= 3:
            lo, hi = gap_interval(a, b)
            out(f"  gap (in-season less offseason): {gap:+.0f} points (90% {100 * lo:+.0f} to {100 * hi:+.0f})")
        out(f"  verdict: {'unclear, too few (< 20 movers)' if in_mv.height < 20 else ('within 15 points' if abs(gap) <= 15 else 'outside 15 points')}")
        if job != "receiver_yac":
            ok.append(in_mv.height >= 20 and abs(gap) <= 15)
        by = {int(s): int(n) for s, n in in_mv.group_by("season").len().iter_rows()}
        out(f"  in-season movers by season: {", ".join(f"{k} {v}" for k, v in sorted(by.items())) if by else 'none'}")
    out(f"\npass rule (both gaps within 15 points, 20+ movers each): {'PASS' if all(ok) else 'not held'}")

    # added after the result: F442's season-to-season test (VOE's own functions and floors) on both
    # forms of each offense job; VOE's report ran it on the nearer outcomes, the shipped sum reads EPA
    out("")
    out("added after the result: VOE's season-to-season mover test, offense (floors: QB 200, back 100, receiver 50)")
    info = V.player_info(on)
    team = R.main_team(on)
    for near, label in ((True, "nearer outcomes (the form F442 reports)"), (False, "EPA over expected (the shipped sum's form)")):
        tabs = V.job_tables(p, on, info, near=near, by_group=True)
        for job in ("qb", "back", "receiver"):
            prs = R.pairs_of(tabs[job], team, R.FLOOR[job])
            k = owners.kept(prs, "rate", seed=0, draws=500)
            lo, hi = owners.kept_interval(prs, "rate", seed=0, draws=1000)
            out(f"  {label}, {job}: {k['pairs']} pairs ({k['movers']} movers); repeat {k['repeat']:.2f}; stayers {k['stayers']:+.2f}, movers {k['movers_r']:+.2f}; kept {100 * k['share_kept']:.0f}% (90% {100 * lo:.0f} to {100 * hi:.0f})")
    out.save()


main()
