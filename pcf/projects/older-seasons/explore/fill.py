"""The backward fill (METHOD.md). The shipped grid, history, model and chain, unchanged; this only
chooses which seasons' habits go in.

    python fill.py grids            # plain grids, truth, season sums; then featured grids H and N
    python fill.py fit              # sequence and share rungs on 2019-2024, H and N
    python fill.py season 2016 H    # fill one season (chances, best and likeliest lineups)
"""

from __future__ import annotations

import pickle
import sys
import time

import common as k
import polars as pl

from pcf.experts.participation_live import chain, grid, history, model, reconstruct

c = pl.col
VERSIONS = ("H", "N")
KINDS = ("sequence", "share")


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def base_grid(season: int) -> pl.DataFrame:
    """The shipped grid (with the answer key where there is one). No history yet."""
    path = k.OUT / "base" / f"{season}.parquet"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        g = k.plain_grid(season)
        if season >= 2016:
            g = grid.with_truth(g, k.truth(season))
        g.sort(*grid.SIDE_KEYS, "gsis_id", "n").write_parquet(path)
    return pl.read_parquet(path)


def sums() -> dict[int, tuple[pl.DataFrame, pl.DataFrame]]:
    """(player sums, pair sums) of each training season, from its answer key."""
    path = k.OUT / "sums.pkl"
    if not path.exists():
        out = {}
        for s in k.TRAIN:
            gt = base_grid(s)
            out[s] = (history.season_sums(gt)[0], history.pair_sums(gt))
            log(f"sums {s}")
        path.write_bytes(pickle.dumps(out))
    return pickle.loads(path.read_bytes())


def featured(g: pl.DataFrame, season: int, version: str) -> pl.DataFrame:
    """`reconstruct.featured` with the habits of METHOD.md: H takes the player and pair sums of
    every training season but this one (relabelled as earlier, which is all the shipped code
    reads), N takes none. Team habits are zero in both."""
    empty_p, empty_t = reconstruct._empty_sums()
    ps, pairs = empty_p, None
    if version == "H":
        use = [s for s in k.TRAIN if s != season]
        all_sums = sums()
        relabel = pl.lit(season - 1, pl.Int32)
        ps = pl.concat([all_sums[s][0] for s in use]).with_columns(season=relabel)
        pairs = pl.concat([all_sums[s][1] for s in use]).with_columns(season=relabel)
    coaches = k.raw(season)[2]
    f = model.cell_columns(history.features(g, ps, empty_t, coaches, pairs))
    keep = [x for x in reconstruct.KEEP if x in f.columns]
    keep += [x for x in ("on", "full_truth") if x in f.columns]
    floats = [x for x in keep if f.schema[x] == pl.Float64 and x != "share"]
    return f.select(keep).with_columns([c(x).cast(pl.Float32) for x in floats])


def featured_cached(season: int, version: str) -> pl.DataFrame:
    path = k.OUT / "featured" / f"{version}_{season}.parquet"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        featured(base_grid(season), season, version).write_parquet(path)
    return pl.read_parquet(path)


def models(version: str) -> dict[str, model.OnFieldModel]:
    path = k.OUT / f"models_{version}.pkl"
    if not path.exists():
        train = pl.concat(
            [featured_cached(s, version).filter(~c("full")) for s in k.TRAIN],
            how="vertical_relaxed",
        )
        log(f"fit {version}: {train.height} cells")
        out = {kind: model.fit(train, kind, seed=k.SEED) for kind in KINDS}
        path.write_bytes(pickle.dumps(out))
    return pickle.loads(path.read_bytes())


def fill(f: pl.DataFrame, m: model.OnFieldModel, likeliest: bool = True) -> pl.DataFrame:
    """Cells with `p`, `best` (snap-matched) and, if asked, `likeliest`."""
    inf = chain.infer(f, m)
    out = chain.best_guess(inf, totals=True, mix=True)
    if likeliest:
        top = chain.best_guess(inf, totals=False, mix=True).select(
            *grid.CELL_KEYS, likeliest=c("best")
        )
        out = out.join(top, on=grid.CELL_KEYS, how="left")
    return out


def filled_path(season: int, version: str):
    return k.OUT / "filled" / f"{version}_{season}.parquet"


def run_season(season: int, version: str) -> None:
    path = filled_path(season, version)
    path.parent.mkdir(parents=True, exist_ok=True)
    f = featured_cached(season, version)
    ms = models(version)
    keep = [*grid.CELL_KEYS, "team", "season", "week", "n", "n_plays", "group", "share", "full",
            "named", "pinned", "sd", "fixed_drive", "drive_n"]  # fmt: skip
    keep += [x for x in ("on", "full_truth") if x in f.columns]
    out = f.sort(*grid.CELL_KEYS).select(keep)
    for kind in KINDS:
        got = fill(f, ms[kind], likeliest=kind == "sequence")
        cols = [c("p").cast(pl.Float32).alias(f"p_{kind}"), c("best").alias(f"best_{kind}")]
        if kind == "sequence":
            cols.append(c("likeliest").alias("likeliest_sequence"))
        out = out.join(got.select(*grid.CELL_KEYS, *cols), on=grid.CELL_KEYS, how="left")
        log(f"{season} {version} {kind} done")
    out.sort(*grid.SIDE_KEYS, "gsis_id", "n").write_parquet(path)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "grids":
        for s in k.ALLOWED:
            base_grid(s)
            log(f"grid {s}")
        sums()
        for v in VERSIONS:
            for s in k.ALLOWED:
                featured_cached(s, v)
            log(f"featured {v}")
    elif what == "fit":
        for v in VERSIONS:
            models(v)
            log(f"models {v}")
    elif what == "season":
        for v in sys.argv[3:]:
            run_season(int(sys.argv[2]), v)
