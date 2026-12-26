# ruff: noqa: E501
"""H339: the same back gains more a carry beside a more running quarterback, with the call held. RP_rules.md."""

from __future__ import annotations

import numpy as np
import polars as pl
from rp_common import (
    LAST,
    SEED,
    c,
    cluster_slope,
    codes,
    expected,
    interval,
    pbp,
    runs,
    say,
    shuffle_within,
    with_participation,
)
from rp_lineman import ybc_games

from pcf.validation import attribution as A

STEP = 2.2  # designed QB runs a game, one standard step (the row's H339 figure)


def starters() -> pl.DataFrame:
    """game, team, the main passer and his designed runs a game in his other starts."""
    p = pl.concat([pbp(s) for s in range(2016, LAST + 1)])
    qb = (
        p.filter(c("passer_player_id").is_not_null())
        .group_by("game_id", "season", "week", "posteam", qb="passer_player_id")
        .len()
        .sort("game_id", "posteam", "len", "qb")
        .group_by("game_id", "posteam", maintain_order=True)
        .last()
        .drop("len")
    )
    designed = (
        runs()
        .filter(c("season") >= 2016)
        .group_by("game_id", "posteam", qb="rusher_player_id")
        .len("designed")
    )
    qb = qb.join(designed, on=["game_id", "posteam", "qb"], how="left").with_columns(
        c("designed").fill_null(0)
    )
    season = qb.group_by("qb", "season").agg(sn=pl.len(), st=c("designed").sum())
    career = qb.group_by("qb").agg(cn=pl.len(), ct=c("designed").sum())
    qb = qb.join(season, on=["qb", "season"]).join(career, on="qb")
    return qb.with_columns(
        z=pl.when(c("sn") - 1 >= 3)
        .then((c("st") - c("designed")) / (c("sn") - 1))
        .when(c("cn") > 1)
        .then((c("ct") - c("designed")) / (c("cn") - 1))
    ).drop_nulls("z")


def table() -> pl.DataFrame:
    r = expected(runs().filter(c("back")), "y20", range(2016, LAST + 1))
    r = r.join(
        starters().select("game_id", "posteam", "qb", "z"), on=["game_id", "posteam"], how="inner"
    )
    return r.sort("game_id", "play_id")


def fit(t: pl.DataFrame, y: str, call: bool = True):
    groups = [codes(t, "rusher_player_id", "posteam", "season"), codes(t, "defteam", "season")]
    if call:
        groups.append(codes(t, "run_location", "run_gap", "gun"))
    cluster = codes(t, "posteam", "season")
    x = t["z"].to_numpy().astype(float) / STEP
    return groups, cluster, x, A.residualize(x, groups), t[y].to_numpy().astype(float)


