# ruff: noqa: E501
"""The second batch of rows, part A: movers, receivers, draft, rosters, coaches, scheme.

Read only through reader.py. Where an original script could be run with its loaders swapped, it is
(H112, H165, H382); the others are its steps rewritten. Run through run2.py.
Each function returns (value, cases, note).
"""

from __future__ import annotations

import tempfile
import types
from functools import cache
from pathlib import Path

import measure as M
import numpy as np
import polars as pl
import reader as R

c = pl.col
NEW, OLD = R.NEW, R.MODE == "old"
PROJECTS = Path(__file__).resolve().parents[2]
K = ["game_id", "play_id"]


def years(first: int, last: int = 2024) -> list[int]:
    """The original window when reproducing, else the new season alone."""
    return list(range(first, last + 1)) if OLD else [NEW]


def patch(path: str, swaps: list[tuple[str, str]], stop: str | None = None) -> types.ModuleType:
    """An original script's source with its loaders swapped, run up to `stop`."""
    src = (PROJECTS / path).read_text(encoding="utf-8")
    if stop:
        src = src[: src.index(stop)]
    for old, new in swaps:
        assert old in src, (path, old)
        src = src.replace(old, new)
    m = types.ModuleType("patched")
    m.__dict__.update(__file__=str(PROJECTS / path), R=R, M=M)
    exec(compile(src, path, "exec"), m.__dict__)
    return m


@cache
def roster() -> pl.DataFrame:
    r = R.table("player_game/roster", ["gsis_id", "game_id", "season", "week", "team", "position"], first=2016)
    return r.with_columns(c("team").replace(M.TEAM_FIX), c("season").cast(pl.Int32), c("week").cast(pl.Int32, strict=False)).unique(["gsis_id", "game_id"], keep="first", maintain_order=True)


# ---------------------------------------------------------------- H299: the team's share of a mover's openness
def h299():
    ng = R.table("player_game/ngs", ["gsis_id", "game_id", "ngs_rec_targets", "ngs_rec_avg_separation", "ngs_rec_avg_intended_air_yards"], first=2016)
    ng = ng.filter(c("ngs_rec_targets").is_not_null()).join(roster(), on=["gsis_id", "game_id"]).filter(c("week") <= 18)
    s = ng.group_by("gsis_id", "season", "position").agg(
        sep=(c("ngs_rec_avg_separation") * c("ngs_rec_targets")).sum() / c("ngs_rec_targets").sum(),
        dep=(c("ngs_rec_avg_intended_air_yards") * c("ngs_rec_targets")).sum() / c("ngs_rec_targets").sum(),
        games=pl.len(), team=c("team").mode().sort().first())
    s = s.filter((c("games") >= 6) & c("position").is_in(["WR", "TE"]) & c("sep").is_not_null() & c("dep").is_not_null())
    parts = []
    for _, g in s.sort("season", "gsis_id").group_by(["season", "position"], maintain_order=True):
        b = M.ols(g["sep"].to_numpy(), g["dep"].to_numpy())
        parts.append(g.with_columns(res=c("sep") - (b[0] + b[1] * c("dep"))))
    s = pl.concat(parts).sort("season", "gsis_id")
    prev = s.select("gsis_id", season=c("season") + 1, own="res", old="team")
    j = s.join(prev, on=["gsis_id", "season"]).filter(c("team") != c("old"))
    tm = s.select("team", season=c("season") + 1, gsis_id2="gsis_id", r="res")
    new = j.select("gsis_id", "season", "team").join(tm, on=["team", "season"]).filter(c("gsis_id2") != c("gsis_id"))
    j = j.join(new.group_by("gsis_id", "season").agg(mates=c("r").mean()), on=["gsis_id", "season"])
    j = j.filter(c("season").is_in(years(2016, 2022))).sort("season", "gsis_id")
    b = M.ols(j["res"].to_numpy(), j["mates"].to_numpy(), j["own"].to_numpy())
    return float(b[1]), j.height, f"his own, held: {b[2]:+.2f}"


