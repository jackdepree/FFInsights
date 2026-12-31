"""scorekeeper v1's scored run: the ladder against the no-noise target, the shuffles, the two
assumption checks, reliability, the break table and the outputs. Rules: BETS.md.

    uv run --no-sync python projects/scorekeeper/build/run.py

Reads through the gateway (PCF_DATA_DIR chooses the data); writes only under this checkout's
pcf/data/outputs/scorekeeper/.
"""

from __future__ import annotations

import json

import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.scorekeeper import breaks, checks, clean, crew, data, score
from pcf.experts.scorekeeper.columns import LINKED, STRONG, WEAK

c = pl.col
PAIRS = [
    ("c3", "plain"), ("c4", "plain"), ("c3", "road3"), ("c4", "road3"), ("c4", "c3"),
    ("c3r3", "road3"), ("c4r3", "road3"), ("road3", "plain"), ("c3", "road"), ("c4", "road"),
]  # fmt: skip
SPANS = {"held": score.HELD, "early": score.EARLY, "all": score.EARLY + score.HELD}


def main() -> None:
    seal()
    out = get_config().pcf_dir / "data" / "outputs" / "scorekeeper"
    report = out / "report"
    report.mkdir(parents=True, exist_ok=True)
    cells = data.cells()
    readers = data.second_readers(cells)
    res: dict = {}

    eff = crew.walk(cells, LINKED, list(range(2009, data.LAST + 2)))
    frames, versions = {}, {}
    for name in LINKED:
        f = score.frame(cells, name)
        a = score.cleaned(f, score.effect_matrix(f, eff, 3))
        b = score.cleaned(f, score.effect_matrix(f, eff, 4))
        frames[name] = f
        versions[name] = {
            "plain": f.plain, "road3": f.road3, "road": f.road, "c3": a["clean"],
            "c4": b["clean"], "c3r3": a["clean_road3"], "c4r3": b["clean_road3"],
        }  # fmt: skip
    for span, seasons in SPANS.items():
        for label, names in [("strong", STRONG), *[(n, [n]) for n in WEAK]]:
            res[f"{span}/{label}"] = score.compare(
                [frames[n] for n in names], [versions[n] for n in names], PAIRS, seasons
            )
    res["shuffle"] = {
        f"{n}/c{r}": score.shuffled(frames[n], score.effect_matrix(frames[n], eff, r), score.HELD)
        for n in LINKED
        for r in (3, 4)
    }
    pl.DataFrame(
        [
            row | {"pair": f"{a}-{b}"}
            for n in LINKED
            for a, b in PAIRS[:7]
            for row in [
                {k: v for k, v in x.items() if k not in (a, b)} | {"r_a": x[a], "r_b": x[b]}
                for x in score.per_season(frames[n], versions[n], a, b)
            ]
        ]
    ).write_csv(report / "gains_per_season.csv")

    obs = crew.observed(cells.filter(c("column").is_in(LINKED)))
    ch = checks.crew_changes(crew.by_stadium(obs))
    ch.write_csv(report / "crew_changes.csv")
    res["far_share"] = dict(
        ch.group_by("column").agg((c("z").abs() > checks.FAR).mean()).sort("column").iter_rows()
    )
    res["tenants"] = checks.tenants(obs).to_dicts()

    rel = pl.concat(
        [
            score.reliability(cells, eff, n, r).with_columns(rung=pl.lit(r))
            for n in LINKED
            for r in (3, 4)
        ]
    )
    rel.write_csv(report / "reliability.csv")
    res["reliability"] = (
        rel.group_by("column", "rung")
        .agg(c("reliability").mean())
        .sort("rung", "reliability")
        .to_dicts()
    )

    every = pl.concat([cells.select(readers.columns), readers], how="vertical_relaxed")
    table = breaks.table(every)
    table.write_csv(report / "breaks.csv")

    run_id = clean.stamp()
    (report / "results.json").write_text(json.dumps(res | {"run_id": run_id}, indent=1), "utf-8")
    for rung in (3, 4):
        folder = out / f"rung{rung}" / run_id
        folder.mkdir(parents=True, exist_ok=True)
        clean.history(eff.filter(c("rung") == rung), cells, run_id).write_parquet(
            folder / "history.parquet"
        )
    folder = out / "plays_clean" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    three = eff.filter(c("rung") == 3)
    for season in range(2009, data.LAST + 1):
        plays = clean.clean_plays(data.plays(season), three, STRONG)
        plays.write_parquet(folder / f"{season}.parquet")
    print(json.dumps(res, indent=1))
    with pl.Config(tbl_rows=80, tbl_cols=12, fmt_str_lengths=80, tbl_width_chars=220):
        print(table.select("column", "season", "relative", "known_then", "readers", "verdict"))
    print("run", run_id)


if __name__ == "__main__":
    main()
