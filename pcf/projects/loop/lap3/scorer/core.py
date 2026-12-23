"""The parts every judge uses: the rules a try must pass, the data it's handed, the walk-forward
runs and the look-ahead check, the swapped copies, the fits and the log."""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import ast
import hashlib
import importlib.util
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
KEYS = ["gsis_id", "season"]
COPIES = 19
SEED = 2026
DRAWS = 2000
MAX_MISSING = 0.50  # of receivers with 100+ passing snaps, in the credit seasons
MAX_SAME = 0.995
MAX_STAGES = 4
MAX_BYTES = 30_000
RECEIVERS = ("WR", "TE", "RB")

IMPORTS = {"__future__", "collections", "dataclasses", "functools", "itertools", "math", "numpy", "polars", "scipy", "sklearn", "statistics"}  # fmt: skip
NAMES = {"open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr", "delattr", "input", "breakpoint", "__builtins__", "__loader__", "__spec__", "__file__"}  # fmt: skip
ATTRS = {"load", "loads", "loadtxt", "genfromtxt", "fromfile", "memmap", "open_memmap", "save", "savez", "savetxt", "tofile", "system", "popen", "ctypeslib", "datasets", "DataSource", "io", "SQLContext", "sql", "environ", "deserialize", "loadmat", "fromregex", "os", "sys", "builtins", "modules", "pathlib", "importlib", "subprocess", "inspect"}  # fmt: skip
PREFIXES = ("read_", "scan_", "sink_", "write_", "fetch_")


class Rejected(Exception):
    """The try breaks a rule."""


class LookAhead(Exception):
    """Credit changed when later seasons were removed."""


class Refused(Exception):
    """A stage closed to this command."""


# ---------------------------------------------------------------- the try file
def check_file(path: Path) -> str:
    """Refuses a try that reads or writes files, imports outside the list, or is big enough to
    carry a lookup table. Returns its one-line idea (the docstring's first line)."""
    src = path.read_bytes()
    if len(src) > MAX_BYTES:
        raise Rejected(f"the file is over {MAX_BYTES} bytes")
    tree = ast.parse(src)
    for n in ast.walk(tree):
        mods = []
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods = [n.module or "."]
            bad = [a.name for a in n.names if a.name in ATTRS or a.name.startswith(PREFIXES)]
            if bad:
                raise Rejected(f"line {n.lineno}: importing {bad[0]} isn't allowed")
        for m in mods:
            if m.split(".")[0] not in IMPORTS or set(m.split(".")[1:]) & ATTRS:
                raise Rejected(f"line {n.lineno}: import {m} isn't allowed ({', '.join(sorted(IMPORTS))})")
        if isinstance(n, ast.Name) and n.id in NAMES:
            raise Rejected(f"line {n.lineno}: {n.id} isn't allowed")
        if isinstance(n, ast.Attribute) and (n.attr in ATTRS or n.attr.startswith(PREFIXES) or n.attr.startswith("__")):
            raise Rejected(f"line {n.lineno}: .{n.attr} isn't allowed (a try reads only what it's given)")
    doc = ast.get_docstring(tree)
    if not doc:
        raise Rejected("start the file with a one-line docstring saying the idea (it goes in the log)")
    return doc.strip().splitlines()[0]


def load_try(path: Path):
    """A fresh module each call, so nothing carries from one run to the next."""
    spec = importlib.util.spec_from_file_location("the_try", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "credit", None)):
        raise Rejected("the try has no function credit(data)")
    return mod


def sha_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


# ---------------------------------------------------------------- the worlds
def real_world() -> dict:
    """The frozen real data. Checked against its manifest."""
    d = paths.BUILD
    if not (d / "manifest.json").exists():
        import build

        build.build()
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    out = {}
    for name, h in man.items():
        if hashlib.sha256((d / f"{name}.parquet").read_bytes()).hexdigest() != h:
            raise ValueError(f"{name} doesn't match its manifest: a frozen file changed")
        out[name.split("/")[-1]] = pl.read_parquet(d / f"{name}.parquet")
    out["hash"] = hashlib.sha256(json.dumps(man, sort_keys=True).encode()).hexdigest()[:12]
    return out


def view(world: dict, through: int) -> dict:
    """What a try is handed: its three tables, no season after `through`."""
    assert through <= paths.LAST
    return {
        "targets": world["targets"].filter(c("season") <= through),
        "snaps": world["snaps"].filter(c("season") <= through),
        "players": world["players"].clone(),
    }