# ---------------------------------------------------------------- H306: slender receivers against man
def h306():
    seasons = years(2018, 2022)
    p = M.pbp(first=min(seasons)).filter(c("season").is_in(seasons) & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) != 1) & (c("two_point_attempt") == 0) & c("posteam").is_not_null() & c("epa").is_not_null())
    recv = R.table("play/pbp", ["game_id", "play_id", "receiver_player_id"], first=min(seasons)).with_columns(c("play_id").cast(pl.Int64))
    part = R.table("play/participation", [*K, "offense_players", "defense_man_zone_type"], first=min(seasons)).with_columns(c("play_id").cast(pl.Int64)).unique(K, keep="first", maintain_order=True)
    man = pl.when(c("defense_man_zone_type") == "MAN_COVERAGE").then(1.0).when(c("defense_man_zone_type") == "ZONE_COVERAGE").then(0.0)
    d = p.select(*K, "season").join(recv, on=K, how="left").join(part, on=K).with_columns(man=man).filter(c("man").is_not_null())
    d = d.with_columns(gsis_id=c("offense_players").str.split(";")).explode("gsis_id").filter(c("gsis_id").str.len_chars() > 0)
    wr = roster().filter(c("position") == "WR").select("game_id", "gsis_id")
    d = d.join(wr, on=["game_id", "gsis_id"]).with_columns(tg=(c("receiver_player_id") == c("gsis_id")).fill_null(False).cast(pl.Int32))
    t = d.group_by("gsis_id", "season", "man").agg(n=pl.len(), tg=c("tg").sum()).with_columns(r=c("tg") / c("n"))
    t = t.filter(c("man") == 1).join(t.filter(c("man") == 0), on=["gsis_id", "season"], suffix="_z")
    t = t.filter((c("n") >= 50) & (c("n_z") >= 100)).select("gsis_id", "season", d=c("r") - c("r_z"), w=1 / (1 / c("n") + 1 / c("n_z")))
    t = t.with_columns(d=c("d") - (c("d") * c("w")).sum().over("season") / c("w").sum().over("season"))
    who = R.facts("raw/nflverse/players/players.parquet", ["gsis_id", "position", "height", "weight"])
    who = who.filter((c("position") == "WR") & c("height").is_not_null() & c("weight").is_not_null() & c("gsis_id").is_in(wr["gsis_id"].unique().implode()))
    sl, icpt = np.polyfit(who["height"].to_numpy().astype(float), who["weight"].to_numpy().astype(float), 1)
    who = who.with_columns(heavy=c("weight") - (icpt + sl * c("height")))
    who = who.select("gsis_id", slender=c("heavy") < who["heavy"].median())
    t = t.join(who.unique("gsis_id"), on="gsis_id").sort("gsis_id", "season")
    y, w, g = t["d"].to_numpy(), t["w"].to_numpy(), t["slender"].to_numpy()
    value = (w * g * y).sum() / (w * g).sum() - (w * ~g * y).sum() / (w * ~g).sum()
    return float(value), t.height, f"{int(g.sum())} slender rows"


