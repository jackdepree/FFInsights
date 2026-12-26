"""D14: I1071 (a pass rusher's pooled pressure rate and next season's snap share).
`python d14_rush.py power` or `run`. Pressures are PFR's (2018 on), dropbacks on the field from participation."""

# ruff: noqa: E501, I001

from __future__ import annotations

import sys

import numpy as np
import polars as pl

from d14_common import LAST, SEED, Out, c, gain_ci, groups_of, ols, part, plays

FRONT = ["DE", "DT", "NT", "DL", "OLB"]
BASE = ["share", "sacks_pg", "age", "age2", "lpick", "dt", "olb", "moved", "gtd"]
KS = [50, 100, 200, 300, 500, 800, 1200]


def player_seasons() -> pl.DataFrame:
    drop = plays(2018).filter(c("qb_dropback") == 1).select("game_id", "play_id", "season")
    on = part("player_play", "on_field", 2018, ["game_id", "play_id", "side", "gsis_id"]).filter(c("side") == "defense").with_columns(c("play_id").cast(pl.Int64))
    db = drop.join(on, on=["game_id", "play_id"]).group_by("gsis_id", "season").agg(db=pl.len())
    ros = part("player_game", "roster", 2018, ["gsis_id", "game_id", "season", "week", "team", "position", "depth_chart_position", "birth_date", "draft_number"])
    reg = plays(2018, ["game_id", "season_type", "season", "play_id", "posteam", "defteam"]).select("game_id").unique()
    ros = ros.join(reg, on="game_id", how="semi").sort("gsis_id", "season", "week")
    who = ros.group_by("gsis_id", "season", maintain_order=True).agg(
        first_team=c("team").first(), last_team=c("team").last(), pos=c("depth_chart_position").drop_nulls().mode().sort().first(),
        birth=c("birth_date").drop_nulls().first(), pick=c("draft_number").drop_nulls().first())
    snaps = part("player_game", "snaps", 2018, ["gsis_id", "game_id", "season", "defense_snaps", "defense_pct"]).join(reg, on="game_id", how="semi")
    team_snaps = snaps.join(ros.select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"], how="left").filter(c("defense_pct") > 0.2)
    team_snaps = team_snaps.with_columns(total=c("defense_snaps") / c("defense_pct")).group_by("game_id", "team").agg(total=c("total").median())
    season_snaps = team_snaps.join(reg, on="game_id", how="semi").with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32)).group_by("team", "season").agg(team_snaps=c("total").sum().round(1))
    mine = snaps.group_by("gsis_id", "season").agg(snaps=c("defense_snaps").sum())
    pfr = part("player_game", "pfr", 2018, ["gsis_id", "game_id", "season", "pfr_def_def_pressures", "pfr_def_def_sacks"]).join(reg, on="game_id", how="semi")
    pfr = pfr.group_by("gsis_id", "season").agg(press=c("pfr_def_def_pressures").sum(), sacks=c("pfr_def_def_sacks").sum(), games=c("pfr_def_def_sacks").count())
    d = who.join(mine, on=["gsis_id", "season"], how="left").join(season_snaps, left_on=["first_team", "season"], right_on=["team", "season"], how="left")
    d = d.join(db, on=["gsis_id", "season"], how="left").join(pfr, on=["gsis_id", "season"], how="left")
    d = d.with_columns([c(k).fill_null(0) for k in ("snaps", "db", "press", "sacks", "games")]).with_columns(share=(c("snaps") / c("team_snaps")).clip(0, 1))
    return d.sort("gsis_id", "season")


def contracts() -> pl.DataFrame:
    return part("contract", "signed", 1999, ["contract_id", "gsis_id", "season", "guaranteed"]).drop_nulls("gsis_id").sort("gsis_id", "season", "contract_id", "guaranteed")