# ---------------------------------------------------------------- running a try
def tidy(out, through: int, fn_name: str = "credit") -> pl.DataFrame:
    if not isinstance(out, pl.DataFrame):
        raise Rejected(f"{fn_name}(data) must return a polars DataFrame, got {type(out).__name__}")
    need = {"gsis_id", "season", "value", "sd"}
    if not need <= set(out.columns):
        raise Rejected(f"the returned frame needs {sorted(need)}; it has {out.columns}")
    stages = [x for x in out.columns if x.startswith("stage_")]
    if len(stages) > MAX_STAGES:
        raise Rejected(f"{len(stages)} stage columns; the limit is {MAX_STAGES}")
    extra = set(out.columns) - need - set(stages)
    if extra:
        raise Rejected(f"unknown columns {sorted(extra)}: only gsis_id, season, value, sd and stage_*")
    out = out.select("gsis_id", c("season").cast(pl.Int32), *[c(x).cast(pl.Float64).fill_nan(None) for x in ("value", "sd", *stages)])
    if out.select(KEYS).is_duplicated().any():
        raise Rejected("two rows for one player and season")
    if out.height and out["season"].max() > through:
        raise Rejected(f"a row for a season after {through}: the try was only handed seasons up to it")
    for x in ("value", "sd", *stages):
        if out[x].is_infinite().any():
            raise Rejected(f"{x} holds infinity")
    if (out["sd"].drop_nulls() < 0).any():
        raise Rejected("sd is negative")
    return out.sort(*KEYS)


def differs(full: pl.DataFrame, part: pl.DataFrame, season: int) -> str | None:
    if full.columns != part.columns:
        return f"the columns differ ({full.columns} against {part.columns})"
    a, b = full.filter(c("season") == season), part.filter(c("season") == season)
    if a.height != b.height or not a.select(KEYS).equals(b.select(KEYS)):
        return f"season {season} has {a.height} rows with later seasons and {b.height} without"
    for x in [x for x in a.columns if x not in KEYS]:
        u, v = a[x].to_numpy().astype(float), b[x].to_numpy().astype(float)
        same = np.isclose(u, v, rtol=1e-6, atol=1e-9, equal_nan=True)
        if not same.all():
            i = int(np.flatnonzero(~same)[0])
            return f"column {x}, season {season}: {int((~same).sum())} values changed (first {v[i]:.5f} became {u[i]:.5f})"
    return None


def walk_forward(path: Path, world: dict, last: int, first: int = paths.FIRST) -> pl.DataFrame:
    """Each season's credit from a run that was handed nothing later. Then the run on everything
    (through `last`) must give the same values for every earlier season: anything that changes
    when later plays are removed is refused."""
    parts, full = [], None
    for s in range(first, last + 1):
        got = tidy(load_try(path).credit(view(world, s)), s)
        parts.append((s, got))
        full = got
    assert full is not None
    for s, got in parts[:-1]:
        why = differs(full, got, s)
        if why:
            raise LookAhead(f"with seasons after {s} removed, {why}. It looked ahead, or isn't deterministic.")
    return pl.concat([got.filter(c("season") == s) for s, got in parts], how="diagonal_relaxed")


def checks(credit: pl.DataFrame, world: dict, seasons: range, floor: int = 100) -> list[str]:
    """Refuses blank, constant or mostly missing credit on receivers with 100+ passing snaps."""
    s = world["snaps"].filter(c("season").is_in(list(seasons)) & c("position").is_in(RECEIVERS))
    rec = s.group_by("gsis_id", "season").agg(n=pl.len()).filter(c("n") >= floor)
    j = rec.join(credit, on=KEYS, how="left")
    out = []
    for x in [x for x in credit.columns if x not in (*KEYS, "sd")]:
        have = j[x].is_not_null()
        if not have.any():
            raise Rejected(f"column {x} is blank on every receiver")
        if 1 - have.mean() > MAX_MISSING:
            raise Rejected(f"column {x} is missing for {1 - have.mean():.0%} of receivers with 100+ passing snaps (limit {MAX_MISSING:.0%})")
        vals, counts = np.unique(j[x].drop_nulls().to_numpy(), return_counts=True)
        if len(vals) < 2 or counts.max() / counts.sum() > MAX_SAME:
            raise Rejected(f"column {x} is constant ({counts.max() / counts.sum():.1%} of receivers hold one value)")
        out.append(f"{x}: {have.mean():.1%} of receiver-seasons with 100+ passing snaps")
    qb = world["targets"].filter(c("season").is_in(list(seasons))).group_by(gsis_id=c("passer_id"), season=c("season")).agg(n=pl.len()).filter(c("n") >= 150)
    out.append(f"passers with 150+ throws that have a value: {qb.join(credit, on=KEYS, how='left')['value'].is_not_null().mean():.1%}")
    return out