# ---------------------------------------------------------------- H309: an uncatchable throw follows the passer
def h309():
    seasons = list(range(2022, 2025)) if OLD else [NEW - 1, NEW]
    p = R.raw("pbp", [*K, "season", "season_type", "posteam", "passer_player_id", "receiver_player_id", "air_yards", "pass_attempt", "sack"], first=seasons[0])
    p = p.filter((c("season_type") == "REG") & c("season").is_in(seasons) & (c("pass_attempt") == 1) & (c("sack").fill_null(0) == 0) & c("receiver_player_id").is_not_null() & c("air_yards").is_not_null())
    p = p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), c("posteam").replace(M.TEAM_FIX))
    ftn = R.table("play/ftn", [*K, "is_catchable_ball", "is_contested_ball"], first=seasons[0]).with_columns(c("play_id").cast(pl.Int64)).unique(K, keep="first", maintain_order=True)
    t = p.join(ftn, on=K).filter(c("is_catchable_ball").is_not_null() & c("is_contested_ball").is_not_null())
    t = t.with_columns(u=(c("is_catchable_ball").cast(pl.Int8) == 0).cast(pl.Float64), ab=((c("air_yards") + 0.5) // 5).clip(-1, 4), team=c("posteam"))
    t = t.with_columns(u=c("u") - c("u").mean().over("season", "ab"))
    r = t.group_by("passer_player_id", "season").agg(v=c("u").mean(), n=pl.len(), team=c("team").mode().sort().first()).filter(c("n") >= 100).rename({"passer_player_id": "id"})
    j = r.join(r.select("id", season=c("season") - 1, y="v", team_n="team", n_y="n"), on=["id", "season"]).filter(c("team") != c("team_n"))
    tot = t.group_by("team", "season").agg(s=c("u").sum(), tn=pl.len())
    his = t.group_by("passer_player_id", "team", "season").agg(hs=c("u").sum(), hn=pl.len()).rename({"passer_player_id": "id"})
    # his new team's rate that season on everyone else's throws (in the season being forecast)
    new = j.select("id", "season", team=c("team_n"), next=c("season") + 1).join(tot.rename({"season": "next"}), on=["team", "next"]).join(his.rename({"season": "next"}), on=["id", "team", "next"], how="left")
    new = new.with_columns(c("hs", "hn").fill_null(0)).filter(c("tn") - c("hn") >= 50).select("id", "season", other=(c("s") - c("hs")) / (c("tn") - c("hn")))
    old_other = j.select("id", "season", team=c("team_n")).join(tot, on=["team", "season"]).join(his, on=["id", "team", "season"], how="left")
    old_other = old_other.with_columns(c("hs", "hn").fill_null(0)).filter(c("tn") - c("hn") >= 50).select("id", "season", other=(c("s") - c("hs")) / (c("tn") - c("hn")))
    del new  # the original takes the new team's others in the first season of the pair
    j = j.join(old_other, on=["id", "season"]).sort("id", "season")
    if j.height < 5:
        return float("nan"), j.height, "fewer than 5 passers who moved: not scored"
    w = (1 / (1 / c("n") + 1 / c("n_y"))).alias("w")
    j = j.with_columns(w)
    X = np.column_stack([np.ones(j.height), j["v"].to_numpy(), j["other"].to_numpy()])
    s = np.sqrt(j["w"].to_numpy())
    b = np.linalg.lstsq(X * s[:, None], j["y"].to_numpy() * s, rcond=None)[0]
    return float(b[1]), j.height, "passers who changed team"


# ---------------------------------------------------------------- H296: the same QB sends it to the same kind of man
def h296():
    st = R.table("player_game/stats", ["gsis_id", "game_id", "targets", "attempts"], first=2016).with_columns(c("targets", "attempts").fill_null(0))
    sn = R.table("player_game/snaps", ["gsis_id", "game_id", "offense_snaps"], first=2016).filter(c("offense_snaps") > 0)
    qb = st.join(roster(), on=["gsis_id", "game_id"]).filter(c("attempts") > 0).sort("attempts", "gsis_id", descending=True).unique(["game_id", "team"], keep="first", maintain_order=True)
    qb = qb.select("game_id", "team", qb="gsis_id")
    h = sn.join(roster(), on=["gsis_id", "game_id"]).filter(c("position").is_in(["WR", "TE", "RB"])).join(st, on=["gsis_id", "game_id"], how="left").with_columns(c("targets").fill_null(0))
    h = h.with_columns(o=c("season") * 100 + c("week")).sort("gsis_id", "o")
    h = h.with_columns(r8=c("targets").shift(1).rolling_mean(8, min_samples=1).over("gsis_id"))
    h = h.join(qb, on=["game_id", "team"]).filter(c("r8") >= 3)
    star = h.sort(["r8", "gsis_id"], descending=True).group_by("game_id", "team", maintain_order=True).agg(star=c("gsis_id").first(), sr8=c("r8").first(), st=c("targets").first())
    ev = star.filter(c("st") < 0.5 * c("sr8")).select("game_id", "team", "star")
    e = h.join(ev, on=["game_id", "team"]).filter(c("gsis_id") != c("star")).with_columns(up=c("targets") - c("r8"))
    e = e.group_by("game_id", "team", "qb", "position").agg(up=c("up").mean(), o=c("o").first(), season=c("season").first())
    e = e.with_columns(dev=c("up") - c("up").mean().over("position")).sort("qb", "position", "o")
    e = e.with_columns(prior=c("dev").cum_sum().shift(1).over("qb", "position") / (pl.int_range(pl.len()).over("qb", "position") + 2), k=pl.int_range(pl.len()).over("qb", "position")).filter(c("k") >= 1)
    if not OLD:
        e = e.filter(c("season") == NEW)
    return M.corr(e["prior"], e["dev"]), e.height, "the QB's earlier quiet-star games, any season"


# ---------------------------------------------------------------- H215: a usage jump at the round 1/2 line
def h215():
    group = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "OT": "OL", "G": "OL", "OG": "OL", "C": "OL", "OL": "OL",
             "DT": "IDL", "NT": "IDL", "DL": "IDL", "DE": "EDGE", "OLB": "EDGE", "LB": "LB", "ILB": "LB", "MLB": "LB",
             "DB": "DB", "CB": "DB", "S": "DB", "SS": "DB", "FS": "DB", "SAF": "DB", "K": "ST", "P": "ST", "LS": "ST"}  # fmt: skip
    starters = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "IDL": 2, "EDGE": 2, "LB": 2, "DB": 5, "ST": 3}
    side = {g: ("def" if g in ("IDL", "EDGE", "LB", "DB") else "st" if g == "ST" else "off") for g in starters}
    bw = 12
    sn = R.table("player_game/snaps", ["gsis_id", "game_id", "season", "offense_pct", "defense_pct", "st_pct"], first=2013)
    sn = sn.join(roster_all(), on=["gsis_id", "game_id"], how="left").with_columns(wk=c("game_id").str.slice(5, 2).cast(pl.Int32), season=c("season").cast(pl.Int32))
    sn = sn.filter(c("wk") <= pl.when(c("season") >= 2021).then(18).otherwise(17))
    per = sn.group_by("gsis_id", "season").agg(off=c("offense_pct").fill_null(0).sum(), deff=c("defense_pct").fill_null(0).sum(), st=c("st_pct").fill_null(0).sum(), team=c("team").drop_nulls().mode().sort().first())
    # games a team has played: the whole season, or 15 through week 16 (one bye)
    games = pl.when((c("season") == NEW) & pl.lit(not OLD)).then(15).when(c("season") >= 2021).then(17).otherwise(16)
    dall = R.facts("raw/nflverse/draft_picks/draft_picks.parquet", ["season", "round", "pick", "gsis_id", "position"], year="season")
    dall = dall.filter(c("season") >= 2000)
    if OLD:
        dall = dall.filter(c("season") <= 2024)
    rl = dall.group_by(c("season").alias("cls"), "round").agg(last=c("pick").max())
    dp = dall.filter(c("gsis_id").is_not_null()).with_columns(group=c("position").replace_strict(group, default=None)).filter(c("group").is_not_null()).rename({"season": "cls"})
    u = pl.when(c("group").replace_strict(side) == "off").then(c("off")).when(c("group").replace_strict(side) == "def").then(c("deff")).otherwise(c("st")) / games
    allp = per.filter(c("season") <= (2024 if OLD else NEW - 1)).join(dp.select("gsis_id", "group").unique("gsis_id", keep="first", maintain_order=True), on="gsis_id").with_columns(u=u)
    allp = allp.with_columns(rk=c("u").rank("ordinal", descending=True).over("team", "season", "group"))
    bench = dict(allp.filter(c("rk") <= c("group").replace_strict(starters)).group_by("group").agg(c("u").median()).iter_rows())
    cls = list(range(2013, 2025)) if OLD else [NEW]
    d = dp.filter(c("cls").is_in(cls)).with_columns(season=c("cls").cast(pl.Int32)).join(per, on=["gsis_id", "season"], how="left").with_columns(c("off", "deff", "st").fill_null(0.0))
    d = d.with_columns(u=u).with_columns(rel=(c("u") / c("group").replace_strict(bench)).clip(0, 1.5))
    d = d.join(rl.filter(c("round") == 1).select("cls", line=c("last") + 0.5), on="cls").sort("cls", "pick")
    x = (d["pick"] - d["line"]).to_numpy().astype(float)
    keep = np.abs(x) <= bw
    d, x = d.filter(pl.Series(keep)), x[keep]
    after = (x > 0).astype(float)
    X = np.column_stack([np.ones(len(x)), after, x, x * after] + [(d["group"] == g).to_numpy().astype(float) for g in list(starters)[1:]])
    b = np.linalg.lstsq(X, d["rel"].to_numpy(), rcond=None)[0]
    return float(b[1]), d.height, "picks within 12 of the line; positive = the round-2 side plays more"


