"""H327 (the CEO's): does a team that pays one veteran have less behind him, and does a slipping
veteran keep playing when less is behind him? Runs beside the gate and changes nothing.

    PYTHONPATH=src uv run python projects/team-capital/h327.py check|run
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R

from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import panel as P

c = pl.col
YEARS = range(2018, 2025)
CONTROLS = ["lpay", "age", "share_1"]


def build() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(rooms: a team's position group in a season, its best-paid veteran and what is invested in
    the others; slipped: veterans whose share fell, with what was invested behind them before
    the season they slipped)."""
    gw, shares, team_shares, birth = R.gateway(), R.shares(), R.team_shares(), R.birth()
    rooms, slipped = [], []
    for year in YEARS:
        view = P.march(year, gw)
        early = P.kickoff(year - 1, gw).date()
        deals = D.deals(view).filter(
            (c("contract_type") != "Practice")
            & c("group").is_not_null()
            & (c("season") + c("years").fill_null(1) - 1 >= year)
        ).with_columns(team=c("team").str.split("/").list.first())
        # made before the season he slipped (year-1): earlier years, that year's draft class, and
        # that offseason's deals the wire dates before its first game
        before = deals.filter(
            (c("season") <= year - 2)
            | ((c("season") == year - 1) & (c("contract_type") == "Drafted"))
            | ((c("season") == year - 1) & (c("signed_on") < early).fill_null(False))
        ).sort("gsis_id", "season", "apy").unique("gsis_id", keep="last", maintain_order=True)
        picks = view.table("draft_pick").filter(
            c("gsis_id").is_not_null() & (c("season") >= year - 4)
        ).select("gsis_id", slot=(1 - c("pick").log() / np.log(263)).clip(0, 1))
        before = before.join(picks, on="gsis_id", how="left").with_columns(c("slot").fill_null(0.0))
        room = before.group_by("team", "group").agg(
            all_cap=c("cap_pct").fill_null(0).sum(), all_slot=c("slot").sum()
        )
        own = before.select("gsis_id", "team", "group", own_cap=c("cap_pct").fill_null(0),
                            own_slot="slot")  # fmt: skip
        force = P.in_force(P.veteran_deals(view).filter(c("season") < year - 1), year - 1)
        top = (
            force.with_columns(team=c("team").str.split("/").list.first())
            .sort("cap_pct")
            .group_by("team", "group")
            .agg(who=c("gsis_id").last(), top_cap=c("cap_pct").last())
        )
        r = top.join(room, on=["team", "group"]).join(
            own, left_on=["who", "team", "group"], right_on=["gsis_id", "team", "group"], how="left"
        )
        rooms.append(
            r.select(
                "team", "group", "top_cap",
                other_cap=c("all_cap") - c("own_cap").fill_null(0),
                other_slot=c("all_slot") - c("own_slot").fill_null(0),
                season=pl.lit(year - 1, pl.Int32),
            )  # fmt: skip
        )
        fell = (
            shares.filter(c("season") == year - 1)
            .select("gsis_id", own_team="team", share_1="u", y_any="yraw")
            .join(shares.filter(c("season") == year - 2).select("gsis_id", share_2="u"), on="gsis_id")
            .filter(c("share_1") < c("share_2"))
        )
        s = fell.join(force.select("gsis_id", "group", "cap_pct"), on="gsis_id").join(
            room, left_on=["own_team", "group"], right_on=["team", "group"], how="left"
        )
        s = s.join(own.select("gsis_id", "own_cap", "own_slot", team="team"),
                   left_on=["gsis_id", "own_team"], right_on=["gsis_id", "team"], how="left")  # fmt: skip
        s = s.join(
            team_shares.filter(c("season") == year).select("gsis_id", own_team="team", y_team="u"),
            on=["gsis_id", "own_team"], how="left",
        ).join(birth, on="gsis_id", how="left")  # fmt: skip
        slipped.append(
            s.select(
                "gsis_id", "group", "share_1", "y_any",
                y_team=c("y_team").fill_null(0.0),
                lpay=c("cap_pct").clip(lower_bound=0.1).log(),
                age=(pl.date(year, 3, 1) - c("birth")).dt.total_days() / 365.25,
                behind_cap=c("all_cap") - c("own_cap").fill_null(0),
                behind_slot=c("all_slot") - c("own_slot").fill_null(0),
                season=pl.lit(year, pl.Int32),
            )  # fmt: skip
        )
    return pl.concat(rooms), pl.concat(slipped)


def z_in(df: pl.DataFrame, column: str) -> pl.Expr:
    """z within position group and season."""
    z = (c(column) - c(column).mean()) / c(column).std()
    return z.over("group", "season").fill_nan(0).fill_null(0)


def demean(x: np.ndarray, cell: np.ndarray) -> np.ndarray:
    out = x.astype(float).copy()
    for k in np.unique(cell):
        i = cell == k
        out[i] -= out[i].mean(0)
    return out


def slope(x: np.ndarray, y: np.ndarray, ids: np.ndarray, at: int, draws: int = 2000):
    """Coefficient `at` of least squares of y on x (both demeaned), 90% interval by cluster."""
    w, inv = F.clusters(ids, draws)
    xtx = np.zeros((w.shape[1], x.shape[1], x.shape[1]))
    xty = np.zeros((w.shape[1], x.shape[1]))
    np.add.at(xtx, inv, x[:, :, None] * x[:, None, :])
    np.add.at(xty, inv, x * y[:, None])
    if draws:
        a = np.einsum("di,ijk->djk", w, xtx)
        b = np.einsum("di,ij->dj", w, xty)
        boot = np.linalg.solve(a, b[..., None])[:, at, 0]
        lo, hi = np.percentile(boot, [5, 95])
    else:
        lo = hi = np.nan
    return float(np.linalg.solve(xtx.sum(0), xty.sum(0))[at]), float(lo), float(hi)


