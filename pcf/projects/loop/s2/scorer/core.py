"""The scorer's parts: the rules a try file must pass, the walk, the look-ahead check, the model that
adds a try's columns to the opponent, the scores, the shuffled copies and the shared log.
score.py is the command; this is the logic.

The opponent: for each line, the stat's over rate from earlier weeks' lines, shrunk toward 50%
(`PRIOR` pseudo-lines at 50%). A try's columns are added on the log-odds scale:
    logit P(over) = logit(opponent) + sum_j beta_j * z_j
z_j = the column standardised on earlier weeks' lines (a missing value is 0, clipped at +-4), beta
fit by ridge-penalised logistic regression (`LAM`) on lines of earlier weeks only, refit every week.
A try's whole chance of over (`p_over`) enters as ONE column: its departure from the opponent in
log-odds. The same fit is run on shuffled copies of the try's information.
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
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
KEYS = ["gsis_id", "game_id", "stat"]
COPIES = 19
SEED = 2026
MAX_EXTRAS = 30
TIMEOUT = 900
CUT_TOL = 1e-6
PRIOR = 200.0  # the opponent's pseudo-lines at 50%
LAM = 300.0  # the ridge penalty on a standardised column (pseudo-lines)
QUARTER = 0.25
BREAK_EVEN = 52.4  # win rate needed at -110
DRAWS = 1000

IMPORTS = {
    "__future__", "collections", "dataclasses", "functools", "itertools", "math", "numpy",
    "polars", "scipy", "sklearn", "statistics",
}  # fmt: skip
NAMES = {
    "open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr",
    "setattr", "delattr", "input", "breakpoint", "__builtins__", "__loader__", "__spec__", "__file__",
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


class LookAhead(Exception):
    """A forecast changed when later data was removed."""


class Refused(Exception):
    """A stage that is closed to this command."""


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
        if isinstance(n, ast.Attribute) and (n.attr in ATTRS or n.attr.startswith(PREFIXES) or n.attr.startswith("__")):
            raise Rejected(f"line {n.lineno}: .{n.attr} isn't allowed (a try reads only what it's given)")
    doc = ast.get_docstring(tree)
    if not doc:
        raise Rejected("start the file with a one-line docstring saying the idea (it goes in the log)")
    return doc.strip().splitlines()[0]


# ---------------------------------------------------------------- the data
def load_stage(stage: str) -> dict:
    if stage == "exam":
        raise Refused("the exam is Opus's alone: it reads 2026 once, after the code is frozen. This scorer never opens 2026.")
    if stage not in paths.STAGES:
        raise Refused(f"unknown stage {stage!r}: search or gate")
    d = paths.HOME / stage
    if not (d / "manifest.json").exists():
        raise FileNotFoundError(f"no frozen files in {d}: run build_data.py")
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    for f, h in man["files"].items():
        if hashlib.sha256((d / f).read_bytes()).hexdigest() != h:
            raise ValueError(f"{d / f} doesn't match its manifest: the frozen file changed")
    lines, history, oc = (pl.read_parquet(d / f"{n}.parquet") for n in ("lines", "history", "outcomes"))
    if max(lines["gw"].max(), history["gw"].max(), oc["gw"].max()) > man["last_gw"] or lines["gw"].max() // 100 >= paths.VAULT_FIRST:
        raise ValueError("the frozen files hold a week past the stage's end (or the vault)")
    return {
        "stage": stage, "dir": d, "scored": man["scored"], "last_gw": man["last_gw"], "lines": lines,
        "history": history, "outcomes": oc,
        "hash": hashlib.sha256(json.dumps(man["files"], sort_keys=True).encode()).hexdigest()[:12],
    }  # fmt: skip


def scorer_hash() -> str:
    h = hashlib.sha256()
    for f in ("score.py", "core.py", "worker.py", "paths.py"):
        h.update((paths.HERE / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


# ---------------------------------------------------------------- the walk and the look-ahead check
def walk(try_path: Path, d: Path, out: Path, last_gw: int) -> pl.DataFrame:
    cmd = [sys.executable, str(paths.HERE / "worker.py"), str(try_path), str(d), str(out), str(last_gw)]
    try:
        p = subprocess.run(cmd, cwd=paths.HERE, capture_output=True, text=True, timeout=TIMEOUT, errors="replace")
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"the try ran over {TIMEOUT} s") from e
    if p.returncode:
        raise RuntimeError("the try failed:\n" + "\n".join(p.stderr.strip().splitlines()[-12:]))
    return pl.read_parquet(out)


def cutoffs(data: dict, seed: int) -> list[int]:
    """Three weeks, picked from the try's hash: one before the scored weeks (if any), two inside them."""
    rng = np.random.default_rng(seed)
    w = sorted(data["lines"]["gw"].unique().to_list())
    lo = [x for x in w if x < data["scored"][0]]
    sc = [x for x in w if data["scored"][0] <= x <= data["scored"][1]]
    out = []
    if lo:
        out.append(int(lo[int(rng.integers(1, len(lo)))]) if len(lo) > 1 else int(lo[0]))
    for i in rng.choice(np.arange(1, len(sc)), size=min(2, len(sc) - 1), replace=False):
        out.append(int(sc[int(i)]))
    return sorted(set(out))


