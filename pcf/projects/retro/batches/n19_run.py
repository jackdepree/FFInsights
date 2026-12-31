"""N19, step 3: the scored run of H214 and the reads beside it (N19_bets.md)."""

# ruff: noqa: E501

from __future__ import annotations

import n19_common as N
import numpy as np
import polars as pl

c = pl.col


def rule(out: N.Out, p: pl.DataFrame, call: pl.DataFrame, tag: str, value: str = "amb") -> None:
    teams = N.Teams(p)
    amb = teams.p[value].to_numpy()
    rng = np.random.default_rng(N.SEED + 2)
    side = teams.cells["side"].to_numpy()
    season = teams.cells["season"].to_numpy()
    var = N.variance_test(teams, amb, rng)
    out(f"\n== {tag} ==")
    out(
        f"(a) spread of team-season ambiguity: {100 * var['real'] ** 0.5:.2f} points against copies' mean {100 * var['null_mean'] ** 0.5:.2f}, largest {100 * var['null_max'] ** 0.5:.2f}; beats {var['beats']} of 19"
    )
    many = N.variance_test(teams, amb, np.random.default_rng(N.SEED + 3), copies=999)
    values, null = 0, []
    for _ in range(999):
        x = amb.copy()
        for g in teams.groups:
            x[g] = amb[g[rng.permutation(len(g))]]
        null.append(np.mean(teams.dev(x) ** 2))
    values = int((var["real"] > np.array(null)).sum())
    out(
        f"    of 999 copies, the row's kind: beats {many['beats']}; only the values shuffled: beats {values} (variance {var['real'] / np.mean(null):.2f} of their mean)"
    )
    for s in ("offense", "defense"):
        v = N.variance_test(teams, amb, rng, pick=side == s)
        out(
            f"    {s}: {100 * v['real'] ** 0.5:.2f} against {100 * v['null_mean'] ** 0.5:.2f} (largest {100 * v['null_max'] ** 0.5:.2f}), beats {v['beats']} of 19"
        )
    out("    by season, beats of 19 (spread / copies' mean): " + "; ".join(
        f"{s} {v['beats']} ({(v['real'] / v['null_mean']) ** 0.5:.2f})" for s in N.SCORED for v in [N.variance_test(teams, amb, rng, pick=season == s)]
    ))  # fmt: skip
    dev = teams.dev(amb)
    reps = {}
    for who, label in (("caller", "coordinator"), ("hc", "head coach")):
        pr = N.pairs(teams, call, who)
        rep = reps[who] = N.repeat(dev, pr, rng)
        out(
            f"(b) {label}: r same {rep['r_same']:+.3f} (90% {rep['lo']:+.3f} to {rep['hi']:+.3f}, {rep['n_same']} pairs), after a change {rep['r_changed']:+.3f} ({rep['n_changed']} pairs)"
        )
        for s in ("offense", "defense"):
            r = N.repeat(dev, pr.filter(c("side") == s), rng)
            out(
                f"    {s}: same {r['r_same']:+.3f} ({r['lo']:+.3f} to {r['hi']:+.3f}, {r['n_same']}), changed {r['r_changed']:+.3f} ({r['n_changed']})"
            )
        if who == "caller":
            x, y = dev[pr["i"].to_numpy()], dev[pr["j"].to_numpy()]
            same, ss = pr["same"].to_numpy(), pr["season"].to_numpy()
            out("    by season (S to S+1), same / changed: " + "; ".join(
                f"{s} {N.corr(x[(ss == s) & same], y[(ss == s) & same]):+.2f} / {N.corr(x[(ss == s) & ~same], y[(ss == s) & ~same]):+.2f}" for s in sorted(set(ss.tolist()))
            ))  # fmt: skip
            clean = N.repeat(dev, pr.filter(c("season") >= 2021), rng)
            out(
                f"    2021-2024 only: same {clean['r_same']:+.3f} ({clean['lo']:+.3f} to {clean['hi']:+.3f}), changed {clean['r_changed']:+.3f}"
            )
    a, b = N.holds(var, reps["caller"])
    out(
        f"RULE ({tag}): (a) {'pass' if a else 'fail'}; (b) {'pass' if b else 'fail'} -> H214 {'holds' if a and b else 'does not hold'}"
    )
    out(f"    head-coach version of (b): {'pass' if N.holds(var, reps['hc'])[1] else 'fail'}")


