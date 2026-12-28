# ruff: noqa: E501
"""What each break moves (RULES.md, "Mends"): the 2024 board rebuilt in a scratch copy with one
convention at a time, then all together, and the disagreement flags sorted.
`python projects/war/books/mends.py` writes `out/`."""

from __future__ import annotations

from dataclasses import dataclass, replace

import common as K
import polars as pl

from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war import run as X
from pcf.experts.war import sizing as S
from pcf.experts.war import split as SP

c = pl.col
S24 = 2024
PM = ("OL", "DL", "LB", "DB")


@dataclass(frozen=True)
class Mend:
    """One convention for WAR. All off is the shipped board."""

    one_target: bool = False  # war_forward: passer and receiver sum to 1
    qb_history: float | None = None  # his share of his own run in war_forward (today none)
    qb_board: float | None = None  # in war_season (today half)
    others_run: bool = False
    drop_aborted: bool = False
    drop_hits: bool = False
    per_share: bool = False  # war_season's replacement per share of a touch, as the history does
    passer: float = 0.5
    price: str = "epa"


ALONE = {
    "one share a target (war_forward only)": Mend(one_target=True),
    "quarterback keeps half his run (war_forward; war_season has it)": Mend(qb_history=0.5),
    "other runners paid (receivers, tight ends)": Mend(others_run=True),
    "aborted snaps to the team": Mend(drop_aborted=True),
    "no hits bonus on top of plus-minus": Mend(drop_hits=True),
    "one replacement rule: per share of a touch": Mend(per_share=True),
}
READING = Mend(True, 0.5, 0.5, True, True, True, True)
OPTIONS = {  # judgment calls, each beside the reading
    "QB run: all his": replace(READING, qb_history=1.0, qb_board=1.0),
    "pass split: passer 0.62 (split.py's repeat share)": None,  # filled in main
    "price: VOE's smoothed EPA over situation": replace(READING, price="sresid"),
    "rushers' hits bonus kept": replace(READING, drop_hits=False),
}


class Base:
    def __init__(self, w: K.World):
        self.w = w
        cache = K.CACHE / "gate_raw.parquet"
        if cache.exists():
            self.raw = pl.read_parquet(cache)
        else:
            self.raw = R.gate_raw(w.f.plays, w.on, w.m, D.SEASONS)
            K.CACHE.mkdir(exist_ok=True)
            self.raw.write_parquet(cache)
        self.hits = R.hits(w.f.plays, w.on, D.SEASONS)
        units = P.unit_games(w.f.plays)
        self.W = P.weigh(P.lineup(w.f, units), P.played_from_snaps(w.f), units)
        units = P.add(units, P.project(self.W, self.hits, "x", "P820"))
        self.units = units.filter(c("season").is_in(list(X.ALL)) & c("uv0").is_not_null())
        self.pos = w.f.positions.select(
            pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any")
        )
        self.names = X.names_of()
        self.ppw = B.points_per_win(w.f.games, D.LAST)
        price = w.voe.select("game_id", c("play_id").cast(pl.Int64), "sresid")
        self.priced = (
            w.plays.join(price, on=K.KEY, how="left")
            .with_columns(epa=c("sresid").fill_null(c("epa")))
            .drop("sresid")
        )

    def plays(self, md: Mend) -> pl.DataFrame:
        return self.priced if md.price == "sresid" else self.w.plays


def rules(view: str, md: Mend) -> K.Rules:
    qb = md.qb_board if view == "board" else md.qb_history
    return K.Rules(view, one_target=md.one_target, qb_share=qb, others_run=md.others_run,
                   passer=md.passer, drop_aborted=md.drop_aborted)  # fmt: skip


