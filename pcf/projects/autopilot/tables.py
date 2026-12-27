# ruff: noqa: E501
"""Builds the saved tables the proof cards read, once each, into outputs/autopilot/tables/<name>/<hash>/.

    PYTHONPATH=src python projects/autopilot/tables.py war|opps|out|plays|men|line_gap

`war`: one row per unit-game (MIXTURE.md's, decides F1170 to F1172) with WAR's shipped columns and
20 columns of pure noise. `opps`: one row per player-game with the next-game forecast shipped before
F1050, F1050's two columns and 20 of noise. `plays` and `men`: the play-level cards' tables
(`on_off.py`), 2016-2024; `men` has each man's label columns from the season before, and 20 random
ones."""

import hashlib
import io
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col
HERE = Path(__file__).resolve().parent
NOISE = 20
FIRST = 2016


def save(name: str, d: pl.DataFrame, noise: bool = True) -> None:
    rng = np.random.default_rng(20261226)
    if noise:
        d = d.with_columns(
            [pl.Series(f"noise{i:02d}", rng.standard_normal(d.height)) for i in range(1, NOISE + 1)]
        )
    buf = io.BytesIO()
    d.write_parquet(buf)
    digest = hashlib.sha1(buf.getvalue()).hexdigest()[:16]
    folder = get_config().zone("outputs") / "autopilot" / "tables" / name / digest
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "table.parquet").write_bytes(buf.getvalue())
    print(
        f"outputs/autopilot/tables/{name}/{digest}/table.parquet  {d.shape}  seasons {d['season'].min()}-{d['season'].max()}"
    )


def war() -> None:
    from pcf.data.gateway import Gateway, TableSource
    from pcf.experts.war import data as D
    from pcf.experts.war import project as P
    from pcf.experts.war import ratings as R

    outputs = get_config().zone("outputs")
    saved = outputs / "war" / "a8774897749247efa568f2b4e8a69108"
    f = D.frames()
    U = P.unit_games(f.plays)
    W = P.weigh(P.lineup(f, U), P.played_from_snaps(f), U)
    m = R.meta(R.on_field(f))
    W = W.join(
        m.select("pid", "side", season=c("season") + 1, n="n", old="team"),
        on=["pid", "season", "side"],
        how="left",
    )
    key = ["game_id", "team", "side"]
    clue = W.group_by(key).agg(
        known=(c("w") * (c("n").fill_null(0) >= 300)).sum() / c("w").sum(),
        stay=(c("w") * (c("old") == c("team")).fill_null(False)).sum() / c("w").sum(),
    )
    u = pl.read_parquet(saved / "units.parquet").select(
        *key, "season", "week", "Pv", "Pg", "P820", "Pgu", "as_of"
    )
    u = u.join(U.select(*key, "uvg", "uv0", "std", "cumK"), on=key).join(clue, on=key)
    games = Gateway(TableSource()).calendar.games.select("game_id", "kickoff")
    u = u.join(games, on="game_id", how="left")
    u = u.with_columns(upd=(c("week") >= 5).cast(pl.Float64) * (c("Pgu") - c("Pg")), cumL=(1 + c("cumK")).log(),
                       known=c("known").fill_null(0), stay=c("stay").fill_null(0))  # fmt: skip
    save("war-units", u.filter(c("season") <= 2024).sort("season", "week", *key))


def opps() -> None:
    sys.path.insert(0, str(HERE.parent / "player-opportunity" / "build3"))
    import common as C

    d, _, base, _ = C.load()
    base = base.select("gsis_id", "game_id", opps_ship="opps_pred")
    hist = (
        get_config().zone("outputs")
        / "player-opportunity"
        / "4acff84698fc42cfa32b43f521be9534"
        / "history.parquet"
    )
    stamp = (
        pl.read_parquet(hist)
        .filter(c("quantity") == "carries")
        .select("gsis_id", "game_id", "as_of")
    )
    u = d.select(
        "gsis_id",
        "game_id",
        "season",
        "week",
        "team",
        "pos",
        "played",
        "kickoff",
        "opps",
        "c_pie",
        "t_pos",
    )
    u = u.join(base, on=["gsis_id", "game_id"]).join(stamp, on=["gsis_id", "game_id"], how="left")
    u = u.filter(c("played") & (c("season") <= 2024) & c("as_of").is_not_null())
    save("player-opps", u.sort("season", "week", "game_id", "gsis_id"))