def main() -> None:
    t = table()
    say(
        "H339: backs' runs",
        t.height,
        "; starting QBs' designed runs a game: mean %.2f, sd %.2f" % (t["z"].mean(), t["z"].std()),
    )
    both = t.group_by("posteam", "season").agg(k=c("qb").n_unique()).filter(c("k") > 1)
    say(
        "  team-seasons with more than one starting passer:",
        both.height,
        "of",
        t.select("posteam", "season").n_unique(),
    )
    groups, cluster, x, rx, y = fit(t, "oe")
    b, se = cluster_slope(rx, y, cluster)
    say(
        "  yards over expected a carry per 2.2 more QB runs, call held:",
        interval(b, se),
        "; spread of x left after the groups %.3f steps" % rx.std(),
    )
    say(
        "  outcome residual slope check: y residualized gives",
        round(float(rx @ A.residualize(y, groups) / (rx @ rx)), 4),
    )
    rg = np.random.default_rng(SEED)
    # the QB's number shuffled among the games of a team-season
    games = t.select("game_id", "posteam", "season", "z").unique(
        ["game_id", "posteam"], maintain_order=True
    )
    gvals, ggrp = games["z"].to_numpy().astype(float) / STEP, codes(games, "posteam", "season")
    keys = t.select("game_id", "posteam")
    null, fakes = [], []
    for i in range(200):
        f = shuffle_within(gvals, ggrp, rg)
        fx = keys.join(
            games.select("game_id", "posteam").with_columns(f=pl.Series(f)),
            on=["game_id", "posteam"],
            how="left",
            maintain_order="left",
        )["f"].to_numpy()
        frx = A.residualize(fx, groups, tol=1e-6, rounds=60)
        null.append(float(frx @ y / (frx @ frx)))
        if i < 100:
            fakes.append((fx, frx))
    bar = float(np.quantile(null, 0.95))
    say(
        "  beats %.1f%% of shuffles (mean %+.4f); 95th of shuffles %+.4f"
        % (100 * np.mean(b > np.array(null)), np.mean(null), bar)
    )
    for eff in [0.0, 0.1, 0.2, 0.3]:
        found = 0
        for fx, frx in fakes:
            est = float(frx @ (y + eff * fx) / (frx @ frx))
            found += est > bar and est - 1.645 * se > 0
        say(f"  planted {eff} yards per step: held {100 * found / len(fakes):.0f}% of the time")
    for s in range(2016, LAST + 1):
        tt = t.filter(c("season") == s)
        _, cl, _, r2, y2 = fit(tt, "oe")
        bb, sse = cluster_slope(r2, y2, cl)
        say(f"    season {s}: {interval(bb, sse)}")

    say("readings")
    g2, cl2, _, r2, y2 = fit(t, "oe", call=False)
    say("  call not held:", interval(*cluster_slope(r2, y2, cl2)))
    say(
        "  stuff rate, call held (share per step):",
        interval(*cluster_slope(rx, t["stuff"].to_numpy(), cluster)),
    )
    say(
        "  points a carry, call held:",
        interval(
            *cluster_slope(A.residualize(x, groups), t["epa"].fill_null(0).to_numpy(), cluster)
        ),
    )
    wp = with_participation(t).filter(c("box").is_not_null())
    g3, cl3, x3, r3, _ = fit(wp, "box")
    say(
        "  men in the box, call held (2016-2024):",
        interval(*cluster_slope(r3, wp["box"].to_numpy(), cl3)),
    )
    w = (
        ybc_games()
        .join(
            starters().select("game_id", team="posteam", season="season", qb="qb", z="z"),
            on=["game_id", "team"],
        )
        .filter(c("carries") > 0)
    )
    gg = [codes(w, "team", "season")]
    wx = A.residualize(w["z"].to_numpy().astype(float) / STEP, gg)
    weight = w["carries"].to_numpy().astype(float)
    bb = float((weight * wx) @ w["ybc_att"].to_numpy() / ((weight * wx) @ wx))
    say(
        f"  yards before contact a carry, same team-season, game level (2018-2024): {bb:+.4f} per step (not call-held)"
    )
    # between seasons: the back stays on his team, the quarterback's number changes
    back = (
        t.group_by("rusher_player_id", "posteam", "season")
        .agg(oe=c("oe").mean(), z=c("z").mean(), n=pl.len())
        .filter(c("n") >= 50)
    )
    nxt = back.with_columns(season=c("season") - 1)
    j = back.join(nxt, on=["rusher_player_id", "posteam", "season"], suffix="_next")
    dz = (j["z_next"] - j["z"]).to_numpy() / STEP
    dy = (j["oe_next"] - j["oe"]).to_numpy()
    wt = (j["n"] * j["n_next"] / (j["n"] + j["n_next"])).to_numpy()
    X = np.column_stack([np.ones(len(dz)), dz]) * np.sqrt(wt)[:, None]
    beta = np.linalg.lstsq(X, dy * np.sqrt(wt), rcond=None)[0]
    teams = codes(j, "posteam")
    draws = []
    for _ in range(2000):
        pick = rg.integers(0, teams.max() + 1, teams.max() + 1)
        cnt = np.bincount(pick, minlength=teams.max() + 1)[teams]
        draws.append(
            np.linalg.lstsq(X * np.sqrt(cnt)[:, None], dy * np.sqrt(wt * cnt), rcond=None)[0][1]
        )
    say(
        f"  between seasons, same back and team ({j.height} pairs): {beta[1]:+.3f} per step (90% {np.quantile(draws, 0.05):+.3f} to {np.quantile(draws, 0.95):+.3f})"
    )

    # pays: next game's backs' yards a carry, walk-forward, with the starter's rate from earlier games only
    gm = (
        t.group_by("game_id", "season", "week", team="posteam", opp="defteam", qb="qb")
        .agg(y=c("y20").mean(), n=pl.len())
        .sort("season", "week", "game_id")
    )
    s0 = (
        starters()
        .sort("qb", "season", "week")
        .with_columns(
            prior=(c("designed").cum_sum().shift(1) / c("designed").cum_count().shift(1)).over("qb")
        )
        .select("game_id", team="posteam", prior="prior")
    )
    gm = (
        gm.join(s0, on=["game_id", "team"])
        .sort("team", "season", "week")
        .with_columns(own=c("y").shift(1).rolling_mean(16, min_samples=4).over("team"))
    )
    d = (
        gm.sort("opp", "season", "week")
        .with_columns(dy=c("y").shift(1).rolling_mean(16, min_samples=4).over("opp"))
        .select("game_id", "opp", "dy")
    )
    gm = gm.join(d, on=["game_id", "opp"]).drop_nulls(["own", "dy", "prior"])
    errs = []
    for s in range(2018, LAST + 1):
        tr, te = gm.filter(c("season") < s), gm.filter(c("season") == s)
        e = []
        for cols in [["own", "dy"], ["own", "dy", "prior"]]:
            Xa = np.column_stack([np.ones(tr.height)] + [tr[v].to_numpy() for v in cols])
            wa = np.sqrt(tr["n"].to_numpy())
            bb = np.linalg.lstsq(Xa * wa[:, None], tr["y"].to_numpy() * wa, rcond=None)[0]
            Xb = np.column_stack([np.ones(te.height)] + [te[v].to_numpy() for v in cols])
            e.append(te["n"].to_numpy() * (te["y"].to_numpy() - Xb @ bb) ** 2)
        errs.append(te.select("season", "week").with_columns(a=pl.Series(e[0]), b=pl.Series(e[1])))
    per = pl.concat(errs)
    wk = per.group_by("season", "week").agg(a=c("a").sum(), b=c("b").sum()).sort("season", "week")
    a, bbb = wk["a"].to_numpy(), wk["b"].to_numpy()
    i = rg.integers(0, len(a), (2000, len(a)))
    gain = 1 - bbb[i].sum(1) / a[i].sum(1)
    say(
        "  pays: next game's backs' yards, squared error removed %+.3f%% (90%% %+.3f to %+.3f)"
        % (
            100 * (1 - bbb.sum() / a.sum()),
            100 * np.quantile(gain, 0.05),
            100 * np.quantile(gain, 0.95),
        )
    )
    for row in (
        per.group_by("season").agg(g=1 - c("b").sum() / c("a").sum()).sort("season").iter_rows()
    ):
        say(f"    {row[0]}: {100 * row[1]:+.3f}%")


if __name__ == "__main__":
    main()
