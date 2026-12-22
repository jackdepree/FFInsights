"""The scorer's parts: the rules a try file must pass, the walk, the look-ahead check, the
scores, the shuffled copies and the shared log. score.py is the command; this is the logic.

The score: for each scored season s and position, a least-squares line per target is fit on the
games played in 2016..s-1 and applied to season s. The baseline's inputs are the shipped form's
[raw product, nohist] (it reproduces the shipped forecast); a try's are the same plus its extra
columns, or its whole forecast in place of the raw product. Both are fit on the same rows.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import model as M

c = pl.col
KEYS = ["gsis_id", "game_id"]
POS = ("RB", "WR", "TE")
TARGETS = ("targets", "carries")
COPIES = 19
SEED = 2026
MAX_EXTRAS = 30
TIMEOUT = 900  # seconds, per walk
CUT_TOL = 1e-6

# ---------------------------------------------------------------- what a try may contain
IMPORTS = {
    "__future__", "collections", "dataclasses", "functools", "itertools", "math", "numpy",
    "polars", "scipy", "sklearn", "statistics",
}  # fmt: skip
NAMES = {
    "open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr",
    "setattr", "delattr", "input", "breakpoint", "__builtins__", "__loader__", "__spec__",
    "__file__",
}  # fmt: skip
ATTRS = {
    "load", "loads", "loadtxt", "genfromtxt", "fromfile", "memmap", "open_memmap", "save",
    "savez", "savetxt", "tofile", "system", "popen", "ctypeslib", "datasets", "DataSource",
    "io", "SQLContext", "sql", "environ", "deserialize", "loadmat", "fromregex", "os", "sys",
    "builtins", "modules", "pathlib", "importlib", "subprocess", "inspect",
}  # fmt: skip
PREFIXES = ("read_", "scan_", "sink_", "write_", "fetch_")
MAX_BYTES = 30_000


class Rejected(Exception):
    """The try file breaks a rule."""


def check_file(path: Path) -> str:
    """Refuses a try that reads or writes files, imports anything outside the list, or is big
    enough to carry a lookup table. Returns its one-line idea (the docstring's first line)."""
    src = path.read_bytes()
    if len(src) > MAX_BYTES:
        raise Rejected(f"the file is over {MAX_BYTES} bytes")
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods = [n.module or "."]
            bad = [a.name for a in n.names if a.name in ATTRS or a.name.startswith(PREFIXES)]
            if bad:
                raise Rejected(f"line {n.lineno}: importing {bad[0]} isn't allowed")
        else:
            mods = []
        for m in mods:
            if m.split(".")[0] not in IMPORTS or set(m.split(".")[1:]) & ATTRS:
                raise Rejected(f"line {n.lineno}: import {m} isn't allowed ({', '.join(sorted(IMPORTS))})")
        if isinstance(n, ast.Name) and n.id in NAMES:
            raise Rejected(f"line {n.lineno}: {n.id} isn't allowed")
        if isinstance(n, ast.Attribute) and (
            n.attr in ATTRS or n.attr.startswith(PREFIXES) or n.attr.startswith("__")
        ):
            raise Rejected(f"line {n.lineno}: .{n.attr} isn't allowed (a try reads only what it's given)")
    doc = ast.get_docstring(tree)
    if not doc:
        raise Rejected("start the file with a one-line docstring saying the idea (it goes in the log)")
    return doc.strip().splitlines()[0]


# ---------------------------------------------------------------- the data
def load_stage(stage: str) -> dict:
    d = paths.HOME / stage
    if not (d / "manifest.json").exists():
        raise FileNotFoundError(f"no frozen files in {d}: run build_data.py")
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    for f, h in man["files"].items():
        if hashlib.sha256((d / f).read_bytes()).hexdigest() != h:
            raise ValueError(f"{d / f} doesn't match its manifest: the frozen file changed")
    return {
        "dir": d,
        "scored": man["scored"],
        "hash": hashlib.sha256(json.dumps(man["files"], sort_keys=True).encode()).hexdigest()[:12],
        "rows": pl.read_parquet(d / "rows.parquet"),
        "outcomes": pl.read_parquet(d / "outcomes.parquet"),
        "folds": pl.read_parquet(d / "folds.parquet"),
    }


def scorer_hash() -> str:
    h = hashlib.sha256()
    files = [paths.FUNNEL / f for f in ("score.py", "core.py", "worker.py", "paths.py")]
    for f in [*files, Path(M.__file__)]:
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


# ---------------------------------------------------------------- the walk and the look-ahead check
def walk(try_path: Path, data: Path, out: Path, last_gw: int) -> pl.DataFrame:
    cmd = [sys.executable, str(paths.FUNNEL / "worker.py"), str(try_path), str(data), str(out), str(last_gw)]
    try:
        p = subprocess.run(cmd, cwd=paths.FUNNEL, capture_output=True, text=True,
                           timeout=TIMEOUT, errors="replace")  # fmt: skip
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"the try ran over {TIMEOUT} s") from e
    if p.returncode:
        raise RuntimeError("the try failed:\n" + "\n".join(p.stderr.strip().splitlines()[-12:]))
    return pl.read_parquet(out)


