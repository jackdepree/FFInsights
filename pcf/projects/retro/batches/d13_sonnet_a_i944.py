# ruff: noqa: E501, I001
"""D13 Sonnet A, I944: starting linemen out and the opposing front's stuff rate, added, on next game's rushing yards.
Bets in D13_sonnet_a_bets.md. Run from pcf/ with PCF_DATA_DIR set and PYTHONPATH=src;projects/retro/batches."""

import dataclasses
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d13_sonnet_a_common import COPIES, LAST, SEED, Out, c, matched_fit, table  # noqa: E402
import d13_sonnet_a_absent as A  # noqa: E402
from pcf.baselines.crude import yardstick as Y  # noqa: E402

out = Out("d13_sonnet_a_i944")
f_ = lambda x: f"{100 * x:+.2f}%"  # noqa: E731


def carries() -> pl.DataFrame:
    parts = []
    for s in range(2015, LAST + 1):  # 2015 only to give 2016 week 1 a history
        p = table("play", ("pbp",), [s]).filter((c("rush_attempt") == 1) & (c("qb_scramble") != 1) & (c("qb_kneel") != 1) & c("yards_gained").is_not_null() & (c("season_type") == "REG"))
        parts.append(p.group_by("game_id", "season", "week", team="posteam", defense="defteam").agg(n=pl.len(), yds=c("yards_gained").sum(), stuffs=(c("yards_gained") <= 0).sum()))
    return pl.concat(parts).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def stuff_rate(cr: pl.DataFrame, window: int = 8, least: int = 4) -> pl.DataFrame:
    """Each defense's stuff rate over its previous `window` games (across seasons) before each game."""
    d = cr.select("game_id", "season", "week", team="defense", n="n", st="stuffs").sort("team", "season", "week")
    d = d.with_columns(
        sn=c("st").shift(1).rolling_sum(window, min_samples=least).over("team"),
        dn=c("n").shift(1).rolling_sum(window, min_samples=least).over("team"),
    ).with_columns(stuff=c("sn") / c("dn"))
    return d.select("game_id", defense="team", stuff="stuff")


def ypc_allowed(cr: pl.DataFrame, window: int = 8, least: int = 4) -> pl.DataFrame:
    d = cr.select("game_id", "season", "week", team="defense", n="n", y="yds").sort("team", "season", "week")
    d = d.with_columns(sy=c("y").shift(1).rolling_sum(window, min_samples=least).over("team"), dn=c("n").shift(1).rolling_sum(window, min_samples=least).over("team"))
    return d.select("game_id", defense="team", opp_ypc=c("sy") / c("dn"))


