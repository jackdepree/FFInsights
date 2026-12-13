"""The build's run: the gate, the ladder by draft class, the checks, the ranges, the downstream
board, the saved outputs and the report.

    python -m pcf.experts.draft_slot.run            # everything, logged to MLflow
    python -m pcf.experts.draft_slot.run --no-log   # the report only
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from functools import partial
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import check_output
from pcf.data.gateway import Gateway, TableSource
from pcf.experts.draft_slot import data as D
from pcf.experts.draft_slot import downstream as DS
from pcf.experts.draft_slot import model as M
from pcf.experts.draft_slot import walk as W
from pcf.experts.draft_slot.gate import gate
from pcf.validation import calibration

c = pl.col
PROJECT = "draft-slot"
REPORT = Path(__file__).resolve().parents[4] / "projects" / PROJECT / "build"
CLASSES = range(2014, D.LAST + 1)
TEST = tuple(range(2021, 2025))
EARLIER = tuple(range(2017, 2021))
COPIES = 19


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}
        self.seasons: list[dict] = []

    def __call__(self, *text: str) -> None:
        for t in text:
            self.lines.append(t)
            print(t, flush=True)


def pct(g: tuple) -> str:
    return f"{100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


def scored(preds: pl.DataFrame, classes: Sequence[int], k: int = 1) -> pl.DataFrame:
    return preds.filter(c("cls").is_in(list(classes)) & (c("k") == k) & c("rel").is_not_null())


def against(
    out: Report, base: pl.DataFrame, new: pl.DataFrame, classes, k: int, label: str, seed: int
) -> tuple:
    """The gain of `new` over `base` on the same rows, printed and saved per season."""
    a, b = scored(base, classes, k), scored(new, classes, k)
    assert (a["pick"] == b["pick"]).all() and (a["cls"] == b["cls"]).all()
    g = W.gain(W.sq(a), W.sq(b), a["gsis_id"].to_numpy(), seed)
    for s in sorted(a["cls"].unique().to_list()):
        i = (a["cls"] == s).to_numpy()
        out.seasons.append(
            {"input": label, "career_year": k, "class": s, "rows": int(i.sum()),
             "gain_pct": 100 * float(1 - W.sq(b)[i].sum() / W.sq(a)[i].sum())}
        )  # fmt: skip
    out(f"  {label}, classes {classes[0]}-{classes[-1]}, year {k} (n {a.height}): {pct(g)}")
    return g


def shuffled_picks(steps: list[W.Step], seed: int):
    """A tweak that hands each player another pick (and its round) from his group and class."""
    every = pl.concat([s.test.select("gsis_id", "group", "cls", "pick", "round") for s in steps])
    early = pl.concat([s.train.select("gsis_id", "group", "cls", "pick", "round") for s in steps])
    all_ = pl.concat([every, early]).unique("gsis_id", keep="first", maintain_order=True)
    keys = (all_["group"] + "_" + all_["cls"].cast(pl.String)).to_numpy()
    rng = np.random.default_rng(seed)
    order = D.keys_shuffle(np.arange(all_.height), keys, rng)
    new = all_.select("gsis_id").with_columns(
        pick_=pl.Series(all_["pick"].to_numpy()[order]),
        round_=pl.Series(all_["round"].to_numpy()[order]),
    )

    def apply(df: pl.DataFrame) -> pl.DataFrame:
        j = df.join(new, on="gsis_id", how="left", maintain_order="left")
        return j.with_columns(pick="pick_", round="round_").drop("pick_", "round_")

    return lambda train, test: (apply(train), apply(test))


def with_ranges(steps: list[W.Step], rung) -> pl.DataFrame:
    out = []
    for s in steps:
        test = s.test.with_columns(pred=pl.Series(rung(s.train, s.test), dtype=pl.Float64))
        out.append(W.ranges(test, W.inner_oos(s.train, rung)))
    return pl.concat(out)


# ---------------------------------------------------------------- outputs


def live_class(frames: D.Frames, rung) -> tuple[pl.DataFrame, W.Step]:
    """The newest draft class's forecast, from a model fit on seasons through the last one the
    build may read. Only the class's draft rows are read for it (decision 0096)."""
    base = frames.view()
    step = W.Step.__new__(W.Step)
    drafted, ps = D.picks(base), D.player_seasons(base)
    newest = Gateway(TableSource(seasons=[D.LIVE_CLASS])).view(
        D.END_OF_TIME, "offseason_events", D.INPUTS
    )
    new = D.picks(newest)
    step.at = newest.table("draft_pick")["known_at"].max()
    step.cls = D.LIVE_CLASS
    step.bench = D.benchmarks(ps, drafted, D.LAST + 1)
    step.train = D.career_rows(drafted, ps, step.bench)
    step.train_end = base.table("player_game", seasons=[D.LAST])["known_at"].max()
    test = D.career_rows(new, ps, step.bench, last=D.LIVE_CLASS + 3)
    step.test = test.with_columns(rel=pl.lit(None, dtype=pl.Float64), u=pl.lit(None))
    return with_ranges([step], rung), step


