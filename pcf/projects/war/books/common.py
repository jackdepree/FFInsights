# ruff: noqa: E501
"""Shared loading and the credit ledger for the books (RULES.md). A scratch copy: it imports the
experts' code and reads saved runs, and writes nothing under `src/` or the data folder.

A *credit* row is (season, game_id, play_id, pid, grp, role, w): this man is paid `w` of this play.
`Rules` says which convention the ledger follows; the defaults are what the code does today."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.voe import values as V
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
CACHE = Path(tempfile.gettempdir()) / "pcf_books"
YEARS = (2021, 2022, 2023, 2024)
WAR_RUN = "2793e2786d7645f1a76142f18ca3629c"  # version 7 (registry, war.history_runs)
VOE_RUN = "dbad2fdd4a5d4363808b90ba7ce8955f"  # job values 3 (registry, voe.history_runs)
TOUCH = ("QB", "RB", "WR", "TE")
KEY = ["game_id", "play_id"]


def saved(project: str, run: str, table: str) -> pl.DataFrame:
    return pl.read_parquet(get_config().zone("outputs") / project / run / f"{table}.parquet")


def war_history() -> pl.DataFrame:
    return saved("war", WAR_RUN, "history")


def voe_history() -> pl.DataFrame:
    return saved("voe", VOE_RUN, "history")


def save(df: pl.DataFrame, name: str) -> None:
    OUT.mkdir(exist_ok=True)
    df.write_csv(OUT / f"{name}.csv", float_precision=4)


@dataclass
class World:
    """What both experts read. `plays`: WAR's plays (with the on-field flag); `m`: WAR's meta
    (player-season-side: plays on the field, position group, team); `voe`: VOE's play table with
    its outcome; `von`: VOE's on-field map."""

    f: D.Frames
    on: pl.DataFrame
    m: pl.DataFrame
    plays: pl.DataFrame
    voe: pl.DataFrame
    von: pl.DataFrame


def load() -> World:
    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    listed = on.select(KEY).unique().with_columns(on_field=pl.lit(True))
    plays = f.plays.with_columns(c("play_id").cast(pl.Int64)).join(
        listed.with_columns(c("play_id").cast(pl.Int64)), on=KEY, how="left"
    )
    plays = plays.with_columns(c("on_field").fill_null(False))
    interim = get_config().zone("interim") / "voe"
    voe = pl.read_parquet(interim / "outcomes.parquet")  # the cache voe.run reads (run.py:main)
    von = pl.read_parquet(interim / "on_field.parquet")
    return World(f, on, m, plays, voe, von)


def raw_plays() -> pl.DataFrame:
    """Every regular-season offensive snap 2021-2024 as the play-by-play names it, with no filter
    either expert applies."""
    cols = ["game_id", "play_id", "season", "season_type", "week", "posteam", "defteam", "play_type", "epa",
            "two_point_attempt", "qb_kneel", "qb_spike", "qb_scramble", "qb_dropback", "sack", "interception",
            "complete_pass", "fumble", "aborted_play", "penalty", "special_teams_play", "passer_player_id",
            "receiver_player_id", "rusher_player_id"]  # fmt: skip
    out = []
    for s in YEARS:
        v = Gateway(TableSource(seasons=[s])).view(END_OF_TIME, "retrospective", {"play": ("pbp",)})
        out.append(v.table("play", seasons=[s]).select(cols).filter(c("season_type") == "REG"))
    x = pl.concat(out, how="vertical_relaxed").with_columns(
        c("play_id").cast(pl.Int64), c("season").cast(pl.Int32)
    )
    return x


def groups(m: pl.DataFrame) -> pl.DataFrame:
    return m.filter(c("side") == "o").select("pid", "season", "grp")