def rows() -> pl.DataFrame:
    """One row per front player-season t with 150+ dropbacks on the field, its features and season t+1's share and sacks."""
    d = player_seasons()
    pooled = pl.concat([d.select("gsis_id", season=c("season") + lag, p="press", n="db") for lag in (0, 1, 2)])
    pooled = pooled.group_by("gsis_id", "season").agg(p=c("p").sum(), n=c("n").sum())
    x = d.filter(c("pos").is_in(FRONT) & (c("db") >= 150) & (c("season") < LAST)).join(pooled, on=["gsis_id", "season"])
    nxt = d.select("gsis_id", season=c("season") - 1, next_share="share", next_team="first_team", next_sacks="sacks", next_games="games")
    x = x.join(nxt, on=["gsis_id", "season"], how="left")
    money = contracts().select("gsis_id", signed=c("season"), cid="contract_id", gtd="guaranteed")
    m = x.select("gsis_id", "season").join(money, on="gsis_id").filter(c("signed") <= c("season")).sort("gsis_id", "season", "signed", "cid", "gtd", nulls_last=True)
    m = m.group_by("gsis_id", "season", maintain_order=True).agg(gtd=c("gtd").last())
    x = x.join(m, on=["gsis_id", "season"], how="left")
    age = c("season") - c("birth").cast(pl.String).str.slice(0, 4).cast(pl.Int32)
    x = x.with_columns(
        y=c("next_share").fill_null(0), y2=(c("next_sacks") / c("next_games")).fill_nan(0).fill_null(0), age=age.cast(pl.Float64),
        lpick=c("pick").fill_null(260).cast(pl.Float64).log(), dt=c("pos").is_in(["DT", "NT"]).cast(pl.Float64), olb=(c("pos") == "OLB").cast(pl.Float64),
        moved=(c("next_team") != c("last_team")).fill_null(True).cast(pl.Float64), sacks_pg=c("sacks") / c("games").clip(1), gtd=c("gtd").fill_null(0), rate=c("p") / c("n"))
    x = x.with_columns(age=c("age").fill_null(c("age").mean()))
    return x.with_columns(age2=c("age") ** 2, group=pl.when(c("dt") == 1).then(pl.lit("dt")).when(c("olb") == 1).then(pl.lit("olb")).otherwise(pl.lit("de"))).sort("season", "gsis_id")


def shrink(x: pl.DataFrame, before: int) -> np.ndarray:
    """Pooled pressure rate pulled toward the position group's mean; k chosen on pairs with season < before."""
    tr = x.filter(c("season") < before)
    means = dict(tr.group_by("group").agg(m=c("p").sum() / c("n").sum()).iter_rows())
    mu = np.array([means[g] for g in x["group"]])
    at = x["season"].to_numpy() < before
    best = None
    for k in KS:
        z = (x["p"].to_numpy() + k * mu) / (x["n"].to_numpy() + k)
        X = np.column_stack([np.ones(x.height), x.select(BASE).to_numpy(), z])
        yy = x["y"].to_numpy()
        sse = float(((X[at] @ ols(X[at], yy[at]) - yy[at]) ** 2).sum())
        if best is None or sse < best[0]:
            best = (sse, z)
    return best[1]


def walk(x: pl.DataFrame, y: str = "y", rate: np.ndarray | None = None) -> pl.DataFrame:
    """Base and base-plus-rate forecasts of seasons 2021-2024 (feature seasons 2020-2023), each fit on
    earlier feature seasons. `rate` gives a ready column in place of the shrunk one."""
    out = []
    for t in range(2020, LAST):
        z = shrink(x, t) if rate is None else rate
        tr, te = x["season"].to_numpy() < t, x["season"].to_numpy() == t
        B = np.column_stack([np.ones(x.height), x.select(BASE).to_numpy()])
        N = np.column_stack([B, z])
        yy = x[y].to_numpy()
        out.append(pl.DataFrame({"season": x["season"].filter(pl.Series(te)) + 1, "gsis_id": x["gsis_id"].filter(pl.Series(te)), "y": yy[te],
                                 "base": B[te] @ ols(B[tr], yy[tr]), "new": N[te] @ ols(N[tr], yy[tr])}))
    return pl.concat(out)


def stat(w: pl.DataFrame):
    y = w["y"].to_numpy()
    return gain_ci((w["new"].to_numpy() - y) ** 2, (w["base"].to_numpy() - y) ** 2, w["gsis_id"].to_numpy())


def passes(g) -> bool:
    return g[1] > 0 and g[0] >= 0.005


def coef(x: pl.DataFrame, z: np.ndarray, y: np.ndarray) -> float:
    """Points of next-season share per standard deviation of the rate, beside the base inputs."""
    X = np.column_stack([np.ones(x.height), x.select(BASE).to_numpy(), (z - z.mean()) / z.std()])
    return float(ols(X, y)[-1])


def real(x: pl.DataFrame, z: np.ndarray, y: np.ndarray, draws: int = 2000):
    """The coefficient a sd with its 90% interval, players resampled (in sample: "is it real?")."""
    X = np.column_stack([np.ones(x.height), x.select(BASE).to_numpy(), (z - z.mean()) / z.std()])
    rng = np.random.default_rng(SEED)
    g = groups_of(x["gsis_id"].to_numpy())
    bs = []
    for _ in range(draws):
        i = np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])
        bs.append(ols(X[i], y[i])[-1])
    return float(ols(X, y)[-1]), float(np.percentile(bs, 5)), float(np.percentile(bs, 95))


