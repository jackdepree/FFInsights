"""Measure every cell (METHOD.md) the same way. Writes cells_open.csv (train and tune),
sealed/final_values.parquet and sealed/final_easy.parquet (the final part). Nothing about a final
value is printed: only the sealed files' row counts.

Needs PYTHONPATH=pcf/src and the _cache tables from tables.py."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import numpy as np
import polars as pl

from pcf.validation.owners import main_team

import stat_list

c = pl.col
HERE = Path(__file__).resolve().parent
CACHE = HERE / "_cache"
SEALED = HERE / "sealed"
DRAWS = 200
MIN_UNITS = {"within": 50, "next": 50, "moved": 30, "inherit": 30, "forecast": 300}
SEATS = {"QB": 1, "RB": 2, "WR": 3, "TE": 1, "DL": 4, "LB": 3, "DB": 4, "K": 1, "P": 1, "OL": 5}


def volume(pos: str) -> pl.Expr:
    """The season volume that ranks a team's seats at a position."""
    n = lambda x: c(x).fill_null(0)
    return {"QB": n("db"), "RB": n("car") + n("rec"), "WR": n("rec"), "TE": n("rec"),
            "DL": n("tkl"), "LB": n("tkl"), "DB": n("tkl"), "OL": n("off_snap") + n("g"),
            "K": n("fga") + n("xpa"), "P": n("punts")}[pos]


def yards(pos: str) -> pl.Expr:
    """The next game's yards a forecast is scored against."""
    n = lambda x: c(x).fill_null(0)
    return {"QB": n("pa_yd") + n("ru_yd"), "RB": n("ru_yd") + n("rec_yd"), "WR": n("rec_yd"),
            "TE": n("rec_yd"), "DL": n("opp_yd"), "LB": n("opp_yd"), "DB": n("opp_yd"),
            "OL": n("own_yd"), "K": 3 * n("fgm") + n("xpm"), "P": n("punt_net"),
            "TEAM_O": n("t_yd"), "TEAM_D": n("t_yd")}[pos]


def corr_se(x: np.ndarray, y: np.ndarray, cluster: np.ndarray, rng) -> tuple[float, float, int]:
    """r, its bootstrap se (resampling clusters) and the number of clusters."""
    _, inv = np.unique(cluster, return_inverse=True)
    k = inv.max() + 1
    stats = np.zeros((k, 6))
    for j, v in enumerate((np.ones_like(x), x, y, x * x, y * y, x * y)):
        stats[:, j] = np.bincount(inv, weights=v, minlength=k)

    def r_of(s):
        n, sx, sy, sxx, syy, sxy = s.T
        with np.errstate(invalid="ignore", divide="ignore"):
            return (sxy - sx * sy / n) / np.sqrt((sxx - sx * sx / n) * (syy - sy * sy / n))

    r = float(r_of(stats.sum(0)))
    w = rng.multinomial(k, np.full(k, 1 / k), size=DRAWS)
    boot = r_of(w @ stats)
    boot = boot[np.isfinite(boot)]
    se = float(np.std(boot)) if len(boot) > DRAWS // 2 else float("nan")
    return r, se, int(k)


def pair_cell(frame: pl.DataFrame, x: str, y: str, cluster: str, q: str, rng) -> dict | None:
    f = frame.filter(c(x).is_finite() & c(y).is_finite())
    if f.height < MIN_UNITS[q]:
        return None
    xv, yv = f[x].to_numpy().astype(float), f[y].to_numpy().astype(float)
    if np.std(xv) < 1e-12 or np.std(yv) < 1e-12:
        return None
    units = f[cluster].to_numpy()
    if q == "forecast" and len(np.unique(units)) < 30:
        return None
    r, se, k = corr_se(xv, yv, units, rng)
    if not (np.isfinite(r) and np.isfinite(se)):
        return None
    return {"r": r, "se": se, "n": f.height, "units": k}


def demean(f: pl.DataFrame, cols: list[str], by: str) -> pl.DataFrame:
    return f.with_columns([(c(x) - c(x).mean().over(by)).alias(x) for x in cols])


