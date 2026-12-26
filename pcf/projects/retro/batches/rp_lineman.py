# ruff: noqa: E501
"""H337 (one lineman losing ruins the run): does the weakest of the five matter beyond their average? RP_rules.md."""

from __future__ import annotations

import numpy as np
import polars as pl
from rp_common import (
    BACKS,
    LAST,
    OL,
    RAW,
    SEED,
    boot_mean,
    c,
    codes,
    expected,
    franchise,
    raw,
    rosters,
    runs,
    say,
    shuffle_within,
    with_participation,
)

from pcf.validation import attribution as A
from pcf.validation.consistency import consistency

PEOPLE = pl.read_parquet(RAW / "players" / "players.parquet")
PFR = (
    PEOPLE.filter(c("pfr_id").is_not_null())
    .select("gsis_id", "pfr_id")
    .unique("pfr_id", maintain_order=True)
)


def snaps() -> pl.DataFrame:
    s = pl.concat(
        [
            raw(
                "snap_counts",
                y,
                [
                    "game_id",
                    "season",
                    "week",
                    "game_type",
                    "pfr_player_id",
                    "position",
                    "team",
                    "offense_snaps",
                    "offense_pct",
                ],
            )
            for y in range(2012, LAST + 1)
        ],
        how="vertical_relaxed",
    )
    return (
        s.filter(c("game_type") == "REG")
        .join(PFR, left_on="pfr_player_id", right_on="pfr_id", how="left")
        .with_columns(franchise("team"), c("season").cast(pl.Int32), c("week").cast(pl.Int32))
    )


def contracts() -> pl.DataFrame:
    k = pl.read_parquet(
        RAW / "contracts" / "historical_contracts.parquet",
        columns=["gsis_id", "year_signed", "years", "apy_cap_pct"],
    )
    return k.drop_nulls(["gsis_id", "year_signed"]).filter(c("year_signed") <= LAST)


def cap_share(players: pl.DataFrame) -> pl.DataFrame:
    """gsis_id, season, cap: the share on his latest contract signed by that season; 0 where none."""
    j = players.join(contracts(), on="gsis_id", how="left").filter(
        c("year_signed").is_null() | (c("year_signed") <= c("season"))
    )
    got = (
        j.sort("gsis_id", "season", "year_signed", "apy_cap_pct")
        .group_by("gsis_id", "season", maintain_order=True)
        .last()
    )
    return players.join(
        got.select("gsis_id", "season", cap="apy_cap_pct"), on=["gsis_id", "season"], how="left"
    ).with_columns(c("cap").fill_null(0))


def quality(s: pl.DataFrame) -> pl.DataFrame:
    """One row per lineman-season: the three things known before it, standardized within season, averaged."""
    ol = s.filter(c("position").is_in(OL) & c("gsis_id").is_not_null() & (c("offense_snaps") > 0))
    who = ol.select("gsis_id", "season").unique(maintain_order=True)
    past = (
        s.filter(c("gsis_id").is_not_null())
        .group_by("gsis_id", "season")
        .agg(n=c("offense_snaps").sum())
    )
    before = (
        who.join(past.rename({"season": "then"}), on="gsis_id", how="left")
        .filter(c("then") < c("season"))
        .group_by("gsis_id", "season")
        .agg(before=c("n").sum())
    )
    pick = (
        PEOPLE.select("gsis_id", pick=c("draft_pick").cast(pl.Float64))
        .drop_nulls("gsis_id")
        .unique("gsis_id", maintain_order=True)
    )
    q = (
        cap_share(who)
        .join(before, on=["gsis_id", "season"], how="left")
        .join(pick, on="gsis_id", how="left")
    )
    q = q.with_columns(
        draft=-c("pick").fill_null(270).log(),
        exp=(c("before").fill_null(0) + 1).log(),
    )
    z = [
        ((c(x) - c(x).mean().over("season")) / c(x).std().over("season")).alias("z_" + x)
        for x in ["cap", "draft", "exp"]
    ]
    return q.with_columns(z).select(
        "gsis_id", "season", quality=(c("z_cap") + c("z_draft") + c("z_exp")) / 3
    )