def cutoffs(data: dict, seed: int) -> list[int]:
    """One week in the training seasons and one in each scored season, picked from the try's hash."""
    rng = np.random.default_rng(seed)
    r = data["rows"]
    seasons = [int(rng.integers(paths.TRAIN_FROM, data["scored"][0])), *data["scored"]]
    out = []
    for s in seasons:
        w = r.filter(c("season") == s)["gw"].unique().sort().to_list()
        out.append(int(w[int(rng.integers(1, len(w) - 1))]))
    return out


def truncated(data: dict, cut: int, d: Path) -> Path:
    """A copy of the data with everything from week `cut` on removed: that week's rows keep what
    was known before kickoff, its outcomes and every later week are gone."""
    d.mkdir(parents=True)
    rows = data["rows"].filter(c("gw") <= cut)
    before = rows.filter(c("gw") < cut).select(KEYS)
    rows.write_parquet(d / "rows.parquet")
    data["outcomes"].join(before, on=KEYS, how="semi", maintain_order="left").write_parquet(d / "outcomes.parquet")
    return d


def differs(full: pl.DataFrame, cut: pl.DataFrame) -> str | None:
    """What changed between the full walk and the truncated one (same weeks), if anything."""
    f, g = full.sort(KEYS), cut.sort(KEYS)
    if f.height != g.height or not f.select(KEYS).equals(g.select(KEYS)):
        return "the rows forecast changed"
    for x in sorted((set(f.columns) | set(g.columns)) - {*KEYS, "gw"}):
        a, b = (h[x].to_numpy().astype(float) if x in h.columns else np.full(h.height, np.nan) for h in (f, g))
        same = np.isclose(a, b, rtol=CUT_TOL, atol=CUT_TOL, equal_nan=True)
        if not same.all():
            i = int(np.flatnonzero(~same)[0])
            return (f"column {x}: {int((~same).sum())} forecasts changed "
                    f"(first: week index {f['gw'][i]}, {a[i]:.4f} became {b[i]:.4f})")
    return None


def run_try(try_path: Path, data: dict, seed: int) -> pl.DataFrame:
    """The full walk, then the look-ahead check at each cutoff. Raises LookAhead."""
    with tempfile.TemporaryDirectory(prefix="funnel_") as tmp:
        tmp = Path(tmp)
        last = int(data["rows"]["gw"].max())
        # the walk reads its own copy, holding only the two files a walk needs
        full_dir = tmp / "full"
        full_dir.mkdir()
        for f in ("rows.parquet", "outcomes.parquet"):
            shutil.copyfile(data["dir"] / f, full_dir / f)
        full = walk(try_path, full_dir, tmp / "full.parquet", last)
        shutil.rmtree(full_dir)
        for cut in cutoffs(data, seed):
            d = truncated(data, cut, tmp / f"cut{cut}")
            part = walk(try_path, d, tmp / f"cut{cut}.parquet", cut)
            why = differs(full.filter(c("gw") <= cut), part)
            if why:
                raise LookAhead(f"with week {cut} on removed, {why}. It looked ahead, or isn't "
                                "deterministic (seed every random step).")
            shutil.rmtree(d)
        return full.drop("gw")


def base_output(base_path: Path, data: dict) -> pl.DataFrame:
    """The --beside base's columns: its full walk and look-ahead check, run once per base file and
    data and kept (the base is frozen, so the same file gives the same columns)."""
    h = hashlib.sha256()
    h.update(base_path.read_bytes().replace(b"\r\n", b"\n"))
    h.update(data["hash"].encode())
    h.update((paths.FUNNEL / "worker.py").read_bytes().replace(b"\r\n", b"\n"))
    f = paths.HOME / "beside_cache" / f"{h.hexdigest()[:16]}.parquet"
    if f.exists():
        return pl.read_parquet(f)
    out = run_try(base_path, data, int(h.hexdigest()[:8], 16))
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f"{f.stem}.{os.getpid()}.tmp")
    out.write_parquet(tmp)
    os.replace(tmp, f)
    return out