# ---------------------------------------------------------------- swapped copies
def volumes(world: dict) -> pl.DataFrame:
    """gsis_id, season, pos, vol: what 'similar' means when credit is swapped."""
    s = world["snaps"].filter(c("position").is_in(RECEIVERS)).group_by("gsis_id", "season", "position").len()
    s = s.sort(["gsis_id", "season", "len", "position"], descending=[False, False, True, False])
    rec = s.group_by("gsis_id", "season", maintain_order=True).agg(pos=c("position").first(), vol=c("len").sum())
    qb = world["targets"].group_by(gsis_id=c("passer_id"), season=c("season")).agg(vol=pl.len()).filter(c("vol") >= 30)
    qb = qb.with_columns(pos=pl.lit("QB")).select("gsis_id", "season", "pos", "vol")
    return pl.concat([rec.filter(~c("gsis_id").is_in(qb["gsis_id"])), qb], how="vertical_relaxed").sort(*KEYS)


def swapped(credit: pl.DataFrame, vol: pl.DataFrame, seed: int, block: int = 8) -> pl.DataFrame:
    """A copy with each player's credit handed to another of the same season and position and
    similar volume (blocks of 8 by volume); all columns move together."""
    rng = np.random.default_rng(seed)
    j = credit.join(vol, on=KEYS, how="left").with_columns(c("pos").fill_null("other"), c("vol").fill_null(0))
    j = j.sort("season", "pos", "vol", "gsis_id")
    rank = j.with_columns(r=pl.int_range(pl.len()).over("season", "pos"), n=pl.len().over("season", "pos"))
    grp = rank.select("season", "pos", b=(c("r") // block).clip(0, (c("n") // block - 1).clip(0)))
    key = grp.with_columns(u=pl.Series(rng.random(j.height)))
    order = key.with_row_index("i").sort("season", "pos", "b", "u")["i"].to_numpy()
    vals = [x for x in credit.columns if x not in KEYS]
    donor = j.select(vals)[order]
    return pl.concat([j.select(KEYS), donor], how="horizontal").sort(*KEYS)


# ---------------------------------------------------------------- fits and intervals
def ridge(Xa: np.ndarray, ya: np.ndarray, wa: np.ndarray, Xb: np.ndarray, lam: float = 1.0):
    """Weighted least squares on standardized columns with a light ridge (lam rows' worth);
    returns the forecasts of Xb and the standardized coefficients."""
    w = wa / wa.mean()
    mu = (w[:, None] * Xa).sum(0) / w.sum()
    sd = np.sqrt((w[:, None] * (Xa - mu) ** 2).sum(0) / w.sum())
    keep = sd > 1e-12
    sd = np.where(keep, sd, 1.0)
    Za, Zb = (Xa - mu) / sd * keep, (Xb - mu) / sd * keep
    ym = (w * ya).sum() / w.sum()
    A = Za.T @ (w[:, None] * Za) + lam * np.eye(Za.shape[1])
    beta = np.linalg.solve(A, Za.T @ (w * (ya - ym)))
    return ym + Zb @ beta, beta


def boot_gain(e0: np.ndarray, e1: np.ndarray, groups: np.ndarray) -> list[float]:
    """[gain %, lower, upper] of 1 - sum(e1)/sum(e0), groups drawn whole, 90%. `e0` and `e1` may
    have a column per target; the gains are then averaged."""
    e0, e1 = np.atleast_2d(e0.T).T, np.atleast_2d(e1.T).T
    u, inv = np.unique(groups, return_inverse=True)
    s0 = np.stack([np.bincount(inv, e0[:, k], len(u)) for k in range(e0.shape[1])], 1)
    s1 = np.stack([np.bincount(inv, e1[:, k], len(u)) for k in range(e1.shape[1])], 1)
    w = np.random.default_rng(SEED).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    bs = 100 * (1 - (w @ s1) / (w @ s0)).mean(1)
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return [float(100 * (1 - s1.sum(0) / s0.sum(0)).mean()), float(lo), float(hi)]


def passes(res: dict, stage: str) -> bool:
    """Search: a gain above zero, 16 or more of 19 copies, the right direction. Gate: the 90%
    interval above zero, all 19 copies, the right direction."""
    g, beaten, right = res["gain"], res["copies_beaten"], res["direction_ok"]
    if stage in ("gate", "thin"):
        return bool(g[1] > 0 and beaten >= res["copies"] and right)
    return bool(g[0] > 0 and beaten >= 16 and right)


# ---------------------------------------------------------------- the shared log
@contextmanager
def locked(path: Path, wait: float = 120.0):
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
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except (OSError, NameError):
                pass
        f.close()


def log_path() -> Path:
    return Path(os.environ.get("LAP3_LOG") or paths.HOME / "tries.jsonl")


def append(record: dict) -> None:
    line = (json.dumps(record, separators=(",", ":")) + "\n").encode()
    with locked(log_path()):
        with open(log_path(), "ab") as f:
            f.write(line)


def read_log() -> list[dict]:
    if not log_path().exists():
        return []
    with locked(log_path()):
        text = log_path().read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def scorer_hash() -> str:
    h = hashlib.sha256()
    for f in ("score.py", "core.py", "change.py", "league.py", "build.py", "old_build.py", "era.py", "paths.py", "pay.py"):
        h.update((paths.HERE / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]
