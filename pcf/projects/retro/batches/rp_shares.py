# ruff: noqa: E501
"""H328 (stuffs are the line's) and H332 (an 8-yard run is shared equally). Parts: build | real stuff|big |
plant stuff|big line|equal FIRST LAST. Rules: RP_rules.md."""

from __future__ import annotations

import sys

import numpy as np
import polars as pl
from rp_common import (
    HERE,
    LAST,
    OL,
    SEED,
    D,
    c,
    expected,
    franchise,
    pbp,
    rosters,
    runs,
    say,
    with_participation,
)
from scipy import sparse

from pcf.validation import attribution as A

NAMES = ["back", "line", "qb", "caller", "tight end/fullback", "front"]
SCENARIO = {  # shares of back, line, qb, caller
    "stuff": {"line": [0.20, 0.50, 0.15, 0.15], "equal": [0.25, 0.25, 0.25, 0.25]},
    # H332: the claim's three, the QB's variance left as the fit found it
    "big": {"equal": [1 / 3, 1 / 3, None, 1 / 3], "line": [0.35, 0.55, None, 0.10]},
}
AMONG = {"stuff": [0, 1, 2, 3], "big": [0, 1, 3]}


def table(target: str) -> pl.DataFrame:
    r = runs()
    if target == "stuff":
        r = expected(
            with_participation(r).filter(c("back")), "stuff", range(2017, LAST + 1), box=True
        )
    else:
        r = with_participation(expected(r.filter(c("back")), "big", range(2016, LAST + 1)))
    out = []
    for s in sorted(r["season"].unique()):
        ros = rosters(s)
        line = set(ros.filter(c("position").is_in(OL))["gsis_id"])
        ends = set(ros.filter(c("position").is_in(["TE", "FB"]))["gsis_id"])
        x = r.filter(c("season") == s)
        on = [v.split(";") for v in x["on"].fill_null("").to_list()]
        x = x.with_columns(
            line=pl.Series([[p for p in v if p in line] for v in on], dtype=pl.List(pl.String)),
            ends=pl.Series([[p for p in v if p in ends] for v in on], dtype=pl.List(pl.String)),
        )
        out.append(x.filter(c("line").list.len() >= 5))
    r = pl.concat(out)
    qb = (
        pl.concat([pbp(s) for s in range(2016, LAST + 1)])
        .filter(c("passer_player_id").is_not_null())
        .group_by("game_id", "posteam", qb="passer_player_id")
        .len()
        .sort("game_id", "posteam", "len", "qb")
        .group_by("game_id", "posteam", maintain_order=True)
        .last()
        .drop("len")
    )
    k = pl.read_parquet(D / "interim" / "coordinators" / "coordinators.parquet").select(
        posteam=franchise("team"), season=c("season").cast(pl.Int32), hc="head_coach", oc="oc"
    )
    q = (
        pl.read_parquet(D / "interim" / "play_caller" / "posteriors.parquet")
        .filter(c("unit") == "off")
        .select(posteam=franchise("team"), season=c("season").cast(pl.Int32), p="p_coordinator")
    )
    k = k.join(q, on=["posteam", "season"], how="left").with_columns(
        caller=pl.when(c("oc").is_null() | (c("p").fill_null(1) < 0.5))
        .then(c("hc"))
        .otherwise(c("oc"))
        .str.to_lowercase()
    )
    r = r.join(qb, on=["game_id", "posteam"], how="left").join(
        k.select("posteam", "season", "caller"), on=["posteam", "season"], how="left"
    )
    return r.with_columns(c("qb").fill_null("none"), c("caller").fill_null("none"))


def build_fit(r: pl.DataFrame) -> A.Shares:
    def col(x):
        return r[x].to_numpy().astype(str)

    ends = [v if v else ["nobody"] for v in r["ends"].to_list()]
    parts = [
        A.one_hot(A.pooled(col("rusher_player_id"), 40)),
        A.members(r["line"].to_list(), 300),
        A.one_hot(A.pooled(col("qb"), 60)),
        A.one_hot(col("caller")),
        A.members(ends, 300),
        A.one_hot((r["defteam"] + r["season"].cast(pl.String)).to_numpy().astype(str)),
    ]
    season = A.one_hot(r["season"].to_numpy())
    n_line = A.one_hot(np.minimum(r["line"].list.len().to_numpy(), 7))[:, 1:]
    return A.Shares(
        parts, sparse.hstack([season, n_line]).tocsr(), r["oe"].to_numpy().astype(float)
    )


