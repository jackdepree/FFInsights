# ruff: noqa: E501
"""H338: a great back is vision and balance. Both measures are fixed in RP_rules.md before any name is read."""

from __future__ import annotations

import numpy as np
import polars as pl
from rp_common import BACKS, LAST, RAW, SEED, c, expected, franchise, names, raw, rosters, runs, say
from rp_lineman import PEOPLE, PFR

from pcf.validation.consistency import consistency

MIN_CARRIES, MIN_MATES, TARGETS = 80, 30, range(2020, LAST + 1)


def weekly() -> pl.DataFrame:
    """Backs' PFR weekly rushing: carries, yards before and after contact, broken tackles."""
    cols = [
        "game_id",
        "season",
        "week",
        "team",
        "pfr_player_id",
        "carries",
        "rushing_yards_before_contact",
        "rushing_yards_after_contact",
        "rushing_broken_tackles",
        "game_type",
    ]
    w = pl.concat(
        [raw("pfr_week_rush", y, cols) for y in range(2018, LAST + 1)], how="vertical_relaxed"
    ).filter(c("game_type") == "REG")
    pos = pl.concat(
        [
            rosters(y).select(season=pl.lit(y, pl.Int32), gsis_id="gsis_id", pos="position")
            for y in range(2018, LAST + 1)
        ]
    )
    w = w.with_columns(
        c("season").cast(pl.Int32), c("week").cast(pl.Int32), franchise("team")
    ).join(PFR, left_on="pfr_player_id", right_on="pfr_id", how="inner")
    return w.join(pos, on=["season", "gsis_id"], how="left").filter(c("pos").is_in(BACKS)).select(
        "game_id", "season", "week", "team", "gsis_id", "carries",
        ybc=c("rushing_yards_before_contact"), yac=c("rushing_yards_after_contact"), broken=c("rushing_broken_tackles").fill_null(0),
    )  # fmt: skip


def season_measures(w: pl.DataFrame) -> pl.DataFrame:
    t = w.group_by("gsis_id", "season", "team").agg(c("carries", "ybc", "yac", "broken").sum())
    team = w.group_by("team", "season").agg(tc=c("carries").sum(), ty=c("ybc").sum())
    t = t.join(team, on=["team", "season"]).with_columns(mates=c("tc") - c("carries"))
    t = t.with_columns(
        diff=pl.when(c("mates") >= MIN_MATES).then(
            c("ybc") / c("carries") - (c("ty") - c("ybc")) / c("mates")
        )
    )
    s = (
        t.sort("gsis_id", "season", "team")
        .group_by("gsis_id", "season", maintain_order=True)
        .agg(
            carries=c("carries").sum(),
            vision=(c("diff") * c("carries")).sum()
            / c("carries").filter(c("diff").is_not_null()).sum(),
            seen=c("diff").is_not_null().sum(),
            yac_att=c("yac").sum() / c("carries").sum(),
            br_att=c("broken").sum() / c("carries").sum(),
            team=c("team").sort_by("carries").last(),
        )
    )
    s = s.filter((c("carries") >= MIN_CARRIES) & (c("seen") > 0))
    z = [
        ((c(x) - c(x).mean().over("season")) / c(x).std().over("season")).alias("z_" + x)
        for x in ["br_att", "yac_att", "vision"]
    ]
    return s.with_columns(z).with_columns(balance=(c("z_br_att") + c("z_yac_att")) / 2)


def over_expected() -> pl.DataFrame:
    r = expected(runs().filter(c("back")), "y20", range(2018, LAST + 1))
    return r.group_by(gsis_id="rusher_player_id", season="season").agg(
        yoe=c("oe").mean(), n=pl.len()
    )


def pairs(m: pl.DataFrame, y: pl.DataFrame) -> pl.DataFrame:
    a = m.join(y.select("gsis_id", "season", "yoe"), on=["gsis_id", "season"])
    nxt = m.select(
        "gsis_id",
        season=c("season") - 1,
        next_team="team",
        next_vision="vision",
        next_balance="balance",
        next_carries="carries",
    )
    nxt = nxt.join(
        y.select("gsis_id", season=c("season") - 1, target="yoe", next_n="n"),
        on=["gsis_id", "season"],
    )
    return (
        a.join(nxt, on=["gsis_id", "season"])
        .with_columns(target_season=c("season") + 1)
        .sort("gsis_id", "season")
    )


MODELS = {
    "average": [],
    "vision": ["vision"],
    "balance": ["balance"],
    "both": ["vision", "balance"],
    "past": ["yoe"],
    "past+both": ["yoe", "vision", "balance"],
}