def standard(preds: pl.DataFrame, step: W.Step, run_id: str, rung_name: str) -> pl.DataFrame:
    """The standard output schema, in relative usage and in usage (snap share)."""
    bench = c("group").replace_strict(step.bench, return_dtype=pl.Float64)
    ids = ["cls", "pick", c("k").alias("career_year"), "season", "gsis_id", "group", "team"]
    rel = preds.select(
        *ids,
        quantity=pl.lit("draft_slot_rel_usage"),
        mean="pred", q10="q10", q50="q50", q90="q90", p_nonzero="p_nonzero",
        if_nonzero_mean="if_nonzero_mean", if_nonzero_q10="if_nonzero_q10",
        if_nonzero_q50="if_nonzero_q50", if_nonzero_q90="if_nonzero_q90",
        bench=bench,
    )  # fmt: skip
    values = ["q10", "q50", "q90", "if_nonzero_q10", "if_nonzero_q50", "if_nonzero_q90"]
    # a share tops out at 1; the two means scale together so mean stays p_nonzero x if-nonzero
    usage = rel.with_columns(
        *((c(v) * c("bench")).clip(0, 1) for v in values),
        mean=c("mean") * c("bench"),
        if_nonzero_mean=c("if_nonzero_mean") * c("bench"),
        quantity=pl.lit("draft_slot_usage"),
    )
    at = pl.lit(step.at).cast(pl.Datetime("us", "UTC"))
    end = pl.lit(step.train_end).cast(pl.Datetime("us", "UTC"))
    return pl.concat([rel, usage]).drop("bench").with_columns(
        as_of=at,
        train_end=end,
        model=pl.lit(f"{PROJECT}:{rung_name}"),
        model_version=pl.lit("1"),
        run_id=pl.lit(run_id),
        cadence=pl.lit("offseason_events"),
    )


def intent(frames: D.Frames) -> pl.DataFrame:
    """The team-intent table (descriptive): each pick's room before the draft, how empty it was
    against the other teams' (1 = emptiest) and its z-score within group and class."""
    view = frames.view()
    rows = []
    for s in CLASSES:
        v = frames.view(D.draft_moment(view, s))
        vac = D.room_vacancy(D.player_seasons(v), v.table("contract"), s)
        vac = vac.with_columns(
            room_rank=c("vac").rank("min", descending=True).over("room"),
            room_z=(c("vac") - c("vac").mean().over("room")) / c("vac").std().over("room"),
        )
        picked = D.picks(v).filter(c("cls") == s)
        rows.append(picked.join(vac, on=["cls", "team", "room"], how="left"))
    return pl.concat(rows).select(
        "cls", "pick", "round", "team", "gsis_id", "group", "room", "vac", "room_rank", "room_z"
    )


