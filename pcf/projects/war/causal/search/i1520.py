# ruff: noqa: E501
"""I1520 by TESTS_RULES.md. PCF_DATA_DIR=... PYTHONPATH=src python projects/war/causal/search/i1520.py
Planted check first; the 2021-2024 answer is computed only where it is found 60% of the time or more."""
import numpy as np
import polars as pl
from sklearn.tree import DecisionTreeRegressor, export_text

from common import cross_fit, pbp, plays, rosters

SIT = ["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "xpass", "shotgun", "no_huddle", "n_rb", "n_te", "n_wr"]
CR = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
TREES, SIMS = 40, 100


def men_games(p, ros):
    """One row per man, game and dropback inside his time on the field; off = 1 when he sat."""
    full = pbp()
    prod = pl.concat([full.select("season", pl.col(c).alias("p")) for c in CR]).drop_nulls("p").group_by("season", "p").agg(v=pl.len().cast(pl.Float64))
    yds = full.filter(pl.col("receiver_player_id").is_not_null()).group_by("season", pl.col("receiver_player_id").alias("p")).agg(v=pl.col("yards_gained").sum())
    pos = pl.col("depth_chart_position")
    men = ros.rename({"gsis_id": "p"}).with_columns(g=pl.when(pos.is_in(["DT", "NT"])).then(pl.lit("tackle")).when(pos.is_in(["DE", "OLB", "EDGE"])).then(pl.lit("end")).when(pl.col("position") == "WR").then(pl.lit("receiver"))).drop_nulls("g")
    prior = pl.concat([prod.with_columns(k=pl.lit("d")), yds.with_columns(pl.col("v").cast(pl.Float64), k=pl.lit("o"))]).with_columns(pl.col("season") + 1)
    men = men.with_columns(k=pl.when(pl.col("g") == "receiver").then(pl.lit("o")).otherwise(pl.lit("d"))).join(prior, on=["season", "p", "k"], how="left").with_columns(pl.col("v").fill_null(0))
    men = men.with_columns(star=pl.col("v").rank("ordinal", descending=True).over("season", "g") <= 40).select("season", "p", "g", "star")
    out = []
    for side, col, team, outcome in (("d", "defense_players", "defteam", "was_pressure"), ("o", "offense_players", "posteam", "epa")):
        base = p.filter(pl.col(col).str.len_chars() > 0).with_columns(team=pl.col(team))
        long = base.select("season", "game_id", "play_id", "team", pl.col(col).str.split(";").alias("p")).explode("p")
        on = long.join(men.filter((pl.col("g") == "receiver") == (side == "o")), on=["season", "p"])
        span = on.group_by("season", "game_id", "team", "p", "g", "star").agg(a=pl.col("play_id").min(), b=pl.col("play_id").max())
        db = base.filter((pl.col("qb_dropback") == 1) & pl.col(outcome).is_not_null() & pl.col("xpass").is_not_null()).select("game_id", "play_id", "team", "down", y=pl.col(outcome).cast(pl.Float64), *[pl.col(c).cast(pl.Float64).alias("x_" + c) for c in SIT])
        d = span.join(db, on=["game_id", "team"]).filter(pl.col("play_id").is_between(pl.col("a"), pl.col("b"))).join(on.select("game_id", "play_id", "p", pl.lit(0.0).alias("t")), on=["game_id", "play_id", "p"], how="left").with_columns(pl.col("t").fill_null(1.0), k=pl.concat_str("p", "game_id"))
        d = d.filter(pl.col("t").mean().over("k").is_between(0.10, 0.60)).sort("g", "k", "play_id")
        # expected outcome from the situation, fit once per dropback, apart for each period
        u = db.join(base.select("season", "game_id", "play_id"), on=["game_id", "play_id"]).sort("game_id", "play_id")
        m = np.zeros(len(u))
        for per in (u["season"].to_numpy() <= 2020, u["season"].to_numpy() >= 2021):
            v = u.filter(pl.Series(per))
            m[per] = cross_fit(v.select(["x_" + c for c in SIT]).to_numpy(), v["y"].to_numpy(), v["game_id"].to_numpy())
        out.append(d.join(u.select("game_id", "play_id").with_columns(m=pl.Series(m)), on=["game_id", "play_id"], how="left").sort("g", "k", "play_id"))
    return pl.concat(out)


class Block:
    """One position's rows, discovery and confirmation."""

    def __init__(self, x):
        self.X = np.nan_to_num(x.select(["x_" + c for c in SIT]).to_numpy(), nan=0.0)
        self.y, self.m, self.t = x["y"].to_numpy(), x["m"].to_numpy(), x["t"].to_numpy()
        _, self.k = np.unique(x["k"].to_numpy(), return_inverse=True)
        _, self.game = np.unique(x["game_id"].to_numpy(), return_inverse=True)
        self.disc = x["season"].to_numpy() <= 2020
        self.down = x["down"].to_numpy()
        self.season = x["season"].to_numpy()
        self.nk = np.bincount(self.k)
        self.Z = np.column_stack([np.ones(len(x)), self.X])

    def demean(self, v):
        return v - (np.bincount(self.k, v) / self.nk)[self.k]

    def residuals(self, y, t):
        e = np.zeros(len(t))
        for per in (self.disc, ~self.disc):
            e[per] = self.Z[per] @ np.linalg.lstsq(self.Z[per], t[per], rcond=None)[0]
        return self.demean(y - self.m), self.demean(t - e)

    def shift(self, rng):
        """His absences moved around inside each game, blocks kept."""
        start = np.concatenate([[0], np.cumsum(self.nk)[:-1]])[self.k]
        n = self.nk[self.k]
        off = rng.integers(0, 10_000, len(self.nk))[self.k]
        return self.t[start + (np.arange(len(self.t)) - start + off) % n]


def forest(b, Yr, Tr, seed=1):
    """Honest R-learner forest, fit on 2016-2020: structure from half the games, leaf gaps from the other half."""
    rng = np.random.default_rng(seed)
    idx = np.flatnonzero(b.disc)
    pred = np.zeros(len(Yr))
    pseudo = Yr / np.where(np.abs(Tr) < 1e-3, 1e-3, Tr)
    w = Tr**2
    leaf = max(len(idx) // 40, 500)
    for i in range(TREES):
        half = rng.random(b.game.max() + 1) < 0.5
        a, h = idx[half[b.game[idx]]], idx[~half[b.game[idx]]]
        tree = DecisionTreeRegressor(max_depth=3, min_samples_leaf=leaf, max_features=0.6, random_state=seed * 1000 + i).fit(b.X[a], pseudo[a], sample_weight=w[a])
        node_h, node = tree.apply(b.X[h]), tree.apply(b.X)
        size = tree.tree_.node_count
        num, den = np.bincount(node_h, Tr[h] * Yr[h], size), np.bincount(node_h, w[h], size)
        flat = (Tr[h] * Yr[h]).sum() / w[h].sum()
        val = (num + 5 * flat) / (den + 5)
        pred += val[node]
    return pred / TREES


def straight(b, Yr, Tr):
    mu, sd = b.X[b.disc].mean(0), b.X[b.disc].std(0) + 1e-9
    Z = np.column_stack([np.ones(len(Yr)), (b.X - mu) / sd])
    A = Z * Tr[:, None]
    return Z @ np.linalg.lstsq(A[b.disc], Yr[b.disc], rcond=None)[0]


def thirds(b, tau, Yr, Tr, rows=None):
    """Gap in the costliest third less the gap in the least costly, 2021-2024, and its 95% range by game."""
    idx = np.flatnonzero(~b.disc if rows is None else rows)
    order = idx[np.argsort(tau[idx], kind="stable")]  # most negative first: costliest
    n = len(order) // 3
    infl, gap = np.zeros((2, b.game.max() + 1)), []
    for j, s in enumerate((order[:n], order[-n:])):
        den = (Tr[s] ** 2).sum()
        th = (Tr[s] * Yr[s]).sum() / den
        gap.append(th)
        infl[j] = np.bincount(b.game[s], Tr[s] * (Yr[s] - th * Tr[s]) / den, b.game.max() + 1)
    se = np.sqrt(((infl[0] - infl[1]) ** 2).sum())
    d = gap[0] - gap[1]
    return d, d - 1.96 * se, d + 1.96 * se, gap


def planted(b, flat, extra, sims=SIMS):
    rng = np.random.default_rng(9)
    hit = 0
    for s in range(sims):
        t = b.shift(rng)
        y = b.y + t * (flat + extra * (b.down >= 3))
        Yr, Tr = b.residuals(y, t)
        hit += thirds(b, forest(b, Yr, Tr, s), Yr, Tr)[2] < 0
    return hit / sims


def describe(x, b, tau):
    d = np.flatnonzero(b.disc)
    v = dict(zip(SIT, b.X[d].T, strict=True))
    t = tau[d]
    cuts = {"1st down": v["down"] == 1, "2nd down": v["down"] == 2, "3rd or 4th down": v["down"] >= 3, "3 yards or less": v["ydstogo"] <= 3, "8 yards or more": v["ydstogo"] >= 8,
            "ahead by 8+": v["score_differential"] >= 8, "within 7": np.abs(v["score_differential"]) <= 7, "behind by 8+": v["score_differential"] <= -8,
            "last 5 minutes": v["game_seconds_remaining"] <= 300, "pass very likely (xpass 75%+)": v["xpass"] >= 0.75, "run likely (xpass under 50%)": v["xpass"] < 0.5, "red zone": v["yardline_100"] <= 20,
            "shotgun": v["shotgun"] == 1, "under center": v["shotgun"] == 0, "3+ receivers": v["n_wr"] >= 3, "2+ tight ends": v["n_te"] >= 2}
    print(f"  forest's gap, 2016-2020, average {t.mean():+.4f}; by group:")
    print("   " + "; ".join(f"{k} {t[m].mean():+.4f}" for k, m in cuts.items() if m.sum()))
    s = DecisionTreeRegressor(max_depth=2, min_samples_leaf=len(d) // 10).fit(b.X[d], t)
    print("  the forest's gaps summed up in two questions:\n" + export_text(s, feature_names=SIT, decimals=4).replace("\n", "\n   "))


if __name__ == "__main__":
    d = men_games(plays(), rosters())
    for g, flat, extra, unit in (("end", -0.013, -0.013, "points of pressure"), ("tackle", -0.013, -0.013, "points of pressure"), ("receiver", -0.020, -0.020, "EPA a dropback")):
        x = d.filter((pl.col("g") == g) & pl.col("star"))
        b = Block(x)
        print(f"\n== star {g}s: {x['k'].n_unique():,} man-games, {len(x):,} dropbacks ({int(b.disc.sum()):,} in 2016-2020), off share {b.t.mean():.2f}", flush=True)
        none = planted(b, flat, 0.0)
        found = planted(b, flat, extra)
        big = planted(b, flat, 3 * extra, sims=40)
        print(f"  planted check: flat gap only {none:.0%} false alarms; extra gap on 3rd/4th down found {found:.0%}; three times that {big:.0%}", flush=True)
        Yr, Tr = b.residuals(b.y, b.t)
        tau = forest(b, Yr, Tr)
        describe(x, b, tau)
        if found < 0.60:
            print("  CAN'T SEE IT: 2021-2024 not opened.")
            continue
        dif, lo, hi, gap = thirds(b, tau, Yr, Tr)
        k = lambda u: u * (100 if g != "receiver" else 1)  # noqa: E731
        print(f"  DECIDING, 2021-2024 ({unit}): costliest third {k(gap[0]):+.3f}, least {k(gap[1]):+.3f}, difference {k(dif):+.3f} ({k(lo):+.3f} to {k(hi):+.3f}) -> {'held' if hi < 0 else 'failed'}")
        lin = thirds(b, straight(b, Yr, Tr), Yr, Tr)
        print(f"  straight-line version: difference {k(lin[0]):+.3f} ({k(lin[1]):+.3f} to {k(lin[2]):+.3f})")
        c = ~b.disc
        f0 = (Tr[b.disc] * Yr[b.disc]).sum() / (Tr[b.disc] ** 2).sum()
        e0 = ((Yr[c] - f0 * Tr[c]) ** 2).sum()
        for name, t in (("forest", tau), ("straight line", straight(b, Yr, Tr))):
            print(f"  {name}: {100 * (1 - ((Yr[c] - t[c] * Tr[c]) ** 2).sum() / e0):+.3f}% less error than the flat gap ({k(f0):+.3f}) on 2021-2024")
        for s in range(2021, 2025):
            q = thirds(b, tau, Yr, Tr, rows=b.season == s)
            print(f"    {s}: {k(q[0]):+.3f}")
        rng = np.random.default_rng(21)
        fk = []
        for s in range(20):
            Y2, T2 = b.residuals(b.y, b.shift(rng))
            q = thirds(b, forest(b, Y2, T2, s), Y2, T2)
            fk.append(q[2] < 0)
        print(f"  fake change (absences moved inside games), 20 runs: {sum(fk)} come out held")
        o = d.filter((pl.col("g") == g) & ~pl.col("star"))
        both = pl.concat([x, o])
        bo = Block(both.sort("k", "play_id"))
        # the same forest's groups on ordinary men: refit on stars inside the joined block
        isstar = both.sort("k", "play_id")["star"].to_numpy()
        Yo, To = bo.residuals(bo.y, bo.t)
        disc = bo.disc.copy()
        bo.disc = disc & isstar
        to = forest(bo, Yo, To)
        bo.disc = disc
        q = thirds(bo, to, Yo, To, rows=~disc & ~isstar)
        print(f"  ordinary men in the stars' groups, 2021-2024: difference {k(q[0]):+.3f} ({k(q[1]):+.3f} to {k(q[2]):+.3f})")
