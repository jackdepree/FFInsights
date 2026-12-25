# ruff: noqa: E501
"""Checks before any real link (METHOD.md): the rule's copy, the rebuild, leaks, counts, planted
and shuffled. No real ingredient is read beside a later job value here except after shuffling it
among players. Writes checks_*.csv. Needs LINK_RULE_DIR."""

from __future__ import annotations

import json

import numpy as np
import polars as pl

import common as C
from ideas import IDEAS

c = pl.col
DRAWS = 1000


def rule_copy() -> None:
    folder = C.rule_folder()
    import link_core
    import link_inputs
    import link_models as M

    chosen = json.loads((folder / "chosen.json").read_text(encoding="utf-8"))
    labelled, targets = M.load()
    rule = M.Smart(labelled, tuple(chosen["smart"]))
    mine = rule.predict(targets).round(5)
    frozen = targets.select(M.KEYS).join(pl.read_parquet(folder / "forecasts.parquet"), on=M.KEYS, how="left")
    gap = np.abs(mine - frozen["smart"].to_numpy()).max()
    print(f"rule copy: {targets.height} frozen smart forecasts, largest gap {gap:.6f}; trained on {labelled.height} links")
    assert gap < 2e-5
    names = ["within_a", "next_a", "within_b", "next_b", "r_ab"]
    (C.HERE / "coefficients.json").write_text(
        json.dumps(
            {
                "form": "r = b0 + repeats (within_a, next_a, within_b, next_b) + r_ab + r_ab x each repeat",
                "variant": chosen["smart"],
                "terms": ["intercept", *names, *[f"r_ab*{k}" for k in names[:4]]],
                "b": rule.b.tolist(),
                "blank_fill": rule.numbers.fill,
                "trained_links": labelled.height,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )

    # the player-week table gives the grid's own inputs back (grid's roster positions)
    players = pl.read_parquet(C.CACHE / "players.parquet")
    stats = link_core.read_stats()
    stored = pl.read_csv(folder / "inputs.csv", infer_schema_length=None)
    links = [
        ("DL", "pressures per snap (defender)", "sacks per snap (defender)"),
        ("WR", "targets per route", "catch rate"),
        ("DB", "missed-tackle rate", "tackles for loss per snap"),
        ("QB", "sack rate (QB)", "success per dropback"),
    ]
    for pos, a, b in links:
        p = link_core.Position(players, pos, stats)
        got = link_inputs.inputs_for(p, [dict(a=a, b=b, part="", ceo="", family_a="", family_b="", same_family="0", overlap="0")])[0]
        want = stored.filter((c("position") == pos) & (c("a") == a) & (c("b") == b)).row(0, named=True)
        gaps = {k: abs(got[k] - want[k]) for k in [*names, "n"]}
        print(f"grid inputs {pos} {a} / {b}: largest gap {max(gaps.values()):.5f}")
        assert max(gaps.values()) < 1e-3, gaps


def rebuild_and_leaks() -> None:
    from pcf.experts.voe import values as V

    d = C.Data()
    pub = d.published
    assert pub.select("gsis_id", "season", "job").is_duplicated().sum() == 0
    plays, on, info = C.voe_inputs()
    tables = C.job_tables(plays, on, info)
    out = []
    for job, t in tables.items():
        week = d.jobw.filter(c("job") == job).group_by("gsis_id", "season").agg(c("x").sum(), c("n").sum())
        j = t.join(week, on=["gsis_id", "season"], how="full", suffix="_w", coalesce=True)
        assert j.null_count().sum_horizontal()[0] == 0, job
        gap = float(((j["x"] - j["x_w"]).abs() + (j["n"] - j["n_w"]).abs()).max())
        out.append({"check": "weekly sums equal VOE's job table", "job": job, "rows": j.height, "largest_gap": gap})
    # the value for season s from plays cut at s equals the published one
    for s in C.SEASONS:
        cut = C.job_tables(*C.voe_inputs(s))
        for job, t in cut.items():
            v = V.value(t, V.K[job], job in C.POOLED).filter(c("season") == s)
            want = pub.filter((c("job") == job) & (c("season") == s))
            j = want.join(v.select("gsis_id", "v"), on="gsis_id", how="left")
            assert j["v"].null_count() == 0, (job, s)
            out.append({"check": f"published value of {s} from plays up to {s}", "job": job, "rows": j.height,
                        "largest_gap": float((j["value"] - j["v"]).abs().max())})  # fmt: skip
    # the linemen's plus-minus against WAR's saved rate
    war = pl.read_parquet(C.DATA / "outputs" / "war" / C.WAR_RUN / "history.parquet").filter(
        (c("group") == "OL") & (c("side") == "o")
    )
    mine = d.line.filter(c("half") == "all").select("gsis_id", c("season").cast(pl.Int32), "v")
    j = war.select("gsis_id", c("season").cast(pl.Int32), "rate").join(mine, on=["gsis_id", "season"])
    r = float(np.corrcoef(j["rate"], j["v"])[0, 1])
    out.append({"check": f"linemen plus-minus against WAR's saved rate (r {r:.4f})", "job": "line", "rows": j.height,
                "largest_gap": float((j["rate"] - j["v"]).abs().max())})  # fmt: skip
    t = pl.DataFrame(out)
    t.write_csv(C.HERE / "checks_rebuild.csv")
    print(t.filter(c("job") != "line").group_by("job").agg(c("rows").sum(), c("largest_gap").max()))
    print(t.filter(c("job") == "line"))


def counts(d: C.Data) -> None:
    out = []
    for idea in IDEAS:
        for t in C.idea_tables(d, idea):
            for (pos,), sub in t.group_by("pos"):
                mover = sub.filter(c("team") != c("next_team")).height
                out.append({"idea": idea.id, "job": t["job"][0], "pos": pos, "pairs": sub.height,
                            "players": sub["gsis_id"].n_unique(), "movers": mover,
                            "first_season": int(sub["season"].min()), "last_season": int(sub["season"].max())})  # fmt: skip
    t = pl.DataFrame(out).sort("idea", "job", "pos")
    t.write_csv(C.HERE / "checks_counts.csv")
    print(t.group_by("idea").agg(c("pairs").sum()).sort("idea"))


def fake(t: pl.DataFrame, k: float, rng: np.random.Generator) -> pl.Series:
    """An ingredient with a link of k with next season's rate, beyond the values held."""
    cells = [f"{p}|{s}" for p, s in zip(t["pos"], t["season"], strict=True)]
    _, cell = np.unique(cells, return_inverse=True)
    dummies = np.eye(cell.max() + 1)[cell]
    X = np.column_stack([dummies, *[t[x].to_numpy() for x in C.controls_for(t["job"][0])]])
    y = t["Y"].to_numpy()
    res = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    return pl.Series("A", k * res / res.std() + np.sqrt(1 - k * k) * rng.standard_normal(t.height))


def planted(d: C.Data) -> None:
    rows, smallest = [], []
    grid = np.round(np.arange(0.01, 0.401, 0.01), 2)
    for idea in IDEAS:
        tables = C.idea_tables(d, idea)
        rng = np.random.default_rng([2026, int(idea.id[1:])])
        for k in (0.0, 0.05, 0.10, 0.20):
            with_fake = [t.with_columns(fake(t, k, rng)) for t in tables]
            point, boot = C.idea_link(with_fake, DRAWS)
            rows.append({"idea": idea.id, "planted": k, "found": point, "lo": np.percentile(boot, 5), "hi": np.percentile(boot, 95)})
            if k == 0.10:
                se = float(boot.std())
        found_at = None
        noise = [[rng.standard_normal(t.height) for t in tables] for _ in range(300)]
        signal = [fake(t, 1.0, rng).to_numpy() for t in tables]
        for k in grid:
            hits = 0
            for draw in noise:
                made = [t.with_columns(A=pl.Series(k * s + np.sqrt(1 - k * k) * e))
                        for t, s, e in zip(tables, signal, draw, strict=True)]
                hits += C.idea_link(made)[0] - 1.645 * se > 0
            if hits >= 0.8 * len(noise):
                found_at = float(k)
                break
        smallest.append({"idea": idea.id, "jobs": "+".join(idea.jobs), "pairs": sum(t.height for t in tables),
                         "se": se, "smallest_found_80pct": found_at})  # fmt: skip
        print(idea.id, "se", round(se, 3), "smallest", found_at, flush=True)
    pl.DataFrame(rows).write_csv(C.HERE / "checks_planted.csv", float_precision=4)
    pl.DataFrame(smallest).write_csv(C.HERE / "checks_smallest.csv", float_precision=4)


def shuffled(d: C.Data) -> None:
    out = []
    for idea in IDEAS:
        tables = C.idea_tables(d, idea)
        rng = np.random.default_rng([7, int(idea.id[1:])])
        got = []
        for _ in range(200):
            mixed = []
            for t in tables:
                order = np.arange(t.height)
                a = t["A"].to_numpy()
                for idx in t.with_row_index("i").group_by("pos", "season", maintain_order=True).agg(c("i"))["i"]:
                    idx = idx.to_numpy()
                    order[idx] = rng.permutation(idx)
                mixed.append(t.with_columns(A=pl.Series(a[order])))
            got.append(C.idea_link(mixed)[0])
        got = np.array(got)
        out.append({"idea": idea.id, "shuffles": len(got), "mean": got.mean(), "sd": got.std(), "largest": np.abs(got).max()})
    t = pl.DataFrame(out)
    t.write_csv(C.HERE / "checks_shuffled.csv", float_precision=4)
    print(t)


def main() -> None:
    rule_copy()
    rebuild_and_leaks()
    d = C.Data()
    counts(d)
    planted(d)
    shuffled(d)


if __name__ == "__main__":
    main()
