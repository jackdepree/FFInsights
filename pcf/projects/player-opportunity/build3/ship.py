"""The ship test (R3-1): the two pies against the shipped forecast and against the plain pie, on
2019-2024; 19 shuffled copies; and the check that the package reproduces the pilot's try.

    PYTHONPATH=src uv run python projects/player-opportunity/build3/ship.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402
from pcf.composites.player_opportunity import model as M  # noqa: E402
from pcf.composites.player_opportunity import pies as P  # noqa: E402
from pcf.config import get_config  # noqa: E402

c = pl.col
FUNNEL = Path(__file__).resolve().parents[2] / "retro" / "funnel"
COPIES = 19


def the_try():
    path = FUNNEL / "finalists" / "cand1_carrypie_posmix_ship.py"
    spec = importlib.util.spec_from_file_location("cand1", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def same_columns(R: C.Report) -> None:
    """The package's `c_pie` and `t_pos` beside the pilot's try, on the pilot's own frozen rows."""
    folder = get_config().zone("interim") / "funnel" / "final"
    rows = pl.read_parquet(folder / "rows.parquet")
    past = rows.join(pl.read_parquet(folder / "outcomes.parquet"), on=B.KEYS, how="left")
    have = rows.filter(c("season") >= P.TRAIN_FROM)
    mine = P.columns(past, have)
    cand = the_try()
    theirs = pl.concat(
        cand.forecast(past.filter(c("gw") < w), have.filter(c("gw") == w))
        for w in have["gw"].unique().sort()
    )
    j = theirs.join(mine, on=B.KEYS, suffix="_mine")
    R(f"\n== The package's columns against the pilot's try, {j.height:,} rows of 2017-2024")
    for x in ("c_pie", "t_pos"):
        diff = np.abs((j[f"{x}_mine"] - j[x]).to_numpy())
        R(
            f"  {x}: largest difference {np.nanmax(diff):.2e}, rows off by over 1e-9: {(diff > 1e-9).sum()}"
        )


def pilots_form(d: pl.DataFrame, base: pl.DataFrame, picks: dict, y: pl.DataFrame) -> pl.DataFrame:
    """The try as the pilot scored it: the two pies and the two shipped columns, fit from 2016
    (where the columns are empty, filled 0), 2023-2024."""
    j = d.join(
        base.select(*B.KEYS, t_ship="targets_pred", c_ship="carries_pred"), on=B.KEYS, how="left",
        maintain_order="left",
    )  # fmt: skip
    out = None
    for tgt, cols in (("targets", ["t_pos", "t_ship"]), ("carries", ["c_pie", "c_ship"])):
        parts = []
        for s in (2023, 2024):
            prep = B.prep_pull(picks[s][tgt])
            part = prep(j.filter(c("season").is_between(2016, s)), s)
            part = part.with_columns(
                raw=B.rung_raw(1, "_sat")[tgt], **{x: c(x).fill_null(0.0) for x in cols}
            )
            for pos in ("RB", "WR", "TE"):
                tr = part.filter((c("pos") == pos) & c("played") & (c("season") < s))
                te = part.filter((c("pos") == pos) & (c("season") == s))
                feats = ["raw", "nohist", *cols]
                b = M.ols(
                    tr.select(feats).to_numpy().astype(float), tr[tgt].to_numpy().astype(float)
                )
                pred = np.clip(M.predict(b, te.select(feats).to_numpy().astype(float)), 0, None)
                parts.append(te.select(*B.KEYS).with_columns(pl.Series(f"{tgt}_pred", pred)))
        got = pl.concat(parts)
        out = got if out is None else out.join(got, on=B.KEYS)
    return out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def main() -> None:
    R = C.Report("ship")
    R("player-opportunity round 3: the ship test. 2019-2024 chose the columns (the pilot), so this")
    R(
        "confirms the wiring and is not new evidence. Squared error of targets + carries (opps), games"
    )
    R("played, given he plays; 2,000 resamples of whole weeks.")
    d, _, base, picks = C.load()
    y = C.outcomes(d)
    shipped = base.join(y.filter(c("season").is_in(C.ALL)).select(B.KEYS), on=B.KEYS, how="semi")
    walks = {k: P.walk(d, picks, v, C.ALL) for k, v in C.NAMES.items()}
    for k, v in walks.items():
        v.write_parquet(F.cache_dir() / f"round3_{k}.parquet")
    base.write_parquet(F.cache_dir() / "round3_shipped.parquet")

    j = C.paired(walks["new"], shipped, y)
    R.compare("two columns against shipped", j)
    R.compare("two columns against shipped, 2018 (trained on 2017 only)", j, seasons=[2018])
    R.compare("plain team pie against shipped", C.paired(walks["plain"], shipped, y))
    R.compare("two columns against the plain team pie", C.paired(walks["new"], walks["plain"], y))

    R("\n== Pools the pilot reported (two columns against shipped, opps)")
    for seasons in ([2019, 2020], [2021, 2022], [2023, 2024]):
        R(
            f"  {seasons[0]}-{seasons[1]}: {C.show(C.gain(j.filter(c('season').is_in(seasons)), 'opps'))}"
        )
    form = C.paired(pilots_form(d, base, picks, y), shipped, y)
    R("  the pilot's exact form (with the two shipped columns, fit from 2016), 2023-2024:")
    for t in C.TARGETS:
        R(f"    {t:8s} {C.show(C.gain(form, t))}")

    best = {t: [] for t in C.TARGETS}
    test = shipped.join(y.filter(c("season").is_in(C.TEST)).select(B.KEYS), on=B.KEYS, how="semi")
    for k in range(1, COPIES + 1):
        sh = M.shuffle_within(d, ["c_pie", "t_pos"], ["gw", "pos"], C.SEED + k)
        jj = C.paired(P.walk(sh, picks, P.SHIPPED, C.TEST), test, y)
        for t in C.TARGETS:
            best[t].append(C.gain(jj, t)["gain"])
    R("\n== 19 copies (the two columns moved among same-position players of the week)")
    for t in C.TARGETS:
        R(
            f"  {t:8s} best {100 * max(best[t]):+.3f}%, median {100 * float(np.median(best[t])):+.3f}%"
        )

    same_columns(R)
    R.save()


if __name__ == "__main__":
    main()
