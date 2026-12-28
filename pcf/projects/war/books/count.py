# ruff: noqa: E501
"""The count (RULES.md): 2021-2024, by play type, who is paid for each play's points.
`python projects/war/books/count.py` writes `out/`."""

from __future__ import annotations

import common as K
import polars as pl

from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
ORDER = ["completion to receiver", "incompletion to receiver", "completion to tight end", "incompletion to tight end",
         "completion to back", "incompletion to back", "completion to other", "incompletion to other",
         "throwaway or no target", "interception", "sack", "scramble", "designed quarterback run", "back run",
         "receiver run", "other run", "aborted snap", "penalty, no play", "two-point try", "kneel", "spike"]  # fmt: skip
VIEWS = ("voe", "war_season", "war_history", "war_forecast")


def shares(w: K.World) -> dict[str, pl.DataFrame]:
    """Each view's sum of offense shares a play."""
    ledgers = {
        "voe": K.voe_credit(w.voe),
        "war_season": K.war_credit(w.plays, w.m, K.Rules("board")),
        "war_history": K.war_credit(w.plays, w.m, K.Rules("history")),
        "war_forecast": K.war_credit(w.plays, w.m, K.Rules("forecast")),
    }
    return {k: v.group_by("game_id", "play_id").agg(s=c("w").sum()) for k, v in ledgers.items()}