def fives(s: pl.DataFrame) -> pl.DataFrame:
    """team-game: average quality of the five linemen with the most snaps, and the shortfall of the worst."""
    q = quality(s)
    ol = s.filter(c("position").is_in(OL) & c("gsis_id").is_not_null()).join(
        q, on=["gsis_id", "season"], how="inner"
    )
    top = (
        ol.sort("game_id", "team", "offense_pct", "gsis_id", descending=[False, False, True, False])
        .group_by("game_id", "team", maintain_order=True)
        .head(5)
    )
    return (
        top.group_by("game_id", "season", "week", "team")
        .agg(n=pl.len(), mean_q=c("quality").mean(), worst=c("quality").min(), ids=c("gsis_id"))
        .filter(c("n") == 5)
        .with_columns(shortfall=c("mean_q") - c("worst"))
    )


def ybc_games() -> pl.DataFrame:
    w = pl.concat(
        [
            raw(
                "pfr_week_rush",
                y,
                [
                    "game_id",
                    "season",
                    "team",
                    "pfr_player_id",
                    "carries",
                    "rushing_yards_before_contact",
                    "game_type",
                ],
            )
            for y in range(2018, LAST + 1)
        ],
        how="vertical_relaxed",
    ).filter(c("game_type") == "REG")
    pos = pl.concat(
        [
            rosters(y).select(season=pl.lit(y, pl.Int32), gsis_id="gsis_id", pos="position")
            for y in range(2018, LAST + 1)
        ]
    )
    w = (
        w.with_columns(c("season").cast(pl.Int32), franchise("team"))
        .join(PFR, left_on="pfr_player_id", right_on="pfr_id", how="left")
        .join(pos, on=["season", "gsis_id"], how="left")
        .filter(c("pos").is_in(BACKS))
    )
    return (
        w.group_by("game_id", "team")
        .agg(ybc=c("rushing_yards_before_contact").sum(), carries=c("carries").sum())
        .with_columns(ybc_att=c("ybc") / c("carries"))
    )


def table() -> pl.DataFrame:
    r = expected(
        with_participation(runs()).filter(c("back")), "stuff", range(2017, LAST + 1), box=True
    )
    g = r.group_by("game_id", "season", "week", team="posteam", opp="defteam").agg(
        n=pl.len(), oe=c("oe").mean(), stuff=c("stuff").mean()
    )
    return g.join(fives(snaps()), on=["game_id", "season", "week", "team"], how="inner").join(
        ybc_games().select("game_id", "team", "ybc_att", "carries"),
        on=["game_id", "team"],
        how="left",
    )


def weighted_within(t: pl.DataFrame, cols: list[str], y: str, w: str):
    """Weighted least squares of y on cols with season and opposing defense-season taken out."""
    weight = np.sqrt(t[w].to_numpy().astype(float))
    groups = [codes(t, "season"), codes(t, "opp", "season")]

    def take(v):
        # weighted within-group removal by alternating weighted means
        r = v.astype(float).copy()
        ww = weight**2
        for _ in range(100):
            moved = 0.0
            for g in groups:
                m = np.bincount(g, ww * r) / np.bincount(g, ww)
                r -= m[g]
                moved = max(moved, np.abs(m).max())
            if moved < 1e-9:
                break
        return r

    X = np.column_stack([take(t[x].to_numpy()) * weight for x in cols])
    Y = take(t[y].to_numpy()) * weight
    return X, Y, take


def slopes(X, Y):
    return np.linalg.lstsq(X, Y, rcond=None)[0]


def cluster_ci(X, Y, cluster, draws=2000):
    u = np.unique(cluster)
    XtX = np.stack([X[cluster == k].T @ X[cluster == k] for k in u])
    XtY = np.stack([X[cluster == k].T @ Y[cluster == k] for k in u])
    rg = np.random.default_rng(SEED)
    out = []
    for _ in range(draws):
        i = rg.integers(0, len(u), len(u))
        out.append(np.linalg.solve(XtX[i].sum(0), XtY[i].sum(0)))
    out = np.array(out)
    return np.quantile(out, [0.05, 0.95], axis=0), out


