"""The second reading (TESTS_RULES.md), run after the first answers: the same numbers with the
CEO's three reasons for taking the lead back off also held (passing downs, rest, short yardage)."""

from __future__ import annotations

import absence as A
import common as C
import numpy as np
import polars as pl
import share as S
from sharper import pulled, show

c = pl.col
KEYS = ("d", "tg", "yl", "bx", "dtg", "sc", "clock", "gun", "own", "relief", "dp")


def touches() -> pl.DataFrame:
    """Every scrimmage play: the ball-carrier or target's touches just before, the drive's play."""
    out = []
    for season in C.SEASONS:
        cols = ["game_id", "play_id", "posteam", "fixed_drive", "play_type", "rusher_player_id", "receiver_player_id",
                "score_differential", "qtr", "half_seconds_remaining", "shotgun"]  # fmt: skip
        p = C.raw("pbp", season, cols).filter(c("play_type").is_in(["run", "pass"]) & c("posteam").is_not_null())
        p = p.with_columns(c("play_id").cast(pl.Float64)).sort("game_id", "play_id")
        rows, drive, last, streak, n = [], None, None, 0, 0
        for g, pid, team, d, kind, rusher, target in p.select(cols[:7]).iter_rows():
            if (g, team, d) != drive:
                drive, last, streak, n = (g, team, d), None, 0, 0
            who = rusher if kind == "run" else target
            n += 1
            own = streak if who is not None and who == last else 0
            relief = who != last and streak >= 2
            rows.append((g, pid, own, relief, n))
            streak = streak + 1 if who is not None and who == last else (1 if who is not None else 0)
            last = who
        t = pl.DataFrame(rows, schema={"game_id": pl.String, "play_id": pl.Float64, "own_n": pl.Int32, "relief_b": pl.Boolean, "dp_n": pl.Int32}, orient="row")
        out.append(p.select("game_id", "play_id", "score_differential", "qtr", "half_seconds_remaining", "shotgun").join(t, on=["game_id", "play_id"]))
    return pl.concat(out, how="vertical_relaxed")


def runs() -> pl.DataFrame:
    x = C.runs().drop("exp", "res").join(touches(), on=["game_id", "play_id"], how="left")
    x = x.with_columns(
        dtg=c("d").cast(pl.String) + "|" + c("tg"),
        sc=c("score_differential").fill_null(0).cut([-15, -8, -1, 0, 7, 14]).cast(pl.String),
        clock=c("qtr").cast(pl.Int32).cast(pl.String) + pl.when(c("half_seconds_remaining") <= 120).then(pl.lit("late")).otherwise(pl.lit("")),
        gun=c("shotgun").fill_null(0).cast(pl.Int32).cast(pl.String),
        own=c("own_n").fill_null(0).clip(0, 2).cast(pl.String),
        relief=c("relief_b").fill_null(False).cast(pl.String),
        dp=c("dp_n").fill_null(1).cut([1, 3, 6, 9]).cast(pl.String),
        short=(c("yardline_100") <= 3) | (c("ydstogo") <= 2),
    )
    return C.situation(x, KEYS)


def main() -> None:
    x = runs()
    st = C.stints(x)
    st = st.join(C.teammate_quality(st), on=["season", "team", "pid"], how="left")
    sv = C.seasons_of(st)
    p = C.pairs(sv)
    print(f"runs {x.height}; short (1-2 to go or from the 3) {x['short'].mean():.1%}; own touches just before 1+: {(x['own'] != '0').mean():.1%}; relief {(x['relief'] == 'true').mean():.1%}")
    print("\n## The sharper test, the CEO's three reasons held")
    whole, gap = pulled(p, "whole", "runs"), pulled(p, "gap", "neff")
    show("all runs", p, {"whole": whole, "gap": gap})
    show("gap alone", p, {"gap": gap})
    show("adjusted gap", p, {"whole": whole, "adj gap": pulled(p, "gap2", "neff")})
    # whole stays all his runs; only the gap's runs change
    short = st.join(x.filter(c("short")).group_by("season", "team", "pid").agg(n_s=pl.len(), res_s=c("res").sum()), on=["season", "team", "pid"], how="left")
    short = short.with_columns(c("n_s").fill_null(0), c("res_s").fill_null(0.0))
    for label, res, n in (("gap without short runs", "res_long", "n_long"), ("gap on short runs alone", "res_s", "n_s")):
        g = C.seasons_of(short, res=res, n=n).select("pid", "season", g="gap", gn="neff")
        q = p.join(g, on=["pid", "season"], how="left").sort("season", "pid").with_columns(c("g").fill_null(0.0).fill_nan(0.0), c("gn").fill_null(0.0))
        show(label, q, {"whole": whole, "gap": pulled(q, "g", "gn")})

    print("\n## The back's share")
    sh = S.shape(st)
    counts = np.stack([np.bincount(r, minlength=sh[1]) for r in np.random.default_rng(0).integers(0, sh[1], (4000, sh[1]))])
    n = st["n"].to_numpy().astype(float)
    (b, t, s), (_, _, sb) = S.estimate(S.demeaned(st, st["res"].to_numpy() / n), sh, counts)
    print(f"back variance {b:.5f}, team {t:.5f}; share {s:.2f} ({np.nanquantile(sb, 0.05):.2f} to {np.nanquantile(sb, 0.95):.2f})")

    print("\n## The gap ranking, 2021-2024 (backs with 200+ runs)")
    repl = sv.filter(c("runs") >= 50).group_by("season").agg(q=c("gap").quantile(0.25), q2=c("gap2").quantile(0.25))
    r = sv.join(repl, on="season").filter(c("season").is_between(2021, 2024)).group_by("pid").agg(
        runs=c("runs").sum(), gap=((c("gap") - c("q")) * c("runs")).sum(), adj=((c("gap2") - c("q2")) * c("runs")).sum(),
        gap_run=(c("gap") * c("runs")).sum() / c("runs").sum(),
    ).filter(c("runs") >= 200)  # fmt: skip
    r = r.with_columns(rank_gap=c("gap").rank("min", descending=True), rank_adj=c("adj").rank("min", descending=True))
    names = C.backs().filter(c("season") >= 2021).group_by("pid").agg(name=c("name").first())
    named = ["James Conner", "Derrick Henry", "Saquon Barkley", "Josh Jacobs", "Alvin Kamara", "Austin Ekeler",
             "Christian McCaffrey", "Jonathan Taylor", "De'Von Achane"]  # fmt: skip
    for row in r.join(names, on="pid").filter(c("name").is_in(named)).sort("gap", descending=True).iter_rows(named=True):
        print(f"{row['name']:22s} gap a run {row['gap_run']:+.3f}  rank by gap {row['rank_gap']:2d}, adjusted {row['rank_adj']:2d}")

    g = A.other_games(A.games(x), x)
    real, fake = g.filter(c("out")), g.filter(~c("out"))
    print("\n## Lead back out: planted check again")
    A.planted(real, fake)
    print("\n## Lead back out")
    A.opened(real, fake, {"all absences", "hurt"}, set())


if __name__ == "__main__":
    main()
