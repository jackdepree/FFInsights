# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""The 30 reopened items (RULES.md, part A), each rebuilt from the tables `tables.py` writes.
Each builder returns (kind, rows, spec). Rows carry `season` and `cl` (the resampled cluster)."""

from functools import cache
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
D = Path(__file__).resolve().parents[2] / "data" / "more-data"
ALL = list(range(1999, 2025))
TGT = [s for s in ALL if not 2003 <= s <= 2008]  # targets on incompletions are blank in 2003-2008
OFF = ["QB", "RB", "WR", "TE"]
DEF = ["DL", "LB", "DB"]


@cache
def load(name: str) -> pl.DataFrame:
    return pl.read_parquet(D / f"{name}.parquet")


@cache
def roster() -> pl.DataFrame:
    """2002-2015 rosters use detailed positions and some other team codes."""
    groups = {"DE": "DL", "DT": "DL", "NT": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "CB": "DB",
              "S": "DB", "FS": "DB", "SS": "DB", "SAF": "DB", "T": "OL", "G": "OL", "C": "OL", "OT": "OL",
              "OG": "OL", "FB": "RB", "HB": "RB"}  # fmt: skip
    teams = {"ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU", "SL": "LA"}
    r = load("roster").unique(["season", "pid"], keep="first", maintain_order=True)
    return r.with_columns(c("position").replace(groups), c("team").replace(teams))


def pos() -> pl.DataFrame:
    return roster().select("season", "pid", pos="position")


@cache
def pg() -> pl.DataFrame:
    return load("pg").join(pos(), on=["season", "pid"], how="left")


@cache
def ps() -> pl.DataFrame:
    """Player-season totals. `team` is where he played most games."""
    d = pg()
    num = [k for k, t in d.schema.items() if t == pl.Float64]
    return d.group_by("season", "pid").agg(
        *[c(k).sum() for k in num],
        g=pl.len(),
        team=c("team").mode().sort().first(),
        pos=c("pos").first(),
    )


def nxt(d: pl.DataFrame, keys: list[str], cols: list[str]) -> pl.DataFrame:
    """Join each row to the same keys one season later (columns suffixed _n)."""
    later = d.select(
        *keys, (c("season") - 1).alias("season"), *[c(k).alias(f"{k}_n") for k in cols]
    )
    return d.join(later, on=[*keys, "season"], how="inner")


@cache
def sched() -> pl.DataFrame:
    """Team-game facts from the schedule, one row per team."""
    s = load("sched")
    out = []
    for me, them, sign in (("home", "away", 1), ("away", "home", -1)):
        out.append(
            s.select(
                "season",
                "week",
                "game_id",
                "total_line",
                team=f"{me}_team",
                opp=f"{them}_team",
                home=pl.lit(sign == 1),
                pts=c(f"{me}_score"),
                opp_pts=c(f"{them}_score"),
                coach=c(f"{me}_coach"),
                qb=c(f"{me}_qb_id"),
                rest=c(f"{me}_rest"),
                div=c("div_game"),
                spread=c("spread_line") * sign,
            )
        )
    return pl.concat(out).with_columns(margin=c("pts") - c("opp_pts"))


@cache
def team_season() -> pl.DataFrame:
    """Main coach and QB (most starts), and the week-one QB."""
    return (
        sched()
        .sort("week")
        .group_by("season", "team")
        .agg(
            coach=c("coach").mode().sort().first(),
            mainqb=c("qb").mode().sort().first(),
            qb1=c("qb").first(),
        )
    )


@cache
def tg() -> pl.DataFrame:
    return (
        load("tg")
        .join(
            sched().select(
                "game_id", "team", "home", "margin", "pts", "coach", "qb", "spread", "total_line"
            ),
            on=["game_id", "team"],
            how="left",
        )
        .sort("team", "season", "week")
    )


def trail(col: str, by: list[str], n: int = 8, need: int = 4) -> pl.Expr:
    """Mean of the previous n rows, this row excluded (sort first)."""
    return c(col).shift(1).rolling_mean(n, min_samples=need).over(by)


def dummies(d: pl.DataFrame, col: str, values: list[str]) -> tuple[pl.DataFrame, list[str]]:
    names = [f"is_{v}" for v in values]
    return d.with_columns(
        [(c(col) == v).cast(pl.Float64).alias(n) for v, n in zip(values, names)]
    ), names


def gain(d, base, alt, seasons=ALL, offset=None, replace=False):
    cols = list(dict.fromkeys([*base, *alt, "y", *([offset] if offset else [])]))
    d = d.filter(c("season").is_in(seasons)).drop_nulls(cols)
    d = d.filter(pl.all_horizontal([c(k).cast(pl.Float64).is_finite() for k in cols])).sort(
        "season", "cl"
    )
    return "gain", d, dict(base=base, alt=alt, offset=offset, replace=replace)


def coef(d, x, controls, seasons=ALL, perm=None, two=False, sign=1, keep=None):
    """y on the product of the columns in `x`, beside `controls`; season means removed."""
    cols = list(dict.fromkeys([*x, *controls, "y"]))
    d = d.filter(c("season").is_in(seasons)).drop_nulls(cols)
    d = d.filter(pl.all_horizontal([c(k).cast(pl.Float64).is_finite() for k in cols])).sort(
        "season", "cl"
    )
    return "coef", d, dict(x=x, controls=controls, perm=perm or x[-1], two=two, sign=sign)


def mean(d, seasons=ALL, two=False):
    return (
        "mean",
        d.filter(c("season").is_in(seasons))
        .drop_nulls("y")
        .filter(c("y").is_finite())
        .sort("season", "cl"),
        dict(two=two),
    )


# ---------------------------------------------------------------- player-season items


def F951():
    d = pg().filter(c("pos").is_in(["RB", "WR", "TE"]) & c("season").is_in(TGT))
    d = d.with_columns(
        opp=c("tgt") + c("car"),
        yds=c("recyd") + c("rushyd"),
        ep=c("recepa") + c("rushepa"),
        half=pl.when(c("week") <= 8).then(1).otherwise(2),
    ).filter(c("opp") > 0)
    h = d.group_by("season", "pid", "half").agg(
        g=pl.len(), opp=c("opp").sum(), yds=c("yds").sum(), ep=c("ep").sum()
    )
    a = h.filter((c("half") == 1) & (c("g") >= 4)).with_columns(
        use=c("opp") / c("g"), epo=c("ep") / c("opp"), ypo=c("yds") / c("opp")
    )
    b = h.filter(c("half") == 2).select("season", "pid", y=c("opp") / c("g"))
    last = (
        d.group_by("season", "pid")
        .agg(last=c("opp").sum() / pl.len())
        .with_columns(season=c("season") + 1)
    )
    out = a.join(b, on=["season", "pid"]).join(last, on=["season", "pid"], how="left")
    out = out.with_columns(
        nolast=c("last").is_null().cast(pl.Float64), last=c("last").fill_null(0), cl=c("pid")
    )
    return gain(out, ["use", "last", "nolast"], ["use", "last", "nolast", "epo", "ypo"], TGT)


def F1135():
    d = ps().filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("tgt") >= 30) & c("season").is_in(TGT))
    d = d.with_columns(
        with_int=c("recepa") / c("tgt"),
        no_int=(c("recepa") - c("tintepa")) / (c("tgt") - c("tint")),
    )
    d = nxt(d, ["pid"], ["with_int"]).with_columns(y=c("with_int_n"), cl=c("pid"))
    d, pos_ = dummies(d, "pos", ["WR", "TE", "RB"])
    return gain(d, [*pos_, "with_int"], [*pos_, "no_int"], TGT, replace=True)


def _xtd() -> pl.DataFrame:
    """Expected rushing TDs by yard line, from earlier seasons only."""
    cr = load("car").with_columns(
        b=pl.when(c("yl") <= 10)
        .then(c("yl"))
        .when(c("yl") <= 20)
        .then(15)
        .when(c("yl") <= 50)
        .then(35)
        .otherwise(75)
    )
    out = []
    for y in range(2000, 2025):
        rate = cr.filter(c("season") < y).group_by("b").agg(x=c("td").mean())
        out.append(cr.filter(c("season") == y).join(rate, on="b", how="left"))
    return pl.concat(out).group_by("season", "pid").agg(n=pl.len(), over=(c("td") - c("x")).sum())


def F64():
    d = _xtd().filter(c("n") >= 30).with_columns(rate=c("over") / c("n"))
    d = nxt(d, ["pid"], ["rate"]).with_columns(y=c("rate_n"), cl=c("pid"))
    return coef(d, ["rate"], [])


def F124():
    rates = {  # name: (numerator, denominator, floor, needs targets)
        "ypt": ("recyd", "tgt", 30, True),
        "catch": ("rec", "tgt", 30, True),
        "ypc": ("rushyd", "car", 50, False),
        "epa": ("passepa", "att", 150, False),
        "td": ("passtd", "att", 150, False),
        "int": ("ints", "att", 150, False),
        "sack": ("sacks", "att", 150, False),
        "scr": ("scr", "plays", 150, False),
    }
    base = ps().with_columns(plays=c("att") + c("scr"))
    parts = []
    for name, (num, den, floor, targets) in rates.items():
        d = base.filter(c(den) >= floor)
        if targets:
            d = d.filter(c("season").is_in(TGT))
        d = d.with_columns(r=c(num) / c(den))
        d = d.with_columns(
            z=(c("r") - c("r").mean().over("season")) / c("r").std().over("season")
        ).select("season", "pid", "z")
        prev = d.select("pid", (c("season") + 1).alias("season"), prev="z")
        d = nxt(d, ["pid"], ["z"]).join(prev, on=["pid", "season"])
        parts.append(d.with_columns(rate=pl.lit(name)))
    d = pl.concat(parts).with_columns(y=c("z_n"), cl=c("pid"), trend=c("z") - c("prev"))
    d, names = dummies(d, "rate", list(rates))
    d = d.with_columns(
        [(c(n) * c("z")).alias(f"z_{n}") for n in names]
        + [(c(n) * c("trend")).alias(f"t_{n}") for n in names]
    )
    b = [f"z_{n}" for n in names]
    return gain(d, b, [*b, *[f"t_{n}" for n in names]])


def F654():
    r = roster().select("season", "pid", "height", "weight")
    d = ps().filter(c("pos").is_in(["WR", "TE"]) & (c("rztgt") >= 10) & c("season").is_in(TGT))
    d = d.join(r, on=["season", "pid"]).with_columns(
        big=((c("height") >= 75) | (c("weight") >= 215)).cast(pl.Float64),
        r=c("rzrectd") / c("rztgt"),
    )
    d = nxt(d, ["pid"], ["r"]).with_columns(y=c("r_n"), cl=c("pid"))
    return coef(d, ["r", "big"], ["r", "big"], TGT, perm="big")


def F1139():
    q = ps().filter(c("att") >= 150)
    runs = ps().select(
        "season", "pid", run_epa="rushepa", runs="car"
    )  # scrambles and designed runs
    q = (
        q.select("season", "pid", "att", "passepa")
        .join(runs, on=["season", "pid"], how="left")
        .fill_null(0)
    )
    q = q.with_columns(
        pe=c("passepa") / c("att"),
        re=c("run_epa") / (c("att") + c("runs")),
        all=(c("passepa") + c("run_epa")) / (c("att") + c("runs")),
    )
    d = nxt(q, ["pid"], ["all"]).with_columns(y=c("all_n"), cl=c("pid"))
    return gain(d, ["pe"], ["pe", "re"])


def _qbg() -> pl.DataFrame:
    team = pg().group_by("game_id", "team").agg(team_car=c("car").sum())
    return (
        pg()
        .filter((c("pos") == "QB") & (c("att") >= 15))
        .join(team, on=["game_id", "team"])
        .sort("pid", "season", "week")
    )


def F933():
    d = _qbg().with_columns(f=trail("passyd", ["pid"], 8, 8))
    d = d.drop_nulls("f").with_columns(miss=(c("passyd") - c("f")).abs())
    d = d.with_columns(
        last4=c("miss").shift(1).rolling_mean(4, min_samples=4).over("pid"),
        career=(c("miss").cum_sum() - c("miss")).over("pid") / (pl.int_range(pl.len()).over("pid")),
    )
    d = d.with_columns(y=c("miss"), cl=c("pid")).filter(pl.int_range(pl.len()).over("pid") >= 8)
    return gain(d, ["last4"], ["last4", "career"])


def F953():
    d = _qbg().with_columns(share=c("car") / c("team_car").clip(1))
    d = d.with_columns(f=trail("rushyd", ["pid"]), sh=trail("share", ["pid"]))
    d = d.with_columns(y=c("rushyd"), cl=c("pid"))
    return gain(d, ["f"], ["f", "sh"])


def F989():
    t = (
        tg()
        .select("season", "week", "game_id", "team", "passyd", "qb")
        .sort("team", "season", "week")
    )
    rows = []
    for (season, team), g in t.group_by("season", "team", maintain_order=True):
        q, y = g["qb"].to_list(), g["passyd"].to_numpy()
        for i in range(4, len(q)):
            prior = q[:i]
            main = max(sorted(set(prior)), key=prior.count)
            if q[i] == main and q[i - 1] != main and prior.count(main) >= 3:
                base = y[max(0, i - 8) : i].mean()
                rows.append((season, team, y[i] / base - 1))
    return mean(pl.DataFrame(rows, schema=["season", "cl", "y"], orient="row"))


def F991():
    t = (
        tg()
        .with_columns(ypc=c("runyd") / c("runn"))
        .select("season", "week", "game_id", "team", "opp", "ypc")
    )
    allowed = (
        t.sort("opp", "season", "week")
        .with_columns(weak=trail("ypc", ["opp"]))
        .select("game_id", "team", "weak")
    )
    d = (
        pg()
        .filter(c("season").is_in(TGT))
        .group_by("season", "week", "game_id", "team")
        .agg(rb=(c("tgt") * (c("pos") == "RB")).sum(), all=c("tgt").sum())
    )
    d = d.with_columns(y=100 * c("rb") / c("all")).sort("team", "season", "week")
    d = (
        d.with_columns(own=trail("y", ["team"]))
        .join(allowed, on=["game_id", "team"])
        .drop_nulls(["weak", "own"])
    )
    d = d.with_columns(
        weak=(c("weak") - c("weak").mean().over("season")) / c("weak").std().over("season"),
        cl=c("team"),
    )
    return coef(d, ["weak"], ["own"], TGT, two=True)


def F1002():
    d = pg().filter(
        c("pos").is_in(["WR", "TE", "RB"]) & c("season").is_in(TGT) & ((c("tgt") + c("car")) > 0)
    )
    d = d.sort("pid", "season", "week")
    allowed = d.group_by("season", "week", "game_id", "team", "pos").agg(yds=c("recyd").sum())
    allowed = allowed.join(sched().select("game_id", "team", "opp"), on=["game_id", "team"]).sort(
        "opp", "pos", "season", "week"
    )
    allowed = allowed.with_columns(allow=trail("yds", ["opp", "pos"])).select(
        "game_id", "team", "pos", "allow"
    )
    ages = roster().select(
        "season", "pid", born=c("birth_date").str.slice(0, 4).cast(pl.Int32, strict=False)
    )
    d = d.with_columns(
        f=trail("recyd", ["pid"]),
        ft=trail("tgt", ["pid"]),
        new=(c("team") != c("team").shift(1).over("pid")).cast(pl.Float64),
    )
    s = sched().select(
        "game_id", "team", "rest", "div", "spread", implied=c("total_line") / 2 + c("spread") / 2
    )
    d = d.join(s, on=["game_id", "team"]).join(ages, on=["season", "pid"], how="left")
    d = d.join(allowed, on=["game_id", "team", "pos"], how="left")
    d = d.with_columns(
        age=c("season") - c("born"),
        y=c("recyd"),
        cl=c("pid"),
        rest=c("rest").cast(pl.Float64),
        div=c("div").cast(pl.Float64),
    )
    d, pos_ = dummies(d, "pos", ["WR", "TE", "RB"])
    base = [*pos_, "f", "ft"]
    return gain(d, base, [*base, "rest", "div", "age", "implied", "spread", "new", "allow"], TGT)


def F1262():
    # his receivers' yards a target with other passers that season
    live = _throws()
    pair = live.group_by("season", "qb", "rec").agg(n=pl.len(), yds=c("yds").sum())
    rec = live.group_by("season", "rec").agg(N=pl.len(), Y=c("yds").sum())
    league = live.group_by("season").agg(lg=c("yds").mean())
    pair = pair.join(rec, on=["season", "rec"]).join(league, on="season")
    pair = pair.with_columns(
        exp=pl.when(c("N") - c("n") >= 10)
        .then((c("Y") - c("yds")) / (c("N") - c("n")))
        .otherwise(c("lg"))
    )
    q = pair.group_by("season", "qb").agg(
        att=c("n").sum(), edge=(c("yds") - c("n") * c("exp")).sum() / c("n").sum()
    )
    q = q.filter(c("att") >= 150).rename({"qb": "pid"})
    home = ps().select("season", "pid", "team")
    q = q.join(home, on=["season", "pid"]).join(
        team_season().select("season", "team", "coach"), on=["season", "team"]
    )
    d = nxt(q, ["pid"], ["edge", "coach"]).with_columns(
        y=c("edge_n"), same=(c("coach") == c("coach_n")).cast(pl.Float64), cl=c("pid")
    )
    return coef(d, ["edge", "same"], ["edge", "same"], TGT, perm="same")


@cache
def _throws() -> pl.DataFrame:
    """One row per target: passer, receiver, yards. Read from the raw plays."""
    from tables import SEASONS, plays

    out = []
    for y in SEASONS:
        if y in TGT:
            p = plays(y).filter(
                c("down").is_not_null()
                & (c("pass_attempt") == 1)
                & (c("sack") == 0)
                & c("receiver_player_id").is_not_null()
                & c("passer_player_id").is_not_null()
            )
            out.append(
                p.select(
                    "season",
                    "game_id",
                    "posteam",
                    qb="passer_player_id",
                    rec="receiver_player_id",
                    yds=c("receiving_yards").fill_null(0),
                )
            )
    return pl.concat(out)


def F1267():
    q = (
        ps()
        .filter(c("att") >= 50)
        .with_columns(ya=c("passyd") / c("att"))
        .select("season", "pid", "ya")
    )
    d = (
        ps()
        .filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("tgt") >= 30) & c("season").is_in(TGT))
        .with_columns(ypg=c("recyd") / c("g"))
    )
    d = nxt(d, ["pid"], ["ypg", "team"]).filter(c("team") == c("team_n"))
    ts = team_season()
    d = d.join(ts.select("season", "team", old="mainqb"), on=["season", "team"])
    d = d.join(
        ts.select((c("season") - 1).alias("season"), "team", new="qb1"), on=["season", "team"]
    ).filter(c("old") != c("new"))
    d = d.join(q.rename({"pid": "old", "ya": "ya_old"}), on=["season", "old"]).join(
        q.rename({"pid": "new", "ya": "ya_new"}), on=["season", "new"]
    )
    d = d.with_columns(y=c("ypg_n"), lift=c("ya_new") - c("ya_old"), cl=c("pid"))
    d, pos_ = dummies(d, "pos", ["WR", "TE", "RB"])
    return gain(d, [*pos_, "ypg"], [*pos_, "ypg", "lift"], TGT)


def I1247():
    designed = (
        pg()
        .filter(c("pos") == "QB")
        .group_by("season", "team", "game_id")
        .agg(runs=(c("car") - c("scr")).sum())
    )
    designed = designed.group_by("season", "team").agg(runs=c("runs").mean())
    d = ps().filter((c("pos") == "RB") & (c("car") >= 50)).with_columns(ypc=c("rushyd") / c("car"))
    d = d.select("season", "pid", "team", "ypc").join(designed, on=["season", "team"])
    d = nxt(d, ["pid"], ["team", "ypc", "runs"]).filter(c("team") == c("team_n"))
    d = d.with_columns(y=c("ypc_n") - c("ypc"), dq=(c("runs_n") - c("runs")) / 2.2, cl=c("pid"))
    return coef(d, ["dq"], [])


def F62():
    d = (
        pg()
        .filter(c("pos") == "QB")
        .with_columns(half=pl.when(c("week") <= 8).then(1).otherwise(2))
    )
    h = d.group_by("season", "pid", "half").agg(
        g=pl.len(),
        yds=c("rushyd").sum(),
        car=c("car").sum(),
        rz=c("rzcar").sum(),
        td=c("rushtd").sum(),
    )
    a = h.filter((c("half") == 1) & (c("g") >= 4)).with_columns(
        yg=c("yds") / c("g"), cg=c("car") / c("g"), rzg=c("rz") / c("g")
    )
    d = a.join(
        h.filter(c("half") == 2).select("season", "pid", y="td"), on=["season", "pid"]
    ).with_columns(cl=c("pid"))
    return gain(d, ["yg", "cg"], ["yg", "cg", "rzg"])


def F955():
    d = (
        pg()
        .filter((c("pos") == "QB") & (c("att") > 0))
        .with_columns(half=pl.when(c("week") <= 8).then(1).otherwise(2))
    )
    h = d.group_by("season", "pid", "half").agg(g=pl.len(), td=c("passtd").sum())
    d = h.filter(c("half") == 1).join(
        h.filter(c("half") == 2).select("season", "pid", gr="g", tdr="td"), on=["season", "pid"]
    )
    d = d.with_columns(
        p=1 - (-(c("td") / c("g")) * c("gr")).exp(), y=(c("tdr") > 0).cast(pl.Float64), cl=c("pid")
    )
    return gain(d, [], ["p"])


def F1543():
    d = (
        pg()
        .filter((c("pos") == "RB") & ((c("car") + c("tgt")) > 0))
        .select("season", "week", "team", "pid", "car", "rushepa")
    )
    rows = []
    for (season, team), g in d.sort("week").group_by("season", "team", maintain_order=True):
        weeks = sorted(set(g["week"].to_list()))
        by = {}  # week -> {pid: (car, epa)}
        for w, pid, car, ep in g.select("week", "pid", "car", "rushepa").iter_rows():
            by.setdefault(w, {})[pid] = (car, ep)
        for i, w in enumerate(weeks):
            tot = {}
            for v in weeks[:i]:
                for pid, (car, _) in by[v].items():
                    tot[pid] = tot.get(pid, 0) + car
            if i < 3 or not tot:
                continue
            lead = max(sorted(tot), key=tot.get)
            if lead in by[w] or not any(lead in by[v] for v in weeks[i + 1 :]):
                continue

            def others(v):
                car = sum(a for p, (a, _) in by[v].items() if p != lead)
                ep = sum(b for p, (_, b) in by[v].items() if p != lead)
                return (car, ep)

            here = others(w)
            usual = [others(v) for v in weeks if lead in by[v]]
            car, ep = sum(a for a, _ in usual), sum(b for _, b in usual)
            if here[0] >= 5 and car >= 20:
                rows.append((season, team, ep / car - here[1] / here[0]))
    return mean(pl.DataFrame(rows, schema=["season", "cl", "y"], orient="row"))


# ---------------------------------------------------------------- game items


def _off_def() -> pl.DataFrame:
    t = load("tg")
    cols = ["passepa", "passn", "runepa", "runn", "epa", "plays", "series", "wpa"]
    other = t.select("game_id", team="opp", **{f"d_{k}": k for k in cols})
    t = t.join(other, on=["game_id", "team"]).join(
        sched().select("game_id", "team", "margin", "home"), on=["game_id", "team"]
    )
    return t.with_columns(
        epp=c("epa") / c("plays"),
        d_epp=c("d_epa") / c("d_plays"),
        pe=c("passepa") / c("passn"),
        re=c("runepa") / c("runn"),
        d_pe=c("d_passepa") / c("d_passn"),
        d_re=c("d_runepa") / c("d_runn"),
        eps=c("epa") / c("series"),
        d_eps=c("d_epa") / c("d_series"),
        wps=c("wpa") / c("series"),
        d_wps=c("d_wpa") / c("d_series"),
    )


def _diff(cols: list[str]) -> pl.DataFrame:
    t = (
        _off_def()
        .sort("team", "season", "week")
        .with_columns([trail(k, ["team"]).alias(f"t_{k}") for k in cols])
    )
    h = t.filter(c("home")).select(
        "season",
        "week",
        "game_id",
        y=c("margin").cast(pl.Float64),
        **{f"h_{k}": f"t_{k}" for k in cols},
    )
    a = t.filter(~c("home")).select("game_id", **{f"a_{k}": f"t_{k}" for k in cols})
    d = h.join(a, on="game_id").with_columns([(c(f"h_{k}") - c(f"a_{k}")).alias(k) for k in cols])
    return d.with_columns(cl=c("season"))


def H3():
    t = tg().select("game_id", "team", "wp")
    d = _off_def().join(t, on=["game_id", "team"]).sort("team", "season", "week")
    d = d.with_columns(m=trail("margin", ["team"]), w=trail("wp", ["team"]))
    h = d.filter(c("home")).select(
        "season", "game_id", y=c("margin").cast(pl.Float64), hm="m", hw="w"
    )
    a = d.filter(~c("home")).select("game_id", am="m", aw="w")
    g = h.join(a, on="game_id").with_columns(
        m=c("hm") - c("am"), w=c("hw") - c("aw"), cl=c("season")
    )
    return gain(g, ["m"], ["m", "w"])


def H7():
    cols = ["margin", "pe", "re", "d_pe", "d_re"]
    d = _diff(cols)
    return gain(d, ["margin"], cols)


def H40():
    cols = ["epp", "d_epp", "eps", "d_eps", "wps", "d_wps"]
    d = _diff(cols)
    return gain(d, ["epp", "d_epp"], cols)


def H9():
    rng = np.random.default_rng(9)
    s = load("sched").drop_nulls(["home_score", "away_score"])
    rows = []
    for (season,), g in s.group_by("season", maintain_order=True):
        teams = sorted(set(g["home_team"]) | set(g["away_team"]))
        ix = {t: i for i, t in enumerate(teams)}
        h = np.array([ix[t] for t in g["home_team"]])
        a = np.array([ix[t] for t in g["away_team"]])
        m = (g["home_score"] - g["away_score"]).to_numpy().astype(float)
        n, k = len(m), len(teams)
        X = np.zeros((n, k + 1))
        X[np.arange(n), h] += 1
        X[np.arange(n), a] -= 1
        X[:, k] = 1
        beta = np.linalg.lstsq(X, m, rcond=None)[0]
        fit = X @ beta
        sd = np.sqrt(((m - fit) ** 2).sum() / (n - k))

        def share(margins):
            net = np.zeros((*margins.shape[:-1], k, k))
            for j in range(n):
                net[..., h[j], a[j]] += margins[..., j]
                net[..., a[j], h[j]] -= margins[..., j]
            win = (net > 0).astype(float)
            beaten = np.zeros((k, k))
            beaten[h, a] = beaten[a, h] = 1
            decided = (win + np.swapaxes(win, -1, -2)) > 0
            tri_cyc = np.einsum("...ij,...jk,...ki->...", win, win, win) / 3
            dec = decided.astype(float)
            tri_all = np.einsum("...ij,...jk,...ki->...", dec, dec, dec) / 6
            return tri_cyc / tri_all

        sims = np.round(fit + sd * rng.standard_normal((200, n)))
        rows.append((season, str(season), float(share(m) - share(sims).mean())))
    return mean(pl.DataFrame(rows, schema=["season", "cl", "y"], orient="row"))


def H27():
    t = load("tg").group_by("season", "team").agg(rate=c("neupass").sum() / c("neun").sum())
    main = (
        ps()
        .filter(c("att") >= 150)
        .sort("att", descending=True)
        .unique(["season", "team"], keep="first", maintain_order=True)
    )
    d = nxt(main.select("season", "pid", "team"), ["pid"], ["team"]).filter(
        c("team") != c("team_n")
    )
    d = d.join(t, on=["season", "team"]).join(
        t.rename({"team": "team_n", "rate": "before"}), on=["season", "team_n"]
    )
    later = t.select((c("season") - 1).alias("season"), team_n="team", y="rate")
    d = d.join(later, on=["season", "team_n"]).with_columns(cl=c("pid"))
    return coef(d, ["rate"], ["before"])


def H268():
    d = pg().filter(
        c("pos").is_in(["RB", "WR", "TE"]) & c("season").is_in(TGT) & ((c("tgt") + c("car")) > 0)
    )
    team = (
        pg()
        .group_by("game_id", "team")
        .agg(ttgt=c("tgt").sum(), tcar=c("car").sum(), tatt=c("att").sum())
    )
    drives = load("tg").select("game_id", "team", "plays", "series")
    d = (
        d.join(team, on=["game_id", "team"])
        .join(drives, on=["game_id", "team"])
        .sort("pid", "season", "week")
    )
    d = d.with_columns(y=c("recyd") + c("rushyd"))
    d = d.with_columns(
        ts=c("tgt") / c("ttgt").clip(1),
        cs=c("car") / c("tcar").clip(1),
        tpd=c("tgt") / c("tatt").clip(1),
        cpp=c("car") / c("plays"),
        ypd=c("y") / c("series"),
    )
    base, more = ["y", "tgt", "car"], ["ts", "cs", "tpd", "cpp", "ypd"]
    d = d.with_columns([trail(k, ["pid"]).alias(f"t_{k}") for k in [*base, *more]]).with_columns(
        cl=c("pid")
    )
    d, pos_ = dummies(d, "pos", ["RB", "WR", "TE"])
    b = [*pos_, *[f"t_{k}" for k in base]]
    return gain(d, b, [*b, *[f"t_{k}" for k in more]], TGT)


def H296():
    d = (
        pg()
        .filter(c("season").is_in(TGT) & (c("tgt") > 0))
        .select("season", "week", "team", "pid", "tgt", "pos")
    )
    qbs = {
        (s, t, w): q for s, t, w, q in sched().select("season", "team", "week", "qb").iter_rows()
    }
    rows = []
    for (season, team), g in d.sort("week").group_by("season", "team", maintain_order=True):
        by = {}
        for w, pid, tgt, p in g.select("week", "pid", "tgt", "pos").iter_rows():
            by.setdefault(w, {})[pid] = (tgt, p)
        weeks, prev = sorted(by), None
        for i, w in enumerate(weeks):
            if i < 3:
                continue
            tot = {}
            for v in weeks[:i]:
                for pid, (t, p) in by[v].items():
                    if p == "WR":
                        tot[pid] = tot.get(pid, 0) + t
            if not tot:
                continue
            top = max(sorted(tot), key=tot.get)
            games = [by[v][top][0] for v in weeks[:i] if top in by[v]]
            if by[w].get(top, (0, ""))[0] >= 0.5 * np.mean(games):
                continue

            def shares(vs):
                out = {k: 0.0 for k in ("WR", "TE", "RB")}
                n = 0
                for v in vs:
                    for pid, (t, p) in by[v].items():
                        n += t
                        if p in out and pid != top:
                            out[p] += t
                return {k: x / n for k, x in out.items()}

            now, usual = shares([w]), shares(weeks[:i])
            change = {k: now[k] - usual[k] for k in now}
            qb = qbs.get((season, team, w))
            if prev:
                for k in change:
                    rows.append((season, team, change[k], prev[0][k], float(qb == prev[1])))
            prev = (change, qb)
    r = pl.DataFrame(rows, schema=["season", "cl", "y", "v1", "same"], orient="row")
    return coef(r, ["v1", "same"], ["v1", "same"], TGT, perm="same")


def H355():
    d = load("def").join(pos(), on=["season", "pid"]).filter(c("pos").is_in(DEF))
    d = d.group_by("season", "pid").agg(
        g=pl.len(), tfl=c("tfl").sum(), team=c("team").mode().sort().first(), pos=c("pos").first()
    )
    d = d.filter(c("g") >= 8).with_columns(r=c("tfl") / c("g"))
    d = nxt(d, ["pid"], ["r", "team"]).with_columns(
        y=c("r_n"), mover=(c("team") != c("team_n")).cast(pl.Float64), cl=c("pid")
    )
    d, pos_ = dummies(d, "pos", DEF)
    return coef(d, ["r", "mover"], ["r", "mover", "is_DL", "is_LB"], perm="mover", sign=-1)


def I36():
    t = load("tg")
    full = (
        t.group_by("season", "team")
        .agg(prior=c("epa").sum() / c("plays").sum())
        .with_columns(season=c("season") + 1)
    )
    early = (
        t.filter(c("week") <= 4).group_by("season", "team").agg(y=c("epa").sum() / c("plays").sum())
    )
    ts = team_season()
    before = ts.select((c("season") + 1).alias("season"), "team", pc="coach", pq="mainqb")
    d = (
        early.join(full, on=["season", "team"])
        .join(ts, on=["season", "team"])
        .join(before, on=["season", "team"])
    )
    d = d.with_columns(
        newqb=(c("qb1") != c("pq")).cast(pl.Float64), newhc=(c("coach") != c("pc")).cast(pl.Float64)
    )
    d = d.with_columns(new=((c("newqb") + c("newhc")) > 0).cast(pl.Float64)).with_columns(
        inter=c("prior") * c("new"), cl=c("team")
    )
    return gain(d, ["prior", "new"], ["prior", "new", "inter"])


def I902():
    d = ps().filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("tgt") >= 20) & c("season").is_in(TGT))
    team = ps().group_by("season", "team").agg(ttgt=c("tgt").sum())
    d = d.join(team, on=["season", "team"]).with_columns(
        share=c("tgt") / c("ttgt"), ypg=c("recyd") / c("g")
    )
    d = nxt(d, ["pid"], ["recyd", "team"])
    ts = team_season().select("season", "team", "coach")
    vol = load("tg").join(sched().select("game_id", "team", "coach"), on=["game_id", "team"])
    vol = vol.group_by("season", "coach").agg(n=pl.len(), p=c("passn").sum())
    hist = []
    for y in range(2000, 2025):
        h = vol.filter(c("season") < y).group_by("coach").agg(vol=c("p").sum() / c("n").sum())
        hist.append(h.with_columns(season=pl.lit(y - 1, vol["season"].dtype)))
    hist = pl.concat(hist)
    d = d.join(ts.rename({"coach": "old"}), on=["season", "team"])
    d = d.join(
        ts.select((c("season") - 1).alias("season"), team_n="team", coach="coach"),
        on=["season", "team_n"],
    )
    d = d.filter(c("coach") != c("old")).join(hist, on=["season", "coach"])
    d = d.with_columns(y=c("recyd_n"), inter=c("share") * c("vol"), cl=c("pid"))
    d, pos_ = dummies(d, "pos", ["WR", "TE", "RB"])
    base = [*pos_, "ypg", "share", "vol"]
    return gain(d, base, [*base, "inter"], TGT)


def I1135():
    half = load("tg").select("game_id", "h1home", "h1away").unique("game_id")
    g = (
        load("sched")
        .drop_nulls(["home_score", "spread_line", "total_line"])
        .join(half, on="game_id")
    )
    g = g.with_columns(
        eh=(c("total_line") + c("spread_line")) / 4, ea=(c("total_line") - c("spread_line")) / 4
    )
    g = g.with_columns(
        dh=c("home_score") - c("h1home") - c("eh"), da=c("away_score") - c("h1away") - c("ea")
    )
    lg = (
        pl.concat([g.select("season", d="dh"), g.select("season", d="da")])
        .group_by("season")
        .agg(lg=c("d").mean())
    )
    g = g.join(lg, on="season").filter(c("h1home") != c("h1away"))
    lead = c("h1home") > c("h1away")
    dl = pl.when(lead).then(c("dh")).otherwise(c("da")) - c("lg")
    dt = pl.when(lead).then(c("da")).otherwise(c("dh")) - c("lg")
    return mean(g.with_columns(y=-dl - dt, cl=c("game_id")))


def I1251():
    d = (
        ps()
        .filter(c("pos").is_in(["WR", "TE", "RB"]) & (c("tgt") >= 30) & c("season").is_in(TGT))
        .with_columns(r=c("recepa") / c("tgt"))
    )
    team = ps().group_by("season", "team").agg(te=c("recepa").sum(), tn=c("tgt").sum())
    d = d.join(team, on=["season", "team"]).with_columns(
        mates=(c("te") - c("recepa")) / (c("tn") - c("tgt"))
    )
    d = (
        nxt(d, ["pid"], ["r", "team"])
        .filter(c("team") == c("team_n"))
        .with_columns(y=c("r_n"), cl=c("pid"))
    )
    d, pos_ = dummies(d, "pos", ["WR", "TE", "RB"])
    return gain(d, [*pos_, "r"], [*pos_, "r", "mates"], TGT)


def F1132():
    dg = (
        load("def")
        .group_by("season", "pid")
        .agg(c("tfl").sum(), c("stop").sum(), team=c("team").mode().sort().first())
    )
    faced = (
        load("tg")
        .group_by("season", "opp")
        .agg(faced=c("runn").sum(), y=c("runepa").sum() / c("runn").sum())
        .rename({"opp": "team"})
    )
    dg = dg.join(faced.select("season", "team", "faced"), on=["season", "team"])
    dg = dg.with_columns(
        tr=c("tfl") / c("faced"), sr=c("stop") / c("faced"), season=c("season") + 1
    ).select("season", "pid", "tr", "sr")
    new = roster().filter(c("position").is_in(DEF)).select("season", "pid", "team")
    d = (
        new.join(dg, on=["season", "pid"])
        .group_by("season", "team")
        .agg(tfl=c("tr").sum(), stops=c("sr").sum(), n=pl.len())
    )
    d = d.join(faced.select("season", "team", "y"), on=["season", "team"]).with_columns(
        cl=c("team")
    )
    return gain(d, ["tfl"], ["stops"], replace=True)


# id: (builder, plant, matters, value). Plant and matters are in RULES.md's units.
ITEMS = {
    "F951": (F951, 0.3, 1.0, "B"),
    "F1132": (F1132, 1.0, 2.0, "A"),
    "F1139": (F1139, 1.1, 1.0, "A"),
    "F1135": (F1135, 0.7, 0.5, "A"),
    "F64": (F64, 0.16, 0.10, "A"),
    "F124": (F124, 1.5, 1.0, "B"),
    "F654": (F654, 0.08, 0.08, "B"),
    "F933": (F933, 0.9, 0.5, "B"),
    "F953": (F953, 0.8, 0.5, "B"),
    "F989": (F989, 0.03, 0.03, "C"),
    "F991": (F991, 0.4, 0.5, "C"),
    "F1002": (F1002, 0.2, 0.5, "B"),
    "F1262": (F1262, 0.20, 0.10, "B"),
    "F1267": (F1267, 0.5, 1.0, "B"),
    "I1247": (I1247, 0.15, 0.10, "A"),
    "F62": (F62, 10.0, 3.0, "B"),
    "F955": (F955, 1.0, 1.0, "C"),
    "F1543": (F1543, 0.02, 0.02, "A"),
    "H3": (H3, 0.5, 0.5, "C"),
    "H7": (H7, 0.5, 0.5, "C"),
    "H9": (H9, 0.02, 0.02, "C"),
    "H27": (H27, 0.10, 0.15, "B"),
    "H40": (H40, 0.5, 0.5, "C"),
    "H268": (H268, 0.3, 0.5, "B"),
    "H296": (H296, 0.10, 0.10, "B"),
    "H355": (H355, 0.10, 0.10, "A"),
    "I36": (I36, 0.3, 0.5, "C"),
    "I902": (I902, 0.2, 0.5, "B"),
    "I1135": (I1135, 0.5, 0.5, "C"),
    "I1251": (I1251, 0.8, 1.0, "A"),
}
