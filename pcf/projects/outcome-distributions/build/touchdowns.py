"""H286's side bet (rule: BUILD_BETS.md): is a tight end's chance of a touchdown flatter across the
salary ranking, and harder to forecast from salary, than a back's or a wide receiver's?

    uv run python projects/outcome-distributions/build/touchdowns.py
"""

from __future__ import annotations

import common as C
import numpy as np
import polars as pl
from scipy.optimize import minimize

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
SEASONS = range(2015, 2022)
POSITIONS = ("RB", "WR", "TE")


def logistic(x: np.ndarray, y: np.ndarray, at: np.ndarray) -> np.ndarray:
    z, m, s = x / 1000, (x / 1000).mean(), (x / 1000).std()
    z = (z - m) / s

    def loss(b):
        eta = b[0] + b[1] * z
        return np.sum(np.logaddexp(0, eta) - y * eta)

    b = minimize(loss, np.zeros(2), method="BFGS").x
    return 1 / (1 + np.exp(-(b[0] + b[1] * (at / 1000 - m) / s)))


def forecast(d: pl.DataFrame) -> pl.DataFrame:
    """Each row's Brier score and the position's earlier rate's, fit on earlier seasons."""
    out = []
    for season in SEASONS:
        past, now = d.filter(c("season") < season), d.filter(c("season") == season)
        y = now["td"].to_numpy()
        p = logistic(past["salary"].to_numpy(), past["td"].to_numpy(), now["salary"].to_numpy())
        out.append(
            now.with_columns(
                b=pl.Series((p - y) ** 2), base=pl.Series((past["td"].mean() - y) ** 2)
            )
        )
    return pl.concat(out)


def main() -> None:
    table = pl.read_parquet(C.INTERIM / "salary.parquet").filter(c("played").cast(pl.Boolean))
    g = Gateway(TableSource(C.Path(C.MAIN) / "tables", seasons=list(range(2014, 2022))))
    pg = g.view(END_OF_TIME, "in_season", {"player_game": ("stats",)}).table("player_game")
    td = pg.filter(c("stats_known_at").is_not_null()).select(
        "gsis_id",
        "game_id",
        td=((c("rushing_tds").fill_null(0) + c("receiving_tds").fill_null(0)) > 0).cast(pl.Float64),
    )
    d = table.join(td, on=["gsis_id", "game_id"]).filter(c("position").is_in(POSITIONS))
    d = d.with_columns(
        rank=c("salary").rank("ordinal", descending=True).over("week_id", "position")
    ).sort("week_id", "position", "gsis_id")
    rng = np.random.default_rng(1)
    shuffled = d.with_columns(_r=pl.Series(rng.random(d.height))).with_row_index("_i")
    vals = shuffled.sort("week_id", "position", "_r")["salary"]
    shuffled = shuffled.sort("week_id", "position", "_i").with_columns(salary=vals)

    weeks = np.array(sorted(d.filter(c("season").is_in(SEASONS))["week_id"].unique()))
    sums, null, flat = {}, {}, {}
    for pos in POSITIONS:
        for store, frame in ((sums, d), (null, shuffled)):
            got = forecast(frame.filter(c("position") == pos))
            w = got.group_by("week_id").agg(c("b").sum(), c("base").sum()).sort("week_id")
            assert w["week_id"].to_list() == weeks.tolist()
            store[pos] = (w["b"].to_numpy(), w["base"].to_numpy())
        g = d.filter((c("position") == pos) & c("season").is_in(SEASONS))
        top = g.filter(c("rank") <= 6)["td"].mean()
        next_ = g.filter(c("rank").is_between(13, 30))["td"].mean()
        flat[pos] = (top, next_)

    def skill(pos, idx=slice(None), store=sums):
        b, base = store[pos]
        return 100 * (1 - b[idx].sum() / base[idx].sum())

    lines = []
    for pos in POSITIONS:
        top, next_ = flat[pos]
        lines.append(
            f"{pos}: salary removes {skill(pos):.2f}% of Brier score (shuffled "
            f"{skill(pos, store=null):+.2f}%); touchdown rate ranks 1-6 {top:.3f}, "
            f"13-30 {next_:.3f}, ratio {next_ / top:.2f}"
        )
    boot = [rng.integers(len(weeks), size=len(weeks)) for _ in range(1000)]
    for other in ("RB", "WR"):
        diff = [skill("TE", i) - skill(other, i) for i in boot]
        lo, hi = np.quantile(diff, [0.05, 0.95])
        lines.append(
            f"TE minus {other}: {skill('TE') - skill(other):+.2f} points of Brier score removed "
            f"({lo:+.2f} to {hi:+.2f})"
        )
    text = "\n".join(lines)
    print(text)
    (C.OUT / "touchdowns.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
