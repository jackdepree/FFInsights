# ruff: noqa: E501
"""The table for cards I1271 and I1290: WAR's shipped weekly unit forecast and the two challengers,
one row a unit-game. It makes forecasts and never scores them.

    PCF_DATA_DIR=<data> PYTHONPATH=src python -X utf8 projects/autopilot/war_forecasts.py

- `shipped`: version 6's forecast (version 5 on offense), rebuilt here and checked against the run.
- `plain`: the same chain with a plain quarterback record in the seat (I1271).
- `onmiss`: the unit keeps its own weight and the opponent is fitted on its earlier misses (I1290);
  `copy_01`..`copy_19` are `onmiss` with opponents shuffled within season and side.
Every weight is fitted on earlier seasons only."""

import glob

import numpy as np
import polars as pl
from tables import save

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.experts.war import gate as G
from pcf.experts.war import opponent as OPP
from pcf.experts.war import seat as SEAT

c = pl.col
RUN = "512204a58412447b8007a66f7612737f"
UNITS = "outputs/war/5d09b4c8172542b59b8edde1d1ac6235/units_full.parquet"  # its predictors are version 6's, 2017 on
COLS = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", "qb"]
WALK = range(2018, 2025)
PULL = 300  # dropbacks of the average passer mixed into a quarterback's record
KEYS = ["game_id", "team", "side"]


def plain_records(seats: pl.DataFrame, games: pl.DataFrame) -> pl.DataFrame:
    """game_id, team, plain: the expected starter's earlier points a dropback (EPA), a season's age
    halving each, pulled by PULL dropbacks of the league's own earlier average."""
    files = [sorted((get_config().zone("raw") / "nflverse" / "pbp" / f"season={y}").glob("*.parquet"))[-1] for y in range(2014, 2025)]
    p = pl.concat([pl.read_parquet(f, columns=["season", "week", "qb_dropback", "qb_epa", "id"]) for f in files], how="vertical_relaxed")
    p = p.filter((c("qb_dropback") == 1) & c("qb_epa").is_not_null() & c("id").is_not_null())
    g = p.group_by(c("season").cast(pl.Int64), c("week").cast(pl.Int64), "id").agg(e=c("qb_epa").sum(), n=pl.len())
    g = g.sort("season", "week", "id")
    season, week, ids = g["season"].to_numpy(), g["week"].to_numpy(), g["id"].to_numpy()
    e, n = g["e"].to_numpy(), g["n"].to_numpy().astype(float)
    league: dict[tuple[int, int], float] = {}
    out = []
    want = seats.join(games, on=["game_id", "team"]).select("game_id", "team", "qb_id", "season", "week")
    for game, team, qb, s, w in want.iter_rows():
        before = (season < s) | ((season == s) & (week < w))
        k = 0.5 ** (s - season)
        if (s, w) not in league:
            league[s, w] = float((k * e)[before].sum() / (k * n)[before].sum())
        mine = before & (ids == qb)
        out.append((game, team, float(((k * e)[mine].sum() + PULL * league[s, w]) / ((k * n)[mine].sum() + PULL))))
    return pl.DataFrame(out, schema=["game_id", "team", "plain"], orient="row")


def chain(units: pl.DataFrame) -> pl.DataFrame:
    """Version 5's walk-forward forecast, then version 6's opponent step on defenses."""
    fc = G.walk_forward(units, COLS, list(WALK), side=True).drop_nulls("pred")
    fc = fc.with_columns(mean=c("pred"), q10=c("pred"), q50=c("pred"), q90=c("pred"))
    return OPP.add(fc)


