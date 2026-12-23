"""The scorer's parts: the rules a try must pass, the data it's handed, the look-ahead check, the
opponent's walk with the try's columns beside it, the scores, the shuffled copies and the log.
score.py is the command; this is the logic.

The opponent: the yardstick's `receiving_next` lasso with participation's forecasts and the shipped
volume forecast (F347). A try's columns are added as more lasso inputs, refit each season on
earlier rows only. Both forecasts are of the same rows, on the same folds.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import ast
import hashlib
import importlib.util
import json
import os
import time
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import polars as pl

from build import CLASSES, VOLUME
from pcf.baselines.crude.model import variant, with_experts
from pcf.validation import backtest
from pcf.validation.scores import mean_pinball

c = pl.col
KEYS = ["gsis_id", "game_id"]
COPIES = 19
SEED = 2026
DRAWS = 2000
MAX_COLUMNS = 5
MAX_MISSING = 0.50  # of the scored rows, and of the rows the model fits on
MAX_SAME = 0.995  # one value on this share of the filled rows is a constant
CUT_TOL = 1e-6
MAX_BYTES = 30_000
WORKERS = 4
POSITIONS = ("WR", "TE", "RB")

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


class Rejected(Exception):
    """The try breaks a rule."""


class LookAhead(Exception):
    """A column changed when later data was removed."""


class Refused(Exception):
    """A stage that is closed to this command."""


# ---------------------------------------------------------------- the try file
def check_file(path: Path) -> str:
    """Refuses a try that reads or writes files, imports anything outside the list, or is big
    enough to carry a lookup table. Returns its one-line idea (the docstring's first line)."""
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
    """A fresh module each call, so nothing carries from the full run to a cut one."""
    spec = importlib.util.spec_from_file_location("the_try", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn, direction = getattr(mod, "columns", None), getattr(mod, "DIRECTION", None)
    if not callable(fn):
        raise Rejected("the try has no function columns(data)")
    if not isinstance(direction, dict) or not direction or not set(direction.values()) <= {1, -1}:
        raise Rejected('declare DIRECTION = {"column": 1 or -1}: 1 = more of it means more yards than the opponent says')
    return fn, direction


# ---------------------------------------------------------------- the data
class Data(Mapping):
    """The tables a try may read, each loaded when first asked for, and cut at `cut` (a week,
    season*100+week) if the look-ahead check is running."""

    def __init__(self, folder: Path, cut: int | None, cache: dict, extra: dict | None = None):
        self.folder, self.cut, self.cache, self.extra = folder, cut, cache, extra or {}
        self.used: set[str] = set()

    def __iter__(self):
        return iter([*CLASSES, *self.extra])

    def __len__(self):
        return len(CLASSES) + len(self.extra)

    def __getitem__(self, name: str) -> pl.DataFrame:
        if name not in CLASSES and name not in self.extra:
            raise KeyError(f"no table {name!r}; there are: {', '.join(sorted(CLASSES))}")
        self.used.add(name)
        if name not in self.cache:
            self.cache[name] = self.extra.get(name) if name in self.extra else pl.read_parquet(self.folder / f"{name}.parquet")
        d, kind = self.cache[name], CLASSES.get(name, self.extra and "post")
        if self.cut is None:
            return d.clone()
        if kind == "pre":
            return d.filter(c("gw") <= self.cut)
        if kind == "post":
            return d.filter(c("gw") < self.cut)
        return d.filter(c("season") < self.cut // 100)


def load_stage(stage: str, home: Path | None = None) -> dict:
    if stage == "exam":
        raise Refused("the exam is Opus's alone: 2026, once. This scorer never opens 2026.")
    if stage not in paths.STAGES and stage != "line":
        raise Refused(f"unknown stage {stage!r}: search or gate")
    d = (home or paths.HOME) / stage
    if not (d / "manifest.json").exists():
        raise FileNotFoundError(f"no frozen files in {d}: run build.py")
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    for name, h in man["files"].items():
        if hashlib.sha256((d / f"{name}.parquet").read_bytes()).hexdigest() != h:
            raise ValueError(f"{d / name} doesn't match its manifest: the frozen file changed")
    features = pl.read_parquet(d / "features.parquet")
    outcomes = pl.read_parquet(d / "outcomes.parquet")
    rows = pl.read_parquet(d / "rows.parquet")
    top = paths.STAGES[stage]["last"] if stage != "line" else paths.LINE_SEASON
    limit = paths.LINE_SEASON if stage == "line" else paths.BLOCKED - 1
    if max(rows["season"].max(), features["season"].max()) > min(top, limit):
        raise Refused(f"the {stage} files hold a blocked season")
    out = {
        "stage": stage, "dir": d, "features": features, "outcomes": outcomes, "rows": rows,
        "scored": paths.STAGES[stage]["scored"] if stage in paths.STAGES else (2024, paths.LINE_SEASON),
        "cache": {},
        "hash": hashlib.sha256(json.dumps(man["files"], sort_keys=True).encode()).hexdigest()[:12],
    }  # fmt: skip
    if stage == "line":
        out["lines"] = pl.read_parquet(d / "lines.parquet")
    return out


def scorer_hash() -> str:
    h = hashlib.sha256()
    for f in ("score.py", "core.py", "build.py", "paths.py", "line_check.py"):
        h.update((paths.HERE / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


# ---------------------------------------------------------------- running a try, and looking ahead
def _call(path: Path, data: dict, cut: int | None) -> tuple[pl.DataFrame, dict, set[str]]:
    fn, direction = load_try(path)
    view = Data(data["dir"], cut, data["cache"])
    out = fn(view)
    if not isinstance(out, pl.DataFrame):
        raise Rejected(f"columns(data) must return a polars DataFrame, got {type(out).__name__}")
    if not set(KEYS) <= set(out.columns):
        raise Rejected("the returned frame needs gsis_id and game_id")
    cols = [x for x in out.columns if x not in KEYS]
    if set(cols) != set(direction):
        raise Rejected(f"DIRECTION names {sorted(direction)} but the frame's columns are {sorted(cols)}")
    if len(cols) > MAX_COLUMNS:
        raise Rejected(f"{len(cols)} columns; the limit is {MAX_COLUMNS}")
    if out.select(KEYS).is_duplicated().any():
        raise Rejected("the returned frame has two rows for one player-game")
    rows = view["rows"]
    if out.join(rows.select(KEYS), on=KEYS, how="anti").height:
        raise Rejected("the returned frame has player-games that aren't in data['rows']")
    out = out.select(*KEYS, *[c(x).cast(pl.Float64).fill_nan(None) for x in cols])
    if any(out[x].is_infinite().any() for x in cols):
        raise Rejected("a column holds infinity")
    return rows.select(*KEYS, "gw").join(out, on=KEYS, how="left"), direction, view.used


def cutoffs(data: dict, seed: int) -> list[int]:
    """One week (4 to 12) inside each scored season, picked from the try's hash."""
    rng = np.random.default_rng(seed)
    return [s * 100 + int(rng.integers(4, 13)) for s in data["scored"]]


def differs(full: pl.DataFrame, part: pl.DataFrame) -> str | None:
    if full.height != part.height:
        return f"{full.height - part.height} rows of past weeks appear or vanish"
    j = full.join(part.drop("gw"), on=KEYS, how="left", suffix="_cut")
    for x in [x for x in full.columns if x not in (*KEYS, "gw")]:
        a, b = j[x].to_numpy().astype(float), j[f"{x}_cut"].to_numpy().astype(float)
        same = np.isclose(a, b, rtol=CUT_TOL, atol=CUT_TOL, equal_nan=True)
        if not same.all():
            i = int(np.flatnonzero(~same)[0])
            return f"column {x}: {int((~same).sum())} values changed (first: week {j['gw'][i]}, {a[i]:.4f} became {b[i]:.4f})"
    return None


def run_try(path: Path, data: dict, seed: int) -> tuple[pl.DataFrame, dict, list[str]]:
    """The try on the stage's data, then again with each cutoff's later data removed. Raises
    LookAhead if any value at or before a cutoff changes."""
    full, direction, used = _call(path, data, None)
    for cut in cutoffs(data, seed):
        part, _, _ = _call(path, data, cut)
        why = differs(full.filter(c("gw") <= cut), part.filter(c("gw") <= cut))
        if why:
            raise LookAhead(f"with week {cut % 100} of {cut // 100} on removed, {why}. It looked ahead, or isn't deterministic.")
    return full.drop("gw"), direction, sorted(used)


# ---------------------------------------------------------------- the columns
def panel(data: dict, values: pl.DataFrame) -> dict:
    """The opponent's rows with the try's raw columns beside them, in one fixed order."""
    cols = [x for x in values.columns if x not in KEYS]
    clash = set(cols) & set(data["features"].columns)
    if clash:
        raise Rejected(f"columns {sorted(clash)} are already the opponent's: rename them")
    feats = data["features"].sort("step", "game_id", "gsis_id")
    j = feats.select(*KEYS).join(values, on=KEYS, how="left", maintain_order="left")
    X = np.column_stack([j[x].to_numpy().astype(float) for x in cols])
    return {"feats": feats, "cols": cols, "X": X}


def checks(data: dict, P: dict) -> list[str]:
    """Refuses a blank, constant, mostly missing or week-constant column; returns what each covers."""
    f, out = P["feats"], []
    season = f["season"].to_numpy()
    scored = np.isin(season, data["scored"])
    wk = f["step"].to_numpy()
    played = None
    p = data["dir"] / "played.parquet"
    if p.exists():
        keys = pl.read_parquet(p).with_columns(_p=pl.lit(True))
        played = f.select(*KEYS).join(keys, on=KEYS, how="left", maintain_order="left")["_p"].fill_null(False).to_numpy()
    for i, x in enumerate(P["cols"]):
        v = P["X"][:, i]
        have = ~np.isnan(v)
        if not have[scored].any():
            raise Rejected(f"column {x} is blank on every scored row")
        for name, m in (("scored rows", scored), ("rows the model fits on", np.ones(len(v), bool))):
            miss = 1 - have[m].mean()
            if miss > MAX_MISSING:
                raise Rejected(f"column {x} is missing on {miss:.0%} of the {name} (limit {MAX_MISSING:.0%}). Write 0 where the thing didn't happen.")
        vals, counts = np.unique(v[scored & have], return_counts=True)
        if len(vals) < 2 or counts.max() / counts.sum() > MAX_SAME:
            raise Rejected(f"column {x} is constant ({counts.max() / counts.sum():.1%} of filled scored rows hold one value)")
        d = pl.DataFrame({"w": wk[scored & have], "v": v[scored & have]})
        spread = d.group_by("w").agg(k=c("v").n_unique(), n=pl.len()).filter(c("n") > 1)
        if (spread["k"] == 1).mean() > 0.95:
            raise Rejected(f"column {x} is the same for every player in a week: shuffled copies couldn't erase it")
        line = f"{x}: filled on {have[scored].mean():.1%} of scored rows, not 0 on {(v[scored & have] != 0).mean():.1%} of those"
        if played is not None:
            line += f"; filled when he played {have[scored & played].mean():.1%}, when he didn't {have[scored & ~played].mean() if (scored & ~played).any() else float('nan'):.1%}"
        out.append(line)
    return out


def filled(P: dict, X: np.ndarray) -> np.ndarray:
    """A missing value takes its position's median over earlier seasons (the first season: its own)."""
    season = P["feats"]["season"].to_numpy()
    pos = P["feats"]["position"].to_numpy().astype(str)
    out = X.copy()
    for s in np.unique(season):
        for p in np.unique(pos):
            here = (season == s) & (pos == p)
            for i in range(X.shape[1]):
                gap = here & np.isnan(X[:, i])
                if not gap.any():
                    continue
                pool = X[(pos == p) & (season < s), i]
                pool = pool[~np.isnan(pool)]
                if not len(pool):
                    pool = X[here & ~np.isnan(X[:, i]), i]
                out[gap, i] = np.median(pool) if len(pool) else 0.0
    return out


# ---------------------------------------------------------------- the shuffled copies
def level(P: dict) -> str:
    """'team' when teammates in a game share the value (every column), else 'player'."""
    f = P["feats"]
    for i in range(len(P["cols"])):
        d = pl.DataFrame({"g": f["game_id"], "t": f["team"], "v": P["X"][:, i]}).filter(c("v").is_not_nan())
        g = d.group_by("g", "t").agg(k=c("v").n_unique(), n=pl.len()).filter(c("n") > 1)
        if g.height == 0 or (g["k"] == 1).mean() < 0.95:
            return "player"
    return "team"


def donor_shuffle(P: dict, seed: int, how: str) -> np.ndarray:
    """A copy that keeps each column's shape in time and loses whose it is. Within each season
    (and position, for player-level columns) every player, or team, is handed another's series:
    each of his rows takes the donor's value at the nearest week. So a trait that stays with a
    player stays with one player, and a team's value stays shared by its receivers."""
    rng = np.random.default_rng(seed)
    f = P["feats"]
    unit = ["team"] if how == "team" else ["gsis_id"]
    block = ["season"] if how == "team" else ["season", "position"]
    base = f.select("season", "position", "team", "gsis_id", "week").with_row_index("row")
    series = base.with_columns(pl.Series(f"x{i}", P["X"][:, i]) for i in range(len(P["cols"])))
    series = series.unique([*block, *unit, "week"], keep="first", maintain_order=True)
    units = base.select(*block, *unit).unique(maintain_order=True)
    order = units.with_columns(r=pl.Series(rng.random(units.height))).sort(*block, "r")
    donor = order.select(*block, *unit).with_columns(donor=c(unit[0]))
    home = units.sort(*block, *unit)
    donor = donor.with_columns(pl.Series(unit[0], home[unit[0]].to_numpy()))
    left = base.join(donor, on=[*block, *unit], how="left").sort("week")
    right = series.select(*block, "week", donor=c(unit[0]), *[f"x{i}" for i in range(len(P["cols"]))]).sort("week")
    got = left.join_asof(right, on="week", by=[*block, "donor"], strategy="nearest", check_sortedness=False).sort("row")
    return np.column_stack([got[f"x{i}"].to_numpy().astype(float) for i in range(len(P["cols"]))])


# ---------------------------------------------------------------- the walk
def walk(data: dict, P: dict, X: np.ndarray | None, y: np.ndarray | None = None, seasons=None) -> dict:
    """The opponent's forecasts of the scored seasons (with `X`'s columns added), one fit a season
    on earlier rows, and each fit's coefficient on the added columns (target units per 1 SD).
    `y` replaces the outcomes (the proofs' planted effects)."""
    feats = P["feats"]
    cols = []
    if X is not None:
        cols = P["cols"]
        F = filled(P, X)
        feats = feats.with_columns(pl.Series(x, F[:, i]) for i, x in enumerate(cols))
    expert = with_experts(variant("receiving", "next", "lasso"), ("participation",), extra=(VOLUME, *cols))()
    oc = data["outcomes"]
    if y is not None:
        oc = P["feats"].select(*KEYS).with_columns(pl.Series("y", y)).join(oc.select(*KEYS, "known_at"), on=KEYS)
    pool = feats.join(oc, on=KEYS, how="inner")
    out, coefs = [], {}
    for s in seasons or data["scored"]:
        rows = feats.filter(c("season") == s)
        model, _ = backtest.fit_at(expert, pool, rows["as_of"].min(), int(s))
        pred = expert.predict(model, rows)
        out.append(pred.select(*KEYS, "mean", "q10", "q50", "q90"))
        if cols:
            k = [expert.columns.index(x) for x in cols]
            coefs[int(s)] = {x: float(model["lasso"]["coef"][j]) for x, j in zip(cols, k, strict=True)}
    return {"pred": pl.concat(out), "coef": coefs}


def rows_scored(data: dict, P: dict, pred: pl.DataFrame, y: np.ndarray | None = None) -> pl.DataFrame:
    """Each scored row's range score (mean pinball at q10, q50, q90) and miss, with its groups."""
    info = P["feats"].select(*KEYS, "season", "position")
    if y is None:
        truth = data["outcomes"].select(*KEYS, "y")
    else:
        truth = P["feats"].select(*KEYS).with_columns(pl.Series("y", y))
    d = pred.join(truth, on=KEYS, how="inner").join(info, on=KEYS, how="left")
    d = d.with_columns(rs=mean_pinball(), miss=(c("q50") - c("y")).abs())
    return d.sort("game_id", "gsis_id")


def resample(num: np.ndarray, den: np.ndarray, games: np.ndarray) -> list[float]:
    """[gain %, lower, upper] of sum(num)/sum(den), games drawn whole, 90%."""
    u, inv = np.unique(games, return_inverse=True)
    a, b = np.bincount(inv, num), np.bincount(inv, den)
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    boot = 100 * (w @ a) / (w @ b)
    lo, hi = np.quantile(boot, [0.05, 0.95])
    return [float(100 * a.sum() / b.sum()), float(lo), float(hi)]


def _gain(base: pl.DataFrame, new: pl.DataFrame) -> float:
    return float(100 * (1 - new["rs"].sum() / base["rs"].sum()))


def evaluate(data: dict, P: dict, direction: dict, copies: int = COPIES, y: np.ndarray | None = None,
             base: pl.DataFrame | None = None, how: str | None = None) -> dict:  # fmt: skip
    """The whole score of a panel's columns. `base` reuses the opponent's scored rows."""
    if base is None:
        base = rows_scored(data, P, walk(data, P, None, y)["pred"], y)
    run = walk(data, P, P["X"], y)
    new = rows_scored(data, P, run["pred"], y)
    if not new.select(KEYS).equals(base.select(KEYS)):
        raise RuntimeError("the two forecasts aren't on the same rows")
    d = (base["rs"] - new["rs"]).to_numpy()
    n = base["rs"].to_numpy()
    games = base["game_id"].to_numpy().astype(str)
    season, pos = base["season"].to_numpy(), base["position"].to_numpy().astype(str)
    res = {
        "rows": base.height, "games": int(len(np.unique(games))), "gain": resample(d, n, games),
        "miss_base": float(base["miss"].mean()), "miss_new": float(new["miss"].mean()),
        "by_season": {int(s): resample(d[season == s], n[season == s], games[season == s]) for s in np.unique(season)},
        "by_position": {p: resample(d[pos == p], n[pos == p], games[pos == p]) for p in POSITIONS if (pos == p).any()},
        "max_change": float(np.abs(new["mean"].to_numpy() - base["mean"].to_numpy()).max()),
    }  # fmt: skip
    # which way each column pushes: its coefficient, and the forecast's change between high and low values
    weight = {int(s): float((season == s).sum()) for s in np.unique(season)}
    move = new.select(*KEYS, m=c("mean") - base["mean"])
    xs = P["feats"].select(*KEYS).with_columns(pl.Series(x, P["X"][:, i]) for i, x in enumerate(P["cols"]))
    move = move.join(xs, on=KEYS, how="left")
    res["sign"] = {}
    for x in P["cols"]:
        per = {s: run["coef"][s][x] for s in run["coef"]}
        avg = sum(per[s] * weight[s] for s in per) / sum(weight.values())
        v = move.filter(c(x).is_not_null() & c(x).is_not_nan())
        lo, hi = v[x].quantile(0.2), v[x].quantile(0.8)
        top, bottom = v.filter(c(x) >= hi)["m"].mean(), v.filter(c(x) <= lo)["m"].mean()
        res["sign"][x] = {
            "per_sd": float(avg), "by_season": per, "top_minus_bottom": float((top or 0) - (bottom or 0)),
            "pushes": int(np.sign(avg)) if abs(avg) > 1e-9 else 0, "declared": int(direction[x]),
        }  # fmt: skip
    signs = res["sign"].values()
    res["direction_ok"] = all(s["pushes"] in (0, s["declared"]) for s in signs) and any(s["pushes"] for s in signs)
    if copies:
        res["shuffle"] = how or level(P)

        def one(k: int) -> float:
            Xk = donor_shuffle(P, SEED + 1000 + k, res["shuffle"])
            return _gain(base, rows_scored(data, P, walk(data, P, Xk, y)["pred"], y))

        with ThreadPoolExecutor(WORKERS) as pool:
            gains = list(pool.map(one, range(copies)))
        res["copies"] = copies
        res["copy_gains"] = [round(g, 4) for g in gains]
        res["copies_beaten"] = int(sum(res["gain"][0] > g + 1e-9 for g in gains))
    return res


def passes(res: dict, stage: str) -> bool:
    """The card's bars. Search: a gain above zero, more than 15 of 19 copies beaten, the declared
    direction. Gate: the same with all 19 beaten."""
    need = res["copies"] if stage == "gate" else 16
    return bool(res["gain"][0] > 0 and res["copies_beaten"] >= need and res["direction_ok"])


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
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except (OSError, NameError):
                pass
        f.close()


def log_path() -> Path:
    return Path(os.environ.get("LAP2_LOG") or paths.HOME / "tries.jsonl")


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