@cache
def roster_all() -> pl.DataFrame:
    r = R.table("player_game/roster", ["gsis_id", "game_id", "team"], first=2013)
    return r.unique(["gsis_id", "game_id"], keep="first", maintain_order=True)


# ---------------------------------------------------------------- H112: brought a top player in, or left it empty
def h112():
    out = Path(tempfile.mkdtemp(prefix="cc_vac_"))
    vc = patch("vacated-opportunity/explore/vo_common.py", [
        ("seasons=SEASONS, columns=None) -> pl.DataFrame:", "seasons=None, columns=None) -> pl.DataFrame:\n    seasons = seasons or SEASONS"),  # the default was bound to the old years
        ('return pl.concat([pl.read_parquet(T / path / f"season={s}" / "data.parquet", columns=columns) for s in seasons], how="diagonal_relaxed")',
         'return R.table(path, columns, first=min(seasons)).filter(c("season").cast(pl.Int32).is_in(list(seasons)) if columns is None or "season" in columns else True)'),
        ('pl.concat([pl.read_parquet(f) for f in (T / "team_game" / "schedule").rglob("*.parquet")], how="diagonal_relaxed")', 'R.table("team_game/schedule", first=2016)'),
        ('pl.concat([pl.read_parquet(f) for f in (T / "team_game" / "pace").rglob("*.parquet")], how="diagonal_relaxed")', 'R.table("team_game/pace", first=2016)'),
        ("top = ps.filter(c(\"top\") & (c(\"season\") <= 2023))", 'top = ps.filter(c("top") & (c("season") <= LAST_S))'),
    ], stop='if __name__ == "__main__":')
    vc.O = out
    vc.SEASONS = range(2016, 2025 if OLD else NEW + 1)
    vc.LAST_S = 2023 if OLD else NEW - 1
    vc.build()
    pg, tg, ps = vc.load()
    dep = vc.departures(ps)
    nleft = dep.group_by("team", "season", "group").agg(n_left=pl.len())
    on_team = ps.select("gsis_id", "team", "season").unique()
    nxt = ps.select("gsis_id", "team", "group", "rank", season=c("season") - 1).filter(c("season") <= vc.LAST_S)
    new = nxt.join(on_team, on=["gsis_id", "team", "season"], how="anti")
    brought = new.group_by("team", "season", "group").agg(new_top=(c("rank") <= c("group").replace_strict(vc.TOPK, return_dtype=pl.Int64)).any())
    grp = nxt.select("team", "season", "group").unique()
    brought = grp.join(brought, on=["team", "season", "group"], how="left").with_columns(c("new_top").fill_null(False))
    se = tg.group_by("team", "season").agg(off=c("off_epa").mean(), de=c("def_epa").mean())
    se2 = se.join(se.select("team", season=c("season") - 1, off_n="off", de_n="de"), on=["team", "season"])
    h = nleft.join(brought, on=["team", "season", "group"]).join(se2, on=["team", "season"])
    h = h.with_columns(d=pl.when(c("group").is_in(list(vc.OFFENSE))).then(c("off_n") - c("off")).otherwise(-(c("de_n") - c("de"))))
    if not OLD:
        h = h.filter(c("season") == NEW - 1)
    value = h.filter(c("new_top"))["d"].mean() - h.filter(~c("new_top"))["d"].mean()
    return float(value), h.height, f"{int(h['new_top'].sum())} brought one in"


