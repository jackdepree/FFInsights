# ruff: noqa: E501
"""H330: a tight end who both blocks and catches helps the run. Two-way labels come from the season before.
RP_rules.md."""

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
    raw,
    rosters,
    runs,
    say,
    shuffle_within,
    with_participation,
)
from rp_lineman import snaps

from pcf.validation import attribution as A


def plays(season: int) -> pl.DataFrame:
    """Every designed run and dropback with who was on the field and which tight ends."""
    p = pbp(season).filter(
        (
            (c("play_type") == "run")
            & (c("qb_kneel").fill_null(0) == 0)
            & (c("qb_scramble").fill_null(0) == 0)
        )
        | (c("qb_dropback") == 1)
    )
    p = p.filter(c("two_point_attempt").fill_null(0) == 0)
    part = raw(
        "participation",
        season,
        ["nflverse_game_id", "play_id", "offense_players", "defenders_in_box", "offense_personnel"],
    ).select(
        game_id="nflverse_game_id",
        play_id=c("play_id").cast(pl.Int64),
        on="offense_players",
        box=c("defenders_in_box").cast(pl.Float64),
        pers="offense_personnel",
    )
    return p.join(part, on=["game_id", "play_id"]).filter(c("on").is_not_null() & (c("on") != ""))


def labels() -> pl.DataFrame:
    """gsis_id, season (the season the label is used in), two_way (from the season before)."""
    s = snaps().filter(c("gsis_id").is_not_null())
    out = []
    for before in range(2016, LAST):
        p = plays(before).with_columns(
            run=(c("play_type") == "run") & (c("qb_dropback").fill_null(0) == 0),
            players=c("on").str.split(";"),
        )
        tes = set(rosters(before).filter(c("position") == "TE")["gsis_id"])
        ok = (
            set(
                s.filter(c("season") == before)
                .group_by("gsis_id")
                .agg(n=c("offense_snaps").sum())
                .filter(c("n") >= 150)["gsis_id"]
            )
            & tes
        )
        team_games = p.group_by("game_id", "posteam").agg(
            runs=c("run").sum(), backs=(~c("run")).sum()
        )
        e = p.select("game_id", "posteam", "run", "players").explode("players")
        e = e.filter(c("players").is_in(sorted(ok)))
        per = e.group_by("game_id", "posteam", gsis_id="players").agg(
            on_runs=c("run").sum(), on_backs=(~c("run")).sum()
        )
        per = per.join(team_games, on=["game_id", "posteam"])
        t = per.group_by("gsis_id").agg(
            run_share=c("on_runs").sum() / c("runs").sum(),
            pass_share=c("on_backs").sum() / c("backs").sum(),
            dropbacks=c("on_backs").sum(),
        )
        targets = (
            raw("pbp", before, ["receiver_player_id", "season_type", "pass_attempt", "sack"])
            .filter((c("season_type") == "REG") & (c("pass_attempt") == 1) & (c("sack") == 0))
            .group_by(gsis_id="receiver_player_id")
            .len("targets")
        )
        t = t.join(targets, on="gsis_id", how="left").with_columns(
            rate=c("targets").fill_null(0) / c("dropbacks")
        )
        median = t["rate"].median()
        t = t.with_columns(
            two_way=(c("run_share") >= 0.5) & (c("pass_share") >= 0.5) & (c("rate") >= median),
            season=pl.lit(before + 1, pl.Int32),
        )
        out.append(t)
    return pl.concat(out)


def table() -> tuple[pl.DataFrame, pl.DataFrame]:
    lab = labels()
    r = expected(runs().filter(c("back")), "y20", range(2017, LAST + 1))
    r = with_participation(r)
    r = r.join(
        pl.concat(
            [
                rosters(s)
                .filter(c("position") == "TE")
                .select(season=pl.lit(s, pl.Int32), te="gsis_id")
                for s in range(2017, LAST + 1)
            ]
        )
        .group_by("season")
        .agg(tes=c("te")),
        on="season",
    )
    on = r["on"].fill_null("").str.split(";").to_list()
    te_sets = [set(v) for v in r["tes"].to_list()]
    mine = [[p for p in v if p in t] for v, t in zip(on, te_sets, strict=True)]
    r = r.with_columns(
        n_te=pl.Series([len(m) for m in mine]),
        te=pl.Series([m[0] if len(m) == 1 else None for m in mine], dtype=pl.String),
    ).filter(c("n_te") == 1)
    r = r.join(
        lab.select("gsis_id", "season", "two_way"),
        left_on=["te", "season"],
        right_on=["gsis_id", "season"],
        how="inner",
    )
    return r.drop("tes"), lab