class LookAhead(Exception):
    """A forecast changed when later data was removed."""


# ---------------------------------------------------------------- the scores
def columns_of(out: pl.DataFrame) -> tuple[str, dict[str, list[str]]]:
    """('whole', {target: [its _pred column]}) or ('extras', {target: its extra columns})."""
    cols = [x for x in out.columns if x not in KEYS]
    whole = [x for x in cols if x in ("targets_pred", "carries_pred")]
    if whole:
        if len(whole) != len(cols):
            raise Rejected("return either targets_pred/carries_pred or extra columns, not both")
        return "whole", {y: [f"{y}_pred"] for y in TARGETS if f"{y}_pred" in cols}
    if len(cols) > MAX_EXTRAS:
        raise Rejected(f"{len(cols)} extra columns: the limit is {MAX_EXTRAS}")
    taken = {"s", "season", "gw", "pos", "played", "nohist", "raw_targets", "raw_carries", "fold", *TARGETS}
    if taken & set(cols):
        raise Rejected(f"rename the column(s) {sorted(taken & set(cols))}")
    return "extras", {
        "targets": [x for x in cols if not x.startswith("c_")],
        "carries": [x for x in cols if not x.startswith("t_")],
    }


def fold_tables(data: dict, out: pl.DataFrame, base: pl.DataFrame | None = None) -> list[pl.DataFrame]:
    """Per scored season s: the rows of 2016..s with the raw product, outcomes and try columns,
    in a fixed order. With `base` (the --beside columns, renamed `__b0`, `__b1`...) they come too."""
    rows = data["rows"].select(*KEYS, "season", "gw", "pos")
    y = data["outcomes"].select(*KEYS, "played", "targets", "carries")
    tables = []
    for s in data["scored"]:
        f = data["folds"].filter(c("fold") == s).drop("fold")
        t = f.join(rows, on=KEYS).join(y, on=KEYS).join(out, on=KEYS, how="left")
        if base is not None:
            t = t.join(base, on=KEYS, how="left")
        t = t.sort("gw", *KEYS)
        tables.append(t.with_columns(s=pl.lit(s)))
    return tables


def fit(t: pl.DataFrame, s: int, y: str, X: np.ndarray) -> np.ndarray:
    """Predictions for every row of the fold, the line fit per position on games played before s."""
    pos = t["pos"].to_numpy()
    train = t["played"].to_numpy() & (t["season"].to_numpy() < s)
    yy = t[y].to_numpy().astype(float)
    pred = np.zeros(t.height)
    for p in POS:
        m = pos == p
        b = M.ols(X[m & train], yy[m & train])
        pred[m] = np.clip(M.predict(b, X[m]), 0.0, None)
    return pred


def designs(t: pl.DataFrame, s: int, mode: str, use: dict, buse: dict | None = None) -> dict:
    """Per target: the baseline's prediction on every row and the try's inputs (`X` pieces).
    `buse` (--beside): per target, the base's columns, which join the baseline and the try."""
    out = {}
    for y in TARGETS:
        raw = t[f"raw_{y}"].to_numpy().astype(float)
        nohist = t["nohist"].to_numpy().astype(float)
        bcols = (buse or {}).get(y, [])
        Eb = np.nan_to_num(t.select(bcols).fill_null(0.0).to_numpy().astype(float), posinf=0.0, neginf=0.0) \
            if bcols else np.zeros((t.height, 0))
        base = fit(t, s, y, np.column_stack([raw, nohist, Eb]) if bcols else np.column_stack([raw, nohist]))
        cols = use.get(y, [])
        if mode == "whole":
            if cols:
                v = t[cols[0]].to_numpy().astype(float)
                v = np.where(np.isfinite(v), v, raw)
                # a row the try left out of the scored season gets the shipped forecast back
                missing = t[cols[0]].is_null().to_numpy() & (t["season"].to_numpy() == s)
            else:
                v, missing = raw, t["season"].to_numpy() == s
            out[y] = {"base": base, "v": v, "missing": missing, "nohist": nohist, "raw": raw, "given": bool(cols),
                      "Eb": Eb}
        else:
            E = t.select(cols).fill_null(0.0).to_numpy().astype(float) if cols else np.zeros((t.height, 0))
            if not np.isfinite(E).all():
                E = np.nan_to_num(E, posinf=0.0, neginf=0.0)
            out[y] = {"base": base, "E": E, "nohist": nohist, "raw": raw, "Eb": Eb}
    return out