def truncated(data: dict, cut: int, d: Path) -> Path:
    """A copy with week `cut` and everything after removed from the results: that week's lines keep
    what was known before kickoff, no result of it or of a later week remains."""
    d.mkdir(parents=True)
    data["lines"].filter(c("gw") <= cut).write_parquet(d / "lines.parquet")
    data["history"].filter(c("gw") < cut).write_parquet(d / "history.parquet")
    return d


def differs(full: pl.DataFrame, cut: pl.DataFrame) -> str | None:
    f, g = full.sort(KEYS), cut.sort(KEYS)
    if f.height != g.height or not f.select(KEYS).equals(g.select(KEYS)):
        return "the lines forecast changed"
    for x in sorted((set(f.columns) | set(g.columns)) - {*KEYS, "gw"}):
        a, b = (h[x].to_numpy().astype(float) if x in h.columns else np.full(h.height, np.nan) for h in (f, g))
        same = np.isclose(a, b, rtol=CUT_TOL, atol=CUT_TOL, equal_nan=True)
        if not same.all():
            i = int(np.flatnonzero(~same)[0])
            return f"column {x}: {int((~same).sum())} forecasts changed (first: week {f['gw'][i]}, {a[i]:.4f} became {b[i]:.4f})"
    return None


def run_try(try_path: Path, data: dict, seed: int, cuts: list[int] | None = None) -> pl.DataFrame:
    """The full walk, then the look-ahead check at each cutoff. Raises LookAhead."""
    with tempfile.TemporaryDirectory(prefix="loop1_") as tmp:
        tmp = Path(tmp)
        full_dir = tmp / "full"
        full_dir.mkdir()
        for f in ("lines.parquet", "history.parquet"):
            shutil.copyfile(data["dir"] / f, full_dir / f)
        full = walk(try_path, full_dir, tmp / "full.parquet", data["last_gw"])
        shutil.rmtree(full_dir)
        for cut in cutoffs(data, seed) if cuts is None else cuts:
            d = truncated(data, cut, tmp / f"cut{cut}")
            part = walk(try_path, d, tmp / f"cut{cut}.parquet", cut)
            why = differs(full.filter(c("gw") <= cut), part)
            if why:
                raise LookAhead(f"with week {cut} on removed, {why}. It looked ahead, or isn't deterministic (seed every random step).")
            shutil.rmtree(d)
        return full.drop("gw")


# ---------------------------------------------------------------- the scores
def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def _sig(z):
    return 1 / (1 + np.exp(-z))


def opponent(gw: np.ndarray, stat: np.ndarray, over: np.ndarray) -> np.ndarray:
    """Each stat's over rate from lines of earlier weeks, shrunk toward 50% (PRIOR pseudo-lines)."""
    p0 = np.full(len(gw), 0.5)
    for s in np.unique(stat):
        m = stat == s
        for w in np.unique(gw[m]):
            prev = m & (gw < w)
            p0[m & (gw == w)] = (over[prev].sum() + PRIOR * 0.5) / (prev.sum() + PRIOR)
    return p0