def play_types(raw: pl.DataFrame, m: pl.DataFrame) -> pl.DataFrame:
    """One type per play, the first that fits (RULES.md). Special teams and clock rows dropped."""
    g = groups(m)
    x = raw.join(
        g.rename({"pid": "receiver_player_id", "grp": "rgrp"}),
        on=["receiver_player_id", "season"],
        how="left",
    )
    x = x.join(
        g.rename({"pid": "rusher_player_id", "grp": "ugrp"}),
        on=["rusher_player_id", "season"],
        how="left",
    )
    keep = (
        c("play_type").is_in(["pass", "run", "qb_kneel", "qb_spike"])
        | ((c("play_type") == "no_play") & (c("penalty") == 1))
        | (c("two_point_attempt").fill_null(0) == 1)
    )
    x = x.filter(keep & c("posteam").is_not_null())
    on = lambda name: c(name).fill_null(0) == 1  # noqa: E731
    caught = (
        pl.when(on("complete_pass")).then(pl.lit("completion")).otherwise(pl.lit("incompletion"))
    )
    to = (
        pl.col("rgrp")
        .replace_strict(
            {"RB": "back", "WR": "receiver", "TE": "tight end"},
            default="other",
            return_dtype=pl.String,
        )
        .fill_null("other")
    )
    t = (
        pl.when(on("two_point_attempt"))
        .then(pl.lit("two-point try"))
        .when(c("play_type") == "no_play")
        .then(pl.lit("penalty, no play"))
        .when((c("play_type") == "qb_kneel") | on("qb_kneel"))
        .then(pl.lit("kneel"))
        .when((c("play_type") == "qb_spike") | on("qb_spike"))
        .then(pl.lit("spike"))
        .when(on("aborted_play"))
        .then(pl.lit("aborted snap"))
        .when(on("qb_scramble"))
        .then(pl.lit("scramble"))
        .when(on("sack"))
        .then(pl.lit("sack"))
        .when(on("interception"))
        .then(pl.lit("interception"))
        .when((c("play_type") == "pass") & c("receiver_player_id").is_null())
        .then(pl.lit("throwaway or no target"))
        .when(c("play_type") == "pass")
        .then(caught + pl.lit(" to ") + to)
        .when(c("ugrp") == "QB")
        .then(pl.lit("designed quarterback run"))
        .when(c("ugrp") == "RB")
        .then(pl.lit("back run"))
        .when(c("ugrp").is_in(["WR", "TE"]))
        .then(pl.lit("receiver run"))
        .otherwise(pl.lit("other run"))
    )
    return x.with_columns(type=t)


# ---------------------------------------------------------------- the offense's credit
@dataclass(frozen=True)
class Rules:
    """The conventions. `view`: "history" (history.parquet and war_forward), "board" (the board's
    war_season), "forecast" (the weekly ratings). The rest are mends (all off today)."""

    view: str = "history"
    one_target: bool = False  # passer and receiver sum to 1 on every target
    qb_share: float | None = (
        None  # a quarterback's own run; None: the view's own (history 0, board 0.5)
    )
    others_run: bool = False  # a run by a non-back, non-quarterback goes to him
    passer: float = 0.5  # the passer's part of a targeted pass when it is shared
    drop_aborted: bool = False