def within(r: pl.DataFrame, y: str = "oe"):
    """Two-way minus one-way inside the same team-season (team-seasons with both)."""
    both = r.group_by("posteam", "season").agg(k=c("two_way").n_unique()).filter(c("k") == 2)
    r = r.join(both, on=["posteam", "season"], how="semi").sort("game_id", "play_id")
    group = codes(r, "posteam", "season")
    x = r["two_way"].cast(pl.Float64).to_numpy()
    rx = A.residualize(x, [group])
    return r, group, x, rx, r[y].to_numpy().astype(float)


def main() -> None:
    r, lab = table()
    say(
        "H330: tight-end labels by season (two-way, one-way):",
        [
            (
                s,
                int(lab.filter(c("season") == s)["two_way"].sum()),
                lab.filter((c("season") == s) & ~c("two_way")).height,
            )
            for s in range(2017, LAST + 1)
        ],
    )
    say(
        "  runs with one labeled tight end:", r.height, "; two-way share %.2f" % r["two_way"].mean()
    )
    w, group, x, rx, y = within(r)
    say("  team-seasons with both kinds:", len(np.unique(group)), "runs", w.height)
    b, se = cluster_slope(rx, y, group)
    say("  yards over expected a run, two-way minus one-way, same team-season:", interval(b, se))
    # null: the label shuffled among tight ends within a season
    te = w.group_by("te", "season").agg(v=c("two_way").first()).sort("season", "te")
    rg = np.random.default_rng(SEED)
    keys = w.select("te", "season")
    null, found = [], {0.0: 0, 0.2: 0, 0.3: 0}
    values, grp = te["v"].cast(pl.Float64).to_numpy(), codes(te, "season")
    fakes = []
    for _ in range(300):
        f = shuffle_within(values, grp, rg)
        fx = keys.join(
            te.select("te", "season").with_columns(f=pl.Series(f)),
            on=["te", "season"],
            how="left",
            maintain_order="left",
        )["f"].to_numpy()
        frx = A.residualize(fx, [group])
        null.append(float(frx @ y / (frx @ frx)))
        fakes.append((fx, frx))
    bar = float(np.quantile(null, 0.95))
    say(
        "  beats %.1f%% of shuffles; 95th of shuffles %+.4f"
        % (100 * np.mean(b > np.array(null)), bar)
    )
    for eff in found:
        for fx, frx in fakes:
            est = float(frx @ (y + eff * fx) / (frx @ frx))
            found[eff] += est > bar and est - 1.645 * se > 0
        say(f"  planted {eff} yards: held {100 * found[eff] / len(fakes):.0f}% of the time")
    for s in range(2017, LAST + 1):
        i = w["season"].to_numpy() == s
        if i.sum():
            rs = A.residualize(x[i], [codes(w.filter(c("season") == s), "posteam")])
            say(
                f"    season {s}: {rs @ y[i] / (rs @ rs):+.3f} ({len(np.unique(group[i]))} team-seasons)"
            )

    say("readings")
    # across teams, same personnel: defense-season and last season's team run efficiency held
    full = r.sort("game_id", "play_id")
    prev = (
        expected(runs().filter(c("back")), "y20", range(2016, LAST + 1))
        .group_by("posteam", "season")
        .agg(prev=c("oe").mean())
        .with_columns(season=c("season") + 1)
    )
    full = full.join(prev, on=["posteam", "season"], how="inner")
    g = codes(full, "defteam", "season")
    xx = A.residualize(full["two_way"].cast(pl.Float64).to_numpy(), [g])
    pv = A.residualize(full["prev"].to_numpy(), [g])
    xx = xx - pv * (pv @ xx) / (pv @ pv)
    bb, sse = cluster_slope(
        xx, full["oe"].to_numpy().astype(float), codes(full, "posteam", "season")
    )
    say("  across teams (defense and last season's run game held):", interval(bb, sse))
    for label, col in [
        ("men in the box", "box"),
        ("points added a run", "epa"),
        ("stuff rate", "stuff"),
    ]:
        ww = w.filter(c(col).is_not_null())
        gg = codes(ww, "posteam", "season")
        cell = codes(ww, "down", "togo", "field", "gun")
        rxx = A.residualize(ww["two_way"].cast(pl.Float64).to_numpy(), [gg, cell])
        bb, sse = cluster_slope(rxx, ww[col].to_numpy().astype(float), gg)
        say(f"  {label}, situation held, same team-season:", interval(bb, sse))
    # all plays, points added
    a = pl.concat(
        [
            plays(s)
            .with_columns(season=pl.lit(s, pl.Int32))
            .select("game_id", "play_id", "season", "posteam", "epa", "on", "down", "qb_dropback")
            for s in range(2017, LAST + 1)
        ]
    )
    tes = {
        (s, p)
        for s in range(2017, LAST + 1)
        for p in rosters(s).filter(c("position") == "TE")["gsis_id"]
    }
    one = [
        [p for p in v.split(";") if (s, p) in tes]
        for v, s in zip(a["on"], a["season"], strict=True)
    ]
    a = a.with_columns(
        te=pl.Series([m[0] if len(m) == 1 else None for m in one], dtype=pl.String)
    ).drop("on")
    a = a.join(
        lab.select(te="gsis_id", season="season", two_way="two_way"),
        on=["te", "season"],
        how="inner",
    ).drop_nulls(["epa", "down"])
    both = a.group_by("posteam", "season").agg(k=c("two_way").n_unique()).filter(c("k") == 2)
    a = a.join(both, on=["posteam", "season"], how="semi")
    gg = codes(a, "posteam", "season")
    for label, mask in [
        ("all plays", np.ones(a.height, bool)),
        ("dropbacks", a["qb_dropback"].to_numpy() == 1),
    ]:
        aa, ga = a.filter(pl.Series(mask)), gg[mask]
        ga = np.unique(ga, return_inverse=True)[1]
        rxx = A.residualize(aa["two_way"].cast(pl.Float64).to_numpy(), [ga, codes(aa, "down")])
        bb, sse = cluster_slope(rxx, aa["epa"].to_numpy().astype(float), ga)
        say(f"  points added, {label} ({aa.height}), same team-season:", interval(bb, sse))
    # play action (FTN, 2022-2024): the gain of a play-action dropback beside the other dropbacks
    f = pl.concat(
        [
            raw("ftn_charting", s, ["nflverse_game_id", "nflverse_play_id", "is_play_action"])
            for s in range(2022, LAST + 1)
        ],
        how="vertical_relaxed",
    )
    f = f.select(
        game_id="nflverse_game_id",
        play_id=c("nflverse_play_id").cast(pl.Int64),
        pa="is_play_action",
    )
    j = a.filter(c("qb_dropback") == 1).join(f, on=["game_id", "play_id"], how="inner")
    gg = codes(j, "posteam", "season")
    pa = j["pa"].cast(pl.Float64).to_numpy()
    two = j["two_way"].cast(pl.Float64).to_numpy()
    X = np.column_stack([A.residualize(v, [gg]) for v in [pa, two, pa * two]])
    yy = A.residualize(j["epa"].to_numpy().astype(float), [gg])
    beta = np.linalg.lstsq(X, yy, rcond=None)[0]
    u = np.unique(gg)
    XtX = np.stack([X[gg == k].T @ X[gg == k] for k in u])
    XtY = np.stack([X[gg == k].T @ yy[gg == k] for k in u])
    dr = []
    for _ in range(1000):
        i = rg.integers(0, len(u), len(u))
        dr.append(np.linalg.solve(XtX[i].sum(0), XtY[i].sum(0))[2])
    say(
        "  play-action gain, extra with the two-way man, points a dropback (2022-2024): %+.3f (%+.3f to %+.3f)"
        % (beta[2], *np.quantile(dr, [0.05, 0.95]))
    )
    # games he misses: the team's one-tight-end runs in games without its two-way man
    main = (
        r.filter(c("two_way"))
        .group_by("posteam", "season", "te")
        .len()
        .sort("posteam", "season", "len", "te")
        .group_by("posteam", "season", maintain_order=True)
        .last()
        .drop("len")
    )
    played = (
        snaps()
        .filter(c("offense_snaps") > 0)
        .select("game_id", te="gsis_id")
        .with_columns(played=pl.lit(1.0))
    )
    allr = expected(runs().filter(c("back")), "y20", range(2017, LAST + 1)).join(
        main, on=["posteam", "season"], how="inner"
    )
    allr = allr.join(played, on=["game_id", "te"], how="left").with_columns(
        c("played").fill_null(0.0)
    )
    allr = allr.join(
        allr.group_by("posteam", "season").agg(k=c("played").n_unique()).filter(c("k") == 2),
        on=["posteam", "season"],
        how="semi",
    )
    gg = codes(allr, "posteam", "season")
    rxx = A.residualize(allr["played"].to_numpy(), [gg])
    bb, sse = cluster_slope(rxx, allr["oe"].to_numpy().astype(float), gg)
    say(
        f"  games he plays against games he misses ({allr.filter(c('played') == 0)['game_id'].n_unique()} games missed, all backs' runs):",
        interval(bb, sse),
    )


if __name__ == "__main__":
    main()
