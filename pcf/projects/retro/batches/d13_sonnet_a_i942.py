# ruff: noqa: E501, I001
"""D13 Sonnet A, I942: a starting cornerback or safety out costs the defense EPA a dropback; bets in D13_sonnet_a_bets.md.
Run from pcf/ with PCF_DATA_DIR set and PYTHONPATH=src;projects/retro/batches."""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d13_sonnet_a_common import COPIES, LAST, SEED, Out, c, matched_fit, pct, table  # noqa: E402
import d13_sonnet_a_absent as A  # noqa: E402

out = Out("d13_sonnet_a_i942")


def dropbacks() -> pl.DataFrame:
    parts = []
    for s in range(2016, LAST + 1):
        p = table("play", ("pbp",), [s]).filter((c("qb_dropback") == 1) & c("epa").is_not_null() & c("defteam").is_not_null() & (c("season_type") == "REG"))
        parts.append(p.group_by("game_id", "season", "week", team="defteam").agg(n=pl.len(), y=c("epa").mean(), yards=c("yards_gained").sum()))
    return pl.concat(parts).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def main() -> None:
    db = dropbacks()
    tg = A.team_games("defense", 3)
    f = db.join(tg.select("game_id", "team", "nst", "n_abs", "n_out"), on=["game_id", "team"], how="inner").with_columns(c("n_abs").cast(pl.Float64), c("n_out").cast(pl.Float64))
    out(f"Defense team-games with a starter list: {f.height:,} (seasons {f['season'].min()}-{f['season'].max()}); mean absent starters {f['n_abs'].mean():.2f}; mean EPA a dropback allowed {f['y'].mean():+.3f}")
    res = {}
    for name, sel in (("2016-2024", (2016, 2024)), ("2016-2019", (2016, 2019)), ("2020-2024", (2020, 2024))):
        d = f.filter(c("season").is_between(*sel))
        b, lo, hi = matched_fit(d, ["n_abs"])
        cop = [matched_fit(d, ["n_abs"], nboot=0, seed=SEED + k, shuffle_within=True)[0][0] for k in range(1, COPIES + 1)]
        res[name] = (b[0], lo[0], hi[0], max(cop))
        out(f"{name} ({d.height:,} team-games): cost per absent starter {b[0]:+.4f} EPA/dropback (90% {lo[0]:+.4f} to {hi[0]:+.4f}); 19 fake-date placebos max {max(cop):+.4f}, min {min(cop):+.4f}")
        if name == "2016-2024":
            by = {}
            for s in range(2016, LAST + 1):
                bs, *_ = matched_fit(d.filter(c("season") == s), ["n_abs"], nboot=0)
                by[s] = bs[0]
            out("  by season:", ", ".join(f"{k} {v:+.3f}" for k, v in by.items()))
            out.season("cost_epa_per_absent", by)
    # absent split by how it's known before kickoff (status) vs only after (snaps)
    d = f.filter(c("season") >= 2019)
    b, lo, hi = matched_fit(d, ["n_out"])
    out(f"Out before kickoff (status not ACT), 2019-2024: {b[0]:+.4f} (90% {lo[0]:+.4f} to {hi[0]:+.4f}); that is what a board could know")
    # yards a dropback, same design
    f2 = f.with_columns(y=c("yards") / c("n"))
    b, lo, hi = matched_fit(f2, ["n_abs"])
    out(f"Yards a dropback (incl. sacks as negative): {b[0]:+.3f} yards per absent starter (90% {lo[0]:+.3f} to {hi[0]:+.3f})")
    # planted
    d = f
    b0, _, _ = matched_fit(d, ["n_abs"], nboot=0)
    pl_real = d.with_columns(y=c("y") + 0.04 * c("n_abs"))
    b1, lo1, hi1 = matched_fit(pl_real, ["n_abs"])
    out(f"PLANT +0.04 in real absence games: reads {b1[0]:+.4f} (90% {lo1[0]:+.4f} to {hi1[0]:+.4f}); minus real {b0[0]:+.4f} = recovered {b1[0] - b0[0]:+.4f} (window +0.03 to +0.05)")
    rng = np.random.default_rng(SEED)
    fk = d.with_columns(fake=pl.Series(np.zeros(d.height)))
    order = d.with_columns(r=pl.Series(rng.random(d.height))).sort("team", "season", "r")
    fake = d.sort("team", "season")["n_abs"].to_numpy()  # same counts, other games within team-season
    fk = order.with_columns(fake=pl.Series(fake)).with_columns(y=c("y") + 0.04 * c("fake"))
    b2, _, _ = matched_fit(fk, ["n_abs"], nboot=0)
    base, _, _ = matched_fit(order, ["n_abs"], nboot=0)
    out(f"PLANT +0.04 at fake dates, real counts read: {b2[0]:+.4f} against {base[0]:+.4f} unplanted (should be about the same: plant not found at the real absences)")
    out("\nPassing board (next game) with the opposing defense's starters out before kickoff:")
    from pcf.baselines.crude import yardstick as Y
    board = Y.load_board("passing", "next")
    sched = table("team_game", ("schedule",), range(2016, LAST + 1)).select("game_id", "team", "opponent").unique()
    rows = board.features.select(*board.keys, "season", "team").unique().join(sched, on=["game_id", "team"], how="left")
    cnt = tg.select("game_id", opponent=c("team"), n_out_opp=c("n_out").cast(pl.Float64), n_abs_opp=c("n_abs").cast(pl.Float64))
    frame = rows.join(cnt, on=["game_id", "opponent"], how="left").select(*board.keys, "n_out_opp")
    r = Y.score_input(board, frame, "n_out_opp", fill=0.0, copies=COPIES)
    f_ = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
    out(f"  gain {f_(r['alone'])} (90% {f_(r['alone_lo'])} to {f_(r['alone_hi'])}); copies' max {f_(r['copies_max'])}; p {r['p']:.3f}; counts: {'yes' if r['counts'] else 'no'} ({r['rows']:,} rows)")
    out.save()
    main_b, lo, hi, cmax = res["2016-2024"]
    h1, h2 = res["2016-2019"], res["2020-2024"]
    ok = main_b >= 0.02 and lo > 0 and main_b > cmax and h1[0] >= 0.02 and h2[0] >= 0.02 and r["alone"] >= 0.002
    print("PASS RULE:", "YES" if ok else "NO")


if __name__ == "__main__":
    main()
