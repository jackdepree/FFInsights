# ruff: noqa: E501
"""Does the ledger rebuild the shipped tables? (RULES.md, "The check"). Run this before reading any
count. `python projects/war/books/check.py`"""

from __future__ import annotations

import common as K
import polars as pl

from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R
from pcf.experts.war import run as X

c = pl.col


def report(name: str, joined: pl.DataFrame, mine: str, theirs: str, tol: float) -> dict:
    d = (joined[mine] - joined[theirs]).abs()
    row = {"check": name, "rows": joined.height, "within_tolerance": int((d <= tol).sum()),
           "largest_gap": float(d.max() or 0.0), "tolerance": tol}  # fmt: skip
    print(row)
    return row


def main() -> None:
    w = K.load()
    rows = []
    # WAR's history: the touch groups' season_points
    h = K.war_history().rename({"gsis_id": "pid", "group": "grp"})
    cr = K.war_credit(w.plays, w.m, K.Rules("history"))
    mine = K.touch_values(cr).select("pid", "season", "grp", mine="points")
    j = h.filter(c("grp").is_in(list(K.TOUCH)) & (c("season").is_in(K.YEARS))).join(
        mine, on=["pid", "season", "grp"], how="left"
    )
    j = j.with_columns(c("mine").fill_null(0.0))
    rows.append(
        report(
            "WAR history, QB RB WR TE season_points, 2021-2024", j, "mine", "season_points", 1e-6
        )
    )
    # linemen and defenders: the plus-minus is the saved rate; the hits bonus is rebuilt
    hits = R.hits(w.f.plays, w.on, D.SEASONS)
    pm = h.filter(~c("grp").is_in(list(K.TOUCH)) & c("season").is_in(K.YEARS))
    mults = (
        K.saved("war", K.WAR_RUN, "multipliers")
        .filter(c("term") == "hits")
        .select(season="through", m_hits="m")
    )
    rat = h.select("pid", "season", "side", "grp", n="plays").join(
        hits.select("pid", "season", "side", rate="x"), on=["pid", "season", "side"]
    )
    over = B.replacement(rat.filter(c("grp").is_in(list(R.RUSHERS)))).select(
        "pid", "season", "side", over=c("rate") - c("repl")
    )
    j = pm.join(over, on=["pid", "season", "side"], how="left").join(mults, on="season")
    j = j.with_columns(
        mine=((c("rate") - c("repl")) + c("over").fill_null(0) * c("m_hits")) * c("plays")
    )
    rows.append(
        report(
            "WAR history, OL DL LB DB: (plus-minus over replacement + hits bonus) x plays",
            j,
            "mine",
            "season_points",
            1e-3,
        )
    )
    # the shipped 2024 board
    csv = pl.read_csv(X.FOLDER / X.BOARD, infer_schema_length=None)
    names = X.names_of()
    ppw = B.points_per_win(w.f.games, D.LAST)
    split = K.touch_values(K.war_credit(w.plays, w.m, K.Rules("board")), per_share=False).filter(
        c("season") == 2024
    )
    split = split.filter(c("grp").is_in(["QB", "WR", "TE"])).select(
        "pid", "grp", split=c("points") / ppw
    )
    hh = (
        h.filter(c("season") == 2024)
        .join(names, on="pid", how="left")
        .join(split, on=["pid", "grp"], how="left")
    )
    hh = hh.filter(c("plays") >= 200).with_columns(
        mine=pl.coalesce("split", c("season_points") / ppw), mine_f=c("forward_points") / ppw
    )
    j = csv.join(
        hh.select("name", "grp", "team", "mine", "mine_f", "plays"),
        left_on=["name", "grp", "team", "n"],
        right_on=["name", "grp", "team", "plays"],
        how="left",
    )
    assert j.height == csv.height and j["mine"].null_count() == 0, (
        j.height,
        csv.height,
        j["mine"].null_count(),
    )
    rows.append(
        report(
            "board_2024_v4.csv war_season, every row (file has 3 decimals)",
            j,
            "mine",
            "war_season",
            6e-4,
        )
    )
    rows.append(
        report("board_2024_v4.csv war_forward, every row", j, "mine_f", "war_forward", 6e-4)
    )
    # VOE's job values
    v = K.voe_job_values(w)
    s = K.voe_history().filter(
        c("season").is_in(K.YEARS)
        & c("job").is_in(["qb", "back", "receiver", "rush", "cover", "run_d"])
    )
    s = s.rename({"gsis_id": "pid"}).select(
        "pid", c("season").cast(pl.Int32), "job", "chances", theirs=c("points") * c("chances")
    )
    j = s.join(v.rename({"chances": "n"}), on=["pid", "season", "job"], how="left")
    print("VOE rows not rebuilt:", j["total"].null_count(), "of", j.height)
    j = j.drop_nulls("total")
    for jobs, label in (
        (["qb", "back", "receiver"], "offense"),
        (["rush", "cover", "run_d"], "defense"),
    ):
        x = j.filter(c("job").is_in(jobs))
        rows.append(report(f"VOE history, {label} jobs: chances", x, "n", "chances", 1e-6))
        rows.append(
            report(f"VOE history, {label} jobs: points x chances", x, "total", "theirs", 1e-6)
        )
    K.save(pl.DataFrame(rows), "check")


if __name__ == "__main__":
    main()
