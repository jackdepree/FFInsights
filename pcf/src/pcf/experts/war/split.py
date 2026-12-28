# ruff: noqa: E501
"""war's pass split (third round, decision 0100): each targeted dropback's EPA is shared between
the passer and the targeted receiver in the board's season value. Dropbacks with no target stay
the passer's whole; rushes stay the runner's. Since decision 0114 a quarterback's own runs (scrambles
and designed runs, fumbled snaps out) count half for him too. It changes `season_points` for QB, WR and TE only:
the forward value, the multipliers and the shipped forecast never read it."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.war import ratings as R

c = pl.col
SPLIT_GROUPS = ("QB", "WR", "TE")
ADDED = ("war_split", "war_split_repeat", "war_split_runs", "war_split_runs_half")


def touches(plays: pl.DataFrame) -> pl.DataFrame:
    """One row per credited touch of QB, WR and TE: (pid, season, grp, epa, targeted)."""
    db = c("qb_dropback").fill_null(0) == 1
    tg = c("receiver_player_id").is_not_null()
    d = plays.filter(db)
    q = d.select(pid="passer_player_id", season="season", epa="epa", targeted=tg, grp=pl.lit("QB"))
    r = d.filter(tg).select(
        pid="receiver_player_id", season="season", epa="epa", targeted=tg, grp=pl.lit("WRTE")
    )
    return pl.concat([q, r]).drop_nulls("pid")


def qb_runs(plays: pl.DataFrame, m: pl.DataFrame) -> pl.DataFrame:
    """One row per run by a quarterback: (pid, season, grp, epa, targeted). A fumbled snap isn't a
    run: the play-by-play books it to him at about -1.8 points."""
    qbs = m.filter((c("side") == "o") & (c("grp") == "QB")).select("pid", "season")
    x = plays.filter(
        c("passer_player_id").is_null()
        & c("rusher_player_id").is_not_null()
        & (c("aborted_play").fill_null(0) == 0)
    )
    x = x.select(
        pid="rusher_player_id", season="season", epa="epa", targeted=pl.lit(False), grp=pl.lit("QB")
    )
    return x.join(qbs, on=["pid", "season"], how="semi")


def split_rates(
    plays: pl.DataFrame,
    m: pl.DataFrame,
    share: pl.DataFrame | float,
    run_share: float | None = None,
) -> pl.DataFrame:
    """(pid, season, side, grp, rate_split): EPA a touch over the group's 25th percentile (players
    with 50+ touches), times touches, a play on the field, with the QB's share `a` of a targeted
    dropback (`share`: one number, or a table (season, a)) and the receiver's 1 - a. `run_share`:
    his share of his own runs (None leaves them out)."""
    # On a target to a back the passer keeps 1 - BACK_TARGET_SHARE, so with the back's share in the
    # history's `season_points` the two sum to the play (decision 0140).
    backs = m.filter((c("side") == "o") & (c("grp") == "RB")).select("pid", "season")
    mine = c("receiver_player_id").is_not_null()
    keyed = plays.join(
        backs.with_columns(to_back=pl.lit(True)),
        left_on=["receiver_player_id", "season"], right_on=["pid", "season"], how="left",
    ).with_columns(c("to_back").fill_null(False))
    t = pl.concat(
        [touches(keyed.filter(~(mine & c("to_back")))).with_columns(to_back=pl.lit(False)),
         touches(keyed.filter(mine & c("to_back"))).with_columns(to_back=pl.lit(True))]
    ).with_columns(rw=pl.lit(1.0))
    if run_share is not None:
        runs = qb_runs(plays, m).with_columns(to_back=pl.lit(False), rw=pl.lit(float(run_share)))
        t = pl.concat([t, runs])
    if isinstance(share, float):
        a = pl.lit(share)
        t = t.with_columns(a=a)
    else:
        t = t.join(share, on="season", how="left")
    w = (
        pl.when(~c("targeted"))
        .then(c("rw"))
        .when(c("to_back") & (c("grp") == "QB"))
        .then(1 - R.BACK_TARGET_SHARE)
        .when(c("grp") == "QB")
        .then(c("a"))
        .otherwise(1 - c("a"))
    )
    x = (
        t.with_columns(w=w)
        .group_by("pid", "season", "grp")
        .agg(k=pl.len(), e=(c("epa") * c("w")).mean())
    )
    # receivers: the group label (WR or TE) comes from the meta table
    mm = m.filter(c("side") == "o").select("pid", "season", "grp", "n", "side")
    x = x.with_columns(g=c("grp"))
    qb = x.filter(c("g") == "QB").join(mm, on=["pid", "season", "grp"])
    rc = (
        x.filter(c("g") == "WRTE")
        .drop("grp")
        .join(mm.filter(c("grp").is_in(["WR", "TE"])), on=["pid", "season"])
    )
    x = pl.concat([qb, rc], how="diagonal_relaxed")
    repl = x.filter(c("k") >= R.FLOOR).group_by("season", "grp").agg(repl=c("e").quantile(R.REPL_Q))
    x = x.join(repl, on=["season", "grp"]).with_columns(
        rate_split=(c("e") - c("repl")) * c("k") / c("n")
    )
    return x.select("pid", "season", "side", "grp", "rate_split")


def repeat_share(plays: pl.DataFrame, m: pl.DataFrame, seasons: list[int]) -> pl.DataFrame:
    """(season, a): the passer's share of a targeted dropback = rQ / (rQ + rR), r the
    season-to-season correlation of a player's mean EPA on targeted dropbacks (50+ of them), over
    season pairs ending before `season` only. 0.5 where fewer than two pairs of seasons exist."""
    t = touches(plays).filter(c("targeted"))
    x = (
        t.group_by("pid", "season", "grp")
        .agg(k=pl.len(), e=c("epa").mean())
        .filter(c("k") >= R.FLOOR)
    )
    nxt = x.select("pid", c("season") - 1, "grp", e2="e", k2="k").rename({"season": "season"})
    pairs = x.join(nxt, on=["pid", "season", "grp"]).with_columns(later=c("season") + 1)
    rows = []
    for s in seasons:
        p = pairs.filter(c("later") < s)
        if p["later"].n_unique() < 2:
            rows.append({"season": s, "a": 0.5, "rQ": None, "rR": None})
            continue
        r = {}
        for g in ("QB", "WRTE"):
            q = p.filter(c("grp") == g)
            r[g] = float(np.corrcoef(q["e"].to_numpy(), q["e2"].to_numpy())[0, 1])
        rq, rr = max(r["QB"], 0.0), max(r["WRTE"], 0.0)
        a = rq / (rq + rr) if rq + rr > 0 else 0.5
        rows.append({"season": s, "a": a, "rQ": r["QB"], "rR": r["WRTE"]})
    return pl.DataFrame(
        rows, schema={"season": pl.Int32, "a": pl.Float64, "rQ": pl.Float64, "rR": pl.Float64}
    )


def repeat_gain(fixed: pl.DataFrame, learned: pl.DataFrame, draws: int = 500, seed: int = 1):
    """Season-to-season repeat (r) of the split credit, per group: (group, pairs, r fixed, r
    learned, gain, lo, hi), the 90% interval from resampled players."""
    rng = np.random.default_rng(seed)
    rows = []
    for g in SPLIT_GROUPS:
        cols = []
        for df in (fixed, learned):
            x = df.filter(c("grp") == g)
            y = x.select("pid", c("season") - 1, e2="rate_split")
            cols.append(x.join(y, on=["pid", "season"]).sort("pid", "season"))
        a, b = cols
        pid = a["pid"].to_numpy()
        _, ix = np.unique(pid, return_inverse=True)
        groups = [np.where(ix == k)[0] for k in range(ix.max() + 1)]

        def r(d, take):
            return np.corrcoef(d["rate_split"].to_numpy()[take], d["e2"].to_numpy()[take])[0, 1]

        allr = np.arange(a.height)
        base = (r(a, allr), r(b, allr))
        gains = []
        for _ in range(draws):
            pick = rng.integers(0, len(groups), len(groups))
            take = np.concatenate([groups[k] for k in pick])
            gains.append(r(b, take) - r(a, take))
        lo, hi = np.quantile(gains, [0.05, 0.95])
        rows.append((g, a.height, base[0], base[1], base[1] - base[0], float(lo), float(hi)))
    return rows


def final_board(old: pl.DataFrame, new: pl.DataFrame) -> pl.DataFrame:
    """The board (`old`, run's file) with the split columns (`new`) joined, `war_season` replaced by
    the split value where there is one (`war_whole` keeps run's), and the flags computed on that."""
    from pcf.experts.war import board as B

    if "war_whole" in old.columns:  # a rerun: start from the whole-credit column again
        old = old.with_columns(war_season=c("war_whole"))
    keep = [x for x in old.columns if x not in ADDED]
    board = old.select(keep).join(new, on=["name", "grp", "team"], how="left")
    board = board.with_columns(
        war_whole=c("war_season"),
        war_season=pl.when(c("war_split_runs_half").is_not_null())
        .then(c("war_split_runs_half"))
        .otherwise(c("war_season")),
    )
    return B.flags(board).sort("war_forward", descending=True)


def main() -> None:
    """The 2024 board's split season value, with the repeat check and the football check."""
    from pcf.experts.war import board as B
    from pcf.experts.war import data as D
    from pcf.experts.war import run as X

    path = X.FOLDER / X.BOARD
    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    plays = R.with_field(f.plays, on)
    shares = repeat_share(plays, m, list(D.SEASONS))
    fixed = split_rates(plays, m, 0.5)
    learned = split_rates(plays, m, shares.select("season", "a"))
    runs = split_rates(plays, m, 0.5, 1.0)
    runs_half = split_rates(plays, m, 0.5, 0.5)
    lines = ["shares (season, a, rQ, rR):", str(shares)]
    for row in repeat_gain(fixed, learned):
        g, k, r0, r1, d, lo, hi = row
        lines.append(
            f"repeat {g}: pairs {k}, fixed r {r0:.3f}, repeat-share r {r1:.3f}, gain {d:+.3f} (90% {lo:+.3f} to {hi:+.3f})"
        )
    ppw = B.points_per_win(f.games, D.LAST)
    names = X.names_of()
    n24 = m.filter((c("season") == D.LAST) & (c("side") == "o")).select("pid", "grp", "n", "team")
    new = (
        fixed.filter(c("season") == D.LAST)
        .join(
            learned.filter(c("season") == D.LAST).select("pid", "grp", rs="rate_split"),
            on=["pid", "grp"],
        )
        .join(
            runs.filter(c("season") == D.LAST).select("pid", "grp", rr="rate_split"),
            on=["pid", "grp"],
        )
        .join(
            runs_half.filter(c("season") == D.LAST).select("pid", "grp", rh="rate_split"),
            on=["pid", "grp"],
        )
        .join(n24, on=["pid", "grp"])
        .join(names, on="pid", how="left")
        .with_columns(
            war_split=c("rate_split") * c("n") / ppw, war_split_repeat=c("rs") * c("n") / ppw,
            war_split_runs=c("rr") * c("n") / ppw,
            war_split_runs_half=c("rh") * c("n") / ppw,
        )
        .select("name", "grp", "team", *ADDED)
    )
    board = final_board(pl.read_csv(path), new)
    board.write_csv(path, float_precision=3)
    lines.append(
        f"{board.height} players with 200+ plays, {int(board['flag'].sum())} where WAR (final season value) and VOE disagree by 40+ percentile points"
    )
    flagged = board.filter(c("flag")).select("name", "grp", "war_season", "voe_war", "disagree")
    with pl.Config(tbl_rows=10, float_precision=2, tbl_width_chars=120):
        lines.append("the biggest disagreements (WAR above VOE, then below):")
        lines.append(str(flagged.sort("disagree", descending=True).head(8)))
        lines.append(str(flagged.sort("disagree").head(8)))
    for g in ("QB", "WR", "TE", "RB"):
        x = board.filter(c("grp") == g)
        lines.append(
            f"{g}: n {x.height}, sd whole {x['war_whole'].std():.2f} -> split {x['war_season'].std():.2f}; mean {x['war_whole'].mean():+.2f} -> {x['war_season'].mean():+.2f}; total {x['war_whole'].sum():+.1f} -> {x['war_season'].sum():+.1f}"
        )
    for g in ("QB", "WR", "TE"):
        x = board.filter(c("grp") == g)
        rho = x.select(pl.corr(c("war_whole").rank(), c("war_season").rank()))[0, 0]
        lines.append(f"{g}: rank r whole vs split {rho:.3f}")
        with pl.Config(tbl_rows=12, float_precision=2, tbl_cols=8, tbl_width_chars=160):
            lines.append(
                str(
                    x.sort("war_season", descending=True)
                    .select(
                        "name",
                        "team",
                        "war_whole",
                        "war_season",
                        "war_split_repeat",
                        "war_forward",
                        "voe_war",
                    )
                    .head(8 if g == "QB" else 10)
                )
            )
    top = board.sort("war_season", descending=True).head(10)
    lines.append(
        "top 10 by split season value: "
        + ", ".join(
            f"{a} ({g}) {w:.2f}" for a, g, w in top.select("name", "grp", "war_season").rows()
        )
    )
    old_top = board.sort("war_whole", descending=True).head(10)
    lines.append(
        "top 10 before: "
        + ", ".join(
            f"{a} ({g}) {w:.2f}" for a, g, w in old_top.select("name", "grp", "war_whole").rows()
        )
    )
    mv = (
        board.drop_nulls("war_split")
        .with_columns(
            r0=c("war_whole").rank("ordinal", descending=True).cast(pl.Int64),
            r1=c("war_season").rank("ordinal", descending=True).cast(pl.Int64),
        )
        .with_columns(d=c("r0") - c("r1"))
    )
    lines.append(
        "biggest movers up: "
        + ", ".join(
            f"{a} ({g}) {int(d):+d}"
            for a, g, d in mv.sort("d", descending=True).head(8).select("name", "grp", "d").rows()
        )
    )
    lines.append(
        "biggest movers down: "
        + ", ".join(
            f"{a} ({g}) {int(d):+d}"
            for a, g, d in mv.sort("d").head(8).select("name", "grp", "d").rows()
        )
    )
    (X.FOLDER / "split_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    from pcf.core.seal import seal

    seal()
    main()