def main() -> None:
    cr = carries()
    sr = stuff_rate(cr)
    tg_ret = A.team_games("offense", 5)
    f = cr.filter(c("season") >= 2016).join(sr, on=["game_id", "defense"], how="left").join(tg_ret.select("game_id", "team", "n_abs", "n_out"), on=["game_id", "team"], how="left")
    f = f.filter(c("stuff").is_not_null() & c("n_abs").is_not_null()).with_columns(c("n_abs", "n_out").cast(pl.Float64), y=c("yds"), zs=(c("stuff") - c("stuff").mean()) / c("stuff").std())
    out(f"Team-games with a line list and a stuff history: {f.height:,}; mean linemen out (snaps<5) {f['n_abs'].mean():.2f}; mean stuff rate {f['stuff'].mean():.3f} (sd {f['stuff'].std():.3f}); mean rushing yards {f['y'].mean():.1f}")
    # the matched reading (team-season fixed effect), as I942
    f = f.with_columns(n=c("n"))
    b, lo, hi = matched_fit(f, ["n_abs", "zs"])
    out(f"Matched (team-season FE) rushing yards per lineman out {b[0]:+.2f} (90% {lo[0]:+.2f} to {hi[0]:+.2f}); per sd of opposing stuff rate {b[1]:+.2f} ({lo[1]:+.2f} to {hi[1]:+.2f})")
    # planted: -4 per lineman out, -3 per sd of stuff
    pl_ = f.with_columns(y=c("y") - 4 * c("n_abs") - 3 * c("zs"))
    bp, lop, hip = matched_fit(pl_, ["n_abs", "zs"])
    out(f"PLANT -4 per lineman and -3 per sd of stuff (on real rows): recovered {bp[0] - b[0]:+.2f} and {bp[1] - b[1]:+.2f} (windows -5.33 to -2.67 and -4 to -2); the fit's own 90% on the planted rows: {lop[0]:+.2f} to {hip[0]:+.2f} and {lop[1]:+.2f} to {hip[1]:+.2f}")
    # board scoring
    sched = table("team_game", ("schedule",), range(2016, LAST + 1)).select("game_id", "team", "opponent").unique()
    tgo = tg_ret.select("game_id", "team", n_ol_out=c("n_out").cast(pl.Float64))
    sr_t = sr.rename({"defense": "opponent", "stuff": "opp_stuff"})
    seas = {}
    summary = {}
    for target in ("rushing", "team"):
        board = Y.load_board(target, "next")
        rows = board.features.select(list(dict.fromkeys([*board.keys, "season", "team"]))).unique().join(sched, on=["game_id", "team"], how="left")
        ev = rows.join(tgo, on=["game_id", "team"], how="left").join(sr_t, on=["game_id", "opponent"], how="left")
        # ol out and stuff are for THIS game (known before kickoff: status table and the previous 8 games)
        med = float(ev["opp_stuff"].median())
        both = ev.select(*board.keys, "n_ol_out", "opp_stuff")
        for label, cols in (("both columns", ["n_ol_out", "opp_stuff"]), ("linemen out only", ["n_ol_out"]), ("stuff rate only", ["opp_stuff"])):
            fr = both.select(*board.keys, *cols)
            fills = {"n_ol_out": 0.0, "opp_stuff": med}
            fr = fr.with_columns([c(k).fill_null(fills[k]) for k in cols])
            r = Y.score_input(board, fr, f"{label}", copies=COPIES if label == "both columns" else 0)
            extra = f"; copies' max {f_(r['copies_max'])}, p {r['p']:.3f}, counts {'yes' if r['counts'] else 'no'}" if label == "both columns" else ""
            out(f"[{target} board] {label}: gain {f_(r['alone'])} (90% {f_(r['alone_lo'])} to {f_(r['alone_hi'])}){extra} ({r['rows']:,} rows)")
            summary[(target, label)] = r
        # beside Elo
        fr = both
        fr = fr.with_columns(c("n_ol_out").fill_null(0.0), c("opp_stuff").fill_null(med))
        re = Y.score_input(board, fr, "both beside elo", beside=("elo",))
        out(f"[{target} board] both columns beside Elo: gain {f_(re['alone'])} (90% {f_(re['alone_lo'])} to {f_(re['alone_hi'])})")
        # per season: gain by test season for both columns (and each column alone)
        if target == "rushing":
            for label, cols in (("both", ["n_ol_out", "opp_stuff"]), ("lineman", ["n_ol_out"]), ("stuff", ["opp_stuff"])):
                fr = both.select(*board.keys, *cols).with_columns([c(k).fill_null({"n_ol_out": 0.0, "opp_stuff": med}[k]) for k in cols])
                feats = board.features.join(fr, on=board.keys, how="left")
                new = board.forecast((), extra=cols, feats=feats)
                crude = board.forecast(())
                per = {}
                for s in sorted(new["season"].unique().to_list()):
                    sq1 = ((new.filter(c("season") == s)["y"] - new.filter(c("season") == s)["mean"]) ** 2).sum()
                    sq0 = ((crude.filter(c("season") == s)["y"] - crude.filter(c("season") == s)["mean"]) ** 2).sum()
                    per[s] = 100 * (1 - sq1 / sq0)
                seas[label] = per
                out.season(f"rushing_{label}", per)
                out(f"  per season squared error gain ({label}): " + ", ".join(f"{k} {v:+.2f}" for k, v in per.items()) + f" | positive in {sum(v > 0 for v in per.values())} of {len(per)}")
        if target == "rushing":
            # ADDED after the first run (not in the bets): is the stuff rate only the defence's yards a carry?
            y8 = ypc_allowed(cr).rename({"defense": "opponent"})
            ev2 = ev.join(y8, on=["game_id", "opponent"], how="left")
            m2 = float(ev2["opp_ypc"].median())
            fr2 = ev2.select(*board.keys, "opp_ypc", "opp_stuff").with_columns(c("opp_ypc").fill_null(m2), c("opp_stuff").fill_null(med))
            r1 = Y.score_input(board, fr2.drop("opp_stuff"), "ypc", copies=0)
            r2 = Y.score_input(board, fr2, "ypc and stuff", copies=0)
            out(f"  ADDED: opposing yards a carry allowed alone {f_(r1['alone'])} (90% {f_(r1['alone_lo'])} to {f_(r1['alone_hi'])}); with the stuff rate too {f_(r2['alone'])} ({f_(r2['alone_lo'])} to {f_(r2['alone_hi'])})")
        # planted board on the team board (yards gained): -4/lineman out, -3/sd stuff
        if target == "team":
            z = (ev["opp_stuff"].fill_null(med) - ev["opp_stuff"].mean()) / ev["opp_stuff"].std()
            adj = ev.select(*board.keys, plant=-4 * c("n_ol_out").fill_null(0.0) + -3 * pl.Series(z.to_numpy()))
            oc = board.outcomes.join(adj, on=board.keys, how="left").with_columns(y=c("y") + c("plant").fill_null(0.0)).drop("plant")
            pb = dataclasses.replace(board, outcomes=oc, preds={})
            fr = both.select(*board.keys, "n_ol_out", "opp_stuff").with_columns(c("n_ol_out").fill_null(0.0), c("opp_stuff").fill_null(med))
            rp = Y.score_input(pb, fr, "planted", copies=0)
            out(f"[team board PLANTED -4/lineman, -3/sd stuff] both columns: gain {f_(rp['alone'])} (90% {f_(rp['alone_lo'])} to {f_(rp['alone_hi'])}); nothing-planted real read above")
    out.save()
    r = summary[("rushing", "both columns")]
    ok = r["alone"] >= 0.003 and r["alone_lo"] > 0 and r["counts"] and all(sum(v > 0 for v in seas[k].values()) >= 4 for k in ("lineman", "stuff"))
    print("PASS RULE:", "YES" if ok else "NO")


if __name__ == "__main__":
    main()