def predict_try(t, s, mode, d, y, perm=None) -> np.ndarray:
    """The try's prediction of one fold; `perm` moves its information among similar rows."""
    x = d[y]
    if mode == "whole":
        if not x["given"]:  # no forecast for this target: the shipped one stands
            return x["base"]
        beside = x["Eb"].shape[1] > 0
        if perm is None:
            p = fit(t, s, y, np.column_stack([x["v"], x["nohist"], x["Eb"]]) if beside
                    else np.column_stack([x["v"], x["nohist"]]))  # fmt: skip
            return np.where(x["missing"], x["base"], p)
        if beside:  # the copy: the base's columns stay put; only the try's change to the shipped product moves
            change = (x["v"] - x["raw"])[perm]
            return fit(t, s, y, np.column_stack([x["raw"], x["nohist"], x["Eb"], change]))
        # the copy: the baseline's inputs plus the try's change to the forecast, on the wrong rows
        change = (x["v"] - x["base"])[perm]
        return fit(t, s, y, np.column_stack([x["raw"], x["nohist"], change]))
    E = x["E"] if perm is None else x["E"][perm]
    if E.shape[1] == 0:
        return x["base"]
    if x["Eb"].shape[1]:
        return fit(t, s, y, np.column_stack([x["raw"], x["nohist"], x["Eb"], E]))
    return fit(t, s, y, np.column_stack([x["raw"], x["nohist"], E]))


