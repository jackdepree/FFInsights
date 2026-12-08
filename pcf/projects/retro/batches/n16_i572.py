# ruff: noqa: E501
"""N16, I572: the five-seed interval (`compare_seeds`, decision 0082) on shipped verdicts whose fit
has a seed (N16_bets.md). The list and why each other verdict is out of it: N16.md.

- `snap`: snap-leverage's two rungs, the only shipped no-noise verdict with a seeded downstream fit
  (N6's run again; not part of the bet).
- `td`, `oq`, `part`: beside the bet, shipped champion choices with a seeded tree fit on one side
  (ladder steps, not no-noise tests), refit once a season.

Run from pcf/:  python projects/retro/batches/n16_i572.py snap td oq part > projects/retro/batches/n16_i572.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway, TableSource  # noqa: E402
from pcf.validation import backtest as B  # noqa: E402
from pcf.validation.nulls import no_noise  # noqa: E402
from pcf.validation.scores import mean_pinball, row_losses  # noqa: E402
from pcf.validation.splits import steps  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
SEEDS = (0, 1, 2, 3, 4)
LAST = 2024
SEASONS = list(range(2016, LAST + 1))
HERE = Path(__file__).parent
rows_out: list[dict] = []


def gateway(first: int) -> Gateway:
    return Gateway(TableSource(seasons=list(range(first, LAST + 1))))


def report(label: str, made: dict, base_name: str, new_name: str, keys: list[str], shipped: str) -> None:
    """`made[seed][name]`: scored rows (keys, step, season, loss). Change as % of the base's loss
    (+ = worse), each seed alone and the five together, and by season."""
    base = float(made[0][base_name]["loss"].mean())
    print(f"\n== {label}: {new_name} against {base_name} (range score or the harness's loss, % of the base's; + = worse). Shipped: {shipped}")
    verdicts = []
    for s in SEEDS:
        verdict, comp = no_noise(made[s][new_name], made[s][base_name], keys)
        verdicts.append(verdict)
        print(f"  seed {s} alone: {100 * comp.diff / base:+.3f}% ({100 * comp.lo / base:+.3f} to {100 * comp.hi / base:+.3f}): {verdict}")
    verdict, comp = no_noise([made[s][new_name] for s in SEEDS], [made[s][base_name] for s in SEEDS], keys)
    print(f"  {comp.seeds} seeds together: {100 * comp.diff / base:+.3f}% ({100 * comp.lo / base:+.3f} to {100 * comp.hi / base:+.3f}), {comp.rows} rows: {verdict}")
    by: dict[int, list[float]] = {}
    for s in SEEDS:
        j = made[s][new_name].join(made[s][base_name].select(*keys, b="loss"), on=keys)
        for season, a, b in j.group_by("season").agg(a=c("loss").sum(), b=c("b").sum()).iter_rows():
            by.setdefault(season, []).append(a / b - 1)
    print("  by season (seeds' mean): " + " ".join(f"{k % 100}:{100 * sum(v) / len(v):+.2f}" for k, v in sorted(by.items())))
    for k, v in sorted(by.items()):
        rows_out.append({"test": label, "new": new_name, "base": base_name, "season": k, "change": sum(v) / len(v)})


def snap() -> None:
    sys.path.insert(0, str(HERE.parents[1] / "snap-leverage" / "explore"))
    from spot_check_seeds import K, retired

    M = retired()
    plain = M.VARIANTS["snap_next3_plain"]()
    gw = gateway(2012)
    every = steps(gw.calendar, plain.cadence, range(2019, LAST + 1), plain.run, None)
    test = [s.index for s in every if s.season >= 2020]
    season = {s.index: s.season for s in every}
    feats = B.feature_history(plain, gw, every)
    y = B.targets(plain, gw)

    def scored(rung):
        p = B.walk(M.VARIANTS[f"snap_next3_{rung}"](), feats, y, every, test, refit="season")
        p = p.join(y.select(*K, "y"), on=K).with_columns(loss=mean_pinball(), season=c("step").replace_strict(season))
        return p.select(*K, "step", "season", "loss")

    made = {}
    for s in SEEDS:
        M.TREES["random_state"] = s
        made[s] = {r: scored(r) for r in ("plain", "lev", "full")}
    for rung in ("lev", "full"):
        report("snap-leverage, next 3 games' snap share (no noise)", made, "plain", rung, K, "adds noise")


def ladder(label: str, module, classes: dict, seeded: tuple[str, ...], pairs: list[tuple[str, str, str]], first_read: int) -> None:
    """Walk each class on one feature history per class, five seeds for the seeded ones."""
    gw = gateway(first_read)
    made: dict = {s: {} for s in SEEDS}
    history: dict = {}
    keys = None
    for name, cls in classes.items():
        expert = cls()
        keys = expert.keys()
        first = max(get_config().seasons.first_train, expert.first_train or 0)
        every = steps(gw.calendar, expert.cadence, range(first, LAST + 1), expert.run, expert.event)
        test = [s.index for s in every if s.season in SEASONS]
        season = {s.index: s.season for s in every}
        t0 = time.perf_counter()
        feats = B.feature_history(expert, gw, every)
        outs = B.targets(expert, gw)
        history[name] = feats.height
        print(f"  ({label} {name}: {feats.height} feature rows in {time.perf_counter() - t0:.0f} s)", file=sys.stderr, flush=True)
        for s in SEEDS:
            if name not in seeded and s:
                made[s][name] = made[0][name]
                continue
            module.TREES["random_state"] = s
            pred = B.walk(cls(), feats, outs, every, test, "season", B.HALF_LIFE)
            h = B.standard(cls(), pred).join(outs.select(*keys, "y"), on=keys, how="left")
            made[s][name] = row_losses(h, cls().kind).filter(c("loss").is_not_null()).with_columns(season=c("step").replace_strict(season)).select(*keys, "step", "season", "loss")
            print(f"  ({label} {name} seed {s} done, {time.perf_counter() - t0:.0f} s)", file=sys.stderr, flush=True)
        module.TREES["random_state"] = 0
    for base, new, shipped in pairs:
        report(label, made, base, new, keys, shipped)


def td() -> None:
    from pcf.experts.td_expert import model as T

    v = T.VARIANTS
    ladder("td-expert, players' next-game touchdowns", T, {"volume": v["skill_next_volume"], "volume_trees": v["skill_next_volume_trees"]},
           ("volume_trees",), [("volume", "volume_trees", "trees beat volume by 0.57% (adds value)")], getattr(v["skill_next_volume"], "first_read", None) or 2006)  # fmt: skip


def oq() -> None:
    from pcf.experts.opportunity_quality import model as O

    ladder("opportunity-quality, next game's expected points", O, {"eff": O.Eff, "eff_trees": O.EffTrees},
           ("eff_trees",), [("eff", "eff_trees", "trees beat the lasso by 1.8% (adds value)")], getattr(O.Eff, "first_read", None) or 2006)  # fmt: skip


def part() -> None:
    from pcf.experts.participation import twopart as P

    ladder("participation, next game's snap share", P, {"lasso": P.Lasso, "trees_top": P.TreesTop, "trees_week": P.TreesWeek},
           ("trees_top", "trees_week"), [("trees_top", "trees_week", "trees_week beats trees_top, -0.032 of 3.585 (adds value)"), ("lasso", "trees_week", "trees beat the lasso (adds value)")], getattr(P.Lasso, "first_read", None) or 2006)  # fmt: skip


def main() -> None:
    wanted = sys.argv[1:] or ["snap", "td", "oq", "part"]
    for name in wanted:
        {"snap": snap, "td": td, "oq": oq, "part": part}[name]()
        sys.stdout.flush()
        if rows_out:
            pl.DataFrame(rows_out).write_csv(HERE / "n16_i572_seasons.csv")


if __name__ == "__main__":
    main()
