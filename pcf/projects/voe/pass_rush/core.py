"""RULES.md's tables, pass-rush credits and statistics. `python .../core.py` builds the tables into
PCF_DATA_DIR/interim/voe_pass_rush/ and prints counts only.

PR_NEW=2024 (default): nothing of 2025 is opened. PR_NEW=2025: the one look; 2025 keeps
regular-season weeks 1-16."""

from __future__ import annotations

import glob
import os
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.voe import data as D
from pcf.experts.voe import values as V

c = pl.col
NEW = int(os.environ.get("PR_NEW", "2024"))
if NEW not in (2024, 2025):
    raise RuntimeError(f"PR_NEW must be 2024 or 2025, not {NEW}")
DATA = Path(os.environ["PCF_DATA_DIR"])
OUT = DATA / "interim" / "voe_pass_rush"
SEASONS = tuple(range(2016, NEW + 1))
PFR_FROM = 2018
DEV = tuple(range(2018, 2024))  # S; outcomes 2019 to 2024
K = 300.0  # VOE's shrink for pass rush, kept for every version
B = 2000
VERSIONS = ("v4", "plain", "press", "press_n", "press_n_hold")


# ---------------------------------------------------------------- reading
def rows(path: str, season: int, columns: list[str], rename: dict | None = None) -> pl.DataFrame:
    """One season's folder, cut to its open weeks (2025: regular-season weeks 1-16)."""
    if season > NEW or "vault" in path or "pfr_season" in path:
        raise RuntimeError(f"not open: {path} {season}")
    files = sorted(glob.glob(str(DATA / path / f"season={season}" / "**" / "*.parquet"), recursive=True))
    lf = pl.concat([pl.scan_parquet(f) for f in files], how="diagonal_relaxed")
    if rename:
        lf = lf.rename(rename, strict=False)
    names = lf.collect_schema().names()
    if season == 2025:
        week = c("week").cast(pl.Int32) if "week" in names else c("game_id").str.slice(5, 2).cast(pl.Int32)
        lf = lf.filter(week <= 16)
    return lf.select(columns).collect()


def season_dropbacks(s: int) -> pl.DataFrame:
    """Every regular-season dropback: pressure (a sack counts, F34), rushers sent, passer, the
    passer's usual time to throw from his OTHER games (never the play's own)."""
    p = rows(
        "raw/nflverse/pbp",
        s,
        ["game_id", "play_id", "week", "season_type", "defteam", "down", "ydstogo", "qb_dropback",
         "qb_kneel", "qb_spike", "two_point_attempt", "sack", "passer_player_id"],  # fmt: skip
    ).filter(
        (c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_kneel") == 0)
        & (c("qb_spike") == 0) & (c("two_point_attempt").fill_null(0) == 0)
    ).with_columns(c("play_id").cast(pl.Int64))  # fmt: skip
    q = rows(
        "raw/nflverse/participation",
        s,
        ["game_id", "play_id", "was_pressure", "number_of_pass_rushers", "time_to_throw"],
        {"nflverse_game_id": "game_id"},
    ).with_columns(c("play_id").cast(pl.Int64))
    p = p.join(q, on=["game_id", "play_id"], how="left")
    r = c("number_of_pass_rushers").cast(pl.Int64)
    p = p.with_columns(
        press=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)),
        sent=pl.when(r >= 1).then(r.clip(3, 6)),
        ttt=pl.when(c("sack") == 0).then(c("time_to_throw").cast(pl.Float64).fill_nan(None)),
    )
    game = p.group_by("passer_player_id", "game_id").agg(t=c("ttt").sum(), k=c("ttt").count())
    tot = game.group_by("passer_player_id").agg(T=c("t").sum(), K=c("k").sum())
    league = float(p["ttt"].mean())
    game = game.join(tot, on="passer_player_id").with_columns(
        hold=pl.when(c("K") - c("k") >= 30).then((c("T") - c("t")) / (c("K") - c("k"))).otherwise(league)
    )
    by_sent = p.drop_nulls(["press", "sent"]).group_by("sent").agg(p_sent=c("press").mean())
    mean_press = float(p["press"].mean())
    p = p.join(game.select("passer_player_id", "game_id", "hold"), on=["passer_player_id", "game_id"], how="left")
    p = p.join(by_sent, on="sent", how="left").with_columns(
        c("p_sent").fill_null(mean_press), c("hold").fill_null(league)
    )
    return p.select("game_id", "play_id", "week", "defteam", "down", "ydstogo", "press", "p_sent", "hold")


