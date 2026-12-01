"""dline-play's shared pieces (decision 0065, calls 24-28). The walk, the gain, the per-season gains, the
shuffle and the range score are line-play's (`pcf.experts.line_play.common`, reused, not copied);
this module adds the report folder, the walk on a frame, and the expert's bar **beside** the
offense's side: only the defense's columns are shuffled among defenses in the same season-week."""

# ruff: noqa: E501

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.line_play.common import (  # noqa: F401 (re-exported for this package)
    COPIES,
    MIN_FIT,
    Z80,
    below,
    clear,
    fmt,
    gain,
    per_season,
    per_season_txt,
    pinball,
    range_sd,
    shuffle_within,
    walk_coefs,
    walk_ols,
)

c = pl.col
PROJECT_DIR = Path(__file__).resolve().parents[4] / "projects" / "dline-play"
GAINS: list[dict] = []


def report_dir() -> Path:
    p = PROJECT_DIR / "build"
    p.mkdir(parents=True, exist_ok=True)
    return p


class Report:
    """Lines printed and kept, written to `projects/dline-play/build/<name>.txt`."""

    def __init__(self, name: str):
        self.name, self.lines = name, []

    def __call__(self, *lines: str) -> None:
        for line in lines or ("",):
            print(line, flush=True)
            self.lines.append(line)

    def save(self) -> Path:
        path = report_dir() / f"{self.name}.txt"
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        return path


def save_verdicts(d: dict) -> None:
    p = report_dir() / "verdicts.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    old.update(d)
    p.write_text(json.dumps(old, indent=1, default=float), encoding="utf-8")


def arr(g: pl.DataFrame, cols) -> np.ndarray:
    return (
        np.column_stack([g[x].cast(pl.Float64).to_numpy() for x in cols])
        if cols
        else np.zeros((g.height, 0))
    )


def walk(g: pl.DataFrame, cols, y: str, w: str, min_rows: int = MIN_FIT) -> np.ndarray:
    return walk_ols(
        arr(g, cols),
        g[y].to_numpy(),
        g[w].cast(pl.Float64).to_numpy(),
        g["season"].to_numpy(),
        min_rows,
        intercept=True,
    )


def _log(target, horizon, label, yy, ww, b, m, ss, gd) -> None:
    for t, v in per_season(yy, ww, b, m, ss).items():
        GAINS.append(
            {
                "target": target,
                "horizon": horizon,
                "comparison": label,
                "season": t,
                "gain": round(v, 6),
            }
        )
    GAINS.append({"target": target, "horizon": horizon, "comparison": label, "season": "pooled", "gain": round(gd["gain"], 6),
                  "lo": round(gd["lo"], 6), "hi": round(gd["hi"], 6)})  # fmt: skip


def write_gains() -> None:
    p = report_dir() / "gains_by_season.csv"
    old = []
    if p.exists():
        with p.open(encoding="utf-8") as f:
            old = list(csv.DictReader(f))
    keys = {(r["target"], r["horizon"], r["comparison"]) for r in GAINS}
    rows = [r for r in old if (r["target"], r["horizon"], r["comparison"]) not in keys] + GAINS
    with p.open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(
            f, fieldnames=["target", "horizon", "comparison", "season", "gain", "lo", "hi"]
        )
        wr.writeheader()
        wr.writerows(rows)
    GAINS.clear()


def compare(out: Report, g: pl.DataFrame, y: str, w: str, base: np.ndarray, model: np.ndarray, label: str,
            target: str, horizon: str, seasons, seed: int = 0) -> dict:  # fmt: skip
    m = np.isin(g["season"].to_numpy(), seasons)
    yy, ww, ss = g[y].to_numpy()[m], g[w].cast(pl.Float64).to_numpy()[m], g["season"].to_numpy()[m]
    gd = gain(yy, ww, base[m], model[m], g["ts_id"].to_numpy()[m], seed=seed)
    ps = per_season(yy, ww, base[m], model[m], ss)
    _log(target, horizon, label, yy, ww, base[m], model[m], ss, gd)
    verdict = "clears" if clear(gd) else ("below" if below(gd) else "tie")
    out(f"- {label}: {fmt(gd)} -> {verdict}", f"    by season: {per_season_txt(ps)}")
    return {**gd, "per_season": ps, "verdict": verdict}


def bar(out: Report, g: pl.DataFrame, keep, test, y: str, w: str, label: str, seasons, target: str, horizon: str,
        n: int = COPIES, group: str = "wk", min_rows: int = MIN_FIT) -> dict:  # fmt: skip
    """The expert's bar: `keep + test` against `keep` (the base, refit through the same walk), and
    against `n` copies where only `test`'s columns are shuffled together within `group`; plus the
    range score against the base's range and the 80% range's coverage."""
    yv, wv, tg = g[y].to_numpy(), g[w].cast(pl.Float64).to_numpy(), g["season"].to_numpy()
    XK, XT = arr(g, keep), arr(g, test)
    fb = walk_ols(XK, yv, wv, tg, min_rows, intercept=True)
    fc = walk_ols(np.column_stack([XK, XT]), yv, wv, tg, min_rows, intercept=True)
    m = np.isin(tg, seasons) & np.isfinite(fc) & np.isfinite(fb) & np.isfinite(yv) & (wv > 0)
    ids = g["ts_id"].to_numpy()
    real = gain(yv[m], wv[m], fb[m], fc[m], ids[m])
    _log(target, horizon, label, yv[m], wv[m], fb[m], fc[m], tg[m], real)
    ps = per_season(yv[m], wv[m], fb[m], fc[m], tg[m])
    null = []
    for k in range(1, n + 1):
        Z = shuffle_within(XT, g[group].to_numpy(), seed=k)
        f = walk_ols(np.column_stack([XK, Z]), yv, wv, tg, min_rows, intercept=True)
        mm = m & np.isfinite(f)
        null.append(
            1 - np.sum(wv[mm] * (yv[mm] - f[mm]) ** 2) / np.sum(wv[mm] * (yv[mm] - fb[mm]) ** 2)
        )
    sd_m, sd_b = range_sd(yv, fc, wv, wv, tg, min_rows), range_sd(yv, fb, wv, wv, tg, min_rows)
    mm = m & np.isfinite(sd_m) & np.isfinite(sd_b)
    rm, rb = pinball(yv[mm], fc[mm], sd_m[mm], wv[mm]), pinball(yv[mm], fb[mm], sd_b[mm], wv[mm])
    cover = float(
        np.mean((yv[mm] >= fc[mm] - Z80 * sd_m[mm]) & (yv[mm] <= fc[mm] + Z80 * sd_m[mm]))
    )
    counts = bool(real["lo"] > 0 and real["gain"] > max(null))
    out(f"- {label}: {fmt(real)}; {n} copies' best {100 * max(null):+.2f}% -> {'counts' if counts else 'does not count'}; "
        f"range score {100 * (1 - rm / rb):+.2f}% better than the base's range; 80% range covers {cover:.1%}",
        f"    by season: {per_season_txt(ps)}")  # fmt: skip
    return {
        **real,
        "copies_max": float(max(null)),
        "counts": counts,
        "range_gain": float(1 - rm / rb),
        "coverage": cover,
        "per_season": ps,
    }