def part_one(rooms: pl.DataFrame, others: np.ndarray | None = None, copies: int = F.COPIES,
             draws: int = 2000):  # fmt: skip
    """Slope of what is invested in the others (two z scores summed) on the top veteran's pay."""
    r = rooms.with_columns(others=z_in(rooms, "other_cap") + z_in(rooms, "other_slot"))
    cell = (r["group"] + r["season"].cast(pl.String)).to_numpy()
    top = r["top_cap"].to_numpy().astype(float)
    y = demean(r["others"].to_numpy() if others is None else others, cell)
    ids = r["team"].to_numpy()
    x = demean(top, cell)[:, None]
    real = slope(x, y, ids, 0, draws)
    fake = [slope(demean(F.shuffle_within(top, cell, s), cell)[:, None], y, ids, 0, 0)[0]
            for s in range(copies)]  # fmt: skip
    return real, fake


def part_two(s: pl.DataFrame, y: np.ndarray | None = None, copies: int = F.COPIES,
             draws: int = 2000, target: str = "y_team"):  # fmt: skip
    """Slope of next season's share on what was invested behind him, pay, age and last share held;
    and the slope of pay with and without it (F1018)."""
    s = s.filter(c("age").is_not_null())
    s = s.with_columns(behind=z_in(s, "behind_cap") + z_in(s, "behind_slot"))
    cell = (s["group"] + s["season"].cast(pl.String)).to_numpy()
    behind = s["behind"].to_numpy()
    controls = s.select(CONTROLS).to_numpy().astype(float)
    yy = demean(s[target].to_numpy() if y is None else y, cell)
    ids = s["gsis_id"].to_numpy()
    full = demean(np.column_stack([behind, controls]), cell)
    real = slope(full, yy, ids, 0, draws)
    fake = [
        slope(demean(np.column_stack([F.shuffle_within(behind, cell, k), controls]), cell), yy,
              ids, 0, 0)[0]
        for k in range(copies)
    ]  # fmt: skip
    pay = (slope(full[:, 1:], yy, ids, 0, draws), slope(full, yy, ids, 1, draws))
    return real, fake, pay, len(s)


def holds(real, fake) -> bool:
    """Below zero: interval and every shuffled copy."""
    return real[2] < 0 and real[0] < min(fake)


def check() -> None:
    rooms, s = R.cached("h327_rooms", lambda: build()[0]), R.cached("h327_slipped", lambda: build()[1])
    rng = np.random.default_rng(0)
    r = rooms.with_columns(o=z_in(rooms, "other_cap") + z_in(rooms, "other_slot"))
    base = r["o"].to_numpy()
    cell = (r["group"] + r["season"].cast(pl.String)).to_numpy()
    pay_z = rooms.select(z=z_in(rooms, "top_cap"))["z"].to_numpy()
    s2 = s.filter(c("age").is_not_null())
    b2 = s2.with_columns(behind=z_in(s2, "behind_cap") + z_in(s2, "behind_slot"))["behind"].to_numpy()
    y = s2["y_team"].to_numpy()
    cell2 = (s2["group"] + s2["season"].cast(pl.String)).to_numpy()
    for name, (one, two) in {"nothing": (0.0, 0.0), "planted": (-0.15, -0.02)}.items():
        n1 = n2 = 0
        for rep in range(40):
            others = F.shuffle_within(base, cell, rep + 100) + one * pay_z
            real, fake = part_one(rooms, others, draws=300)
            n1 += holds(real, fake)
            yy = F.shuffle_within(y, cell2, rep + 100) + two * b2 / b2.std()
            real2, fake2, _, _ = part_two(s2, yy, draws=300)
            n2 += holds(real2, fake2)
        print(f"H327 {name}: part 1 holds in {n1}/40, part 2 in {n2}/40 (planted: others -0.15 sd a "
              f"sd of pay; share -2 points a sd behind); rooms {rooms.height}, slipped {s2.height}")  # fmt: skip


def run() -> None:
    rooms, s = R.cached("h327_rooms", lambda: build()[0]), R.cached("h327_slipped", lambda: build()[1])
    real, fake = part_one(rooms)
    print(f"part 1: others invested per cap point of the top veteran {real[0]:+.4f} (90% {real[1]:+.4f} "
          f"to {real[2]:+.4f}); shuffled {min(fake):+.4f} to {max(fake):+.4f}; holds {holds(real, fake)}")  # fmt: skip
    for target in ("y_team", "y_any"):
        real, fake, pay, n = part_two(s, target=target)
        print(f"part 2 ({target}, n {n}): share a sd-sum behind {100 * real[0]:+.2f} points (90% "
              f"{100 * real[1]:+.2f} to {100 * real[2]:+.2f}); shuffled {100 * min(fake):+.2f} to "
              f"{100 * max(fake):+.2f}; holds {holds(real, fake)}; pay's slope {100 * pay[0][0]:+.2f} "
              f"points a log pay without it, {100 * pay[1][0]:+.2f} with it")  # fmt: skip


if __name__ == "__main__":
    {"check": check, "run": run}[sys.argv[1]]()