def season_plays(s: int) -> pl.DataFrame:
    """VOE's plays (run and pass snaps with outcomes). 2025 has no situation model: its `resid` is
    EPA less the season's mean for the down and distance band."""
    if s <= 2024:
        return pl.read_parquet(D.cache_dir() / "outcomes.parquet").filter(c("season") == s)
    cols = [x for x in D.PBP if x not in ("pcf_cp", "pcf_xyac")]
    p = rows("raw/nflverse/pbp", s, cols)
    p = p.filter(
        (c("season_type") == "REG") & c("play_type").is_in(["run", "pass"])
        & (c("two_point_attempt") == 0) & c("posteam").is_not_null() & c("epa").is_not_null()
    ).with_columns(c("play_id").cast(pl.Int64), pass_=(c("play_type") == "pass").cast(pl.Float64))  # fmt: skip
    p = D.standard_teams(D.standard_teams(p.rename({"pass_": "pass"}), "posteam"), "defteam")
    resid = c("epa") - c("epa").mean().over("down", c("ydstogo").clip(1, 15) // 3)
    return p.with_columns(resid=resid, sresid=resid)


def season_on(s: int, p: pl.DataFrame) -> pl.DataFrame:
    """Who was on defense, joined to VOE's plays."""
    if s <= 2024:
        on = pl.read_parquet(D.cache_dir() / "on_field.parquet")
    else:
        on = rows("tables/player_play/on_field", s, ["game_id", "play_id", "side", "gsis_id", "position"])
        on = on.with_columns(c("play_id").cast(pl.Int64)).unique(["game_id", "play_id", "gsis_id"])
        on = on.with_columns(group=c("position").replace_strict(D.GROUP_OF, default=None))
    on = on.filter((c("side") == "defense") & c("gsis_id").is_not_null() & c("group").is_not_null())
    keep = p.select("game_id", "play_id", "season", "week", "defteam", "play_type", "resid")
    return on.join(keep, on=["game_id", "play_id"])


def build_season(s: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    """man_game (one row per defender and game, pass snaps) and onoff (per man, team and game:
    the unit's pressure and points with him on and off)."""
    p = season_plays(s)
    on = season_on(s, p)
    db = season_dropbacks(s)
    cell = db.drop_nulls("press").group_by("down", band=c("ydstogo").clip(1, 15) // 3).agg(e=c("press").mean())
    db = db.with_columns(band=c("ydstogo").clip(1, 15) // 3).join(cell, on=["down", "band"], how="left")
    db = db.with_columns(press_x=c("press") - c("e"))

    pas = on.filter(c("play_type") == "pass").join(
        db.select("game_id", "play_id", "p_sent", "hold", "press_x"), on=["game_id", "play_id"], how="left"
    )
    pas = pas.with_columns(points=-c("resid"))
    ids = D.RUSH_IDS
    plays = p.filter(c("play_type") == "pass")
    cred = pl.concat(
        [plays.select("game_id", "play_id", gsis_id=k, w=pl.lit(float(w))) for k, w in zip(ids, D.RUSH_W, strict=True)]
    ).drop_nulls("gsis_id")
    cred = cred.group_by("game_id", "play_id", "gsis_id").agg(v4=c("w").sum()).with_columns(hs=pl.lit(1.0))
    # v4's credit counts every credited event of the season, on the field or not (values.credit)
    extra = cred.join(plays.select("game_id", "play_id", "week"), on=["game_id", "play_id"])
    by_game = extra.group_by("gsis_id", "game_id").agg(c("v4").sum(), c("hs").sum())

    g = pas.group_by("gsis_id", "game_id", "week", "defteam").agg(
        n=pl.len(), p_sent=c("p_sent").mean(), hold=c("hold").mean(), position=c("position").mode().sort().first(),
        group=c("group").mode().sort().first(), on_press=c("press_x").sum(), on_np=c("press_x").count(),
        on_points=c("points").sum(),
    )  # fmt: skip
    g = g.join(by_game, on=["gsis_id", "game_id"], how="left").with_columns(c("v4", "hs").fill_null(0.0))

    players = pl.read_parquet(DATA / "raw/nflverse/players/players.parquet", columns=["gsis_id", "pfr_id", "weight", "display_name"])
    g = g.join(players.drop_nulls("gsis_id").unique("gsis_id", keep="first", maintain_order=True), on="gsis_id", how="left")
    if s >= PFR_FROM:
        pfr = rows("raw/nflverse/pfr_week_def", s, ["game_id", "pfr_player_id", "def_pressures"])
        pfr = pfr.drop_nulls("pfr_player_id").group_by("game_id", pfr_id="pfr_player_id").agg(pfr=c("def_pressures").sum())
        g = g.join(pfr, on=["game_id", "pfr_id"], how="left")
        g = g.with_columns(pfr=pl.when(c("pfr_id").is_null()).then(None).otherwise(c("pfr").fill_null(0)).cast(pl.Float64))
    else:
        g = g.with_columns(pfr=pl.lit(None, pl.Float64))

    team = pas.unique(["game_id", "play_id"]).group_by("defteam", "game_id").agg(
        t_n=pl.len(), t_press=c("press_x").sum(), t_np=c("press_x").count(), t_points=c("points").sum()
    )
    g = g.join(team, on=["defteam", "game_id"], how="left").with_columns(season=pl.lit(s))
    return g.sort("gsis_id", "week")


def build() -> pl.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for s in SEASONS:
        out.append(build_season(s))
        print("built", s, out[-1].height, flush=True)
    g = pl.concat(out, how="diagonal_relaxed")
    g.write_parquet(OUT / f"man_game_{NEW}.parquet")
    return g


def games() -> pl.DataFrame:
    return pl.read_parquet(OUT / f"man_game_{NEW}.parquet")


def men_table(g: pl.DataFrame) -> pl.DataFrame:
    """One row per defender-season: pass snaps, main team, front group (edge or interior)."""
    team = g.group_by("gsis_id", "season", "defteam").agg(k=c("n").sum()).sort("k", "defteam")
    team = team.group_by("gsis_id", "season", maintain_order=True).agg(team=c("defteam").last())
    m = g.sort("gsis_id", "season", "week").group_by("gsis_id", "season", maintain_order=True).agg(
        name=c("display_name").first(), weight=c("weight").first(), position=c("position").mode().sort().first(),
        group=c("group").mode().sort().first(), snaps=c("n").sum(), hs=c("hs").sum(), v4=c("v4").sum(),
        pfr=c("pfr").sum(), no_pfr=c("pfr").is_null().all(),
    )  # fmt: skip
    front = (
        pl.when(c("position").is_in(["DT", "NT"]) | ((c("position") == "DE") & (c("weight") >= 280))).then(pl.lit("interior"))
        .when((c("position") == "DE") | ((c("position") == "OLB") & (c("weight") >= 240))).then(pl.lit("edge"))
    )  # fmt: skip
    return m.join(team, on=["gsis_id", "season"]).with_columns(grp=front).sort("season", "gsis_id")


# ---------------------------------------------------------------- the versions
def with_credit(g: pl.DataFrame, base: str) -> pl.DataFrame:
    """`cr`: each man-game's credit, in hit-or-sack units. v4: sacks and hits as VOE weighs them.
    plain: half the hit-or-sack plays, half PFR's pressures. press: PFR's pressures alone. Where PFR
    has no number (before 2018, or no PFR id), the hit-or-sack plays stand in."""
    if base == "v4":
        return g.with_columns(cr=c("v4"))
    scale = g.filter(c("pfr").is_not_null()).group_by("season").agg(r=c("hs").sum() / c("pfr").sum())
    g = g.join(scale, on="season", how="left")
    units = c("pfr") * c("r")
    if base == "plain":
        cr = pl.when(c("pfr").is_not_null()).then(0.5 * c("hs") + 0.5 * units).otherwise(c("hs"))
    else:
        cr = pl.when(c("pfr").is_not_null()).then(units).otherwise(c("hs"))
    return g.with_columns(cr=cr).drop("r")


def slopes(g: pl.DataFrame, upto: int, use: list[str]) -> dict[str, float]:
    """How much a front man's own credit a snap moves, as a share of its average, per unit of the
    game's mix (`p_sent`: the league pressure rate at the numbers sent; `hold`: seconds), within the
    man and season, seasons PFR_FROM to `upto`."""
    x = g.filter((c("season") >= PFR_FROM) & (c("season") <= max(upto, PFR_FROM)) & c("group").is_in(["DL", "LB"]) & (c("n") >= 10))
    x = x.filter(c("n").sum().over("gsis_id", "season") >= 100).with_columns(y=c("cr") / c("n"))
    dm = [(c(k) - (c(k) * c("n")).sum().over("gsis_id", "season") / c("n").sum().over("gsis_id", "season")).alias(k) for k in ["y", *use]]
    d = x.with_columns(dm)
    w = np.sqrt(d["n"].to_numpy().astype(float))
    X = d.select(use).to_numpy() * w[:, None]
    b = np.linalg.lstsq(X, d["y"].to_numpy() * w, rcond=None)[0]
    mean = float(x["cr"].sum() / x["n"].sum())
    return {k: float(v) / mean for k, v in zip(use, b, strict=True)}


ADJUST = {"press_n": ["p_sent"], "press_n_hold": ["p_sent", "hold"]}


def season_credit(g: pl.DataFrame, version: str, base: str = "press", log: dict | None = None) -> pl.DataFrame:
    """gsis_id, season, cr, n: each defender's season credit under `version`. An adjusted version
    takes off what the game's mix says an average man of his group would have gained or lost:
    group rate x his snaps x slope x (mix - the season's mean)."""
    use = ADJUST.get(version)
    x = with_credit(g, base if use else version)
    out = []
    for s in sorted(x["season"].unique().to_list()):
        d = x.filter(c("season") == s)
        if use:
            b = slopes(x, s, use)
            if log is not None:
                log[(version, s)] = b
            mean = {k: float((d[k] * d["n"]).sum() / d["n"].sum()) for k in use}
            lr = d.group_by("group").agg(lr=c("cr").sum() / c("n").sum())
            shift = sum((b[k] * (c(k) - mean[k]) for k in use), pl.lit(0.0))
            d = d.join(lr, on="group").with_columns(cr=c("cr") - c("lr") * c("n") * shift)
        out.append(d.group_by("gsis_id", "season").agg(c("cr").sum(), c("n").sum()))
    return pl.concat(out)


def info(g: pl.DataFrame) -> pl.DataFrame:
    """VOE's `player_info` group: the man's most common group on any defensive snap. Taken from
    VOE's own on-field map for 2016-2024, from the man-game table for 2025."""
    on = pl.read_parquet(D.cache_dir() / "on_field.parquet").filter(c("group").is_not_null())
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet", columns=["game_id", "play_id", "season"])
    out = V.player_info(on.join(p, on=["game_id", "play_id"])).select("gsis_id", "season", "group")
    new = g.filter(c("season") > 2024).group_by("gsis_id", "season").agg(group=c("group").mode().sort().first())
    return pl.concat([out, new], how="vertical_relaxed")


def values(g: pl.DataFrame, inf: pl.DataFrame, version: str, base: str = "press", k: float = K, log: dict | None = None) -> pl.DataFrame:
    """gsis_id, season, v, n: VOE's pass-rush value (events over the group's rate, per snap,
    shrunk with k)."""
    t = season_credit(g, version, base, log).join(inf, on=["gsis_id", "season"], how="left")
    lg = t.group_by("season", "group").agg(lr=c("cr").sum() / c("n").sum())
    t = t.join(lg, on=["season", "group"])
    return t.select("gsis_id", "season", v=(c("cr") - c("lr") * c("n")) / (c("n") + k), n=c("n").cast(pl.Float64)).sort("season", "gsis_id")


def ratings(g: pl.DataFrame, base: str = "press", log: dict | None = None) -> dict[str, pl.DataFrame]:
    """Every version's values. `base`: the credit the two adjusted versions sit on."""
    inf = info(g)
    return {v: values(g, inf, v, base, log=log) for v in VERSIONS}


# ---------------------------------------------------------------- the movers' tables
def z(col: str, over=("season", "grp")) -> pl.Expr:
    return (c(col) - c(col).mean().over(over)) / c(col).std().over(over)


def onoff(g: pl.DataFrame) -> pl.DataFrame:
    """Per man, season and team: the unit's pressure (over its down-and-distance expectation) and
    points saved a dropback, with him on less off, in the games he played."""
    a = g.group_by("gsis_id", "season", "defteam").agg(
        on_n=c("n").sum(), on_press=c("on_press").sum(), on_np=c("on_np").sum(), on_points=c("on_points").sum(),
        t_n=c("t_n").sum(), t_press=c("t_press").sum(), t_np=c("t_np").sum(), t_points=c("t_points").sum(),
    )  # fmt: skip
    a = a.with_columns(off_n=c("t_n") - c("on_n"), off_np=c("t_np") - c("on_np"))
    return a.with_columns(
        d_press=c("on_press") / c("on_np") - (c("t_press") - c("on_press")) / c("off_np"),
        d_points=c("on_points") / c("on_n") - (c("t_points") - c("on_points")) / c("off_n"),
        w=c("on_n") * c("off_n") / (c("on_n") + c("off_n")),
    )


def pairs(g: pl.DataFrame, rat: dict[str, pl.DataFrame], seasons=DEV) -> pl.DataFrame:
    """One row per front man with 150+ pass snaps in S and S+1: each version's rating z (season S,
    within edge or interior) and season S+1's outcomes. `mover`: a new main team."""
    men = men_table(g)
    r = men.filter((c("snaps") >= 150) & c("grp").is_not_null() & c("season").is_in(list(seasons)))
    r = r.select("gsis_id", "season", "grp", "name", "team", "snaps")
    for name, v in rat.items():
        r = r.join(v.select("gsis_id", "season", c("v").alias(name)), on=["gsis_id", "season"], how="left")
    r = r.with_columns([z(name).alias(f"z_{name}") for name in rat])
    nxt = men.filter(c("snaps") >= 150).select(
        "gsis_id", season=c("season") - 1, team1="team", snaps1="snaps", hs1=c("hs") / c("snaps"),
        pfr1=pl.when(~c("no_pfr")).then(c("pfr") / c("snaps")),
    )  # fmt: skip
    x = r.join(nxt, on=["gsis_id", "season"]).filter(c("pfr1").is_not_null())
    oo = onoff(g).select("gsis_id", season=c("season") - 1, team1="defteam", d_press="d_press", d_points="d_points", w="w", off_n="off_n", on_n="on_n")
    x = x.join(oo, on=["gsis_id", "season", "team1"], how="left")
    x = x.with_columns(y_hs=z("hs1"), y_pfr=z("pfr1"), mover=c("team") != c("team1"))
    return x.sort("season", "gsis_id")


def draws(cluster: np.ndarray, reps: int = B, seed: int = 7) -> np.ndarray:
    """reps x rows: how often each row's cluster (team) is drawn."""
    _, ix = np.unique(cluster, return_inverse=True)
    n = ix.max() + 1
    counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=reps)
    return counts[:, ix].astype(float)


def corr(W: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    s = W.sum(1)
    mx, my = W @ x / s, W @ y / s
    cov = W @ (x * y) / s - mx * my
    return cov / np.sqrt((W @ (x * x) / s - mx**2) * (W @ (y * y) / s - my**2))


def score(x: pl.DataFrame, names: list[str], ys: list[str], weight: str | None = None, cluster: str = "team1") -> dict:
    """Each rating's mean correlation with the outcomes: element 0 is the data, the rest draws of
    whole teams."""
    base = x[weight].to_numpy().astype(float) if weight else np.ones(x.height)
    W = np.vstack([base, draws(x[cluster].to_numpy()) * base])
    return {n: np.mean([corr(W, x[n].to_numpy().astype(float), x[y].to_numpy().astype(float)) for y in ys], axis=0) for n in names}


def iv(a: np.ndarray, scale: float = 1.0, digits: int = 3) -> str:
    lo, hi = np.quantile(a[1:], [0.05, 0.95])
    return f"{scale * a[0]:+.{digits}f} ({scale * lo:+.{digits}f} to {scale * hi:+.{digits}f})"


def team_rows(x: pl.DataFrame) -> pl.DataFrame:
    """The rows outcome B can use: on for 150+ of the team's dropbacks in his games, off for 50+."""
    return x.filter((c("on_n") >= 150) & (c("off_n") >= 50))


def game_rows(x: pl.DataFrame, g: pl.DataFrame) -> pl.DataFrame:
    """The scored men's S+1 games with 10+ pass snaps, each rate z'd within season and group."""
    gm = g.filter((c("n") >= 10) & c("pfr").is_not_null()).select("gsis_id", season=c("season") - 1, snaps="n", g_hs=c("hs") / c("n"), g_pfr=c("pfr") / c("n"))
    out = x.join(gm, on=["gsis_id", "season"])
    for k in ("g_hs", "g_pfr"):
        w = c("snaps").sum().over("season", "grp")
        mean = (c(k) * c("snaps")).sum().over("season", "grp") / w
        sd = (((c(k) - mean) ** 2 * c("snaps")).sum().over("season", "grp") / w).sqrt()
        out = out.with_columns(((c(k) - mean) / sd).alias(k))
    return out.sort("season", "gsis_id")


def main() -> None:
    g = build()
    men = men_table(g)
    print("\ncounts (no outcome is compared with any rating)")
    front = men.filter(c("grp").is_not_null() & (c("snaps") >= 150))
    for s in range(PFR_FROM, NEW + 1):
        d = g.filter(c("season") == s)
        no_id = float(d.filter(c("pfr").is_null())["n"].sum() / d["n"].sum())
        print(f"  {s}: defender-games {d.height}, pass snaps with no PFR id {100 * no_id:.2f}%, front men with 150+ pass snaps {front.filter(c('season') == s).height}")
    nxt = front.select("gsis_id", season=c("season") - 1, team1="team")
    p = front.join(nxt, on=["gsis_id", "season"]).filter(c("season").is_in(list(DEV)))
    mv = p.filter(c("team") != c("team1"))
    print(f"  pairs S 2018-2023: {p.height}; movers {mv.height}: " + str(dict(sorted(mv['season'].value_counts().iter_rows()))))
    oo = onoff(g).join(mv.select("gsis_id", season=c("season") + 1, defteam="team1"), on=["gsis_id", "season", "defteam"])
    ok = oo.filter((c("on_n") >= 150) & (c("off_n") >= 50))
    print(f"  movers usable for the team outcome (150+ on, 50+ off): {ok.height}; median dropbacks off {oo['off_n'].median():.0f}, on {oo['on_n'].median():.0f}")


if __name__ == "__main__":
    main()