def board(b: Base, md: Mend) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(pid, grp, war_season, war_forward) for every 2024 rating row, and the multipliers."""
    w = b.w
    touch = K.touch_values(K.war_credit(b.plays(md), w.m, rules("history", md))).filter(
        c("grp").is_in(list(K.TOUCH))
    )
    o = w.m.filter(c("side") == "o")
    t = touch.join(o, on=["pid", "season", "grp"]).with_columns(rate=c("points") / c("n"))
    value_raw = pl.concat(
        [t.select(b.raw.columns), b.raw.filter(c("grp").is_in(list(PM)))], how="vertical_relaxed"
    )
    G = R.centre(value_raw, "rate").select(*R.KEYS, g="rate")
    su = S.unit_columns(b.units, b.W, G, b.pos)
    saved_terms = S.TERMS["d"]
    if md.drop_hits:
        S.TERMS["d"] = [t_ for t_ in saved_terms if t_ != S.HITS]
    mults = S.multipliers(su, S24)
    S.TERMS["d"] = saved_terms
    rat = B.replacement(value_raw.filter(c("season") == S24))
    rat = rat.join(S.hit_values(rat, b.hits), on=["pid", "season", "side"], how="left")
    m = dict(mults.select("term", "m").rows())
    hit = pl.lit(0.0) if md.drop_hits else c("over").fill_null(0) * m[S.HITS]
    x = rat.with_columns(
        v=c("rate") - c("repl"),
        hit=hit,
        mult=c("grp").replace_strict(m, default=None, return_dtype=pl.Float64),
    )
    x = x.with_columns(
        season_points=(c("v") + c("hit")) * c("n"),
        forward_points=(c("mult") * c("v") + c("hit")) * c("n"),
    )
    # war_season for QB, WR, TE comes from split.py
    sp = K.touch_values(K.war_credit(b.plays(md), w.m, rules("board", md)), per_share=md.per_share)
    sp = sp.filter((c("season") == S24) & c("grp").is_in(["QB", "WR", "TE"])).select(
        "pid", "grp", split=c("points"), side=pl.lit("o")
    )
    x = x.join(sp, on=["pid", "grp", "side"], how="left")
    x = x.with_columns(
        war_season=pl.coalesce("split", "season_points") / b.ppw,
        war_forward=c("forward_points") / b.ppw,
    )
    return x.select("pid", "side", "grp", "team", "n", "war_season", "war_forward"), mults


def voe_board(b: Base, one_rule: bool = False, **kw) -> pl.DataFrame:
    """(pid, side, voe_war) 2024: VOE's points over the board's replacement (ratings_table)."""
    v = K.voe_job_values(b.w, **kw).filter(c("season") == S24)
    off = v.with_columns(
        side=pl.when(c("job").is_in(["qb", "back", "receiver"]))
        .then(pl.lit("o"))
        .otherwise(pl.lit("d"))
    )
    own = off.group_by("pid", "side").agg(own=c("total").sum())
    x = b.w.m.filter(c("season") == S24).join(own, on=["pid", "side"], how="left")
    x = B.replacement(x.with_columns(rate=c("own").fill_null(0) / c("n")))
    if one_rule:  # skill groups over replacement too, as the column's other groups are
        jobs = K.voe_job_values(b.w, **kw).filter(c("season") == S24)
        jobs = jobs.group_by("pid").agg(chances=c("chances").sum())
        x = x.join(jobs, on="pid", how="left")
        q = x.filter(c("grp").is_in(list(K.TOUCH)) & (c("chances") >= R.FLOOR))
        q = q.group_by("grp").agg(touch=c("rate").quantile(R.REPL_Q))
        x = x.join(q, on="grp", how="left").with_columns(repl=c("repl") + c("touch").fill_null(0))
    return x.select(
        "pid", "side", "grp", "n", voe_war=(c("rate") - c("repl")) * c("n") / b.ppw, own=c("own")
    )


def ranked(x: pl.DataFrame, col: str) -> pl.DataFrame:
    return x.with_columns(rank=c(col).rank("ordinal", descending=True).cast(pl.Int64))


def moves(
    old: pl.DataFrame, new: pl.DataFrame, col: str
) -> tuple[dict, pl.DataFrame, pl.DataFrame]:
    """Both frames keyed (key); returns the summary, every player's move, totals by position."""
    a = ranked(old, col).select("key", "name", "grp", "team", v0=col, r0="rank")
    z = ranked(new, col).select("key", v1=col, r1="rank")
    j = a.join(z, on="key").with_columns(up=c("r0") - c("r1"), dv=c("v1") - c("v0"))
    top = j.filter(c("r0") <= 50)
    summary = {
        "top 50 moving 10+ places": int((top["up"].abs() >= 10).sum()),
        "leaving the top 50": int((top["r1"] > 50).sum()),
        "players moving 10+ places": int((j["up"].abs() >= 10).sum()),
        "mean absolute move in top 50": float(top["up"].abs().mean()),
        "largest value change (wins)": float(j["dv"].abs().max()),
    }
    totals = (
        j.group_by("grp")
        .agg(before=c("v0").sum(), after=c("v1").sum())
        .with_columns(change=c("after") - c("before"))
    )
    return summary, j, totals.sort("grp")


def flags(x: pl.DataFrame, war: str, voe: str) -> pl.DataFrame:
    """run.board_of's rule: percentiles within group, a gap of 40 points or more."""
    p = x.with_columns(
        p_war=c(war).rank("average").over("grp") / pl.len().over("grp"),
        p_voe=c(voe).rank("average").over("grp") / pl.len().over("grp"),
    )
    return p.with_columns(f=(c("p_war") - c("p_voe")).abs() >= 0.4).select(
        "key", "f", "p_war", "p_voe"
    )


