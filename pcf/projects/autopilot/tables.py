# ruff: noqa: E501
"""Builds the saved tables the proof cards read, once each, into outputs/autopilot/tables/<name>/<hash>/.

    PYTHONPATH=src python projects/autopilot/tables.py war|opps|out

`war`: one row per unit-game (MIXTURE.md's, decides F1170 to F1172) with WAR's shipped columns and
20 columns of pure noise. `opps`: one row per player-game with the next-game forecast shipped before
F1050, F1050's two columns and 20 of noise."""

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


def save(name: str, d: pl.DataFrame, noise: bool = True) -> None:
    rng = np.random.default_rng(20261226)
    if noise:
        d = d.with_columns([pl.Series(f"noise{i:02d}", rng.standard_normal(d.height)) for i in range(1, NOISE + 1)])
    buf = io.BytesIO()
    d.write_parquet(buf)
    digest = hashlib.sha1(buf.getvalue()).hexdigest()[:16]
    folder = get_config().zone("outputs") / "autopilot" / "tables" / name / digest
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "table.parquet").write_bytes(buf.getvalue())
    print(f"outputs/autopilot/tables/{name}/{digest}/table.parquet  {d.shape}  seasons {d['season'].min()}-{d['season'].max()}")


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
    W = W.join(m.select("pid", "side", season=c("season") + 1, n="n", old="team"), on=["pid", "season", "side"], how="left")
    key = ["game_id", "team", "side"]
    clue = W.group_by(key).agg(
        known=(c("w") * (c("n").fill_null(0) >= 300)).sum() / c("w").sum(),
        stay=(c("w") * (c("old") == c("team")).fill_null(False)).sum() / c("w").sum(),
    )
    u = pl.read_parquet(saved / "units.parquet").select(*key, "season", "week", "Pv", "Pg", "P820", "Pgu", "as_of")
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
    hist = get_config().zone("outputs") / "player-opportunity" / "4acff84698fc42cfa32b43f521be9534" / "history.parquet"
    stamp = pl.read_parquet(hist).filter(c("quantity") == "carries").select("gsis_id", "game_id", "as_of")
    u = d.select("gsis_id", "game_id", "season", "week", "team", "pos", "played", "kickoff", "opps", "c_pie", "t_pos")
    u = u.join(base, on=["gsis_id", "game_id"]).join(stamp, on=["gsis_id", "game_id"], how="left")
    u = u.filter(c("played") & (c("season") <= 2024) & c("as_of").is_not_null())
    save("player-opps", u.sort("season", "week", "game_id", "gsis_id"))


def regulars_out(f, games: pl.DataFrame) -> pl.DataFrame:
    """(game_id, team, side, grp): position groups with a regular out: at least half the unit's snaps
    in the team's earlier games that season, and not on the active list this game."""
    from pcf.experts.war import project as W

    played = W.played_from_snaps(f)
    total = played.group_by("team", "season", "week", "side").agg(total=c("snaps").max())
    cum = games.join(total.rename({"week": "w2"}), on=["team", "season", "side"]).filter(c("w2") < c("week"))
    cum = cum.group_by("game_id", "team", "side", "season").agg(T=c("total").sum())
    mine = games.join(played.select("pid", "team", "season", "side", "snaps", w2="week"), on=["team", "season", "side"]).filter(c("w2") < c("week"))
    mine = mine.group_by("game_id", "team", "side", "season", "pid").agg(s=c("snaps").sum()).join(cum, on=["game_id", "team", "side", "season"])
    act = f.roster.filter(c("status") == "ACT").select(pid="gsis_id", game_id="game_id").unique()
    out = mine.filter(c("s") >= 0.5 * c("T")).join(act, on=["pid", "game_id"], how="anti")
    pos = f.positions.unique(["gsis_id", "season"]).select(pid="gsis_id", season="season", grp="grp")
    return out.join(pos, on=["pid", "season"], how="left").select("game_id", "team", "side", "grp").unique()


def out() -> None:
    """One row per unit-game: whether a tight end regular is out (`out_te`), for the draft cards."""
    from pcf.experts.war import data as D

    saved = get_config().zone("outputs") / "war" / "a8774897749247efa568f2b4e8a69108"
    u = pl.read_parquet(saved / "units.parquet").select("game_id", "team", "side", "season", "week", "as_of")
    hit = regulars_out(D.frames(), u.drop("as_of")).filter((c("grp") == "TE") & (c("side") == "o"))
    u = u.join(hit.select("game_id", "team", "side", out_te=pl.lit(1.0)), on=["game_id", "team", "side"], how="left")
    save("war-out", u.with_columns(c("out_te").fill_null(0.0)).filter(c("season") <= 2024).sort("season", "week", "game_id", "team", "side"), noise=False)


if __name__ == "__main__":
    {"war": war, "opps": opps, "out": out}[sys.argv[1]]()
