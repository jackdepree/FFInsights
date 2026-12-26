# ruff: noqa: E501
"""The causal check (METHOD.md): a regular front defender misses a game; do runs against his team
succeed more, by about what his value says? Placebo: the absence moved to a random game he
played. Run from pcf/: python projects/war/run_value/rv_causal.py"""

import numpy as np
import polars as pl
import rv_lib as L

from pcf.core.seal import seal
from pcf.experts.war import data as D
from pcf.experts.war import project as PR
from pcf.experts.war import ratings as R
from pcf.experts.war import sizing as S

c = pl.col
SEASONS = tuple(range(2017, 2025))
DRAWS, BOOT = 1000, 2000
FRONT = ("DL", "LB")


def unit_table(run_plays):
    """One row per defense team-game: its run success over expected, signed for the defense."""
    u = PR.unit_games(run_plays.with_columns(epa=c("succ_oe"))).filter((c("side") == "d") & c("season").is_in(SEASONS))
    u = u.sort("season", "team", "week").with_row_index("u")
    return u.with_columns(ts=c("season").cast(pl.String) + "_" + c("team")).with_columns(tsi=c("ts").rank("dense") - 1)


class Stats:
    """Per-team sums for a set of absences: [n, sx, sy, sxx, sxy] over team-games."""

    def __init__(self, units):
        self.tsi = units["tsi"].to_numpy().astype(int)
        self.n_ts = int(self.tsi.max()) + 1
        self.count = np.bincount(self.tsi)
        y = units["uvg"].to_numpy()
        self.y = y - (np.bincount(self.tsi, y) / self.count)[self.tsi]
        teams, self.team = np.unique(units["team"].to_numpy(), return_inverse=True)
        self.nt = len(teams)

    def x(self, unit_idx, cost):
        k = np.bincount(unit_idx, cost, minlength=len(self.y))
        return (np.bincount(self.tsi, k) / self.count)[self.tsi] - k

    def slope_sums(self, unit_idx, cost):
        x = self.x(unit_idx, cost)
        cols = [np.ones_like(x), x, self.y, x * x, x * self.y]
        return np.stack([np.bincount(self.team, col, minlength=self.nt) for col in cols], axis=1)

    def level_sums(self, unit_idx):
        """[absences, summed y in the absent game]."""
        return np.stack([np.bincount(self.team[unit_idx], minlength=self.nt), np.bincount(self.team[unit_idx], self.y[unit_idx], minlength=self.nt)], axis=1)


def slope(t):
    n, sx, sy, sxx, sxy = t[..., 0], t[..., 1], t[..., 2], t[..., 3], t[..., 4]
    return (n * sxy - sx * sy) / (n * sxx - sx * sx)


def level(t):
    return t[..., 1] / t[..., 0]


def net(real, fake, f, counts):
    """(estimate, 5%, 95%) of f(real) - mean over placebo draws of f(fake), teams resampled."""
    est = f(real.sum(0)) - np.mean(f(fake.sum(1)))
    br = f(counts @ real)
    bf = np.mean([f(counts @ d) for d in fake], axis=0)
    return float(est), float(np.percentile(br - bf, 5)), float(np.percentile(br - bf, 95))


def fmt(t):
    return f"{t[0]:+.3f} ({t[1]:+.3f} to {t[2]:+.3f})"


def plain(v, counts, f):
    return (float(f(v.sum(0))), float(np.percentile(f(counts @ v), 5)), float(np.percentile(f(counts @ v), 95)))


def main():
    f = D.frames()
    on = R.on_field(f)
    runs, _ = L.load()
    units = unit_table(runs)
    ab = S.absences(on, f.plays).filter((c("side") == "d") & c("season").is_in(SEASONS))
    n0 = ab.height
    on_roster = f.roster.select(pid="gsis_id", game_id="game_id", team="team").unique()
    ab = ab.join(on_roster, on=["pid", "game_id", "team"], how="semi")
    print(f"missed games of defensive regulars 2017-2024: {n0:,}, on the week's roster {ab.height:,}")
    played = on.filter(c("side") == "d").select("pid", "season", "team", "game_id").unique()

    st = Stats(units)
    keys = units.select("season", "team", "game_id", "u")
    rng = np.random.default_rng(11)
    counts = rng.multinomial(st.nt, np.full(st.nt, 1 / st.nt), size=BOOT).astype(float)

    for y, reader in (("succ", "chosen"), ("succ", "one"), ("epa", "chosen")):
        v = L.pick(pl.read_parquet(L.out_dir() / f"values_{y}.parquet"), y, reader, FRONT).select("pid", season=c("season") + 1, v="value")
        a = ab.join(v, on=["pid", "season"]).join(keys, on=["season", "team", "game_id"]).sort("season", "team", "pid", "game_id")
        a = a.with_columns(cost=c("v") * c("prior"))
        cost = a["cost"].to_numpy()
        u = a["u"].to_numpy().astype(int)
        # every game he played for that team that season, as candidates for the made-up date
        cand = a.select("pid", "season", "team").with_row_index("a").join(played, on=["pid", "season", "team"]).join(keys, on=["season", "team", "game_id"]).sort("a", "u")
        cand = cand.filter(c("a").is_not_null())
        aid = cand["a"].to_numpy().astype(int)
        cu = cand["u"].to_numpy().astype(int)
        start = np.searchsorted(aid, np.arange(a.height))
        num = np.bincount(aid, minlength=a.height)
        keep = num > 0
        real = st.slope_sums(u[keep], cost[keep])
        real_l = st.level_sums(u[keep])
        fake = np.empty((DRAWS, st.nt, 5))
        fake_l = np.empty((DRAWS, st.nt, 2))
        for k in range(DRAWS):
            pick = cu[start[keep] + rng.integers(0, num[keep])]
            fake[k] = st.slope_sums(pick, cost[keep])
            fake_l[k] = st.level_sums(pick)
        print(f"\n== {y} value, {reader} reader: {keep.sum():,} absences with a value from last season")
        print(f"  predicted change when out, mean absolute {np.abs(st.x(u[keep], cost[keep])[u[keep]]).mean():.4f} success over expected a run")
        print("  slope (1 = the value is right): real", fmt(plain(real, counts, slope)), f"| placebo mean {np.mean(slope(fake.sum(1))):+.3f} | real less placebo {fmt(net(real, fake, slope, counts))}")
        print("  mean change in the defense's run value when a regular is out (negative = runs succeed more): real", fmt(plain(real_l, counts, level)), f"| placebo {np.mean(level(fake_l.sum(1))):+.4f} | real less placebo {fmt(net(real_l, fake_l, level, counts))}")
        # the war build's placebo: the game before
        pv = a.filter(c("prev_sh") > 0).drop("u").drop("game_id").rename({"prev_game": "game_id"}).join(keys, on=["season", "team", "game_id"])
        prev = st.slope_sums(pv["u"].to_numpy().astype(int), pv["cost"].to_numpy())
        print(f"  war build's placebo (game before): slope {slope(prev.sum(0)):+.3f}; real less it {fmt(net(real, prev[None], slope, counts))}")


if __name__ == "__main__":
    seal()
    main()