def war_credit(plays: pl.DataFrame, m: pl.DataFrame, r: Rules) -> pl.DataFrame:
    """WAR's offense credit under `r`, on the plays with an on-field list (the only ones it rates)."""
    g = groups(m)
    p = plays.filter(c("on_field"))
    if r.drop_aborted:
        p = p.filter(c("aborted_play").fill_null(0) == 0)
    db = c("qb_dropback").fill_null(0) == 1
    keys = ["season", *KEY, "epa"]

    def who(frame, col, groups_):
        x = frame.select(*keys, pid=col).drop_nulls("pid").join(g, on=["pid", "season"])
        return x.filter(c("grp").is_in(list(groups_)))

    split = r.view == "board" or r.one_target
    rg = g.rename({"pid": "receiver_player_id", "grp": "rgrp"})
    d = p.filter(db).join(rg, on=["receiver_player_id", "season"], how="left")
    to_back = c("rgrp") == "RB"
    targeted = c("receiver_player_id").is_not_null()
    if r.view == "forecast" and not r.one_target:
        pw = pl.lit(1.0)
    else:
        shared = pl.when(to_back.fill_null(False)).then(
            0.5
        )  # decision 0140: every view but the forecast
        if split:
            shared = shared.when(targeted).then(r.passer)
        pw = shared.otherwise(1.0)
    qb = (
        who(d.with_columns(w=pw).with_columns(epa=c("epa")), "passer_player_id", ["QB"])
        if False
        else (
            d.with_columns(w=pw)
            .select(*keys, "w", pid="passer_player_id")
            .drop_nulls("pid")
            .join(g, on=["pid", "season"])
            .filter(c("grp") == "QB")
        )
    )
    qb = qb.with_columns(role=pl.lit("passer"))
    rec = who(d, "receiver_player_id", ["WR", "TE"]).with_columns(
        w=pl.lit(1 - r.passer if split else 1.0), role=pl.lit("receiver")
    )
    parts = [qb, rec]
    if not (r.view == "forecast" and not r.one_target):
        back = who(d, "receiver_player_id", ["RB"]).with_columns(
            w=pl.lit(0.5), role=pl.lit("receiver")
        )
        parts.append(back)
    runs = who(p.filter(~db), "rusher_player_id", ["RB"]).with_columns(
        w=pl.lit(1.0), role=pl.lit("runner")
    )
    parts.append(runs)
    share = r.qb_share if r.qb_share is not None else (0.5 if r.view == "board" else 0.0)
    if share > 0:
        x = p.filter(c("passer_player_id").is_null() & (c("aborted_play").fill_null(0) == 0))
        parts.append(
            who(x, "rusher_player_id", ["QB"]).with_columns(
                w=pl.lit(float(share)), role=pl.lit("qb run")
            )
        )
    if r.others_run:
        x = p.filter(c("passer_player_id").is_null() & (c("aborted_play").fill_null(0) == 0))
        x = x.select(*keys, pid="rusher_player_id").drop_nulls("pid").join(g, on=["pid", "season"])
        parts.append(
            x.filter(~c("grp").is_in(["QB", "RB"])).with_columns(
                w=pl.lit(1.0), role=pl.lit("other run")
            )
        )
    cols = ["season", *KEY, "pid", "grp", "role", "w", "epa"]
    return pl.concat([x.select(cols) for x in parts], how="vertical_relaxed")


def voe_credit(
    voe: pl.DataFrame,
    one_target: bool = False,
    passer: float = 0.5,
    qb_share: float = 1.0,
    m: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """VOE's offense credit (values.py job_tables, near=False): the passer's job, the targeted
    man's job and the runner's job, each whole. `qb_share` (a mend) needs `m` to know who is a
    quarterback."""
    keys = ["season", *KEY]
    pa, ru = voe.filter(c("pass") == 1), voe.filter(c("pass") == 0)
    tg = c("receiver_player_id").is_not_null()
    qb = pa.select(
        *keys,
        pid="passer_player_id",
        w=pl.when(tg & pl.lit(one_target)).then(passer).otherwise(1.0),
        role=pl.lit("qb"),
    )
    rec = pa.select(
        *keys,
        pid="receiver_player_id",
        w=pl.lit(1 - passer if one_target else 1.0),
        role=pl.lit("receiver"),
    )
    run = ru.select(
        *keys,
        pid="rusher_player_id",
        w=pl.lit(1.0),
        role=pl.lit("back"),
        db=c("qb_dropback") if "qb_dropback" in ru.columns else pl.lit(None),
    )
    run = run.drop("db")
    if qb_share != 1.0:
        qbs = groups(m).filter(c("grp") == "QB").select("pid", "season", q=pl.lit(True))
        run = (
            run.join(qbs, on=["pid", "season"], how="left")
            .with_columns(w=pl.when(c("q")).then(qb_share).otherwise(1.0))
            .drop("q")
        )
    return (
        pl.concat([qb, rec, run], how="vertical_relaxed")
        .drop_nulls("pid")
        .with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))
    )


def voe_events(voe: pl.DataFrame) -> pl.DataFrame:
    """VOE's defense credit: one row per (play, man, job, named event). Values.py: every rush and
    coverage name on any play, tackles for loss on run plays only."""
    from pcf.experts.voe import data as VD

    keys = ["season", *KEY, "play_type"]
    parts = []
    for job, ids, ws in (
        ("rush", VD.RUSH_IDS, VD.RUSH_W),
        ("cover", VD.COVER_IDS, [1.0] * 3),
        ("run_d", VD.RUND_IDS, [1.0] * 2),
    ):
        p = voe.filter(c("play_type") == "run") if job == "run_d" else voe
        for k, w in zip(ids, ws, strict=True):
            parts.append(
                p.select(
                    *keys, pid=k, job=pl.lit(job), event=pl.lit(k), w=pl.lit(float(w))
                ).drop_nulls("pid")
            )
    return pl.concat(parts).with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))