def frame(data: dict) -> dict:
    """The lines that can be scored, as arrays sorted by week: results, groups and the opponent."""
    lines = data["lines"].select(*KEYS, "gw", "pos", "close")
    oc = data["outcomes"].select(*KEYS, "void", "push", "over")
    t = lines.join(oc, on=KEYS, how="inner").filter(~c("void") & ~c("push")).sort("gw", "game_id", "gsis_id", "stat")
    t = t.with_columns(
        tier=((c("close").rank("ordinal").over("gw", "pos", "stat") - 1) * 3 // pl.len().over("gw", "pos", "stat")),
    )  # fmt: skip
    gw = t["gw"].to_numpy()
    stat = t["stat"].to_numpy()
    over = t["over"].to_numpy().astype(float)
    p0 = opponent(gw, stat, over)
    g = t.select("gw", "pos", "stat", "tier").with_columns(code=pl.struct("gw", "pos", "stat", "tier").rank("dense"))
    games = t["game_id"].to_numpy()
    _, game_code = np.unique(games, return_inverse=True)
    return {"t": t, "gw": gw, "stat": stat, "over": over, "p0": p0, "group": g["code"].to_numpy(), "game": game_code, "pos": t["pos"].to_numpy()}


def columns_of(out: pl.DataFrame) -> list[str]:
    cols = [x for x in out.columns if x not in KEYS]
    if len(cols) > MAX_EXTRAS:
        raise Rejected(f"{len(cols)} extra columns; the limit is {MAX_EXTRAS}")
    return cols


def information(F: dict, out: pl.DataFrame) -> np.ndarray:
    """The try's columns, aligned to the scorable lines (n x m). `p_over` becomes its departure from
    the opponent in log-odds. A missing value is NaN here (0 after standardising)."""
    cols = columns_of(out)
    j = F["t"].select(KEYS).join(out, on=KEYS, how="left", maintain_order="left")
    X = np.column_stack([j[x].to_numpy().astype(float) for x in cols]) if cols else np.zeros((len(j), 0))
    for i, x in enumerate(cols):
        if x == "p_over":
            X[:, i] = _logit(np.clip(X[:, i], 0.01, 0.99)) - _logit(F["p0"])
    return X


def blank_check(X: np.ndarray, cols: list[str]) -> list[str]:
    """How much of each column is blank. Refuses a column with nothing to compare (one filled value, or none)."""
    out = []
    for i, x in enumerate(cols):
        g = X[~np.isnan(X[:, i]), i]
        if len(g) == 0 or g.max() - g.min() < 1e-12:
            raise Rejected(f"column {x} has {'no values' if len(g) == 0 else 'one value everywhere it is filled'} ({np.isnan(X[:, i]).mean():.0%} blank): nothing to compare. Write 0 where the thing didn't happen.")
        out.append(f"{x}: {np.isnan(X[:, i]).mean():.0%} blank, {(g != 0).sum()} lines not 0")
    return out


def fit_logit(Z: np.ndarray, y: np.ndarray, off: np.ndarray, lam: float = LAM) -> np.ndarray:
    b = np.zeros(Z.shape[1])
    for _ in range(10):
        p = _sig(off + Z @ b)
        g = Z.T @ (y - p) - lam * b
        H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        step = np.linalg.solve(H, g)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return b


def predict(F: dict, X: np.ndarray, first: int, last: int, lam: float = LAM) -> np.ndarray:
    """The try's chance of over on every scorable line of weeks first..last, walking forward: each
    week's weights are fit on the lines of EARLIER weeks only (nothing before `first` is predicted)."""
    gw, y, p0 = F["gw"], F["over"], F["p0"]
    p = p0.copy()
    if X.shape[1] == 0:
        return p
    off = _logit(p0)
    for w in np.unique(gw[(gw >= first) & (gw <= last)]):
        tr, te = gw < w, gw == w
        if tr.sum() < 100:
            continue
        mu = np.nanmean(X[tr], axis=0)
        sd = np.nanstd(X[tr], axis=0)
        sd = np.where(sd > 1e-9, sd, 1.0)
        Z = np.clip(np.nan_to_num((X - mu) / sd, nan=0.0), -4, 4)
        b = fit_logit(Z[tr], y[tr], off[tr], lam)
        p[te] = _sig(off[te] + Z[te] @ b)
    return p


def shuffle_rows(group: np.ndarray, seed: int) -> np.ndarray:
    """A permutation of the rows that keeps each row inside its group (week, position, stat, line size)."""
    rng = np.random.default_rng(seed)
    key = rng.random(len(group))
    order = np.lexsort((key, group))  # rows sorted by group, random within
    idx = np.arange(len(group))
    srt = idx[np.lexsort((idx, group))]  # rows sorted by group, in place
    perm = np.empty(len(group), dtype=int)
    perm[srt] = idx[order]
    return perm


def loglosses(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def resample(num: np.ndarray, den: np.ndarray, code: np.ndarray, level: float = 0.90) -> list[float]:
    """[gain %, lower, upper] of sum(num)/sum(den) (the loss removed over the baseline's loss), resampling whole groups (weeks or games)."""
    u, inv = np.unique(code, return_inverse=True)
    a, b = np.bincount(inv, num), np.bincount(inv, den)
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    boot = 100 * (w @ a) / (w @ b)
    lo, hi = np.quantile(boot, [(1 - level) / 2, 1 - (1 - level) / 2])
    return [float(100 * a.sum() / b.sum()), float(lo), float(hi)]


def top_quarter(v: np.ndarray, gw: np.ndarray) -> np.ndarray:
    """The quarter of each week's lines with the largest value of `v` (how much the chance is liked)."""
    m = np.zeros(len(v), bool)
    for w in np.unique(gw):
        i = np.flatnonzero(gw == w)
        k = max(1, int(round(QUARTER * len(i))))
        m[i[np.argsort(-v[i], kind="stable")[:k]]] = True
    return m


def win_rate(side_over: np.ndarray, y, gw, mask, bet_ok=None) -> list[float]:
    """[win %, lower, upper, bets] betting `side_over` (True = over) on the masked lines; weeks resampled."""
    bet = mask if bet_ok is None else mask & bet_ok
    win = (side_over == (y == 1)).astype(float)
    if bet.sum() == 0:
        return [float("nan")] * 3 + [0]
    u, inv = np.unique(gw[bet], return_inverse=True)
    a, b = np.bincount(inv, win[bet]), np.bincount(inv, np.ones(bet.sum()))
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    boot = 100 * (w @ a) / (w @ b)
    lo, hi = np.quantile(boot, [0.05, 0.95])
    return [float(100 * a.sum() / b.sum()), float(lo), float(hi), int(bet.sum())]


def score(data: dict, out: pl.DataFrame | None, F: dict | None = None, copies: int = COPIES, lam: float = LAM, X: np.ndarray | None = None) -> dict:
    """Scores a try's output (or, for the proofs, the information matrix X itself) on the stage's scored weeks."""
    F = F or frame(data)
    first, last = data["scored"]
    X = information(F, out) if X is None else X
    gw, y, p0 = F["gw"], F["over"], F["p0"]
    sc = (gw >= first) & (gw <= last)
    p = predict(F, X, first, last, lam)
    lb, lt = loglosses(p0, y), loglosses(p, y)
    d, n = (lb - lt)[sc], lb[sc]
    res = {"lines": int(sc.sum()), "weeks": int(np.unique(gw[sc]).size), "gain": resample(d, n, gw[sc]), "gain_games": resample(d, n, F["game"][sc]),
           "max_change": float(np.abs(p - p0).max())}  # fmt: skip
    res["gain_nats_1000"] = float(1000 * d.sum() / sc.sum())
    wk, gm = res["gain"], res["gain_games"]
    res["games_wider"] = bool((gm[2] - gm[1]) > (wk[2] - wk[1]))
    stat = F["stat"]
    res["by_stat"] = {s: resample(d[stat[sc] == s], n[stat[sc] == s], gw[sc][stat[sc] == s]) for s in np.unique(stat)}
    lean = p > 0.5
    res["by_side"] = {name: resample(d[m[sc]], n[m[sc]], gw[sc][m[sc]]) for name, m in (("over", lean), ("under", ~lean)) if (m & sc).sum() > 20}
    # the quarter it likes most: furthest from 50% (what a bettor takes), betting the side it leans to
    lean = p > 0.5
    qs = np.zeros(len(p), bool)
    qs[sc] = top_quarter(np.abs(p - 0.5)[sc], gw[sc])
    pq = lambda m: win_rate(lean[sc], y[sc], gw[sc], m[sc])  # noqa: E731
    lean0 = p0 > 0.5
    q0 = np.zeros(len(p), bool)
    q0[sc] = top_quarter(np.abs(p0 - 0.5)[sc], gw[sc])
    # the quarter where the try moves furthest from the opponent, betting the way it moved: only the try's own information
    lift = np.abs(_logit(p) - _logit(p0))
    ql = np.zeros(len(p), bool)
    ql[sc] = top_quarter(lift[sc], gw[sc])
    res["quarter"] = {"all": pq(qs), "opponent": win_rate(lean0[sc], y[sc], gw[sc], q0[sc]),
                      "by_stat": {s: pq(qs & (stat == s)) for s in np.unique(stat)},
                      "by_side": {"over": pq(qs & lean), "under": pq(qs & ~lean)},
                      "lift": win_rate((p > p0)[sc], y[sc], gw[sc], ql[sc], (p != p0)[sc])}  # fmt: skip
    res["over_rate"] = float(100 * y[sc].mean())
    # shuffled copies: the same walk-forward fit on the try's information moved to other lines of the same week, position, stat and line size
    gains = []
    for k in range(copies):
        perm = shuffle_rows(F["group"], SEED + 1000 + k)
        pk = predict(F, X[perm], first, last, lam)
        gains.append(float(100 * (1 - loglosses(pk, y)[sc].sum() / lb[sc].sum())))
    res["copies"] = copies
    res["copy_gains"] = [round(x, 4) for x in gains]
    res["copies_beaten"] = int(sum(res["gain"][0] > g for g in gains))
    return res


# ---------------------------------------------------------------- the shared log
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
    return Path(os.environ.get("LOOP_LOG") or paths.HOME / "tries.jsonl")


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