# ---------------------------------------------------------------- the run


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args(argv)
    seed = get_config().seed
    out = Report()
    frames = D.Frames()

    g = gate(frames, seed)
    out("== Gate I744: contract vacancy beside log pick and position (fit 2014-2020, test 2021-2024)")
    out(f"  gain {pct((g['gain'], g['lo'], g['hi']))}; copies' max {100 * g['copies_max']:+.2f}%; "
        f"slope {g['slope']:+.3f} per unit of vacancy; train {g['n_train']}, test {g['n_test']}; "
        f"vacancy mean {g['vac_mean']:.2f} sd {g['vac_sd']:.2f}; "
        f"by class {', '.join(f'{s} {100 * v:+.2f}%' for s, v in g['by_season'].items())}")  # fmt: skip
    out(f"  I744 {'HOLDS' if g['holds'] else 'FAILS'}: the build is "
        f"{'the causal direction' if g['holds'] else 'the rookie usage prior (the fallback)'}")
    vac = g["holds"]
    for s, v in g["by_season"].items():
        out.seasons.append({"input": "I744 contract vacancy", "career_year": 1, "class": s,
                            "rows": 0, "gain_pct": 100 * v})  # fmt: skip

    steps = [W.Step(frames, s, vacancy=vac) for s in CLASSES]
    rungs = {k: (partial(f, vac=vac) if vac and k != "0-baseline" else f) for k, f in M.RUNGS.items()}
    preds = {name: W.walk(steps, f) for name, f in rungs.items()}
    out("\n== The ladder (squared error of relative usage removed, walk-forward by class)")
    names = list(rungs)
    chosen = names[0]
    for prev, name in zip(names[:-1], names[1:], strict=True):
        step_gain = against(out, preds[prev], preds[name], TEST, 1, f"{name} over {prev}", seed)
        if chosen == prev and step_gain[1] > 0:  # a tie goes to the simpler rung (rule k)
            chosen = name
    out(f"  the ladder ships {chosen}")
    out("  over the baseline:")
    for name in names[1:]:
        for k in (1, 2, 3, 4):
            against(out, preds[names[0]], preds[name], TEST, k, f"{name} over 0-baseline", seed)
    out("\n== The earlier-seasons check (classes 2017-2020)")
    against(out, preds[names[0]], preds[chosen], EARLIER, 1, f"{chosen} over 0-baseline", seed)
    if chosen != names[1]:
        against(out, preds[names[1]], preds[chosen], EARLIER, 1, f"{chosen} over 1-linear", seed)
    for k in (2, 3):
        against(out, preds[names[0]], preds[chosen], EARLIER, k, f"{chosen} over 0-baseline", seed)

    out("\n== Takeaways tested")
    flat = W.walk(steps, partial(M.structured_rung, slopes=False, vac=vac))
    against(out, flat, preds["2-structured"], TEST, 1, "B8 position x pick slopes", seed)

    out("\n== The shipped rung against 19 shuffled-pick copies (pick shuffled within group and class)")
    base = scored(preds[names[0]], TEST)
    real = 1 - W.sq(scored(preds[chosen], TEST)).sum() / W.sq(base).sum()
    copies = []
    for i in range(COPIES):
        cp = scored(W.walk(steps, rungs[chosen], shuffled_picks(steps, seed + i + 1)), TEST)
        cp = cp.sort("cls", "pick")
        copies.append(float(1 - W.sq(cp).sum() / W.sq(base.sort("cls", "pick")).sum()))
    out(f"  real {100 * real:+.2f}% over the baseline; copies' best {100 * max(copies):+.2f}%, "
        f"mean {100 * np.mean(copies):+.2f}%: beats all {COPIES}: {real > max(copies)}")

    out("\n== Ranges (from past out-of-sample forecasts near the same value; decision 0096)")
    hist = with_ranges(steps, rungs[chosen])
    base_r = with_ranges(steps, rungs[names[0]])
    for label, classes in (("test 2021-2024", TEST), ("earlier 2017-2020", EARLIER)):
        d = scored(hist, classes).with_columns(y="rel", mean="pred")
        rep = calibration.spike_report(d, groups=["group", "cls"])
        ch, sh, bl = rep["chance"], rep["share"], rep["blend"]
        out(f"  {label}, year 1: chance of usage calibration error {ch['error']:.1f} points, slope "
            f"{ch['slope']:.2f}; q10-q90 holds {100 * sh['inside']:.1f}% of rows with usage "
            f"({sh['rows']}), {100 * sh['above']:.0f}% above q50, width {sh['width']:.2f}; "
            f"blended (zeros included) {100 * bl['inside']:.1f}%")  # fmt: skip
        out(f"    chance of usage: forecast {d['p_nonzero'].mean():.3f}, actual {(d['rel'] > 0).mean():.3f}; "
            + ", ".join(f"{r['bin']}: {r['predicted']:.2f}/{r['actual']:.2f} ({r['rows']})"
                        for r in ch["table"].iter_rows(named=True)))  # fmt: skip
        for row in sh["groups"].iter_rows(named=True):
            flag = "" if row["ok"] else "  OUTSIDE"
            judged = "" if row["judged"] else " (under 200, not judged)"
            out(f"    {row['group']}={row['value']}: {100 * row['inside']:.0f}% of {row['rows']}"
                f"{judged}{flag}")  # fmt: skip
        pb = W.gain(W.pinball(scored(base_r, classes)), W.pinball(scored(hist, classes)),
                    scored(hist, classes)["gsis_id"].to_numpy(), seed)  # fmt: skip
        mae = lambda f: float((f["rel"] - f["q50"]).abs().mean())  # noqa: E731
        out(f"    range score over the baseline: {pct(pb)}; q50's mean absolute error "
            f"{mae(scored(hist, classes)):.3f} against {mae(scored(base_r, classes)):.3f}")
    for k in (2, 3, 4):
        d = scored(hist, TEST, k).with_columns(y="rel", mean="pred")
        rep = calibration.spike_report(d)
        out(f"  year {k}: q10-q90 holds {100 * rep['share']['inside']:.1f}% of rows with usage "
            f"({rep['share']['rows']}); chance error {rep['chance']['error']:.1f} points")

    out("\n== Football sanity")
    bad = hist.filter((c("pred") < 0) | (c("pred") > M.CAP) | (c("q10") > c("q50")) | (c("q50") > c("q90")))
    out(f"  forecasts outside 0-{M.CAP} or out of order: {bad.height}")
    last = hist.filter((c("cls") == D.LAST) & (c("k") == 1)).sort("group", "pick")
    up = last.with_columns(rise=c("pred").diff().over("group")).filter(c("rise") > 0.02)
    out(f"  {D.LAST} class: {up.height} of {last.height} picks forecast more than 0.02 above the "
        f"pick before them at their position")  # fmt: skip
    first = hist.filter((c("cls") == D.LAST) & (c("k") == 1)).sort("pred", descending=True)
    for title, part in (("top 20", first.head(20)), ("bottom 20", first.tail(20))):
        out(f"  {title} of the {D.LAST} class (rel. usage forecast, actual): " + "; ".join(
            f"{r['group']} #{r['pick']} {r['team']} {r['pred']:.2f}/{r['rel']:.2f}"
            for r in part.iter_rows(named=True)))  # fmt: skip
    for gp in D.GROUPS:
        part = first.filter(c("group") == gp)
        if part.height:
            out(f"    {gp:4} {D.LAST} class mean forecast {part['pred'].mean():.2f}, actual "
                f"{part['rel'].mean():.2f} ({part.height})")
    out("  curve at the draft, as the newest step would forecast year 1 (relative usage):")
    newest = steps[-1]
    grid = pl.DataFrame(
        [{"pick": p, "round": (p - 1) // 32 + 1, "group": gp, "k": k}
         for gp in D.GROUPS for p in (1, 16, 40, 80, 160, 240) for k in (1, 3)]
    )  # fmt: skip
    grid = grid.with_columns(p=pl.Series(rungs[chosen](newest.train, grid)))
    for gp in D.GROUPS:
        part = grid.filter(c("group") == gp)
        out(f"    {gp:4} " + "  ".join(
            f"#{p}: {part.filter((c('pick') == p) & (c('k') == 1))['p'][0]:.2f}>"
            f"{part.filter((c('pick') == p) & (c('k') == 3))['p'][0]:.2f}"
            for p in (1, 16, 40, 80, 160, 240)))  # fmt: skip

    out("\n== Downstream: rookie opportunities per team game (RB, WR, TE), classes 2019-2024")
    rows = DS.board(frames, hist)
    for label, add, rounds, base_cols in (
        ("B9 prior beside draft round", "prior", True, ()),
        ("prior beside draft capital (N14's form)", "prior", False, ("cap",)),
        ("I531 vacated opportunities beside draft capital", "vacated", False, ("cap",)),
    ):
        for classes in (range(2019, 2025), range(2016, 2019)):
            res = DS.compare(rows, classes, add, rounds, base_cols, seed,
                             copies=classes.start == 2019)  # fmt: skip
            extra = f"; copies' best {100 * res['copies_max']:+.2f}%" if "copies_max" in res else ""
            out(f"  {label}, {classes.start}-{classes.stop - 1} (n {res['n']}): "
                f"{pct((res['gain'], res['lo'], res['hi']))}{extra}")
            for s, v in res["by_season"].items():
                out.seasons.append({"input": label, "career_year": 1, "class": s, "rows": 0,
                                    "gain_pct": 100 * v})  # fmt: skip

    out("\n== Team intent (description only): picks by how empty the room was at the draft")
    it = intent(frames)
    early = it.filter(c("round") <= 3).with_columns(
        third=(c("room_z").rank().over("room", "cls") / pl.len().over("room", "cls"))
    )
    out(f"  round 1-3 picks: mean room z {early['room_z'].mean():+.2f} (0 is an average room); "
        f"all picks {it['room_z'].mean():+.2f}")

    REPORT.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(out.seasons).write_csv(REPORT / "gains_by_season.csv")
    live, live_step = live_class(frames, rungs[chosen])

    def tables(run_id: str) -> tuple[pl.DataFrame, pl.DataFrame]:
        history = pl.concat(
            [standard(hist.filter(c("cls") == s.cls), s, run_id, chosen) for s in steps]
        )
        current = standard(live, live_step, run_id, chosen)
        for t in (history, current):
            check_output(t, ["cls", "pick", "career_year"])
        return history, current

    history, current = tables("no-log")
    out(f"\noutputs: history {history.height:,} rows, live ({D.LIVE_CLASS} class) {current.height:,}")

    if not args.no_log:
        from pcf.core import tracking

        with tracking.attempt(
            PROJECT, train_end=live_step.train_end, name="draft-slot v1",
            params={"gate_holds": vac, "shipped": chosen, "copies": COPIES},
        ) as run:  # fmt: skip
            for name in rungs:
                with tracking.rung(name) as r:
                    res = scored(preds[name], TEST)
                    base = scored(preds[names[0]], TEST)
                    tracking.log_metrics(
                        {"sq_error": float(W.sq(res).mean()),
                         "gain_over_baseline": float(1 - W.sq(res).sum() / W.sq(base).sum())}
                    )  # fmt: skip
                    r.takeaways(TAKEAWAYS[name])
            history, current = tables(run.info.run_id)
            intents = intent(frames)
            folder = get_config().zone("outputs") / PROJECT / run.info.run_id
            folder.mkdir(parents=True, exist_ok=True)
            history.write_parquet(folder / "history.parquet")
            current.write_parquet(folder / "live.parquet")
            intents.write_parquet(folder / "team_intent.parquet")
            tracking.log_metrics({"gate_gain": g["gain"], "shipped_gain": float(real)})
            tracking.log_text("\n".join(out.lines), "report.txt")
            out(f"saved to {folder} (run {run.info.run_id})")
    (REPORT / "report.txt").write_text("\n".join(out.lines) + "\n", encoding="utf-8")


TAKEAWAYS = {
    "0-baseline": "position and career year alone; ignores the pick",
    "1-linear": "log pick is the strongest single input; it undershoots round 2 (second look)",
    "2-structured": "the curve bends; position slopes and growth differ; shrink toward the pool",
    "3-trees": "trees on pick, round, group, year: see the step gain against rung 2",
}


if __name__ == "__main__":
    from pcf.core.seal import seal

    seal()
    main()