def movers(out: N.Out, p: pl.DataFrame, call: pl.DataFrame) -> None:
    out("\n== (c) whose is it ==")
    teams = N.Teams(p)
    dev = teams.cells.with_columns(dev=pl.Series(teams.dev(teams.p["amb"].to_numpy())))
    q = p.with_columns(e=c("amb") - c("amb").mean().over("season", "pos")).select(
        "gsis_id", "season", "team", "side", "pos", "e"
    )
    nxt = q.select("gsis_id", "pos", "side", season=c("season") - 1, team_n="team", e_n="e")
    pr = q.join(nxt, on=["gsis_id", "pos", "side", "season"]).join(
        dev.select(team_n="team", season="season", side="side", new_dev="dev"), on=["team_n", "season", "side"]
    ).sort("gsis_id", "season")  # fmt: skip
    rng = np.random.default_rng(N.SEED + 4)
    for label, d in (
        ("players who changed team", pr.filter(c("team") != c("team_n"))),
        ("players who stayed", pr.filter(c("team") == c("team_n"))),
    ):
        X = np.column_stack([np.ones(d.height), d["e"].to_numpy(), d["new_dev"].to_numpy()])
        y = d["e_n"].to_numpy()
        ids = d["gsis_id"].to_numpy()
        blocks = [np.flatnonzero(ids == i) for i in np.unique(ids)]
        boot = []
        for _ in range(1000):
            idx = np.concatenate([blocks[k] for k in rng.integers(0, len(blocks), len(blocks))])
            boot.append(np.linalg.lstsq(X[idx], y[idx], rcond=None)[0][1:])
        coef = np.linalg.lstsq(X, y, rcond=None)[0][1:]
        lo, hi = np.percentile(boot, [5, 95], axis=0)
        out(
            f"{label} ({d.height} pairs): own last season r {N.corr(d['e'].to_numpy(), y):+.3f}, the side's last season r {N.corr(d['new_dev'].to_numpy(), y):+.3f}; together, per point of his own {coef[0]:+.2f} ({lo[0]:+.2f} to {hi[0]:+.2f}), per point of the side's {coef[1]:+.2f} ({lo[1]:+.2f} to {hi[1]:+.2f})"
        )
    # coordinators who moved: does his old side's ambiguity show up in his new one?
    t = dev.join(
        call.select("team", "season", "side", "caller"), on=["team", "season", "side"]
    ).drop_nulls("caller")
    mv = (
        t.join(
            t.select("caller", "side", season=c("season") - 1, team_n="team", dev_n="dev"),
            on=["caller", "side", "season"],
        )
        .filter(c("team") != c("team_n"))
        .sort("season", "team", "side")
    )
    out(
        f"coordinators who moved ({mv.height} pairs): r {N.corr(mv['dev'].to_numpy(), mv['dev_n'].to_numpy()):+.3f}"
    )


def outcomes(out: N.Out, p: pl.DataFrame) -> None:
    out(
        "\n== outcome reads (walk-forward, targets 2020-2024; both were marked 'can't see' in the power check) =="
    )
    teams = N.Teams(p)
    t = teams.cells.select("team", "season", "side").with_columns(
        dev=pl.Series(teams.dev(teams.p["amb"].to_numpy()))
    )
    tg = N.team_games()
    rng = np.random.default_rng(N.SEED + 5)
    for label, d, block in (
        ("next-season EPA a play, beside this season's", N.epa_rows(tg, t), ["team"]),
        ("game margin, beside Elo", N.margin_rows(tg, t, N.elo()), ["season", "week"]),
    ):
        g = N.added_gain(d, block, rng)
        coef = np.linalg.lstsq(
            np.column_stack([np.ones(d.height), d["base"].to_numpy(), d["x"].to_numpy()]),
            d["y"].to_numpy(),
            rcond=None,
        )[0]
        out(
            f"{label}: squared error removed {100 * g['gain']:+.2f}% (90% {100 * g['lo']:+.2f} to {100 * g['hi']:+.2f}), {g['n']} rows; all-rows slope on ambiguity {coef[2]:+.4f} per 1.00; by season "
            + ", ".join(f"{s} {100 * v:+.2f}%" for s, v in sorted(g["seasons"].items()))
        )


def precision_recall(out: N.Out, p: pl.DataFrame) -> None:
    def table(by: list[str]) -> pl.DataFrame:
        hit = p.group_by(*by, "pos").agg(actual=pl.len(), found=(c("pred") == c("pos")).sum())
        called = p.group_by(*by, pos="pred").agg(
            called=pl.len(), right=(c("pred") == c("pos")).sum()
        )
        return hit.join(called, on=[*by, "pos"], how="full", coalesce=True).with_columns(c("actual", "found", "called", "right").fill_null(0)).with_columns(
            recall=(c("found") / c("actual")).round(3), precision=(c("right") / c("called")).round(3)
        ).drop("right").sort(*by, "pos")  # fmt: skip

    table(["team"]).write_csv(N.HERE / "n19_precision_recall_team.csv")
    table(["team", "season"]).write_csv(N.HERE / "n19_precision_recall_team_season.csv")
    all_ = table([])
    out("\n== precision and recall by position, all teams 2017-2024 ==")
    for r in all_.iter_rows(named=True):
        out(
            f"  {r['pos']:3} recall {r['recall']:.2f} precision {r['precision']:.2f} ({r['actual']} player-seasons)"
        )
    miss = p.filter(c("pred") != c("pos"))
    pair = (
        miss.group_by("pos", "pred")
        .len()
        .sort("len", "pos", "pred", descending=[True, False, False])
        .head(10)
    )
    out(
        f"  misses {miss.height} of {p.height}; most common (label -> read as): "
        + ", ".join(f"{a}->{b} {n}" for a, b, n in pair.iter_rows())
    )


def main() -> None:
    out = N.Out("n19_run")
    p = pl.read_parquet(N.OUT / "players.parquet")
    call = N.callers()
    rule(out, p, call, "as written")
    edge = p.drop("amb", "pred", "pos").rename(
        {"amb_edge": "amb", "pred_edge": "pred", "pos_edge": "pos"}
    )
    rule(out, edge, call, "side read: DE and OLB merged as EDGE")
    movers(out, p, call)
    outcomes(out, p)
    precision_recall(out, p)
    out.save()


if __name__ == "__main__":
    main()