# ---------------------------------------------------------------- values from a ledger
def touch_values(cr: pl.DataFrame, per_share: bool = True, floor: int = R.FLOOR) -> pl.DataFrame:
    """(pid, season, grp, k, kw, paid, repl, points): points over replacement from a credit ledger.
    `per_share`: replacement charged per share of a touch (ratings.touch); else per whole touch
    (split.py)."""
    x = cr.group_by("pid", "season", "grp").agg(
        k=pl.len(), kw=c("w").sum(), paid=(c("epa") * c("w")).sum()
    )
    base = c("kw") if per_share else c("k")
    x = x.with_columns(e=c("paid") / base)
    q = x.filter(c("k") >= floor).group_by("season", "grp").agg(repl=c("e").quantile(R.REPL_Q))
    x = x.join(q, on=["season", "grp"])
    return x.with_columns(points=(c("e") - c("repl")) * base).select(
        "pid", "season", "grp", "k", "kw", "paid", "repl", "points"
    )


def voe_job_values(
    w: World,
    one_target: bool = False,
    passer: float = 0.5,
    qb_share: float = 1.0,
    once_a_sack: bool = False,
    price: str = "sresid",
    one_season: bool = False,
    no_shrink: bool = False,
) -> pl.DataFrame:
    """(pid, season, job, chances, total): VOE's player values rebuilt from the ledger, `total` in
    its points (value x chances). Defaults rebuild the shipped run."""
    p = w.voe
    cr = voe_credit(p, one_target, passer, qb_share, w.m)
    price_of = p.select("season", c("play_id").cast(pl.Int64), "game_id", y=c(price)).with_columns(
        c("season").cast(pl.Int32)
    )
    cr = cr.join(price_of, on=["season", *KEY])
    off = cr.group_by("pid", "season", job="role").agg(x=(c("y") * c("w")).sum(), n=c("w").sum())
    # defense: events over the position group's rate a snap (values.rate_xn)
    on = V.on_with_plays(p, w.von)
    info = V.player_info(on)
    ev = voe_events(p)
    if once_a_sack:
        ev = ev.group_by("season", *KEY, "play_type", "pid", "job").agg(w=c("w").max())
    cr_d = {
        j: ev.filter(c("job") == j).group_by(gsis_id="pid", season="season").agg(cr=c("w").sum())
        for j in ("rush", "cover", "run_d")
    }
    cr_d = {j: t.with_columns(c("season").cast(p["season"].dtype)) for j, t in cr_d.items()}
    pts = V.points_per_unit(p)
    out = []
    for j, kind in (("rush", "pass"), ("cover", "pass"), ("run_d", "run")):
        t = V.rate_xn(on, info, cr_d[j], kind, True).rename({"gsis_id": "pid"})
        out.append(
            t.with_columns(job=pl.lit(j)).select("pid", c("season").cast(pl.Int32), "job", "x", "n")
        )
    t = pl.concat([off.select("pid", "season", "job", "x", "n"), *out], how="vertical_relaxed")
    if not one_season:  # offense's jobs pool three seasons (ladder.OFF_CFG)
        o = t.filter(c("job").is_in(["qb", "back", "receiver"]))
        o = pl.concat(
            [
                o.with_columns(season=c("season") + b, x=c("x") * wt, n=c("n") * wt)
                for b, wt in V.W3.items()
            ]
        )
        o = o.group_by("pid", "season", "job").agg(c("x").sum(), c("n").sum())
        t = pl.concat(
            [o.select(t.columns), t.filter(~c("job").is_in(["qb", "back", "receiver"]))],
            how="vertical_relaxed",
        )
    k = c("job").replace_strict(
        {j: 0.0 if no_shrink else v for j, v in V.K.items()}, return_dtype=pl.Float64
    )
    t = t.with_columns(v=c("x") / (c("n") + k))
    sign = pl.concat(
        [pts[j].with_columns(job=pl.lit(j)) for j in ("rush", "cover", "run_d")]
    ).with_columns(c("season").cast(pl.Int32))
    t = t.join(sign, on=["season", "job"], how="left")
    points = pl.when(c("pts").is_null()).then(c("v")).otherwise(-c("pts") * c("v"))
    return t.filter(c("season") <= 2024).select(
        "pid", "season", "job", chances="n", total=points * c("n")
    )
