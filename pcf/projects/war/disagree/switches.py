# ruff: noqa: E501
"""I1594: WAR's season value a play and VOE's, rebuilt with each design difference as a switch
(RULES.md, section 3). All switches off is WAR, all on is VOE. Scratch only: no expert code changes.

    python projects/war/disagree/switches.py <out_dir>

Writes `ratings.parquet` (one row per player-season 2017-2024 with 200+ plays; columns c000..c127,
the 7-switch mask, plus voe_board for the board's own VOE column) and `check.txt`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.data.gateway import Gateway
from pcf.experts.voe import values as V
from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R
from pcf.experts.war import split as SP

c = pl.col
WAR_RUN = "2793e2786d7645f1a76142f18ca3629c"
SEASONS = tuple(range(2017, 2025))
OFF_SW = ("situation", "luck", "seasons", "shrink", "pass", "runs", "baseline")
DEF_SW = ("hits", "situation", "luck", "seasons", "teammates", "events", "shrink")
PRICE = {(0, 0): "epa", (1, 0): "resid", (0, 1): "smoothed", (1, 1): "sresid"}
KEY = ["pid", "season", "side"]


def names_all() -> pl.DataFrame:
    """Every player's name: `war.run.names_of` reads the 2024 roster only."""
    v = Gateway().view(D.END_OF_TIME, "retrospective", {"player_game": ("roster",)})
    x = v.table("player_game", seasons=list(D.SEASONS)).select(pid="gsis_id", season="season", name="full_name")
    return x.drop_nulls().sort("season").group_by("pid").agg(c("name").last())


def cols(mask: int, names) -> dict[str, int]:
    return {n: (mask >> i) & 1 for i, n in enumerate(names)}


def outcomes() -> pl.DataFrame:
    path = get_config().zone("interim") / "voe" / "outcomes.parquet"
    keep = ["game_id", "play_id", "season", "pass", "epa", "resid", "smoothed", "sresid",
            "passer_player_id", "receiver_player_id", "rusher_player_id"]  # fmt: skip
    return pl.read_parquet(path, columns=keep).filter(c("season").is_between(2016, 2024))


# ---------------------------------------------------------------- offense
def credit_rows(o: pl.DataFrame, m: pl.DataFrame, field_plays: pl.DataFrame) -> pl.DataFrame:
    """One row per (play, credited player, job): the four prices, WAR's share and VOE's (1)."""
    g = m.filter(c("side") == "o").select("pid", "season", "grp")
    field = field_plays.select("game_id", c("play_id").cast(pl.Int64), "aborted_play", "qb_dropback", field=pl.lit(True))
    o = o.join(field, on=["game_id", "play_id"], how="left")
    keep = ["game_id", "play_id", "season", "epa", "resid", "smoothed", "sresid", "field", "aborted_play", "passer_player_id"]
    to_back = o.join(g.filter(c("grp") == "RB"), left_on=["receiver_player_id", "season"], right_on=["pid", "season"], how="semi")
    to_back = to_back.select("game_id", "play_id", to_back=pl.lit(True))
    o = o.join(to_back, on=["game_id", "play_id"], how="left")
    parts = []
    for job, who, mask in (
        ("qb", "passer_player_id", c("pass") == 1),
        ("receiver", "receiver_player_id", c("pass") == 1),
        ("back", "rusher_player_id", c("pass") == 0),
    ):
        x = o.filter(mask & c(who).is_not_null()).select(*keep, "to_back", "receiver_player_id", pid=who)
        parts.append(x.with_columns(job=pl.lit(job)))
    x = pl.concat(parts).join(g, on=["pid", "season"], how="left")
    share = (
        pl.when((c("job") == "qb") & (c("grp") == "QB")).then(
            pl.when(c("receiver_player_id").is_null()).then(1.0)
            .when(c("to_back").fill_null(False)).then(1 - R.BACK_TARGET_SHARE)
            .otherwise(0.5))
        .when((c("job") == "receiver") & (c("grp") == "RB")).then(R.BACK_TARGET_SHARE)
        .when((c("job") == "receiver") & c("grp").is_in(["WR", "TE"])).then(0.5)
        .when((c("job") == "back") & (c("grp") == "RB")).then(1.0)
        .when((c("job") == "back") & (c("grp") == "QB") & c("passer_player_id").is_null()
              & (c("aborted_play").fill_null(0) == 0)).then(0.5)
        .otherwise(0.0)
    )  # fmt: skip
    return x.with_columns(share=share, field=c("field").fill_null(False)).select(
        "pid", "season", "job", "grp", "field", "share", "epa", "resid", "smoothed", "sresid")