def main() -> None:
    w = K.load()
    b = Base(w)
    shares = SP.repeat_share(R.with_field(w.f.plays, w.on), w.m, list(D.SEASONS))
    a24 = float(shares.filter(c("season") == S24)["a"].item())
    OPTIONS["pass split: passer 0.62 (split.py's repeat share)"] = replace(READING, passer=a24)
    print("repeat share of the passer, 2024:", round(a24, 3))

    csv = pl.read_csv(X.FOLDER / X.BOARD, infer_schema_length=None)
    base, mults = board(b, Mend())
    saved = K.saved("war", K.WAR_RUN, "multipliers").filter(c("through") == S24)
    gap = mults.join(saved.select("term", saved="m"), on="term")
    print(
        "multipliers against the saved run, largest gap:",
        float((gap["m"] - gap["saved"]).abs().max()),
    )
    base = base.join(b.names, on="pid", how="left")
    ids = csv.join(
        base.select("name", "grp", "team", "n", "pid", "side", r_s="war_season", r_f="war_forward"),
        on=["name", "grp", "team", "n"],
        how="left",
    )
    assert ids.height == csv.height and ids["pid"].null_count() == 0
    print("rebuild of board_2024_v4.csv, largest gap: war_season", float((ids["r_s"] - ids["war_season"]).abs().max()),
          "war_forward", float((ids["r_f"] - ids["war_forward"]).abs().max()))  # fmt: skip
    ids = ids.with_columns(key=c("pid") + ":" + c("side")).select(
        "key", "pid", "side", "name", "grp", "team", "n", "voe_war", "flag"
    )
    keys = ids.select("key", "pid", "side", "name", "grp", "team")

    def on_board(md: Mend):
        x, mu = board(b, md)
        x = x.with_columns(key=c("pid") + ":" + c("side")).select(
            "key", "war_season", "war_forward"
        )
        out = keys.join(x, on="key", how="left")
        assert out["war_season"].null_count() == 0, md
        return out, mu

    today, _ = on_board(Mend())
    sums, totals, movers, mult_rows, boards = [], [], [], [], {}
    for label, md in [*ALONE.items(), ("ALL MENDS (the reading)", READING), *OPTIONS.items()]:
        new, mu = on_board(md)
        boards[label] = new
        mult_rows.append(mu.select("term", "m").with_columns(mend=pl.lit(label)))
        for col in ("war_season", "war_forward"):
            s, j, t = moves(today, new, col)
            sums.append({"mend": label, "value": col, **s})
            totals.append(t.with_columns(mend=pl.lit(label), value=pl.lit(col)))
            keep = j.filter(((c("r0") <= 50) | (c("r1") <= 50)) & (c("up").abs() >= 10))
            movers.append(
                keep.sort(c("up").abs(), descending=True).with_columns(
                    mend=pl.lit(label), value=pl.lit(col)
                )
            )
        print(label, flush=True)

    # VOE's own ranking, mended: one share a target, half a quarterback's run, one event a sack, raw EPA
    voe0 = voe_board(b)
    check = ids.join(voe0.select("pid", "side", mine="voe_war"), on=["pid", "side"], how="left")
    print(
        "VOE's board column rebuilt, largest gap:",
        float((check["mine"] - check["voe_war"]).abs().max()),
    )
    # (c) mends are faults inside VOE; a what-if pulls it towards WAR and is no mend (RULES.md)
    voe_mends = {
        "VOE: one share a target": dict(one_target=True),
        "VOE: a sack counted once": dict(once_a_sack=True),
        "VOE: ALL MENDS": dict(one_target=True, once_a_sack=True),
        "option: VOE column, one replacement rule alone": dict(one_rule=True),
        "option: VOE ALL MENDS plus one replacement rule": dict(
            one_target=True, once_a_sack=True, one_rule=True
        ),
        "what-if, not a mend: VOE at raw EPA": dict(price="epa"),
        "what-if, not a mend: VOE quarterback half his run": dict(qb_share=0.5),
    }
    voe_all = None
    base_v = keys.join(voe0.select("pid", "side", "voe_war"), on=["pid", "side"], how="left")
    for label, kw in voe_mends.items():
        v = voe_board(b, **kw)
        new = keys.join(v.select("pid", "side", "voe_war"), on=["pid", "side"], how="left")
        s, j, t = moves(base_v, new, "voe_war")
        sums.append({"mend": label, "value": "voe_war", **s})
        totals.append(t.with_columns(mend=pl.lit(label), value=pl.lit("voe_war")))
        keep = j.filter(((c("r0") <= 50) | (c("r1") <= 50)) & (c("up").abs() >= 10))
        movers.append(
            keep.sort(c("up").abs(), descending=True).with_columns(
                mend=pl.lit(label), value=pl.lit("voe_war")
            )
        )
        if label == "VOE: ALL MENDS":
            voe_all = new

    K.save(pl.DataFrame(sums), "moves")
    K.save(pl.concat(totals), "totals_by_position")
    K.save(pl.concat(movers), "movers")
    K.save(pl.concat(mult_rows).pivot(on="term", index="mend", values="m"), "multipliers")
    with pl.Config(
        tbl_rows=40, tbl_cols=10, tbl_width_chars=220, fmt_str_lengths=70, float_precision=2
    ):
        print(pl.DataFrame(sums))

    # ---- the flags: each in the first bin that clears it
    x = ids.join(today.select("key", "war_season"), on="key").join(
        boards["ALL MENDS (the reading)"].select("key", ws1="war_season"), on="key"
    )
    x = x.join(voe_all.select("key", v1="voe_war"), on="key").join(
        voe0.select("pid", "side", own="own"), on=["pid", "side"], how="left"
    )
    shipped = x.filter(c("flag"))
    # step 0: the flag as the column the board shows (run.board_of computed it before split.py)
    shown = flags(x, "war_season", "voe_war").rename({"f": "f_shown"}).select("key", "f_shown")
    mended = flags(x, "ws1", "v1").rename({"f": "f_mended"}).select("key", "f_mended")
    # step 3: one definition: VOE over replacement by WAR's touch rule too (25th percentile a play, 50+ plays credited)
    jobs = K.voe_job_values(w, one_target=True, once_a_sack=True).filter(c("season") == S24)
    jobs = jobs.group_by("pid").agg(chances=c("chances").sum())
    y = x.join(jobs, on="pid", how="left")
    q = y.filter(c("grp").is_in(list(K.TOUCH)) & (c("chances") >= R.FLOOR)).with_columns(
        e=c("v1") / c("n")
    )
    q = q.group_by("grp").agg(repl=c("e").quantile(R.REPL_Q))
    y = y.join(q, on="grp", how="left").with_columns(v2=c("v1") - c("repl").fill_null(0) * c("n"))
    same = flags(y, "ws1", "v2").rename({"f": "f_same"}).select("key", "f_same")
    z = (
        shipped.join(shown, on="key")
        .join(mended, on="key")
        .join(same, on="key")
        .join(y.select("key", "v2"), on="key")
    )
    bin_ = (
        pl.when(c("own").is_null() | (c("own") == 0)).then(pl.lit("1 VOE has no value for him"))
        .when(~c("f_mended")).then(pl.lit("2 cleared by mending faults"))
        .otherwise(pl.lit("3 stands"))
    )  # fmt: skip
    z = z.with_columns(bin=bin_)
    z = z.join(flags(y, "ws1", "v2").select("key", "p_war", "p_voe"), on="key")
    K.save(
        z.select(
            "name",
            "grp",
            "team",
            "n",
            "bin",
            "f_shown",
            "f_same",
            "war_season",
            "voe_war",
            war_mended="ws1",
            voe_same_definition="v2",
            p_war="p_war",
            p_voe="p_voe",
        ).sort("bin", "grp", "name"),
        "flags",
    )
    counts = (
        z.group_by("bin", "grp")
        .len()
        .pivot(on="grp", index="bin", values="len")
        .sort("bin")
        .fill_null(0)
    )
    K.save(counts, "flags_by_bin")
    print(
        "standing flags that one replacement rule would also clear:",
        z.filter((c("bin") == "3 stands") & ~c("f_same")).height,
    )
    print(counts)
    print(
        "flags shipped:",
        z.height,
        "| still flagged on the column the board shows:",
        int(z["f_shown"].sum()),
    )
    new_flags = (
        flags(x, "war_season", "voe_war")
        .filter(c("f"))
        .join(shipped.select("key"), on="key", how="anti")
        .height
    )
    print("new flags on the shown column that the file does not have:", new_flags)
    steps = []
    for label, a, v in (("the file's two columns as shown", "war_season", "voe_war"), ("WAR mended only", "ws1", "voe_war"),
                        ("VOE mended only", "war_season", "v1"), ("both mended", "ws1", "v1"), ("both mended, plus one replacement rule (not a mend)", "ws1", "v2")):  # fmt: skip
        g = flags(y, a, v).join(y.select("key", "flag"), on="key")
        steps.append({"columns": label, "of the 155 still flagged": int((g["f"] & g["flag"]).sum()),
                      "not flagged in the file, flagged now": int((g["f"] & ~g["flag"]).sum()), "flags on the board": int(g["f"].sum())})  # fmt: skip
    K.save(pl.DataFrame(steps), "flag_steps")
    with pl.Config(tbl_cols=6, tbl_width_chars=160, fmt_str_lengths=40):
        print(pl.DataFrame(steps))
    v3 = pl.read_csv(X.FOLDER / "board_2024_v3.csv", infer_schema_length=None)
    print("board_2024_v3.csv flags:", int(v3["flag"].sum()))


if __name__ == "__main__":
    main()