def walk(p: pl.DataFrame, target: np.ndarray, models=MODELS) -> tuple[dict, np.ndarray]:
    """Squared errors times carries on each target season's pairs, each model fit on earlier pairs."""
    w = p["next_n"].to_numpy().astype(float)
    season = p["target_season"].to_numpy()
    out = {k: np.zeros(len(w)) for k in models}
    used = np.zeros(len(w), bool)
    for s in TARGETS:
        tr, te = season < s, season == s
        used |= te
        for k, cols in models.items():
            X = np.column_stack([np.ones(len(w))] + [p[x].to_numpy() for x in cols])
            sw = np.sqrt(w[tr])
            beta = np.linalg.lstsq(X[tr] * sw[:, None], target[tr] * sw, rcond=None)[0]
            out[k][te] = w[te] * (target[te] - X[te] @ beta) ** 2
    return {k: v[used] for k, v in out.items()}, used


def player_draws(ids: np.ndarray, draws: int, seed: int = SEED) -> np.ndarray:
    """draws by rows: how many times each row is in a resample of whole players."""
    u, i = np.unique(ids, return_inverse=True)
    rg = np.random.default_rng(seed)
    counts = rg.multinomial(len(u), np.full(len(u), 1 / len(u)), size=draws)
    return counts[:, i]


def gain(e: dict, better: str, than: str, D: np.ndarray) -> tuple[float, float, float]:
    """Share of `than`'s squared error that `better` removes, with its 90% interval."""
    g = 1 - (D @ e[better]) / (D @ e[than])
    return (
        1 - e[better].sum() / e[than].sum(),
        float(np.quantile(g, 0.05)),
        float(np.quantile(g, 0.95)),
    )


def held(e: dict, D: np.ndarray) -> bool:
    return all(gain(e, "both", other, D)[1] > 0 for other in ["average", "vision", "balance"])


def power(p: pl.DataFrame, r: float, sims: int = 200) -> float:
    """Made-up targets: the real ones shuffled, plus vision and balance each correlating r with them."""
    rg = np.random.default_rng(SEED + 3)
    v = p["vision"].to_numpy()
    b = p["balance"].to_numpy()
    v, b = (v - v.mean()) / v.std(), (b - b.mean()) / b.std()
    rho = np.corrcoef(v, b)[0, 1]
    t = p["target"].to_numpy()
    a = r / (1 + rho)  # so each ends up correlating r
    rest = np.sqrt(max(1 - a**2 * (2 + 2 * rho), 0))
    found = 0
    for i in range(sims):
        noise = rg.permutation((t - t.mean()) / t.std())
        fake = t.mean() + t.std() * (a * (v + b) + rest * noise)
        e, used = walk(p, fake, {k: MODELS[k] for k in ["average", "vision", "balance", "both"]})
        D = player_draws(p["gsis_id"].to_numpy()[used], 500, seed=i)
        found += held(e, D)
    return found / sims