def offense(rows: pl.DataFrame, m: pl.DataFrame, players: pl.DataFrame) -> pl.DataFrame:
    """(pid, season, side, c000..c127): value a play on the field under each mask."""
    mm = m.filter((c("side") == "o") & c("grp").is_in(list(R.TOUCH))).select("pid", "season", "grp", "n")
    out = players
    agg_cache: dict = {}
    for passes in (0, 1):
        for runs in (0, 1):
            # which switch governs this row's share
            governed = pl.when(c("job") == "back").then(pl.lit(bool(runs))).when((c("job") == "qb") & (c("grp").fill_null("") != "QB")).then(pl.lit(bool(runs))).otherwise(pl.lit(bool(passes)))
            x = rows.with_columns(w=pl.when(governed).then(1.0).otherwise(c("share")))
            # VOE counts every play; WAR only plays with an on-field list
            x = x.filter(c("w") > 0)
            for vis in ("field", "all"):
                y = x.filter(c("field")) if vis == "field" else x
                agg_cache[(passes, runs, vis)] = y.group_by("pid", "season", "job").agg(
                    n=pl.len().cast(pl.Float64), sw=c("w").sum(),
                    **{p: (c(p) * c("w")).sum() for p in PRICE.values()})  # fmt: skip
    for mask in range(128):
        s = cols(mask, OFF_SW)
        price = PRICE[(s["situation"], s["luck"])]
        # plays without an on-field list count only once every WAR->VOE difference in coverage is on
        t = agg_cache[(s["pass"], s["runs"], "all" if s["runs"] else "field")]
        now = t.select("pid", "season", "job", nn="n", sw="sw")
        x = t.select("pid", "season", "job", x=price, n="n")
        if s["seasons"]:
            x = pl.concat([x.with_columns(season=c("season") + b, x=c("x") * w, n=c("n") * w) for b, w in V.W3.items()])
            x = x.group_by("pid", "season", "job").agg(c("x").sum(), c("n").sum())
        k = c("job").replace_strict({j: V.K[j] for j in D.JOBS_O}, return_dtype=pl.Float64) if s["shrink"] else pl.lit(0.0)
        x = x.join(now, on=["pid", "season", "job"]).with_columns(tot=c("x") / (c("n") + k) * c("nn"))
        x = x.group_by("pid", "season").agg(tot=c("tot").sum(), nn=c("nn").sum(), sw=c("sw").sum())
        x = x.join(mm, on=["pid", "season"])
        x = x.with_columns(count=pl.when(c("grp") == "RB").then(c("sw")).otherwise(c("nn")))
        repl = x.filter(c("nn") >= R.FLOOR).with_columns(e=c("tot") / c("count")).group_by("season", "grp").agg(repl=c("e").quantile(R.REPL_Q))
        x = x.join(repl, on=["season", "grp"], how="left")
        base = pl.lit(0.0) if s["baseline"] else c("repl") * c("count")
        x = x.select("pid", "season", ((c("tot") - base) / c("n")).alias(f"c{mask:03d}"))
        out = out.join(x, on=["pid", "season"], how="left")
    return out


# ---------------------------------------------------------------- defense
def team_average(plays: pl.DataFrame, on: pl.DataFrame, m: pl.DataFrame, price: str, pooled_groups) -> pl.DataFrame:
    """The teammates switch: a defender's own on-field average, shrunk n / (n + lam), signed."""
    out = []
    first = D.FIRST
    base = on.filter(c("side") == "d").select("pid", "season", "game_id", "play_id")
    for groups, pooled in pooled_groups:
        for s in SEASONS:
            yrs = [t for t in range(s - pooled + 1, s + 1) if t >= first]
            p = plays.filter(c("season").is_in(yrs) & c(price).is_not_null())
            mean = p[price].mean()
            x = base.filter(c("season").is_in(yrs)).join(p.select("game_id", "play_id", price), on=["game_id", "play_id"])
            x = x.group_by("pid").agg(tot=(c(price) - mean).sum(), n=pl.len())
            x = x.with_columns(rate=-c("tot") / (c("n") + R.LAM), season=pl.lit(s, pl.Int32))
            x = x.join(m.filter((c("side") == "d") & c("grp").is_in(list(groups))), on=["pid", "season"], suffix="_m")
            out.append(x.select("pid", "season", "rate"))
    return pl.concat(out)