def regulars_out(f, games: pl.DataFrame) -> pl.DataFrame:
    """(game_id, team, side, grp): position groups with a regular out: at least half the unit's snaps
    in the team's earlier games that season, and not on the active list this game."""
    from pcf.experts.war import project as W

    played = W.played_from_snaps(f)
    total = played.group_by("team", "season", "week", "side").agg(total=c("snaps").max())
    cum = games.join(total.rename({"week": "w2"}), on=["team", "season", "side"]).filter(
        c("w2") < c("week")
    )
    cum = cum.group_by("game_id", "team", "side", "season").agg(T=c("total").sum())
    mine = games.join(
        played.select("pid", "team", "season", "side", "snaps", w2="week"),
        on=["team", "season", "side"],
    ).filter(c("w2") < c("week"))
    mine = (
        mine.group_by("game_id", "team", "side", "season", "pid")
        .agg(s=c("snaps").sum())
        .join(cum, on=["game_id", "team", "side", "season"])
    )
    act = f.roster.filter(c("status") == "ACT").select(pid="gsis_id", game_id="game_id").unique()
    out = mine.filter(c("s") >= 0.5 * c("T")).join(act, on=["pid", "game_id"], how="anti")
    pos = f.positions.unique(["gsis_id", "season"]).select(
        pid="gsis_id", season="season", grp="grp"
    )
    return (
        out.join(pos, on=["pid", "season"], how="left")
        .select("game_id", "team", "side", "grp")
        .unique()
    )


def out() -> None:
    """One row per unit-game: whether a tight end regular is out (`out_te`), for the draft cards."""
    from pcf.experts.war import data as D

    saved = get_config().zone("outputs") / "war" / "a8774897749247efa568f2b4e8a69108"
    u = pl.read_parquet(saved / "units.parquet").select(
        "game_id", "team", "side", "season", "week", "as_of"
    )
    hit = regulars_out(D.frames(), u.drop("as_of")).filter((c("grp") == "TE") & (c("side") == "o"))
    u = u.join(
        hit.select("game_id", "team", "side", out_te=pl.lit(1.0)),
        on=["game_id", "team", "side"],
        how="left",
    )
    save(
        "war-out",
        u.with_columns(c("out_te").fill_null(0.0))
        .filter(c("season") <= 2024)
        .sort("season", "week", "game_id", "team", "side"),
        noise=False,
    )


GROUPS = {
    "interior": ["DT", "NT"], "edge": ["DE", "OLB", "EDGE"], "lb": ["ILB", "MLB", "LB"],
    "db": ["CB", "S", "SS", "FS", "DB", "SAF"], "qb": ["QB"], "rb": ["RB", "HB", "FB"],
    "wr": ["WR"], "te": ["TE"], "ol": ["T", "G", "C", "OT", "OG", "OL"],
}  # fmt: skip
CREDIT = [
    "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id",
    "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id",
]  # fmt: skip
SEASONS = range(2016, 2025)


def _raw(kind: str, season: int, columns: list[str]) -> pl.DataFrame:
    files = sorted(
        (get_config().zone("raw") / "nflverse" / kind / f"season={season}").glob("*.parquet")
    )
    return pl.read_parquet(files[0], columns=columns)


