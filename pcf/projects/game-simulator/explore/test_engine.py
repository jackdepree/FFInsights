"""Simple truths the engine must satisfy (plan step 3), on a simulated 2014 and 2019; and that the
real records rebuild the real scores. Prints each check and exits 1 on any failure."""

# ruff: noqa: E501
from __future__ import annotations

import sys

import numpy as np
import polars as pl
from data import CACHE, KICKOFF, PUNT, TWO, XP
from engine import Options, Pool, simulate
from measures import epa_home, game_stats

c = pl.col
FAILS = []
LATE = "late" in sys.argv  # round two: also run with the fixes on
DECAY = 0.6 if "late" in sys.argv else 1.0


def check(name: str, bad: int, note: str = "") -> None:
    print(f"{'ok  ' if bad == 0 else 'FAIL'} {name}: {bad} {note}")
    if bad:
        FAILS.append(name)


def main() -> None:
    rec = pl.read_parquet(CACHE / "records.parquet")
    games = pl.read_parquet(CACHE / "games.parquet")
    ep = np.load(CACHE / "ep.npy")
    real = rec.with_columns(sim=c("game_id").rank("dense") - 1)
    g = game_stats(real)
    j = games.sort("game_id").with_columns(sim=pl.int_range(pl.len()).cast(g["sim"].dtype)).join(g, on="sim")
    check("real records give the real margin and total", j.filter((c("margin") != c("home_score") - c("away_score")) | (c("total") != c("home_score") + c("away_score"))).height, f"of {j.height} games")  # fmt: skip
    for season in (2014, 2019, 2024):
        pool = Pool(rec, season, ep, decay=DECAY, late=LATE)
        n = 4000
        rng = np.random.default_rng(1)
        ev = simulate(pool, rng.uniform(-0.2, 0.2, n), seed=2, opts=Options(late_min=10))
        print(f"--- {season}: {n} games, {ev.height / n:.1f} rows a game, p_xp {pool.p_xp:.3f}")
        k = ["sim", "half"]
        e = ev.with_columns(nclock=c("clock").shift(-1).over(k), noff=c("off").shift(-1).over(k), ndown=c("down").shift(-1).over(k),
                            nyl=c("yl").shift(-1).over(k), nkind=c("kind").shift(-1).over(k), nsd=c("sd").shift(-1).over(k))  # fmt: skip
        check("the clock never runs backwards", e.filter(c("nclock") > c("clock")).height)
        check("each row's clock is the last one less the time used", e.filter(c("nclock") != c("clock") - c("dt")).height)
        hp = pl.when(c("off") == 0).then(c("pts_off")).otherwise(c("pts_def")).cast(pl.Int32)
        ap = pl.when(c("off") == 0).then(c("pts_def")).otherwise(c("pts_off")).cast(pl.Int32)
        x = ev.with_columns(before=(hp - ap).cum_sum().over("sim") - (hp - ap))
        check("the margin at each snap is the points so far", x.filter(c("sd") != c("before") * (1 - 2 * c("off").cast(pl.Int32))).height)
        scrim = (c("kind") <= 6) & (c("down") >= 1)
        after_scr = e.filter(scrim, c("noff").is_not_null(), c("pts_off") == 0, c("pts_def") == 0)
        check("possession changes only when flagged", after_scr.filter((c("noff") != c("off")) != (c("flip") == 1)).height)
        check("a change of possession starts first down", after_scr.filter(c("flip") == 1, c("ndown") != 1).height)
        check("a first down resets the down", after_scr.filter(c("new") == 1, c("ndown") != 1).height)
        check("downs stay in 1..4", ev.filter(scrim, (c("down") < 1) | (c("down") > 4)).height)
        check("field spot stays in 1..99", ev.filter(scrim, (c("yl") < 1) | (c("yl") > 99)).height)
        check("to go never passes the goal", ev.filter(scrim, c("togo") > c("yl")).height)
        td = e.filter((c("pts_off") == 6) | (c("pts_def") == 6), c("half") < 3, c("nkind").is_not_null())
        check("a touchdown is followed by a conversion", td.filter(~c("nkind").is_in([XP, TWO])).height)
        conv = e.filter(c("kind").is_in([XP, TWO]), c("nkind").is_not_null())
        check("a conversion is followed by the other side receiving a kickoff", conv.filter((c("nkind") != KICKOFF) | (c("noff") == c("off"))).height)
        fg = e.filter(c("pts_off") == 3, c("nkind").is_not_null())
        check("a field goal is followed by a kickoff to the other side", fg.filter((c("nkind") != KICKOFF) | (c("noff") == c("off"))).height)
        first = ev.group_by(["sim", "half"], maintain_order=True).first()
        check("every half opens with a kickoff", first.filter(c("kind") != KICKOFF).height)
        hh = first.filter(c("half") <= 2).group_by("sim").agg(c("off").n_unique())
        check("the other side receives the second half", hh.filter(c("off") != 2).height)
        check("halves start at the right clock", first.filter(c("clock") != pl.when(c("half") < 3).then(1800).otherwise(pool.ot_len)).height)
        gs = game_stats(ev)
        ot = ev.filter(c("half") == 3)["sim"].unique()
        reg = ev.filter(c("half") <= 2).group_by("sim").agg((hp - ap).sum().alias("m"))
        check("overtime happens exactly when tied after four quarters", reg.filter((c("m") == 0) != c("sim").is_in(ot.implode())).height, f"({ot.len()} overtime games)")  # fmt: skip
        check("no tie without overtime", gs.filter(c("margin") == 0, ~c("sim").is_in(ot.implode())).height)
        otm = gs.filter(c("sim").is_in(ot.implode()))
        print(f"     overtime ties {100 * (otm['margin'] == 0).mean():.1f}%, punts after fourth down {ev.filter(c('kind') == PUNT, c('down') != 4).height} on other downs")
        check("points-values add to the margin", int((np.abs(pl.DataFrame({"sim": ev["sim"], "v": epa_home(ev, ep)}).group_by("sim").agg(c("v").sum()).sort("sim")["v"].to_numpy() - gs["margin"].to_numpy()) > 1e-6).sum()))  # fmt: skip
        lv = ev.filter(scrim)["level"].value_counts().sort("level")
        print("     widening level used, scrimmage (share):", " ".join(f"{a}:{b / lv['count'].sum():.3f}" for a, b in lv.iter_rows()))
        print(f"     total {gs['total'].mean():.1f}, home margin {gs['margin'].mean():.2f}, margin sd {gs['margin'].std():.1f}")
    print("FAILED: " + ", ".join(FAILS) if FAILS else "all passed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