def defense(f: D.Frames, plays: pl.DataFrame, on: pl.DataFrame, m: pl.DataFrame, players: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    mults = pl.read_parquet(get_config().zone("outputs") / "war" / WAR_RUN / "multipliers.parquet")
    mh = mults.filter(c("term") == "hits").select(season=c("through").cast(pl.Int32), mh="m")
    H = R.hits(f.plays, on, D.SEASONS)
    md = m.filter((c("side") == "d") & c("grp").is_in(["DL", "LB", "DB"]))
    x = md.join(H.select(*KEY, rate="x"), on=KEY)
    x = B.replacement(x.filter(c("grp").is_in(list(R.RUSHERS))))
    hit = x.select("pid", "season", over=c("rate") - c("repl")).join(mh, on="season").select("pid", "season", hit=c("over") * c("mh"))

    fits = {}
    for price in PRICE.values():
        for pooled_lbdb in (3, 1):
            a = R.season_fits(plays, on, m, SEASONS, ["DL"], 1, y=price) if pooled_lbdb == 3 else fits[(price, 3, 0)].filter(c("grp") == "DL").select(*KEY, "rate")
            b = R.season_fits(plays, on, m, SEASONS, ["LB", "DB"], pooled_lbdb, y=price)
            t = pl.concat([a, b]).join(md.select(*KEY, "grp", "n"), on=KEY)
            t = B.replacement(t)
            fits[(price, pooled_lbdb, 0)] = t
            av = team_average(plays, on, m, price, ((["DL"], 1), (["LB", "DB"], pooled_lbdb)))
            fits[(price, pooled_lbdb, 1)] = B.replacement(md.select(*KEY, "grp", "n").join(av, on=["pid", "season"]))
            print("fit", price, pooled_lbdb, flush=True)

    ev = f.voe.filter(c("job").is_in(["rush", "cover", "run_d"])).rename({"gsis_id": "pid"}).with_columns(c("season").cast(pl.Int32))
    k = c("job").replace_strict({j: V.K[j] for j in ("rush", "cover", "run_d")}, return_dtype=pl.Float64)
    ev = ev.with_columns(sh=c("points") * c("chances"), raw=c("points") * (c("chances") + k))
    ev = ev.group_by("pid", "season").agg(sh=c("sh").sum(), raw=c("raw").sum())

    out = players
    for mask in range(128):
        s = cols(mask, DEF_SW)
        t = md.select("pid", "season", "n")
        if s["events"]:
            t = t.join(ev, on=["pid", "season"], how="left").with_columns(
                v=(c("sh" if s["shrink"] else "raw")).fill_null(0) / c("n"))  # fmt: skip
        else:
            fit = fits[(PRICE[(s["situation"], s["luck"])], 1 if s["seasons"] else 3, s["teammates"])]
            t = t.join(fit.select("pid", "season", v=c("rate") - c("repl")), on=["pid", "season"])
        if not s["hits"]:
            t = t.join(hit, on=["pid", "season"], how="left").with_columns(v=c("v") + c("hit").fill_null(0))
        out = out.join(t.select("pid", "season", c("v").alias(f"c{mask:03d}")), on=["pid", "season"], how="left")
    return out, hit


def main(folder: Path) -> None:
    seal()
    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    o = outcomes()
    lines = []

    field_plays = R.with_field(f.plays, on)
    plays = field_plays.with_columns(c("play_id").cast(pl.Int64)).join(
        o.select("game_id", "play_id", "resid", "smoothed", "sresid"), on=["game_id", "play_id"], how="left")
    lines.append(f"plays {f.plays.height}, with an on-field list {field_plays.height}, missing a price {plays['sresid'].null_count()}")

    big = m.filter(c("season").is_in(list(SEASONS)) & (c("n") >= 200))
    po = big.filter((c("side") == "o") & c("grp").is_in(list(R.TOUCH))).select("pid", "season", "side", "grp", "team", "n")
    pd = big.filter((c("side") == "d") & c("grp").is_in(["DL", "LB", "DB"])).select("pid", "season", "side", "grp", "team", "n")

    rows = credit_rows(o, m, f.plays.with_columns(c("play_id").cast(pl.Int64)).join(
        field_plays.select("game_id", c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="semi"))
    off = offense(rows, m, po)
    dfn, _ = defense(f, plays, on, m, pd)
    both = pl.concat([off, dfn], how="vertical_relaxed")

    # the board's own VOE column: pooled chances a play on the field
    vb = R.voe(f.voe, m, raw=True).select(*KEY, voe_board="v")
    both = both.join(vb, on=KEY, how="left")

    # ---- reproduction: all off = WAR, all on = VOE
    hist = pl.read_parquet(get_config().zone("outputs") / "war" / WAR_RUN / "history.parquet",
                           columns=["gsis_id", "season", "side", "season_points", "plays"]).rename({"gsis_id": "pid"})  # fmt: skip
    split = SP.split_rates(field_plays, m, 0.5, 0.5).select(*KEY, "rate_split")
    w = both.join(hist, on=KEY, how="left").join(split, on=KEY, how="left")
    w = w.with_columns(saved=pl.when(c("grp").is_in(list(SP.SPLIT_GROUPS))).then(pl.coalesce("rate_split", c("season_points") / c("plays"))).otherwise(c("season_points") / c("plays")))
    ours = w.filter(c("c000").is_not_null() & c("saved").is_not_null())
    for g, q in ours.group_by("grp", maintain_order=True):
        d = (q["c000"] - q["saved"]).abs()
        lines.append(f"WAR {g[0]}: n {q.height}, largest gap {d.max():.2e}, share within 1e-6 {(d < 1e-6).mean():.3f}, r {np.corrcoef(q['c000'], q['saved'])[0, 1]:.5f}")
    lines.append(f"no WAR value in scratch {both['c000'].null_count()}, none saved {w['saved'].null_count()}")

    pub = f.voe.rename({"gsis_id": "pid"}).with_columns(
        c("season").cast(pl.Int32), side=pl.when(c("job").is_in(list(D.JOBS_O))).then(pl.lit("o")).otherwise(pl.lit("d")))
    # this season's chances: offense from the plays; defense jobs are one season, so as published
    mine = rows.group_by("pid", "season", "job").agg(nn=pl.len())
    pub = pub.join(mine, on=["pid", "season", "job"], how="left").with_columns(
        nn=pl.when(c("side") == "o").then(c("nn").fill_null(0)).otherwise(c("chances")))
    pub = pub.group_by(KEY).agg(tot=(c("points") * c("nn")).sum())
    v = both.join(pub, on=KEY, how="left").with_columns(saved=c("tot").fill_null(0) / c("n"))
    for g, q in v.filter(c("c127").is_not_null()).group_by("grp", maintain_order=True):
        d = (q["c127"] - q["saved"]).abs()
        lines.append(f"VOE {g[0]}: n {q.height}, largest gap {d.max():.2e}, share within 1e-6 {(d < 1e-6).mean():.3f}, r {np.corrcoef(q['c127'], q['saved'])[0, 1]:.5f}")

    board = pl.read_csv(Path(__file__).resolve().parents[1] / "build" / "board_2024_v4.csv")
    from pcf.experts.war import run as X

    b24 = both.filter((c("season") == 2024)).join(X.names_of(), on="pid").join(board.select("name", "grp", "team", "war_season"), on=["name", "grp", "team"])
    ppw = B.points_per_win(f.games, 2024)
    d = (b24["c000"] * b24["n"] / ppw - b24["war_season"]).abs()
    lines.append(f"2024 board: n {b24.height}, largest gap in wins {d.max():.4f}, share within 0.0015 {(d <= 0.0015).mean():.3f}, points a win {ppw:.2f}")

    both = both.join(names_all(), on="pid", how="left")
    both.write_parquet(folder / "ratings.parquet")
    lines.append(f"rows {both.height}")
    (folder / "check.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