def _plays(season: int) -> pl.DataFrame:
    """projects/shifts/first_look.py's plays and held columns, with both sides' players."""
    b = _raw("pbp", season, [
        "season", "week", "game_id", "play_id", "posteam", "defteam", "down", "ydstogo", "score_differential",
        "game_seconds_remaining", "yardline_100", "play_type", "qb_dropback", "qb_scramble", "no_huddle",
        "run_location", "run_gap", "yards_gained", "epa", "success", "xpass", "qb_kneel", "qb_spike",
    ])  # fmt: skip
    p = _raw("participation", season, [
        "nflverse_game_id", "play_id", "offense_personnel", "defense_personnel", "offense_players",
        "defense_players", "number_of_pass_rushers", "time_to_throw", "was_pressure",
    ]).rename({"nflverse_game_id": "game_id"})  # fmt: skip
    b = b.filter(c("play_type").is_in(["run", "pass"]) & (c("qb_kneel") == 0) & (c("qb_spike") == 0)
                 & c("down").is_not_null() & c("xpass").is_not_null())  # fmt: skip
    b = b.with_columns(c("season", "play_id").cast(pl.Int64)).join(
        p.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"]
    )
    op, dp = c("offense_personnel").fill_null(""), c("defense_personnel").fill_null("")
    dl, db = (dp.str.extract(rf"(\d+) {x}").cast(pl.Int32).fill_null(0) for x in ("DL", "DB"))
    rush = (c("play_type") == "run") & (c("qb_scramble") == 0)
    flag = lambda e: e.fill_null(False).cast(pl.Float64)  # noqa: E731
    num = lambda x: c(x).cast(pl.Float64)  # noqa: E731
    return b.select(
        "season", "week", "game_id", "play_id", "posteam", "defteam",
        c("offense_players").fill_null(""), c("defense_players").fill_null(""),
        dropback=num("qb_dropback"), rush=flag(rush), run=flag(rush),
        inside=flag((c("run_location") == "middle") | (c("run_gap") == "guard")),
        nohud=num("no_huddle"), press=num("was_pressure"), ttt=num("time_to_throw").clip(0, 8),
        blitz=(c("number_of_pass_rushers") >= 5).cast(pl.Float64), yds=num("yards_gained").clip(-5, 20),
        epa=num("epa"), success=num("success"),
        xpass=num("xpass"), xpass2=num("xpass") ** 2,
        down2=flag(c("down") == 2), down3=flag(c("down") == 3), down4=flag(c("down") == 4),
        togo=num("ydstogo").clip(0, 20), third_long=flag((c("down") == 3) & (c("ydstogo") >= 6)),
        score=num("score_differential").fill_null(0) / 10, clock=num("game_seconds_remaining").fill_null(0) / 900,
        field=num("yardline_100") / 50,
        p11=flag(op.str.contains("1 RB, 1 TE")), p12=flag(op.str.contains("1 RB, 2 TE")),
        p2=flag(op.str.contains("2 RB")), p10=flag(op.str.contains("1 RB, 0 TE")),
        **{f"l{i}": flag(dl == i) for i in (1, 2, 3, 5, 6)},
        **{f"b{i}": flag(db == i) for i in (2, 3, 4, 6, 7)},
    )  # fmt: skip


def plays() -> None:
    save(
        "plays",
        pl.concat([_plays(y) for y in SEASONS]).sort("season", "game_id", "play_id"),
        noise=False,
    )


def _gap(p: pl.DataFrame, y: str, kind: str, name: str) -> pl.DataFrame:
    """Each defender's own on/off gap in `y` (off minus on) in one season, same game, off 10-60%,
    plays of `kind` (the dropback or rush flag), shrunk toward 0 by off / (off + 100)."""
    p = p.filter((c("defense_players") != "") & c(y).is_not_null() & (c(kind) == 1))
    long = p.select(
        "game_id", "defteam", "play_id", pid=c("defense_players").str.split(";")
    ).explode("pid")
    span = long.group_by("game_id", "defteam", "pid").agg(
        a=c("play_id").min(), b=c("play_id").max()
    )
    d = span.join(p.select("game_id", "defteam", "play_id", y), on=["game_id", "defteam"])
    d = d.filter(c("play_id").is_between(c("a"), c("b")))
    d = d.join(
        long.select("game_id", "pid", "play_id", on=pl.lit(1)),
        on=["game_id", "pid", "play_id"],
        how="left",
    )
    d = d.with_columns(t=(c("on").is_null()).cast(pl.Float64))
    k = ["game_id", "pid"]
    d = d.filter(c("t").mean().over(k).is_between(0.10, 0.60)).with_columns(
        td=c("t") - c("t").mean().over(k)
    )
    g = d.group_by("pid").agg(
        num=(c("td") * c(y)).sum(), den=(c("td") ** 2).sum(), off=c("t").sum()
    )
    return g.filter(c("den") > 0).select(
        "pid", (c("num") / c("den") * c("off") / (c("off") + 100)).alias(name)
    )


def _teams(p: pl.DataFrame) -> pl.DataFrame:
    """pid, team: every team a man has a play for."""
    sides = (("offense_players", "posteam"), ("defense_players", "defteam"))
    return pl.concat(
        [p.select(pid=c(x).str.split(";"), team=c(t)).explode("pid") for x, t in sides]
    ).unique()