def cells_for(rows: pl.DataFrame, pos: str, floor: float, seats: pl.DataFrame | None,
              rng) -> dict[str, dict]:
    """`rows`: unit-game rows of one position and era with unit, season, week, num, den, y
    (the game's yards) and, for players, team; for teams, coach."""
    team = pos.startswith("TEAM")
    rows = rows.filter(c("num").is_not_null() & c("den").is_not_null() & c("num").is_finite())
    if rows.height == 0:
        return {}
    out = {}
    s = rows.group_by("unit", "season").agg(
        c("num").sum(), c("den").sum(),
        num_odd=c("num").filter(c("week") % 2 == 1).sum(),
        den_odd=c("den").filter(c("week") % 2 == 1).sum(),
        num_even=c("num").filter(c("week") % 2 == 0).sum(),
        den_even=c("den").filter(c("week") % 2 == 0).sum(),
        **({"coach": c("coach").mode().sort().first()} if team else {}),
    ).filter((c("den") >= floor) & (c("den") > 0))
    if s.height == 0:
        return {}
    s = s.with_columns(rate=c("num") / c("den"))

    half = max(floor / 5, 1e-9)
    w = s.filter((c("den_odd") >= half) & (c("den_even") >= half)).with_columns(
        odd=c("num_odd") / c("den_odd"), even=c("num_even") / c("den_even"))
    got = pair_cell(demean(w, ["odd", "even"], "season"), "odd", "even", "unit", "within", rng)
    if got:
        out["within"] = got

    s = demean(s, ["rate"], "season")
    if not team:
        s = s.join(seats, on=["unit", "season"], how="left")
    nxt = s.select("unit", (c("season") - 1).alias("season"), y="rate",
                   **({"coach_n": c("coach")} if team else {"team_n": c("team")}))
    p = s.join(nxt, on=["unit", "season"]).rename({"rate": "x"})
    if team:
        groups = {"next": p.filter(c("coach") == c("coach_n")),
                  "inherit": p.filter(c("coach") != c("coach_n"))}
        for q, g in groups.items():
            got = pair_cell(g, "x", "y", "unit", q, rng)
            if got:
                out[q] = got
    else:
        for q, g in (("next", p.filter(c("team") == c("team_n"))),
                     ("moved", p.filter(c("team") != c("team_n")))):
            got = pair_cell(g, "x", "y", "unit", q, rng)
            if got:
                out[q] = got
        # the new man in the same seat: the old occupant's s against another player's s+1
        seat = s.filter(c("rank").is_not_null() & (c("rank") <= SEATS[pos]))
        after = seat.select("team", "rank", (c("season") - 1).alias("season"), y="rate",
                            unit_n="unit")
        h = seat.join(after, on=["team", "rank", "season"]).filter(c("unit") != c("unit_n"))
        got = pair_cell(h.rename({"rate": "x"}), "x", "y", "team", "inherit", rng)
        if got:
            out["inherit"] = got

    g = rows.filter(c("den") > 0).sort("unit", "season", "week").with_columns(
        cn=c("num").cum_sum().over("unit", "season") - c("num"),
        cd=c("den").cum_sum().over("unit", "season") - c("den"),
        before=c("unit").cum_count().over("unit", "season") - 1)
    g = g.filter((c("before") >= 3) & (c("cd") >= floor / 4) & (c("cd") > 0))
    g = g.with_columns(x=c("cn") / c("cd"), y=c("y").cast(pl.Float64))
    got = pair_cell(demean(g, ["x", "y"], "season"), "x", "y", "unit", "forecast", rng)
    if got:
        out["forecast"] = got
    return out


def load_tables() -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    players = pl.read_parquet(CACHE / "players.parquet")
    teams = pl.read_parquet(CACHE / "teams.parquet")
    assert players["season"].max() <= 2024 and teams["season"].max() <= 2024
    allowed = teams.filter(c("side") == "D").select("team", "game_id", opp_yd="t_yd")
    own = teams.filter(c("side") == "O").select("team", "game_id", own_yd="t_yd")
    players = players.join(allowed, on=["team", "game_id"], how="left") \
                     .join(own, on=["team", "game_id"], how="left")
    roster = players.select("gsis_id", "season", "team", c("pos").alias("position"))
    main = main_team(roster, roster.select("gsis_id", "season", "position")) \
        .select(unit="pid", season="season", team="team")
    return players, teams, main


def seat_ranks(players: pl.DataFrame, main: pl.DataFrame, pos: str) -> pl.DataFrame:
    v = players.filter(c("pos") == pos).group_by(unit=c("gsis_id"), season=c("season")) \
               .agg(v=volume(pos).sum())
    v = main.join(v, on=["unit", "season"])
    v = v.sort(["team", "season", "v", "unit"], descending=[False, False, True, False])
    return v.with_columns(rank=c("unit").cum_count().over("team", "season")) \
            .select("unit", "season", "team", "rank")


def measure_all(players, teams, main, ss, rng_seed: int = 2026) -> list[dict]:
    out = []
    seats = {p: seat_ranks(players, main, p) for p in SEATS}
    by_pos = {p: players.filter(c("pos") == p) for p in SEATS}
    by_side = {"TEAM_O": teams.filter(c("side") == "O"), "TEAM_D": teams.filter(c("side") == "D")}
    for s in ss:
        for pos in s["positions"].split():
            team = pos.startswith("TEAM")
            src = by_side[pos] if team else by_pos[pos]
            rows = src.select(
                unit=c("team") if team else c("gsis_id"), season=c("season"), week=c("week"),
                num=c(s["num"]).cast(pl.Float64), den=c(s["den"]).cast(pl.Float64), y=yards(pos),
                **({"coach": c("coach")} if team else {}))
            for era, first, last in stat_list.ERAS:
                if stat_list.FIRST[s["source"]] > last:
                    continue
                key = f"{s['stat']}|{pos}|{era}"
                rng = np.random.default_rng(
                    [rng_seed, int(hashlib.md5(key.encode()).hexdigest()[:8], 16)])
                got = cells_for(rows.filter(c("season").is_between(first, last)), pos,
                                float(s["floor"]), None if team else seats[pos], rng)
                for q, v in got.items():
                    out.append({"stat": s["stat"], "family": s["family"], "position": pos,
                                "era": era, "question": q, "part": s["part"], **v})
    return out


def read_stats() -> list[dict]:
    return list(csv.DictReader(open(HERE / "stats.csv", encoding="utf-8")))


def main() -> None:
    players, teams, main_t = load_tables()
    ss = read_stats()
    never = stat_list.never_logged(ss)
    cells = pl.DataFrame(measure_all(players, teams, main_t, ss), infer_schema_length=None)
    cells = cells.with_columns(never_logged=pl.Series(
        [never[(r["stat"], r["position"], r["question"])] for r in cells.iter_rows(named=True)]))
    SEALED.mkdir(exist_ok=True)
    opened = cells.filter(c("part") != "final")
    final = cells.filter(c("part") == "final")
    opened.write_csv(HERE / "cells_open.csv", float_precision=5)
    final.write_parquet(SEALED / "final_values.parquet")
    final.filter(c("question").is_in(["within", "next"])).write_parquet(
        SEALED / "final_easy.parquet")
    print("open cells", opened.height, "| sealed final rows", final.height,
          "| sealed easy rows", pl.read_parquet(SEALED / "final_easy.parquet").height)


if __name__ == "__main__":
    main()