START = np.array([0.03, 0.02, 0.02, 0.02, 0.02, 0.04])


def real(target: str) -> None:
    r = table(target)
    say(
        target,
        r.height,
        "runs; base rate",
        round(float(r[target].mean()), 4),
        "; seasons",
        sorted(r["season"].unique()),
    )
    fit = build_fit(r)
    x = fit.best(START, 500)
    chains = [fit.draws(x, 1500, seed=SEED + i) for i in range(3)]
    drawn = np.vstack([d for d, _ in chains])
    say("draws kept", [round(k, 2) for _, k in chains])
    among = AMONG[target]
    S = fit.shares(drawn, among)
    _, s2 = fit.solve(x)
    for i, p in enumerate(among):
        q = np.quantile(S[:, i], [0.05, 0.5, 0.95])
        say(
            f"  {NAMES[p]:8s} share {100 * q[1]:.0f}% ({100 * q[0]:.0f}% to {100 * q[2]:.0f}%); one step better = {100 * np.sqrt(s2) * x[p] * np.sqrt(fit.k[p]):.2f} points of the rate"
        )
    v = fit.variances(x)[0]
    say(
        "  as a part of everything fitted:",
        {NAMES[i]: f"{100 * v[i] / v.sum():.0f}%" for i in range(6)},
    )
    say("  lasting part of one run's variance: %.2f%%" % (100 * v.sum() / (1 + v.sum())))
    if target == "stuff":
        b, ln, q, k = S.T
        say(
            "  draws: line>back %.3f, line>qb %.3f, line>caller %.3f; back>line %.3f, qb>line %.3f, caller>line %.3f"
            % (
                (ln > b).mean(),
                (ln > q).mean(),
                (ln > k).mean(),
                (b > ln).mean(),
                (q > ln).mean(),
                (k > ln).mean(),
            )
        )
        all4 = fit.shares(drawn, [0, 1, 2, 3])
        say(
            "  line minus back share: %.2f (%.2f to %.2f)"
            % tuple(np.quantile(all4[:, 1] - all4[:, 0], [0.5, 0.05, 0.95]))
        )
    else:
        four = fit.shares(drawn, [0, 1, 2, 3])
        say(
            "  with the quarterback counted too: back %.0f, line %.0f, qb %.0f, caller %.0f"
            % tuple(100 * np.median(four, axis=0))
        )
    np.save(HERE / f"rp_{target}_x.npy", x)


def verdict(target: str, S: np.ndarray) -> str:
    """S: draws by shares among AMONG[target]."""
    if target == "stuff":
        b, ln, q, k = S.T
        if min((ln > b).mean(), (ln > q).mean(), (ln > k).mean()) >= 0.9:
            return "held"
        if max((b > ln).mean(), (q > ln).mean(), (k > ln).mean()) >= 0.9:
            return "failed"
        return "unclear"
    lo, mid, hi = np.quantile(S, [0.05, 0.5, 0.95], axis=0)
    if ((mid >= 0.25) & (mid <= 0.45) & (lo >= 0.15) & (hi <= 0.55)).all():
        return "held"
    if ((hi < 0.25) | (lo > 0.45)).any():
        return "failed"
    return "unclear"


def plant(target: str, scen: str, first: int, last: int) -> None:
    fit = build_fit(table(target))
    x = np.load(HERE / f"rp_{target}_x.npy")
    real_v = fit.variances(x)[0]  # variances in luck units
    among = AMONG[target]
    want = SCENARIO[target][scen]
    total = sum(real_v[p] for p, w in zip([0, 1, 2, 3], want, strict=True) if w is not None)
    v = real_v.copy()
    for p, w in enumerate(want):
        if w is not None:
            v[p] = total * w
    sd = np.sqrt(v / fit.k)
    _, s2 = fit.solve(x)
    noise = np.sqrt(s2)
    for i in range(first, last):
        rg = np.random.default_rng([SEED, i, len(scen), len(target)])
        y = rg.normal(0, noise, fit.n)
        for p, z in enumerate(fit.parts):
            y += z @ rg.normal(0, sd[p] * noise, z.shape[1])
        fit.set(y)
        best = fit.best(START, 250)
        drawn, _ = fit.draws(best, 500, seed=i)
        S = fit.shares(drawn, among)
        say(
            "PLANT",
            target,
            scen,
            i,
            verdict(target, S),
            "shares",
            [round(float(a), 2) for a in np.median(S, axis=0)],
        )


if __name__ == "__main__":
    if sys.argv[1] == "real":
        real(sys.argv[2])
    else:
        plant(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