def main() -> None:
    assert RAW
    w = weekly()
    m = season_measures(w)
    y = over_expected()
    p = pairs(m, y)
    say(
        "H338: back-seasons",
        m.height,
        "; pairs",
        p.height,
        "; scored pairs (target 2020-2024)",
        p.filter(c("target_season") >= 2020).height,
    )
    say("  correlation of vision with balance %.2f" % np.corrcoef(m["vision"], m["balance"])[0, 1])
    e, used = walk(p, p["target"].to_numpy())
    D = player_draws(p["gsis_id"].to_numpy()[used], 2000)
    for a, b in [
        ("both", "average"),
        ("both", "vision"),
        ("both", "balance"),
        ("vision", "average"),
        ("balance", "average"),
        ("past+both", "past"),
        ("past", "average"),
    ]:
        g = gain(e, a, b, D)
        say(
            f"  {a} against {b}: squared error removed {100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f})"
        )
    season = p["target_season"].to_numpy()[used]
    for s in TARGETS:
        i = season == s
        say(
            f"    {s}: n {i.sum()}, both against average {100 * (1 - e['both'][i].sum() / e['average'][i].sum()):+.2f}%, against vision {100 * (1 - e['both'][i].sum() / e['vision'][i].sum()):+.2f}%, against balance {100 * (1 - e['both'][i].sum() / e['balance'][i].sum()):+.2f}%"
        )
    say("  held by the rule:", held(e, D))
    for r in [0.0, 0.15, 0.25, 0.35]:
        say(f"    planted correlation {r} each: held {100 * power(p, r):.0f}% of the time")

    say("readings")
    for label, mask in [
        ("same team", c("team") == c("next_team")),
        ("new team", c("team") != c("next_team")),
    ]:
        x = p.filter(mask)
        for k in ["vision", "balance"]:
            r = np.corrcoef(x[k], x["next_" + k])[0, 1]
            D2 = player_draws(x["gsis_id"].to_numpy(), 2000)
            a, b = x[k].to_numpy(), x["next_" + k].to_numpy()
            n = D2.sum(1)
            ma, mb = D2 @ a / n, D2 @ b / n
            cov = D2 @ (a * b) / n - ma * mb
            sa, sb = np.sqrt(D2 @ (a * a) / n - ma**2), np.sqrt(D2 @ (b * b) / n - mb**2)
            say(
                f"  {k} repeats, {label} ({x.height} pairs): r {r:+.2f} (90% {np.quantile(cov / sa / sb, 0.05):+.2f} to {np.quantile(cov / sa / sb, 0.95):+.2f})"
            )
    combine = (
        pl.concat(
            [
                pl.read_parquet(f, columns=["pfr_id", "forty", "wt"])
                for f in sorted((RAW / "combine").rglob("*.parquet"))
            ],
            how="vertical_relaxed",
        )
        .drop_nulls("pfr_id")
        .unique("pfr_id", maintain_order=True)
    )
    body = (
        PEOPLE.select("gsis_id", "pfr_id", weight=c("weight").cast(pl.Float64))
        .join(combine, on="pfr_id", how="left")
        .drop_nulls("gsis_id")
        .unique("gsis_id", maintain_order=True)
    )
    q = (
        p.join(body.select("gsis_id", "weight", "forty"), on="gsis_id", how="left")
        .drop_nulls(["weight", "forty"])
        .with_columns(carries_k=c("carries") / 100)
    )
    sel = {
        "average": [],
        "both": ["vision", "balance"],
        "size, speed, carries": ["weight", "forty", "carries_k"],
        "all five": ["weight", "forty", "carries_k", "vision", "balance"],
    }
    e2, used2 = walk(q, q["target"].to_numpy(), sel)
    D2 = player_draws(q["gsis_id"].to_numpy()[used2], 2000)
    for a, b in [("both", "size, speed, carries"), ("all five", "size, speed, carries")]:
        g = gain(e2, a, b, D2)
        say(
            f"  {a} against {b} (backs with a forty, {used2.sum()} pairs): {100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f})"
        )

    # week to week: the measures per game
    g = w.filter(c("carries") > 0)
    tm = g.group_by("game_id", "team").agg(tc=c("carries").sum(), ty=c("ybc").sum())
    g = g.join(tm, on=["game_id", "team"]).with_columns(
        vision=pl.when(c("tc") - c("carries") >= 5).then(
            c("ybc") / c("carries") - (c("ty") - c("ybc")) / (c("tc") - c("carries"))
        ),
        yac_att=c("yac") / c("carries"),
        br_att=c("broken") / c("carries"),
    )
    g = g.filter(c("carries") >= 8).join(
        m.select("gsis_id", "season"), on=["gsis_id", "season"], how="semi"
    )
    z = lambda v: (c(v) - c(v).mean().over("season")) / c(v).std().over("season")  # noqa: E731
    g = g.with_columns(balance=(z("br_att") + z("yac_att")) / 2)
    cons = consistency(g, ["vision", "balance", "yac_att", "br_att"], unit="gsis_id")
    say(
        cons.select(
            "measure",
            "week_r",
            "week_lo",
            "week_hi",
            "season_r",
            "season_lo",
            "season_hi",
            "unit_seasons",
            "verdict",
        )
    )

    say("the CEO's names (read after everything above)")
    nm = names()
    z = m.with_columns(
        vision_pct=c("vision").rank().over("season") / pl.len().over("season"),
        balance_pct=c("balance").rank().over("season") / pl.len().over("season"),
    )
    for who, key in [("Jonathan Taylor", "vision"), ("Kenneth Walker", "balance")]:
        ids = [k for k, v in nm.items() if v and v.startswith(who)]
        x = z.filter(c("gsis_id").is_in(ids)).sort("season")
        say(
            f"  {who} (named for {key}); percentile among that season's backs:",
            [
                (
                    r["season"],
                    f"vision {100 * r['vision_pct']:.0f}",
                    f"balance {100 * r['balance_pct']:.0f}",
                    r["carries"],
                )
                for r in x.iter_rows(named=True)
            ],
        )
    for k in ["vision", "balance"]:
        top = (
            z.group_by("gsis_id")
            .agg(seasons=pl.len(), mean=c(k).mean())
            .filter(c("seasons") >= 3)
            .sort("mean", descending=True)
        )
        say(
            f"  top five career {k} (3+ seasons of {top.height}):",
            [nm.get(i, i) for i in top.head(5)["gsis_id"]],
        )


if __name__ == "__main__":
    main()