# ---------------------------------------------------------------- H165: the score-state tilt stays with the head coach
def h165():
    n7b = patch("retro/batches/n7b.py", [
        ('p = TableSource(seasons=[s]).part("play", "pbp")\n', "p = ALL.filter(c('season').cast(pl.Int32) == s)\n"),
    ], stop="def games()") if False else None
    del n7b
    src = (PROJECTS / "retro/batches/n7b.py").read_text(encoding="utf-8")
    body = src[src.index("def plays()") : src.index("def games()")]
    cols = src[src.index("COLS = [") : src.index("# fmt: skip", src.index("COLS = ["))]
    old = 'p = TableSource(seasons=[s]).part("play", "pbp")'
    assert old in body
    ns: dict = {"pl": pl, "np": np, "c": c}
    exec(cols, ns)
    ns["ALL"] = R.table("play/pbp", ns["COLS"], first=2006).with_columns(c("season").cast(pl.Int32))
    ns["SEASONS"] = list(range(2006, 2025 if OLD else NEW + 1))
    exec(body.replace(old, 'p = ALL.filter(c("season") == s)'), ns)
    d = ns["plays"]().with_columns(c("posteam").replace(M.TEAM_FIX))
    q = d.filter(c("half") == 2, c("sbin").abs() == 2).with_columns(rel=c("risk") - c("risk").mean().over("season", "sbin"))
    a = q.group_by("posteam", "season", "sbin").agg(v=c("rel").mean(), n=pl.len()).filter(c("n") >= 20)
    tl = a.filter(c("sbin") == 2).join(a.filter(c("sbin") == -2), on=["posteam", "season"], suffix="_t").select(team=c("posteam"), season="season", tilt=c("v") - c("v_t"))
    tl = tl.with_columns(c("tilt") - c("tilt").mean().over("season"))
    t = M.team_rows().sort("season", "week")
    ends = t.group_by("team", "season").agg(first=c("coach").first(), last=c("coach").last())
    p = tl.join(tl.select("team", (c("season") - 1).alias("season"), tilt_n="tilt"), on=["team", "season"])
    p = p.join(ends.select("team", "season", "last"), on=["team", "season"]).join(ends.select("team", (c("season") - 1).alias("season"), nxt="first"), on=["team", "season"])
    p = p.filter(c("last") == c("nxt"))
    if not OLD:
        p = p.filter(c("season") == NEW - 1)
    return M.corr(p["tilt"], p["tilt_n"]), p.height, "head coach kept"


