"""The deep dive's toolkit: walk a try once (cached), score any stack of columns against any
other stack with the scorer's own functions, and cut the gain by player, season and position.

Every call that scores or reads 2021-2022 outcomes (stage 'sonnet') is appended to reads.jsonl
with a label, so DEEP.md can count them. Stage 'final' is refused.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402,I001

import core  # noqa: E402
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

c = pl.col
KEYS = core.KEYS
READS = HERE / "reads.jsonl"
CACHE = Path(__file__).resolve().parent / "_cache"  # gitignored
CACHE.mkdir(exist_ok=True)
_DATA: dict[str, dict] = {}


def data(stage: str) -> dict:
    if stage not in ("haiku", "sonnet"):
        raise ValueError("only haiku and sonnet")
    if stage not in _DATA:
        _DATA[stage] = core.load_stage(stage)
    return _DATA[stage]


def log_read(stage: str, label: str, kind: str = "score") -> None:
    if stage == "sonnet":
        with open(READS, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "label": label}) + "\n")


def walk(path: str | Path, stage: str) -> pl.DataFrame:
    """The try's columns for every row (keys + columns), after the scorer's file check and its
    look-ahead walk. Cached by file content, data and worker."""
    path = Path(path).resolve()
    core.check_file(path)
    d = data(stage)
    h = hashlib.sha256()
    h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    h.update(d["hash"].encode())
    h.update((paths.FUNNEL / "worker.py").read_bytes().replace(b"\r\n", b"\n"))
    f = CACHE / f"{h.hexdigest()[:16]}.parquet"
    if f.exists():
        return pl.read_parquet(f)
    out = core.run_try(path, d, int(h.hexdigest()[:8], 16))
    out.write_parquet(f)
    return out


def merged(stage: str, parts: dict[str, pl.DataFrame]) -> pl.DataFrame:
    """Join several walked frames on the keys, prefixing each frame's columns `<name>__`
    unless the name is empty."""
    d = data(stage)
    out = d["rows"].select(*KEYS)
    for name, df in parts.items():
        df = df.select(*KEYS, *[x for x in df.columns if x not in KEYS])
        if name:
            df = df.rename({x: f"{name}__{x}" for x in df.columns if x not in KEYS})
        out = out.join(df, on=KEYS, how="left", maintain_order="left")
    return out


def route(cols: list[str]) -> dict[str, list[str]]:
    """The scorer's rule: a name containing the prefix t_ goes to targets only, c_ to carries only
    (here the *column's own* name, after any `<name>__` prefix)."""
    def own(x): return x.split("__", 1)[-1]
    return {
        "targets": [x for x in cols if not own(x).startswith("c_")],
        "carries": [x for x in cols if not own(x).startswith("t_")],
    }


def evaluate(stage: str, frame: pl.DataFrame, base: list[str], extra: list[str], label: str,
             train_from: int | None = None) -> pl.DataFrame:
    """Per scored row: the error of the baseline (shipped line + `base` columns) and of the try
    (those + `extra` columns), fit per position on earlier seasons, as the scorer does.
    Columns of the result: gsis_id game_id season gw pos targets carries a_targets b_targets
    a_carries b_carries. Logged as one read when stage is sonnet."""
    log_read(stage, label)
    d = data(stage)
    buse, use = route(base), route(extra)
    tables = core.fold_tables(d, frame)
    parts = []
    for t in tables:
        s = int(t["s"][0])
        if train_from is not None:  # a diagnostic only: fewer training seasons (same rows for both lines)
            t = t.filter(c("season") >= train_from)
        des = core.designs(t, s, "extras", use, buse)
        test = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        cols = {}
        for y in core.TARGETS:
            cols[f"a_{y}"] = core.predict_try(t, s, "extras", des, y)[test]
            cols[f"b_{y}"] = des[y]["base"][test]
        parts.append(
            t.filter(pl.Series(test)).select(*KEYS, "season", "gw", "pos", "targets", "carries").with_columns(
                **{k: pl.Series(v) for k, v in cols.items()}
            )
        )
    return pl.concat(parts)


def sq(j: pl.DataFrame, which: str = "opps") -> tuple[np.ndarray, np.ndarray]:
    """(try error, baseline error) squared, for targets, carries or opps (both added)."""
    if which == "opps":
        o = (j["targets"] + j["carries"]).to_numpy()
        a = (j["a_targets"] + j["a_carries"]).to_numpy()
        b = (j["b_targets"] + j["b_carries"]).to_numpy()
    else:
        o = j[which].to_numpy()
        a, b = j[f"a_{which}"].to_numpy(), j[f"b_{which}"].to_numpy()
    return (a - o) ** 2, (b - o) ** 2


def gain(j: pl.DataFrame, which: str = "opps", level: float = 0.90) -> list[float]:
    ea, eb = sq(j, which)
    return core.gain_line(ea, eb, j["gw"].to_numpy(), level)


def fmt(g: list[float]) -> str:
    return f"{g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f})"


def cut(j: pl.DataFrame, level: float = 0.90) -> dict[str, list[float]]:
    """Gains (opps, targets, carries) for all rows, each season, each position, each season x pos."""
    out = {}
    seasons = sorted(j["season"].unique().to_list())
    masks = {"all": np.ones(j.height, bool)}
    for s in seasons:
        masks[str(s)] = (j["season"] == s).to_numpy()
    for p in ("RB", "WR", "TE"):
        masks[p] = (j["pos"] == p).to_numpy()
    for s in seasons:
        for p in ("RB", "WR", "TE"):
            masks[f"{s} {p}"] = ((j["season"] == s) & (j["pos"] == p)).to_numpy()
    gw = j["gw"].to_numpy()
    for y in ("opps", "targets", "carries"):
        ea, eb = sq(j, y)
        for k, m in masks.items():
            out[(k, y)] = core.gain_line(ea[m], eb[m], gw[m], level) if eb[m].sum() > 0 else [0.0, 0.0, 0.0]
    return out


def gain_two_way(j: pl.DataFrame, which: str = "opps", level: float = 0.90, B: int = 1000, seed: int = 7) -> list[float]:
    """Gain with an interval from resampling weeks AND players (independent multinomial weights,
    a row's weight is the product): the wider of the two honest ways to count what repeats."""
    ea, eb = sq(j, which)
    _, wi = np.unique(j["gw"].to_numpy(), return_inverse=True)
    _, pi = np.unique(j["gsis_id"].to_numpy(), return_inverse=True)
    nw, npl = wi.max() + 1, pi.max() + 1
    rng = np.random.default_rng(seed)
    ww = rng.multinomial(nw, np.full(nw, 1 / nw), size=B).astype(np.float32)
    pw = rng.multinomial(npl, np.full(npl, 1 / npl), size=B).astype(np.float32)
    boot = np.empty(B)
    for b in range(B):
        w = ww[b][wi] * pw[b][pi]
        boot[b] = 1 - (w @ ea) / (w @ eb)
    lo, hi = np.quantile(boot, [(1 - level) / 2, 1 - (1 - level) / 2])
    return [100 * float(1 - ea.sum() / eb.sum()), 100 * float(lo), 100 * float(hi)]


def gain_players_only(j: pl.DataFrame, which: str = "opps", level: float = 0.90, B: int = 1000, seed: int = 7) -> list[float]:
    ea, eb = sq(j, which)
    _, pi = np.unique(j["gsis_id"].to_numpy(), return_inverse=True)
    npl = pi.max() + 1
    sa, sb = np.bincount(pi, ea), np.bincount(pi, eb)
    rng = np.random.default_rng(seed)
    w = rng.multinomial(npl, np.full(npl, 1 / npl), size=B)
    boot = 1 - (w @ sa) / (w @ sb)
    lo, hi = np.quantile(boot, [(1 - level) / 2, 1 - (1 - level) / 2])
    return [100 * float(1 - sa.sum() / sb.sum()), 100 * float(lo), 100 * float(hi)]


def by_player(j: pl.DataFrame, which: str = "opps") -> pl.DataFrame:
    """Each player's squared-error saving (baseline - try), games and share of the total saving."""
    ea, eb = sq(j, which)
    df = j.select("gsis_id", "season", "pos").with_columns(save=pl.Series(eb - ea), eb=pl.Series(eb))
    g = df.group_by("gsis_id").agg(pos=c("pos").first(), games=pl.len(), save=c("save").sum(), eb=c("eb").sum())
    tot = float(eb.sum() - ea.sum())
    return g.with_columns(share_of_saving=c("save") / tot, gain_pct=100 * c("save") / c("eb")).sort("save", descending=True)


def leave_top_out(j: pl.DataFrame, k: int = 10, which: str = "opps", level: float = 0.90) -> tuple[list[float], list[str]]:
    bp = by_player(j, which)
    top = bp["gsis_id"].head(k).to_list()
    jj = j.filter(~c("gsis_id").is_in(top))
    return gain(jj, which, level), top


def coefs(stage: str, frame: pl.DataFrame, base: list[str], extra: list[str], season: int, y: str, pos: str):
    """The fitted line's weights (raw product, no-history flag, base columns, extras) for one
    season's fold, one target and position, and the columns' standard deviation: a diagnostic."""
    from pcf.composites.player_opportunity import model as M

    d = data(stage)
    t = [x for x in core.fold_tables(d, frame) if int(x["s"][0]) == season][0]
    cols = route(base)[y] + route(extra)[y]
    X = np.column_stack([t[f"raw_{y}"].to_numpy(), t["nohist"].to_numpy(), np.nan_to_num(t.select(cols).fill_null(0.0).to_numpy().astype(float))])
    m = (t["pos"].to_numpy() == pos) & t["played"].to_numpy() & (t["season"].to_numpy() < season)
    b = M.ols(X[m], t[y].to_numpy().astype(float)[m])
    names = ["raw", "nohist", *cols]
    sd = X[m].std(axis=0)
    return {n: (float(bb), float(s)) for n, bb, s in zip(["const", *names], b, [0.0, *sd])} if len(b) == len(names) + 1 else (b, names)


def cross(stage: str, frame: pl.DataFrame, base: list[str], extra: list[str], label: str,
          try_from: int, base_from: int = 2016, baseline_cols: list[str] | None = None) -> pl.DataFrame:
    """The try (base + extra columns) fit on seasons from `try_from`; the baseline (`baseline_cols`,
    default none: the shipped forecast, which the scorer's line fit from 2016 reproduces) fit from
    `base_from`. Same scored rows. Counts as one read on sonnet."""
    a = evaluate(stage, frame, base, extra, label, train_from=try_from)
    b = evaluate(stage, frame, baseline_cols or [], [], label + " | baseline", train_from=base_from) if False else _baseline(stage, frame, baseline_cols or [], base_from)
    j = a.drop("b_targets", "b_carries").join(
        b.select(*KEYS, "b_targets", "b_carries"), on=KEYS, how="left", maintain_order="left")
    return j


def _baseline(stage, frame, cols, train_from):
    d = data(stage)
    use = route(cols)
    parts = []
    for t in core.fold_tables(d, frame):
        s = int(t["s"][0])
        t = t.filter(c("season") >= train_from)
        des = core.designs(t, s, "extras", {}, use)
        test = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        out = {f"b_{y}": des[y]["base"][test] for y in core.TARGETS}
        parts.append(t.filter(pl.Series(test)).select(*KEYS).with_columns(**{k: pl.Series(v) for k, v in out.items()}))
    return pl.concat(parts)
