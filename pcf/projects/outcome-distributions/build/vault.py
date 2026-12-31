"""The vault run for the ranges, frozen: smooth lines, fitted tail, tied QB-receiver totals.

    uv run python projects/outcome-distributions/build/vault.py          dry run on 2024
    ... vault.py --season 2025 --open --lasso F --ecr_blend F --runs project=run_id ...
                                                        the vault. ONCE, on the CEO's word.

It stops before reading anything of 2025 unless every input below has 2025 rows: the two forecasts
(`fantasy-projections`' vault saves them as `vault_2025/{lasso,ecr_blend}.parquet`) and the three
histories the volume tiers come from. Do not add a choice here after seeing 2025.

Pass rules, written 2026-12-27, before 2025 (each on lasso and on ecr_blend):
  1. Below the top 30, smooth ranges beat tier ranges: interval above zero.
  2. The 80% range holds 75-85% of scoring rows.
  3. The top 30 are not clearly worse than with tier ranges (interval not below zero).
  4. QB-and-receivers totals with tied draws hold 75-85%.
One season is small: a gain that keeps its sign but whose interval reaches zero is "unclear".
"""

from __future__ import annotations

import argparse

import common as C
import polars as pl

from pcf.composites.outcome_distributions import ranges, tail, ties
from pcf.config import get_config
from pcf.core import tracking
from pcf.core.seal import seal, unseal
from pcf.data.gateway import history_run

c = pl.col
VAULT = 2025  # frozen: its one-time test is all of 2025 (decision 0158)
MODELS = ("lasso", "ecr_blend")
VOLUME = ("player-opportunity", "participation/trees_week", "participation/active")
COMBOS = {
    "QB+WR1": [("QB1", 0), ("WR1", 0)],
    "QB+WR1+WR2": [("QB1", 0), ("WR1", 0), ("WR2", 0)],
}
YEAR = c("game_id").str.slice(0, 4).cast(pl.Int32)


def missing(season: int, files: dict, runs: dict[str, str]) -> list[str]:
    """Inputs with no row of `season` (counted at the read, nothing else read)."""
    paths = {name: files.get(name) for name in MODELS}
    for pid in VOLUME:
        run = runs.get(pid) or history_run(pid, C.PINS[pid])
        root = C.Path(C.MAIN) / "outputs"  # where the gateway reads; publish new runs there
        folder = root / pid
        if "/" in pid and not (folder / run / "history.parquet").exists():
            folder = root / pid.partition("/")[0]
        paths[pid] = folder / run / "history.parquet"
    out = []
    for name, path in paths.items():
        if path is None:
            out.append(f"{name} (pass --{name})")
        elif not pl.scan_parquet(path).filter(YEAR == season).select(pl.len()).collect().item():
            out.append(name)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2024)
    ap.add_argument("--open", action="store_true", help="required for the vault season")
    ap.add_argument("--lasso")
    ap.add_argument("--ecr_blend")
    ap.add_argument("--runs", nargs="*", default=[], help="project=run_id in place of a pin")
    args = ap.parse_args()
    season, runs = args.season, dict(r.split("=", 1) for r in args.runs)
    files = {n: getattr(args, n) for n in MODELS if getattr(args, n)}
    vault = season >= VAULT
    seal()
    if vault:
        if not args.open:
            raise SystemExit(f"{season} is the vault: pass --open (once, on the CEO's word)")
        lack = missing(season, files, runs)
        if lack:
            raise SystemExit(f"nothing opened. No {season} rows in: {', '.join(lack)}")
        unseal()
    means = {n: pl.scan_parquet(p).filter(YEAR <= season).collect() for n, p in files.items()}
    f = C.build(season, means or None, runs)
    keys = C.scoring_keys(f)
    lines = [f"outcome-distributions ranges, season {season}"]
    for model in MODELS:
        p = C.prep(f, model)
        t = ranges.tier_ranges(p, [season])
        s = ranges.smooth_ranges(p, [season]).join(t.select(C.KEYS), on=C.KEYS, how="semi")
        t = ranges.scored(t.join(s.select(C.KEYS), on=C.KEYS, how="semi")).join(
            keys, on=C.KEYS, how="semi"
        )
        s = ranges.scored(s).join(keys, on=C.KEYS, how="semi")
        for name, tiers in (("below the top 30", [3, 4]), ("top 30", [1, 2])):
            pick = c("tier").is_in(tiers)
            g = C.gain(s.filter(pick), t.filter(pick))
            lines.append(f"{model} smooth vs tiers, {name}: {g['gain']:+.2f}% "
                         f"({g['lo']:+.2f} to {g['hi']:+.2f}), {g['rows']} rows")  # fmt: skip
        lines.append(f"{model} 80% range holds: smooth {C.cover(s):.3f}, tiers {C.cover(t):.3f}")

        far = tail.tail_ranges(p, [season]).join(keys, on=C.KEYS, how="semi")
        far = far.filter(c("y").is_not_null())
        for q in ("q95", "q99"):
            lines.append(f"{model} share at or below {q}: {(far['y'] <= far[q]).mean():.3f}")

        g2 = f.filter(c(model).is_not_null()).with_columns(mean=c(model))
        z, grids = ties.marginals(g2)
        roles = ties.depth_roles(g2)
        weeks = sorted(z.filter(c("season") == season)["week_id"].unique().to_list())
        us = ties.units(z, roles, COMBOS, keys)
        rho = ties.rho_by_week(ties.pair_table(z, roles), weeks)
        for name, draws in (("tied", rho), ("independent", None)):
            d = ranges.scored(ties.draw_sums(us, grids, draws).filter(c("season") == season))
            lines.append(f"{model} QB+receivers totals, {name}: holds {C.cover(d):.3f}")
    text = "\n".join(lines)
    print(text)
    (C.OUT / f"vault_{season}.txt").write_text(text + "\n", encoding="utf-8")
    if vault:
        tracking.use_store(get_config().data_dir / "mlflow")
        with tracking.attempt("outcome-distributions", name=f"vault {season}"):
            tracking.log_text(text, "vault.txt")
            tracking.mark_vault_opened("outcome-distributions")


if __name__ == "__main__":
    main()