# ---------------------------------------------------------------- H382: men in the box with the deep threat on the field
def h382():
    def read(kind, seasons, cols):
        first = min(seasons)
        if kind == "participation":
            d = R.raw(kind, [x if x != "nflverse_game_id" else "game_id" for x in cols] + ["season"], first=first, rename={"nflverse_game_id": "game_id"})
            d = d.rename({"game_id": "nflverse_game_id"}).with_columns(season=c("nflverse_game_id").str.slice(0, 4).cast(pl.Int32))
        elif kind == "rosters":
            d = R.raw("rosters" if OLD else "weekly_rosters", ["season", "gsis_id", "position"], first=first).with_columns(c("season").cast(pl.Int32))
        else:
            d = R.raw(kind, [*cols, "season"], first=first).with_columns(c("season").cast(pl.Int32))
        return d.filter(c("season").is_in(list(seasons))).select([x for x in cols if x != "season"] + ["season"])

    src = (PROJECTS / "war/causal/neighbors/h382.py").read_text(encoding="utf-8")
    src = src[: src.index('def show(e, se):')]
    a, b = src.index("def read(kind, years, cols):"), src.index("i64 = c(")
    src = src[:a] + src[b:]
    for old, new in (("range(2016, 2025)", "PRIOR"), ("range(2017, 2025)", "TEST")):
        assert old in src
        src = src.replace(old, new)
    ns: dict = {"read": read, "PRIOR": range(2016 if OLD else NEW - 1, 2025 if OLD else NEW + 1), "TEST": years(2017)}
    src = src.replace('D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"', "D = None").replace("SEASONS = TEST", "SEASONS = TEST")
    exec(compile(src, "h382", "exec"), ns)
    runs = ns["Design"](ns["d"].filter("run"))
    e, se, *_ = runs.fit("box")
    return float(e), int(len(runs.x)), f"90% {e - 1.645 * se:+.3f} to {e + 1.645 * se:+.3f}"


ROWS = {"H299": (h299, 1), "H306": (h306, -1), "H309": (h309, 1), "H296": (h296, 1), "H215": (h215, 1), "H112": (h112, 1), "H165": (h165, 1), "H382": (h382, -1)}
OLDVAL = {"H299": 0.29, "H306": -0.009, "H309": 0.55, "H296": 0.038, "H215": 0.123, "H112": 0.0095, "H165": 0.08, "H382": -0.014}