def test(t: pl.DataFrame, y: str, w: str, label: str, shuffles: int = 500, plant: float = 0.0):
    t = t.filter(c(y).is_not_null() & (c(w) > 0))
    cols = ["mean_q", "shortfall"]
    X, Y, take = weighted_within(t, cols, y, w)
    b = slopes(X, Y)
    cluster = codes(t, "team", "season")
    ci, dr = cluster_ci(X, Y, cluster)
    sd = t["shortfall"].std()
    sdm = t["mean_q"].std()
    scale = 100 if y in ("oe", "stuff") else 1
    say(
        f"  {label}: n {t.height}; per standard step, average quality {scale * b[0] * sdm:+.3f} ({scale * ci[0, 0] * sdm:+.3f} to {scale * ci[1, 0] * sdm:+.3f}); shortfall {scale * b[1] * sd:+.3f} ({scale * ci[0, 1] * sd:+.3f} to {scale * ci[1, 1] * sd:+.3f})"
    )
    fifth = (
        t["mean_q"]
        .qcut(5, labels=[str(i) for i in range(5)], allow_duplicates=True)
        .cast(pl.String)
    )
    grp = codes(t.with_columns(fifth=fifth), "season", "fifth")
    rg = np.random.default_rng(SEED + 1)
    raw_short = t["shortfall"].to_numpy()
    weight = np.sqrt(t[w].to_numpy().astype(float))
    null = []
    for _ in range(shuffles):
        s = shuffle_within(raw_short, grp, rg)
        X2 = np.column_stack([X[:, 0], take(s) * weight])
        null.append(slopes(X2, Y)[1])
    null = np.array(null)
    say(
        f"    shortfall beats {100 * (b[1] > null).mean():.1f}% of shuffles; 95th of shuffles {scale * np.quantile(null, 0.95) * sd:+.3f}"
    )
    return t, X, Y, take, b, ci, null, grp, sd, sdm, scale, dr


def power(
    t, X, Y, take, b, ci, null, grp, sd, scale, effect_pts: float, w: str, n: int = 300
) -> float:
    """Plant `effect_pts` points of stuff rate per standard step of a shuffled shortfall on the real games;
    the share of plants the held rule finds."""
    rg = np.random.default_rng(SEED + 2)
    weight = np.sqrt(t[w].to_numpy().astype(float))
    se = (ci[1, 1] - ci[0, 1]) / (2 * 1.645)
    bar = np.quantile(null, 0.95)
    raw_short = t["shortfall"].to_numpy()
    found = 0
    for _ in range(n):
        s = shuffle_within(raw_short, grp, rg)
        X2 = np.column_stack([X[:, 0], take(s) * weight])
        Y2 = Y + take(s * effect_pts / 100 / sd) * weight
        got = slopes(X2, Y2)[1]
        found += got > bar and got - 1.645 * se > 0
    return found / n