def permutation(t: pl.DataFrame, level: np.ndarray, seed: int) -> np.ndarray:
    """A shuffle of rows within week, position and volume third (by the baseline's opportunities)."""
    g = t.select("gw", "pos").with_columns(level=pl.Series(level), i=pl.int_range(pl.len()))
    g = g.with_columns(tier=((c("level").rank("ordinal").over("gw", "pos") - 1) * 3 // pl.len().over("gw", "pos")))
    return M.shuffle_within(g, ["i"], ["gw", "pos", "tier"], seed)["i"].to_numpy()


def gain_line(ea, eb, gw, level: float = 0.90) -> list[float]:
    """[gain %, lower, upper]: the share of the baseline's squared error removed, weeks resampled,
    with the interval at `level` (90% by default: the same numbers as M.gain)."""
    if level == 0.90:
        g, lo, hi = M.gain(ea, eb, gw, SEED)
        return [100 * g, 100 * lo, 100 * hi]
    u, inv = np.unique(gw, return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=1000)
    boot = 1 - (w @ sa) / (w @ sb)
    lo, hi = np.quantile(boot, [(1 - level) / 2, 1 - (1 - level) / 2])
    return [100 * float(1 - sa.sum() / sb.sum()), 100 * float(lo), 100 * float(hi)]


def split_base(base_out: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, list[str]]]:
    """The --beside base's columns, routed to targets by their prefix and renamed so a try's own
    names can't collide with them. A base must return extra columns, not a whole forecast."""
    mode, use = columns_of(base_out)
    if mode != "extras":
        raise Rejected("a --beside base must return extra columns, not a whole forecast")
    names = [x for x in base_out.columns if x not in KEYS]
    new = {x: f"__b{i}" for i, x in enumerate(names)}
    return base_out.rename(new), {y: [new[x] for x in cols] for y, cols in use.items()}


def score(data: dict, out: pl.DataFrame, copies: int = COPIES, base_out: pl.DataFrame | None = None,
          level: float = 0.90) -> dict:
    """The gain over the shipped forecast on games played in the scored seasons. With `base_out`
    (--beside) the baseline is the shipped forecast plus the base's columns, the try is those plus
    its own: the gain is what the try adds to the base, on the same rows and seasons."""
    mode, use = columns_of(out)
    base, buse = split_base(base_out) if base_out is not None else (None, None)
    tables = fold_tables(data, out, base)
    parts, ds, changed = [], [], 0.0
    for t in tables:
        s = int(t["s"][0])
        d = designs(t, s, mode, use, buse)
        test = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        preds = {}
        for y in TARGETS:
            preds[y] = (predict_try(t, s, mode, d, y), d[y]["base"])
            changed = max(changed, float(np.max(np.abs(preds[y][0][test] - preds[y][1][test]), initial=0.0)))
        cols = {}
        for y, (a, b) in preds.items():
            truth = t[y].to_numpy().astype(float)
            cols[f"a_{y}"], cols[f"b_{y}"] = a[test], b[test]
            cols[y] = truth[test]
        parts.append(t.filter(pl.Series(test)).select("season", "gw", "pos").with_columns(
            **{k: pl.Series(v) for k, v in cols.items()}))  # fmt: skip
        ds.append((t, s, d, test))
    j = pl.concat(parts)
    errs = {}
    for y in TARGETS:
        errs[y] = ((j[f"a_{y}"] - j[y]) ** 2, (j[f"b_{y}"] - j[y]) ** 2)
    opps = j["targets"] + j["carries"]
    errs["opps"] = ((j["a_targets"] + j["a_carries"] - opps) ** 2, (j["b_targets"] + j["b_carries"] - opps) ** 2)
    errs = {k: (a.to_numpy(), b.to_numpy()) for k, (a, b) in errs.items()}
    season, pos, gw = j["season"].to_numpy(), j["pos"].to_numpy(), j["gw"].to_numpy()
    res = {"mode": mode, "n": j.height, "max_change": changed, "gains": {}, "cells": {}}
    if base_out is not None or level != 0.90:
        res["level"] = level
        res["beside"] = base_out is not None
    masks = {"all": np.ones(j.height, bool)}
    for s in data["scored"]:
        masks[str(s)] = season == s
    for p in POS:
        masks[p] = pos == p
    for s in data["scored"]:
        for p in POS:
            masks[f"{s} {p}"] = (season == s) & (pos == p)
    for name, m in masks.items():
        res["cells"][name] = {
            y: gain_line(a[m], b[m], gw[m], level) if b[m].sum() > 0 else [0.0, 0.0, 0.0]
            for y, (a, b) in errs.items()
        }
    res["gains"] = res["cells"].pop("all")

    beaten = {y: 0 for y in errs}
    for k in range(1, copies + 1):
        cop = {y: [] for y in errs}
        for t, s, d, test in ds:
            perm = permutation(t, d["targets"]["base"] + d["carries"]["base"], SEED + 1000 * s + k)
            a = {y: predict_try(t, s, mode, d, y, perm)[test] for y in TARGETS}
            truth = {y: t[y].to_numpy().astype(float)[test] for y in TARGETS}
            for y in TARGETS:
                cop[y].append((a[y] - truth[y]) ** 2)
            cop["opps"].append((a["targets"] + a["carries"] - truth["targets"] - truth["carries"]) ** 2)
        for y in errs:
            a, b = errs[y]
            real, copy = 1 - a.sum() / b.sum(), 1 - np.concatenate(cop[y]).sum() / b.sum()
            beaten[y] += int(real > copy + 1e-12)
    res["copies_beaten"] = beaten
    res["copies"] = copies
    return res


# ---------------------------------------------------------------- the log
@contextmanager
def locked(path: Path, wait: float = 120.0):
    """One writer at a time (an OS lock: it frees itself if a session dies)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f = open(path.with_suffix(".lock"), "a+b")  # noqa: SIM115
    end = time.time() + wait
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt

                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() > end:
                    raise TimeoutError(f"couldn't lock {path}") from None
                time.sleep(0.05)
        yield
    finally:
        if os.name == "nt":
            import msvcrt

            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        f.close()


def log_path() -> Path:
    return Path(os.environ.get("FUNNEL_LOG") or paths.HOME / "tries.jsonl")


def append(record: dict) -> None:
    line = (json.dumps(record, separators=(",", ":")) + "\n").encode()
    with locked(log_path()):
        with open(log_path(), "ab") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())


def read_log() -> list[dict]:
    if not log_path().exists():
        return []
    with locked(log_path()):
        text = log_path().read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def claim_final(name: str, sha: str) -> None:
    """The final read is once per try: by file name and by file content."""
    d = paths.HOME / "final_reads"
    d.mkdir(parents=True, exist_ok=True)
    with locked(d / "claim"):
        marks = [d / f"name-{name}", d / f"sha-{sha}"]
        seen = [r for r in read_log() if r.get("stage") == "final" and (r["try"] == name or r["try_sha"] == sha)]
        if seen or any(m.exists() for m in marks):
            raise Rejected(f"the final read of {name} has already been run; it runs once")
        for m in marks:
            m.write_text(datetime.now().isoformat(), encoding="utf-8")
