# ruff: noqa: E501
"""Does the calls' real part pay? I1117 (each side's call) on next game's points a dropback, and
I1119 (the pair and the read) on next game's first-read-or-designed share. Team-games 2023-2024,
week 3 on. Coverage is left out: it is charted after the season, so it can't be known in time.
Call effects come from earlier seasons only; rates are the team's own in this season's earlier games.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say
from g1_calls import calls


def team_games():
    d = K.dropbacks((2022, 2023, 2024)).filter(c("is_play_action").is_not_null(), c("n_defense_box").is_not_null())
    off, dfn = calls(d)
    dfn = {k: v for k, v in dfn.items() if k not in ("man", "two_high")}
    read = d.select(c("read_thrown").is_in(["1", "DES"]) & c("thrown")).to_series().fill_null(False).cast(pl.Float64)
    d = d.with_columns([pl.Series("o_" + k, v) for k, v in off.items()] + [pl.Series("d_" + k, v) for k, v in dfn.items()] + [read.alias("read1")])
    onames, dnames = ["o_" + k for k in off], ["d_" + k for k in dfn]
    g = d.group_by("season", "week", "game_id", "posteam", "defteam").agg(
        pl.len().alias("n"), c("epa").mean(), c("read1").mean(), *[c(x).mean() for x in onames + dnames]).sort("season", "week", "game_id")
    return d, g, onames, dnames


def to_date(g, key, col):
    """A team's average over earlier games this season, shrunk (4 games) toward its last season, or the league's."""
    out = np.full(g.height, np.nan)
    season, team, week, v = g["season"].to_numpy(), g[key].to_numpy(), g["week"].to_numpy(), g[col].to_numpy()
    for s in np.unique(season):
        prev = season == (s - 1)
        for t in np.unique(team[season == s]):
            rows = np.flatnonzero((season == s) & (team == t))
            anchor = v[prev & (team == t)].mean() if (prev & (team == t)).any() else v[season == min(season)].mean()
            for i in rows:
                past = v[rows][week[rows] < week[i]]
                out[i] = (past.sum() + 4 * anchor) / (len(past) + 4)
    return out


def effects(d, season, ycol, names, pairs=None):
    """Each call's effect (ridge, both sides together; optional pairs) fit on seasons before `season`."""
    tr = d.filter(c("season") < season)
    x = [np.ones(tr.height)] + [tr[n].to_numpy() for n in names]
    if pairs:
        x += [tr[a].to_numpy() * tr[b].to_numpy() for a, b in pairs]
    x = np.column_stack(x)
    lam = 1.0 if not pairs else None
    if pairs:
        p = np.full(x.shape[1], 1.0)
        p[0] = 0
        p[1 + len(names):] = 300.0
        a = x.T @ x
        a[np.diag_indices_from(a)] += p
        return np.linalg.solve(a, x.T @ tr[ycol].to_numpy())
    return K.ridge(x, tr[ycol].to_numpy(), lam)


def walk(x, y, season, scored, train_from=2023):
    out = np.zeros(len(y))
    for s in scored:
        tr, te = (season < s) & (season >= train_from), season == s
        out[te] = x[te] @ K.ridge(x[tr], y[tr], 1.0)
    return out


def main():
    d, g, onames, dnames = team_games()
    season, week, game = g["season"].to_numpy(), g["week"].to_numpy(), K.codes(g["game_id"])
    rates_o = {n: to_date(g, "posteam", n) for n in onames}
    rates_d = {n: to_date(g, "defteam", n) for n in dnames}
    for target, label in (("epa", "I1117: next game's points a dropback"), ("read1", "I1119: next game's first-read-or-designed share")):
        # Compared within a season (the codes drift): each season's league level comes off the target and every term.
        def level(v):
            return v - np.array([v[season == s].mean() for s in (2022, 2023, 2024)])[season - 2022]
        y = level(g[target].to_numpy())
        base_off = level(to_date(g, "posteam", target))
        base_def = level(to_date(g, "defteam", target))
        extra = np.zeros(g.height)
        for s in (2023, 2024):
            te = season == s
            if target == "epa":
                b = effects(d, s, "epa", onames + dnames)
                extra[te] = sum(b[1 + i] * ({**rates_o, **rates_d}[n][te]) for i, n in enumerate(onames + dnames))
            else:
                pairs = [(a, bb) for a in onames for bb in dnames]
                b = effects(d, s, "read1", onames + dnames, pairs)
                extra[te] = sum(b[1 + len(onames) + len(dnames) + i] * rates_o[a][te] * rates_d[bb][te] for i, (a, bb) in enumerate(pairs))
        # 2023 is fit on 2022's team-games, 2024 on 2022-2023.
        xb = np.column_stack([np.ones(g.height), base_off, base_def])
        keep = (season >= 2023) & (week >= 3)

        def gain(yy, e):
            p0 = walk(xb, yy, season, (2023, 2024), 2022)
            p1 = walk(np.column_stack([xb, e]), yy, season, (2023, 2024), 2022)
            se0 = (yy - p0) ** 2
            diff = se0 - (yy - p1) ** 2
            return 100 * diff[keep].sum() / se0[keep].sum(), diff[keep], se0[keep]

        ez = level(extra) / level(extra)[season >= 2023].std()
        ez[season == 2022] = 0
        # 2022 has no earlier charted season: its rows carry no call term, so 2023 is scored from a fit with none.
        v, diff, se0 = gain(y, ez)
        lo, hi = K.boot_ratio(diff, se0, K.codes(game[keep]))
        def shuffled(i):
            rng = np.random.default_rng(40 + i)
            e = ez.copy()
            for s in (2023, 2024):
                for w in np.unique(week[season == s]):
                    r = np.flatnonzero((season == s) & (week == w))
                    e[r] = ez[rng.permutation(r)]
            return e
        null = [gain(y, shuffled(i))[0] for i in range(19)]
        say(f"\n{label}: {int(keep.sum())} team-games; added to the team's and opponent's own record to date")
        say(f"  call term: {v:+.3f}% of squared error [{100 * lo:+.3f}, {100 * hi:+.3f}]; copies max {max(null):+.3f}%")
        y24 = season == 2024
        k = y24 & (week >= 3)
        p0 = walk(xb, y, season, (2024,), 2023)
        p1 = walk(np.column_stack([xb, ez]), y, season, (2024,), 2023)
        d24, s24 = ((y - p0) ** 2 - (y - p1) ** 2)[k], ((y - p0) ** 2)[k]
        lo, hi = K.boot_ratio(d24, s24, K.codes(game[k]))
        say(f"  2024 alone, fit on 2023: {100 * d24.sum() / s24.sum():+.3f}% [{100 * lo:+.3f}, {100 * hi:+.3f}]")
        sd = y[keep].std()
        for size in (0.0, 0.15):
            fake = shuffled(99)
            yy = y + size * sd * fake
            say(f"  planted check: {size:.2f} of the target's spread tied to a shuffled call term -> {gain(yy, fake)[0]:+.3f}%")


if __name__ == "__main__":
    main()