def men() -> None:
    outputs = get_config().zone("outputs")
    war = pl.read_parquet(outputs / "war" / "a8774897749247efa568f2b4e8a69108" / "history.parquet")
    voe = pl.read_parquet(outputs / "voe" / "1ac8bb36ae324e7fb24a2ab84b54a9e6" / "history.parquet")
    group = None
    for name, at in GROUPS.items():
        cond = c("depth_chart_position").is_in(at)
        group = (
            pl.when(cond).then(pl.lit(name))
            if group is None
            else group.when(cond).then(pl.lit(name))
        )
    out = []
    for y in SEASONS:
        r = _raw_roster(y).with_columns(group=group).drop_nulls(["gsis_id", "group"])
        r = r.sort("gsis_id").unique("gsis_id", keep="first", maintain_order=True)
        before = _raw("pbp", y - 1, CREDIT)
        prod = (
            pl.concat([before.select(pid=c(x)) for x in CREDIT])
            .drop_nulls()
            .group_by("pid")
            .agg(prod=pl.len())
        )
        r = r.join(prod, left_on="gsis_id", right_on="pid", how="left").with_columns(
            c("prod").fill_null(0)
        )
        if y > FIRST:
            old = _plays(y - 1)
            snaps = pl.concat(
                [
                    old.select(pid=c(x).str.split(";")).explode("pid")
                    for x in ("offense_players", "defense_players")
                ]
            )
            r = r.join(
                snaps.group_by("pid").agg(snaps=pl.len()),
                left_on="gsis_id",
                right_on="pid",
                how="left",
            )
            r = r.join(
                _gap(old, "press", "dropback", "press_gap"),
                left_on="gsis_id",
                right_on="pid",
                how="left",
            )
            r = r.join(
                _gap(old, "yds", "rush", "run_gap"), left_on="gsis_id", right_on="pid", how="left"
            )
            # stayed: one team for all his plays last season and this one (which men are compared, not a label)
            now = _teams(_plays(y))
            was = _teams(old)
            one = pl.concat([was, now]).unique().group_by("pid").agg(teams=c("team").n_unique())
            one = one.join(was.select("pid").unique(), on="pid", how="semi").join(
                now.select("pid").unique(), on="pid", how="semi"
            )
            r = r.join(
                one.select("pid", stayed=(c("teams") == 1).cast(pl.Int8)),
                left_on="gsis_id",
                right_on="pid",
                how="left",
            )
            r = r.with_columns(c("snaps").fill_null(0))
        else:
            r = r.with_columns(
                snaps=pl.lit(None, pl.UInt32),
                press_gap=pl.lit(None, pl.Float64),
                run_gap=pl.lit(None, pl.Float64),
                stayed=pl.lit(None, pl.Int8),
            )
        for name, src, col in (("war", war, "season_points"), ("voe", voe, "points")):
            v = src.filter(c("season") == y - 1).group_by("gsis_id").agg(c(col).sum().alias(name))
            r = r.join(v, on="gsis_id", how="left")
        out.append(r.with_columns(season=pl.lit(y), from_season=pl.lit(y - 1)))
    d = pl.concat(out, how="diagonal_relaxed").sort("season", "gsis_id")
    ids = d["gsis_id"].unique().sort()
    rng = np.random.default_rng(20261226)
    draws = pl.DataFrame(
        {"gsis_id": ids, **{f"noise{i:02d}": rng.random(len(ids)) for i in range(1, NOISE + 1)}}
    )
    d = d.join(draws, on="gsis_id", how="left", maintain_order="left")
    save(
        "men",
        d.select(
            "season",
            "from_season",
            "gsis_id",
            "group",
            "weight",
            "prod",
            "snaps",
            "war",
            "voe",
            "press_gap",
            # biggest drop in pressure with him off ranks first
            (-c("press_gap")).alias("press_drop"),
            "run_gap",
            "stayed",
            c("^noise.*$"),
        ),
        noise=False,
    )