def on_misses(fc: pl.DataFrame, shuffle: int | None = None) -> np.ndarray:
    """own + a + b*opp (+ c*opp_qb on defense), a, b, c fitted on earlier seasons' misses of `own`."""
    x = OPP.attach(fc.drop("own", "own_q10", "own_q50", "own_q90", "opp", "opp_qb", strict=False))
    season, side = x["season"].to_numpy(), x["side"].to_numpy()
    y, own = x["uvg"].to_numpy().astype(float), x["own"].to_numpy().astype(float)
    opp = x["opp"].to_numpy().astype(float).copy()
    qb = x["opp_qb"].fill_null(0).to_numpy().astype(float).copy()
    if shuffle is not None:
        rng = np.random.default_rng(shuffle)
        for s in np.unique(season):
            for a in np.unique(side):
                q = np.flatnonzero((season == s) & (side == a) & ~np.isnan(opp))
                p = rng.permutation(q)
                opp[q], qb[q] = opp[p], qb[p]
    new = own.copy()
    known = ~np.isnan(opp)
    for a in ("o", "d"):
        for s in range(OPP.FIRST_OPPONENT, 2025):
            cols = [opp] + ([qb] if a == "d" and s >= OPP.FIRST_QB else [])
            X = np.column_stack([np.ones(len(y)), *cols])
            tr, te = known & (side == a) & (season < s), known & (side == a) & (season == s)
            if tr.any() and te.any():
                new[te] = own[te] + X[te] @ np.linalg.lstsq(X[tr], (y - own)[tr], rcond=None)[0]
    return new


def main() -> None:
    root = get_config().zone("outputs").parent
    saved = pl.read_parquet(glob.glob(str(root / "outputs" / "war" / RUN / "units.parquet"))[0])
    units = pl.read_parquet(root / UNITS).filter(c("season").is_between(2017, 2024) & c("uv0").is_not_null())
    units = units.select(*KEYS, "season", "week", "uvg", "uv0", "std", "Pv", "Pg", "P820", "Pgu")
    kick = Gateway().view(END_OF_TIME, "retrospective", {"team_game": ("schedule",)}).table("team_game", seasons=list(range(2017, 2025)))
    units = units.join(kick.filter(c("home")).select("game_id", "kickoff"), on="game_id", how="left")
    assert units["kickoff"].null_count() == 0
    seats = SEAT.seats(2017, 2024)
    units = SEAT.add(units, seats).sort("season", "week", *KEYS)

    shipped = chain(units)
    check = shipped.join(saved.select(*KEYS, saved="mean"), on=KEYS)
    gap = float((check["mean"] - check["saved"]).abs().max())
    print(f"shipped forecast rebuilt: largest difference from run {RUN[:8]} is {gap:.1e} over {check.height:,} unit-games")
    assert gap < 1e-8

    seats = seats.select("game_id", "team", "qb_id")
    games = units.filter(c("side") == "o").select("game_id", "team", "season", "week")
    plain = plain_records(seats, games)
    swapped = units.join(plain, on=["game_id", "team"], how="left", maintain_order="left")
    swapped = swapped.with_columns(qb=pl.when(c("side") == "o").then(c("plain").fill_null(0.0)).otherwise(0.0)).drop("plain")
    other = chain(swapped)

    out = shipped.select(*KEYS, "season", "week", "uvg", "kickoff", shipped="mean")
    out = out.join(other.select(*KEYS, plain="mean"), on=KEYS, how="left", maintain_order="left")
    fc = shipped.select(*KEYS, "season", "week", "uvg", "qb", "q10", "q50", "q90", mean=c("own"))
    new = {"onmiss": on_misses(fc)} | {f"copy_{i:02d}": on_misses(fc, shuffle=i) for i in range(1, 20)}
    attached = OPP.attach(fc).select(KEYS).with_columns([pl.Series(k, v) for k, v in new.items()])
    out = out.join(attached, on=KEYS, how="left", maintain_order="left")
    assert out.null_count().sum_horizontal().item() == 0
    out = out.with_columns(as_of=c("kickoff") - pl.duration(hours=1)).sort("season", "week", *KEYS)
    save("war-forecasts", out, noise=False)


if __name__ == "__main__":
    main()