def main() -> None:
    w = K.load()
    raw = K.play_types(K.raw_plays(), w.m).with_columns(c("epa").fill_nan(None))
    sh = shares(w)
    x = raw
    for k, v in sh.items():
        x = x.join(v.rename({"s": k}), on=K.KEY, how="left")
    x = x.with_columns([c(k).fill_null(0.0) for k in VIEWS])
    order = pl.DataFrame({"type": ORDER, "o": range(len(ORDER))})

    # ---- offense: paid once, more than once, in part, nobody
    rows = []
    for view in VIEWS:
        s = c(view)
        t = x.group_by("type").agg(
            view=pl.lit(view), plays=pl.len(), points=c("epa").sum(), size=c("epa").abs().sum(),
            once=((s - 1).abs() < 1e-9).mean(), more=(s > 1 + 1e-9).mean(),
            part=((s > 1e-9) & (s < 1 - 1e-9)).mean(), nobody=(s <= 1e-9).mean(),
            paid_points=(s * c("epa")).sum(), paid_size=(s * c("epa").abs()).sum(),
        )  # fmt: skip
        rows.append(t)
    t = (
        pl.concat(rows)
        .with_columns(paid_per_point=c("paid_size") / c("size"))
        .join(order, on="type")
        .sort("o", "view")
    )
    K.save(t.drop("o"), "offense_by_type")
    tot = t.group_by("view").agg(
        plays=c("plays").sum(),
        once=(c("once") * c("plays")).sum() / c("plays").sum(),
        more=(c("more") * c("plays")).sum() / c("plays").sum(),
        part=(c("part") * c("plays")).sum() / c("plays").sum(),
        nobody=(c("nobody") * c("plays")).sum() / c("plays").sum(),
        paid_per_point=c("paid_size").sum() / c("size").sum(),
        points=c("points").sum(), paid_points=c("paid_points").sum(),
    )  # fmt: skip
    K.save(tot, "offense_total")
    with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=220, float_precision=3):
        print(tot)
        print(
            t.select(
                "type",
                "view",
                "plays",
                "points",
                "once",
                "more",
                "part",
                "nobody",
                "paid_per_point",
            )
        )

    # ---- defense: named events a play (VOE's three jobs; WAR's hits bonus)
    ev = K.voe_events(w.voe)
    ev = ev.filter(c("job") != "cover")  # VOE's roster sum leaves coverage out
    n_ev = ev.group_by("game_id", "play_id").agg(n=pl.len(), men=c("pid").n_unique())
    hit = R.hit_events(w.plays.filter(c("on_field"))).group_by("game_id", "play_id").agg(h=pl.len())
    d = raw.join(n_ev, on=K.KEY, how="left").join(
        hit.with_columns(c("play_id").cast(pl.Int64)), on=K.KEY, how="left"
    )
    d = d.with_columns(c("n").fill_null(0), c("men").fill_null(0), c("h").fill_null(0))
    d = d.group_by("type").agg(
        plays=pl.len(), points=c("epa").sum(), voe_none=(c("n") == 0).mean(), voe_one=(c("n") == 1).mean(),
        voe_several=(c("n") > 1).mean(), voe_events=c("n").sum(), voe_men=c("men").sum(),
        war_hit_men=c("h").sum(), war_hit_plays=(c("h") > 0).sum(),
    )  # fmt: skip
    d = d.join(order, on="type").sort("o").drop("o")
    K.save(d, "defense_by_type")
    with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=220, float_precision=3):
        print(d)

    # ---- the same man twice for one play (sack and hit), VOE's rush job
    r = K.voe_events(w.voe).filter((c("job") == "rush") & c("season").is_in(K.YEARS))
    per = r.group_by("game_id", "play_id", "pid").agg(
        events=pl.len(), w=c("w").sum(), names=c("event").sort()
    )
    facts = {
        "rush man-plays": per.height,
        "rush man-plays with two or more names": int((per["events"] > 1).sum()),
        "rush credit": float(per["w"].sum()),
        "rush credit if each man is counted once a play": float(r.group_by("game_id", "play_id", "pid").agg(m=c("w").max())["m"].sum()),
        "sack man-plays (full or half)": int(per.filter(c("names").list.eval(pl.element().str.contains("sack")).list.any()).height),
        "sack man-plays that also carry his quarterback hit": int(per.filter(
            c("names").list.eval(pl.element().str.contains("sack")).list.any()
            & c("names").list.eval(pl.element().str.contains("qb_hit")).list.any()).height),
    }  # fmt: skip

    # ---- which plays each expert sees
    in_voe = w.voe.filter(c("season").is_in(K.YEARS)).select("game_id", c("play_id").cast(pl.Int64))
    in_war = w.plays.filter(c("season").is_in(K.YEARS))
    facts["VOE plays"] = in_voe.height
    facts["WAR plays"] = in_war.height
    facts["WAR plays with no on-field list (no player value)"] = int((~in_war["on_field"]).sum())
    facts["points on those"] = float(in_war.filter(~c("on_field"))["epa"].sum())
    run_pass = raw.filter(
        c("play_type").is_in(["run", "pass"]) & (c("two_point_attempt").fill_null(0) == 0)
    )
    facts["run or pass plays with a penalty tacked on (paid to the skill man)"] = int(
        (run_pass["penalty"].fill_null(0) == 1).sum()
    )
    fum = x.filter(c("fumble").fill_null(0) == 1)
    facts["fumble plays"] = fum.height
    facts["points on fumble plays"] = float(fum["epa"].sum())

    # ---- the price: raw EPA (WAR) against smoothed EPA over the situation (VOE)
    pr = w.voe.filter(c("season").is_in(K.YEARS)).select(
        "game_id", c("play_id").cast(pl.Int64), "sresid", "resid"
    )
    pr = x.join(pr, on=K.KEY)
    price = pr.group_by("type").agg(
        plays=pl.len(), epa=c("epa").mean(), voe_price=c("sresid").mean(), over_situation=c("resid").mean(),
        mean_abs_gap=(c("epa") - c("sresid")).abs().mean(), mean_abs_epa=c("epa").abs().mean(),
    ).join(order, on="type").sort("o").drop("o")  # fmt: skip
    K.save(price, "price_by_type")
    facts["correlation of the two prices, play by play"] = float(
        pr.select(pl.corr("epa", "sresid")).item()
    )
    with pl.Config(tbl_rows=40, float_precision=3):
        print(price)

    # ---- the regressions: what they add to the board's totals
    h = K.war_history().filter(c("season").is_in(K.YEARS))
    side = h.with_columns(
        g=pl.when(c("group").is_in(list(K.TOUCH))).then(pl.lit("skill (credit)")).otherwise(c("group"))
    ).group_by("side", "g").agg(season_points=c("season_points").sum(), size=c("season_points").abs().sum(),
                               plus_minus_raw=(c("rate") * c("plays")).sum())  # fmt: skip
    side = side.sort("side", "g")
    K.save(side, "board_totals_by_group")
    print(side)
    hits = R.hits(w.f.plays, w.on, D.SEASONS)
    rat = h.select(pid="gsis_id", season="season", side="side", grp="group", n="plays")
    rat = rat.join(hits.select("pid", "season", "side", rate="x"), on=["pid", "season", "side"])
    from pcf.experts.war import board as B

    over = B.replacement(rat.filter(c("grp").is_in(list(R.RUSHERS))))
    m = (
        K.saved("war", K.WAR_RUN, "multipliers")
        .filter(c("term") == "hits")
        .select(season="through", m="m")
    )
    over = over.join(m, on="season").with_columns(pts=(c("rate") - c("repl")) * c("m") * c("n"))
    facts["hits bonus: points on the board, 2021-2024"] = float(over["pts"].sum())
    facts["hits bonus: size (absolute points)"] = float(over["pts"].abs().sum())
    facts["pass-rush season_points of DL and LB (absolute), 2021-2024"] = float(
        h.filter(c("group").is_in(["DL", "LB"]))["season_points"].abs().sum()
    )
    mt = K.saved("war", K.WAR_RUN, "multipliers")
    facts["smallest sizing spread of any season (0 would switch sizing off, F1523)"] = float(
        mt["tau"].min()
    )
    facts["hits multiplier 2021-2024"] = str(
        dict(
            mt.filter((c("term") == "hits") & c("through").is_in(K.YEARS))
            .select("through", c("m").round(2))
            .rows()
        )
    )

    # ---- position labels
    von = w.von.join(
        w.voe.select("game_id", "play_id", "season").unique(), on=["game_id", "play_id"]
    )
    vg = (
        von.drop_nulls("group")
        .group_by("gsis_id", "season")
        .agg(voe_grp=c("group").mode().sort().first())
    )
    lab = h.select(
        gsis_id="gsis_id", season=c("season").cast(vg["season"].dtype), war_grp="group"
    ).join(vg, on=["gsis_id", "season"])
    facts["player-seasons with both labels"] = lab.height
    facts["player-seasons VOE and WAR put in different position groups"] = int(
        (lab["war_grp"] != lab["voe_grp"]).sum()
    )
    print(
        lab.filter(c("war_grp") != c("voe_grp"))
        .group_by("war_grp", "voe_grp")
        .len()
        .sort("len", descending=True)
        .head(6)
    )
    # ---- F1524: the in-season update's replacement level, over every kind of touch or within position
    inv = R.involvements(w.f.plays).filter(c("season") == 2023)
    for label, x in (
        ("as shipped", inv),
        ("within position", inv.join(K.groups(w.m), on=["pid", "season", "grp"], how="semi")),
    ):
        q = x.group_by("pid", "grp").agg(k=pl.len(), e=c("epa").mean()).filter(c("k") >= R.FLOOR)
        q = q.group_by("grp").agg(repl=c("e").quantile(R.REPL_Q)).sort("grp")
        facts[f"in-season replacement from 2023, {label}"] = str(
            {g: round(v, 3) for g, v in q.rows()}
        )
    for k, v in facts.items():
        print(f"{k}: {v}")
    K.save(pl.DataFrame({"fact": list(facts), "value": [str(v) for v in facts.values()]}), "facts")


if __name__ == "__main__":
    main()