def line_gap() -> None:
    """I1270, one row per team-season 2018-2024: the defense's pressure rate, WAR's saved line value
    (version 1) of the linemen back with the team, and those linemen's own pressure gap from earlier
    seasons with that team, pooled and pulled hard toward their position's average."""
    from datetime import timedelta

    from pcf.data.gateway import Gateway, TableSource
    from pcf.experts.war import data as D

    sys.path.insert(0, str(HERE.parent / "shifts"))
    import repeat as R

    outputs = get_config().zone("outputs")
    root = outputs.parent
    hist = pl.read_parquet(outputs / "war" / "a8774897749247efa568f2b4e8a69108" / "history.parquet")
    hist = hist.filter(c("group") == "DL")
    plays = _plays_saved(root)
    press = (
        plays.filter((c("dropback") == 1) & c("press").is_not_null())
        .group_by("season", team="defteam")
        .agg(y=c("press").mean())
    )
    mans = (
        plays.filter(c("defense_players") != "")
        .select("season", team="defteam", gsis_id=c("defense_players").str.split(";"))
        .explode("gsis_id")
        .unique()
    )
    one = (
        mans.group_by("season", "gsis_id")
        .agg(n=c("team").len(), team=c("team").first())
        .filter(c("n") == 1)
        .drop("n")
    )
    group = _groups(root)
    seasons = list(range(2018, 2025))
    roster = (
        D.frames(range(2018, 2025))
        .roster.filter((c("week") == 1) & (c("status") == "ACT"))
        .select("season", "team", gsis_id="gsis_id")
        .unique()
    )
    games = Gateway(TableSource()).calendar.games.select(
        "game_id", "season", "kickoff", "home_team", "away_team"
    )
    first = (
        pl.concat([games.select("season", "kickoff", team=x) for x in ("home_team", "away_team")])
        .group_by("season", "team")
        .agg(kickoff=c("kickoff").min())
    )
    spec = {"outcome": "press", "filter": "pass"}
    out = []
    for s in seasons:
        g = R.gaps(spec, root, range(2016, s))  # held effects from earlier seasons only
        k = 10 * g["w"].median()  # one season is about a tenth signal (F1194)
        g = g.join(group, on=["season", "gsis_id"], how="left").join(
            one, on=["season", "gsis_id"], how="inner"
        )
        pooled = g.group_by("gsis_id", "team").agg(
            gap=(c("gap") * c("w")).sum() / c("w").sum(),
            W=c("w").sum(),
            pos=c("pos").sort_by("season").last(),
        )
        mu = pooled.group_by("pos").agg(mu=(c("gap") * c("W")).sum() / c("W").sum())
        pooled = pooled.join(mu, on="pos").with_columns(
            own=(c("gap") - c("mu")) * c("W") / (c("W") + k)
        )
        back = hist.filter(c("season") == s - 1).select(
            "gsis_id", "team", "forward_points", "plays"
        )
        back = back.join(roster.filter(c("season") == s), on=["gsis_id", "team"], how="semi")
        back = back.join(
            pooled.select("gsis_id", "team", "own"), on=["gsis_id", "team"], how="left"
        ).with_columns(c("own").fill_null(0))
        team = back.group_by("team").agg(
            line=c("forward_points").sum(),
            gap=(c("own") * c("plays")).sum() / c("plays").sum(),
            men=pl.len(),
            with_gap=(c("own") != 0).sum(),
        )
        out.append(team.with_columns(season=pl.lit(s, pl.Int32)))
    d = pl.concat(out).join(press, on=["season", "team"]).join(first, on=["season", "team"])
    d = d.with_columns(as_of=c("kickoff") - timedelta(days=1))
    save("line-gap", d.sort("season", "team"), noise=False)
    print(
        d.group_by("season")
        .agg(teams=pl.len(), men=c("men").mean(), with_gap=c("with_gap").mean())
        .sort("season")
    )


def _plays_saved(root: Path) -> pl.DataFrame:
    return pl.read_parquet(root / "outputs/autopilot/tables/plays/9524a1ae5f273a34/table.parquet")


def _groups(root: Path) -> pl.DataFrame:
    men = pl.read_parquet(root / "outputs/autopilot/tables/men/3edeb429baf24816/table.parquet")
    return men.select(c("season").cast(pl.Int32), "gsis_id", pos="group")


def _raw_roster(season: int) -> pl.DataFrame:
    path = sorted(get_config().zone("raw").glob(f"**/*roster*/season={season}/*.parquet"))[0]
    r = pl.read_parquet(path, columns=["gsis_id", "depth_chart_position", "weight"])
    return r.with_columns(c("weight").cast(pl.Float64, strict=False))


if __name__ == "__main__":
    {"war": war, "opps": opps, "out": out, "plays": plays, "men": men, "line_gap": line_gap}[
        sys.argv[1]
    ]()