def shuffled(x: pl.DataFrame, z: np.ndarray, seed: int) -> np.ndarray:
    """The rate moved among players of the same position and last-season snap-share fifth (within season)."""
    rng = np.random.default_rng(seed)
    fifth = x.select(f=c("share").rank("ordinal").over("season", "group") * 5 // (pl.len().over("season", "group") + 1))["f"]
    key = (x["season"].cast(pl.String) + x["group"] + fifth.cast(pl.String)).to_numpy()
    out = z.copy()
    for k in np.unique(key):
        at = np.flatnonzero(key == k)
        out[at] = z[rng.permutation(at)]
    return out


def power(x: pl.DataFrame, R: Out) -> None:
    z = shrink(x, 2020)
    R(f"I1071 power: {x.height} player-seasons (2018-2023), rate shuffled so it carries nothing, then planted")
    y0 = x["y"].to_numpy()
    for pts in (0.0, 0.0125, 0.03):
        hits, gains, found, reals = 0, [], [], 0
        for i in range(100):
            s = shuffled(x, z, i)
            zz = (s - s.mean()) / s.std()
            d = x.with_columns(y=pl.Series(y0 + pts * zz))
            g = stat(walk(d, rate=s))
            hits += passes(g)
            gains.append(g[0])
            found.append(coef(d, s, d["y"].to_numpy()) - coef(x, s, y0))
            reals += real(d, s, d["y"].to_numpy(), draws=300)[1] > 0
        R(f"  planted {100*pts:+.2f} points of share a sd: gain {np.mean(gains):+.2%} (sd {np.std(gains):.2%}), rule passes {hits}%; coefficient interval above zero {reals}%; recovered {100*np.mean(found):+.2f} points")


def run(x: pl.DataFrame, R: Out) -> None:
    w = walk(x)
    g = stat(w)
    R(f"I1071: {x.height} front player-seasons with 150+ dropbacks on the field (2018-2023); {w.height} forecasts of 2021-2024")
    R(f"  next-season snap share, pressure rate added: {g[0]:+.2%} of squared error (90% {g[1]:+.2%} to {g[2]:+.2%}); verdict: {'held' if passes(g) else 'failed'}")
    z = shrink(x, LAST - 1)
    k = real(x, z, x["y"].to_numpy())
    R(f"  real? rate's coefficient, all pairs in sample: {100*k[0]:+.2f} points of share a sd (90% {100*k[1]:+.2f} to {100*k[2]:+.2f})")
    y = w["y"].to_numpy()
    for s in sorted(w["season"].unique()):
        sub = w.filter(c("season") == s)
        v = 1 - ((sub["new"] - sub["y"]) ** 2).sum() / ((sub["base"] - sub["y"]) ** 2).sum()
        R.season("I1071", s, v, sub.height, "snap share gain")
    R("  by season: " + ", ".join(f"{row['season']} {row['value']:+.2%} (n {row['n']})" for row in R.seasons))
    R(f"  mean absolute error: base {np.abs(w['base'].to_numpy()-y).mean():.4f}, with the rate {np.abs(w['new'].to_numpy()-y).mean():.4f}")
    copies = [stat(walk(x, rate=shuffled(x, z, 100 + i)))[0] for i in range(19)]
    R(f"  19 copies (rate shuffled within position and share fifth): gain {min(copies):+.2%} to {max(copies):+.2%}; real beats {sum(g[0] > v for v in copies)}")
    s2 = stat(walk(x, y="y2"))
    R(f"  second outcome, next-season sacks a game: {s2[0]:+.2%} ({s2[1]:+.2%} to {s2[2]:+.2%})")
    # beside the obvious input: does raw sacks already carry it (in the base), and the unshrunk one-season rate
    r1 = stat(walk(x, rate=(x["press"] / x["db"]).to_numpy()))
    R(f"  reported: one season's raw pressure rate in place of the pooled one: {r1[0]:+.2%} ({r1[1]:+.2%} to {r1[2]:+.2%})")


if __name__ == "__main__":
    mode = sys.argv[1]
    x = rows()
    R = Out(f"d14_rush_{mode}")
    (power if mode == "power" else run)(x, R)
    R.save()