def main() -> None:
    t = table()
    say(
        "H337: team-games",
        t.height,
        "seasons",
        sorted(t["season"].unique()),
        "; stuff rate",
        round(float(t["stuff"].mean()), 3),
    )
    say(
        "  shortfall: mean %.2f, sd %.2f; correlation with average quality %.2f"
        % (
            t["shortfall"].mean(),
            t["shortfall"].std(),
            np.corrcoef(t["shortfall"], t["mean_q"])[0, 1],
        )
    )
    res = test(t, "oe", "n", "stuffs over expected (points)")
    tt, X, Y, take, b, ci, null, grp, sd, sdm, scale, dr = res
    for eff in [0.0, 0.25, 0.5, 1.0]:
        say(
            f"    planted {eff} points per step: held {100 * power(tt, X, Y, take, b, ci, null, grp, sd, scale, eff, 'n'):.0f}% of the time"
        )
    say(
        "    shortfall slope beyond average's (per step, weakest says more): share of draws with |shortfall| > |average|: %.3f"
        % (np.abs(dr[:, 1] * sd) > np.abs(dr[:, 0] * sdm)).mean()
    )
    for s in sorted(tt["season"].unique()):
        i = tt["season"].to_numpy() == s
        bs = slopes(X[i], Y[i])
        say(f"    season {s}: shortfall {100 * bs[1] * sd:+.3f}, average {100 * bs[0] * sdm:+.3f}")
    test(t, "ybc_att", "carries", "yards before contact a carry (2018-2024)")

    # backup games: only the worst man is a backup (he is not among the team's usual five that season)
    usual = fives(snaps())
    starts = usual.explode("ids").group_by("team", "season", gsis_id="ids").agg(g=pl.len())
    top5 = (
        starts.sort("team", "season", "g", "gsis_id", descending=[False, False, True, False])
        .group_by("team", "season", maintain_order=True)
        .head(5)
    )
    keys = set(zip(top5["team"], top5["season"], top5["gsis_id"]))
    q = quality(snaps())
    qmap = {(g, s): v for g, s, v in q.iter_rows()}
    flag = []
    for row in usual.iter_rows(named=True):
        out = [p for p in row["ids"] if (row["team"], row["season"], p) not in keys]
        worst = min(row["ids"], key=lambda p: qmap[(p, row["season"])])
        flag.append((row["game_id"], row["team"], len(out), len(out) == 1 and out[0] == worst))
    f = pl.DataFrame(flag, schema=["game_id", "team", "backups", "worst_is_backup"], orient="row")
    j = tt.join(f, on=["game_id", "team"], how="left")
    for label, mask in [
        ("only the worst man is a backup", j["worst_is_backup"]),
        ("no backup playing", j["backups"] == 0),
        ("one backup, not the worst", (j["backups"] == 1) & ~j["worst_is_backup"]),
    ]:
        x = j.filter(mask)
        sums = x.group_by("team", "season").agg(s=(c("oe") * c("n")).sum(), n=c("n").sum())
        lo, hi = boot_mean(sums["s"].to_numpy(), sums["n"].to_numpy())
        say(
            f"    {label}: {x.height} games, stuffs over expected {100 * float((x['oe'] * x['n']).sum() / x['n'].sum()):+.2f} points (90% {100 * lo:+.2f} to {100 * hi:+.2f})"
        )

    # pays: next game's stuff rate, walk-forward by season
    g = tt.sort("team", "season", "week").with_columns(
        own=c("stuff").shift(1).rolling_mean(16, min_samples=4).over("team"),
    )
    d = (
        tt.sort("opp", "season", "week")
        .with_columns(dstuff=c("stuff").shift(1).rolling_mean(16, min_samples=4).over("opp"))
        .select("game_id", "opp", "dstuff")
    )
    g = g.join(d, on=["game_id", "opp"]).drop_nulls(["own", "dstuff"])
    errs = {"base": [], "with": []}
    keys_ = []
    for s in range(2019, LAST + 1):
        tr, te = g.filter(c("season") < s), g.filter(c("season") == s)
        for lab, cols in [
            ("base", ["mean_q", "own", "dstuff"]),
            ("with", ["mean_q", "own", "dstuff", "shortfall"]),
        ]:
            Xa = np.column_stack([np.ones(tr.height)] + [tr[x].to_numpy() for x in cols])
            wa = np.sqrt(tr["n"].to_numpy())
            beta = np.linalg.lstsq(Xa * wa[:, None], tr["stuff"].to_numpy() * wa, rcond=None)[0]
            Xb = np.column_stack([np.ones(te.height)] + [te[x].to_numpy() for x in cols])
            errs[lab].append(te["n"].to_numpy() * (te["stuff"].to_numpy() - Xb @ beta) ** 2)
        keys_.append(te.select("season", "week"))
    k = pl.concat(keys_)
    per = k.with_columns(
        a=pl.Series(np.concatenate(errs["base"])), b=pl.Series(np.concatenate(errs["with"]))
    )
    wk = per.group_by("season", "week").agg(a=c("a").sum(), b=c("b").sum()).sort("season", "week")
    rg = np.random.default_rng(SEED)
    a, bb = wk["a"].to_numpy(), wk["b"].to_numpy()
    i = rg.integers(0, len(a), (2000, len(a)))
    gain = 1 - bb[i].sum(1) / a[i].sum(1)
    say(
        "  pays: next game's stuff rate, squared error removed by adding the shortfall %+.3f%% (90%% %+.3f to %+.3f)"
        % (
            100 * (1 - bb.sum() / a.sum()),
            100 * np.quantile(gain, 0.05),
            100 * np.quantile(gain, 0.95),
        )
    )
    for r_ in (
        per.group_by("season").agg(g=1 - c("b").sum() / c("a").sum()).sort("season").iter_rows()
    ):
        say(f"    {r_[0]}: {100 * r_[1]:+.3f}%")

    cons = consistency(
        tt.select("team", "season", "week", "shortfall", "mean_q"), ["shortfall", "mean_q"]
    )
    say(cons.select("measure", "week_r", "week_lo", "season_r", "season_lo", "verdict"))
    assert A


if __name__ == "__main__":
    main()
