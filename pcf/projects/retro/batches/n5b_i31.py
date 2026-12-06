# ruff: noqa: E501
"""Night batch N5b, I31: series success rate as a drive-level trait, beside EPA.

Team-efficiency's walk. For each board the forecast is y = a + b x the shipped forecast (`mean`,
which already holds the EPA rating, the opponents and home) refit on earlier seasons (2016 on;
first scored season 2017, test 2017-2024), against the same plus the team's series-success rating
(`off_ssr`; `def_ssr` on defense boards; both on pace's boards), as the exploration's map does.
Boards: offense and defense EPA over the next 3 games and the rest of the season
(team-efficiency `*_ridge`), and pace's runs and dropbacks (`_full`), the nearest saved boards to
drives and plays per drive (none for drives themselves). The ratings are the `ridge` run's
published ones at the game's moment (point-in-time). 19 copies of the ssr columns shuffled within
each week, refit through the same walk. Gains per season: n5b_i31_seasons.csv.

Odds (IDEAS.md, Claude 2026-11-15): medium: holds, small; about 1% on drives and plays per drive.
Pass rule, written before the run (N5b.md): counts on a board when the gain's 90% interval is
above 0 (weeks resampled) and it beats all 19 copies; graduates if it counts on any board and is
positive in 5 of 8 seasons (flagged small if one or two seasons carry it); killed otherwise.
The 2025 vault is never read (every history is cut at game_id < 2025).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n5b_i31.py | Out-File -Encoding utf8 projects/retro/batches/n5b_i31.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
SSR = ["off_ssr", "def_ssr"]
BOARDS = {  # name: (project, variant, ssr columns, run id or None for the newest)
    "off EPA next 3": ("team-efficiency", "off_next3_ridge", ["off_ssr"]),
    "def EPA next 3": ("team-efficiency", "def_next3_ridge", ["def_ssr"]),
    "off EPA rest": ("team-efficiency", "off_rest_ridge", ["off_ssr"]),
    "def EPA rest": ("team-efficiency", "def_rest_ridge", ["def_ssr"]),
    "pace runs": ("pace", "runs_full", SSR),
    "pace dropbacks": ("pace", "dropbacks_full", SSR),
}


def latest_run(project: str, variant: str) -> str:
    """The newest run whose history stops before 2025 (the pins N4 used where they exist)."""
    if (project, variant) in N.RUNS:
        return N.RUNS[(project, variant)]
    folder = N.get_config().zone("outputs") / project / variant
    runs = sorted((p for p in folder.iterdir() if (p / "history.parquet").exists()), key=lambda p: p.stat().st_mtime)
    return runs[-1].name[:8]


def walk(d: pl.DataFrame, xs: list[str], first: int = 2017) -> np.ndarray:
    pred = np.full(d.height, np.nan)
    s = d["season"].to_numpy()
    x = np.column_stack([np.ones(d.height)] + [d[v].to_numpy().astype(float) for v in xs])
    y = d["y"].to_numpy().astype(float)
    ok = np.isfinite(x).all(1) & np.isfinite(y)
    for T in range(first, 2025):
        tr, te = ok & (s < T), (s == T) & np.isfinite(x).all(1)
        if tr.sum() < 50:
            continue
        pred[te] = x[te] @ np.linalg.lstsq(x[tr], y[tr], rcond=None)[0]
    return pred


def shuffled(d: pl.DataFrame, cols: list[str], seed: int) -> pl.DataFrame:
    """The columns shuffled together within each (season, week), rows kept in place."""
    rng = np.random.default_rng(seed)
    key = (d["season"] * 100 + d["week"]).to_numpy()
    perm = np.arange(d.height)
    for k in np.unique(key):
        idx = np.flatnonzero(key == k)
        perm[idx] = rng.permutation(idx)
    return d.with_columns(*[pl.Series(k, d[k].to_numpy()[perm]) for k in cols])


def score(d: pl.DataFrame, base: np.ndarray, new: np.ndarray):
    ok = np.isfinite(base) & np.isfinite(new)
    y = d["y"].to_numpy()
    e = N.gain((y - new)[ok] ** 2, (y - base)[ok] ** 2, N.wkey(d.filter(pl.Series(ok))))
    return e, ok


def main() -> None:
    gw = N.gateway()
    pub = N.history("team-efficiency", "off_next3_ridge", gw).select("game_id", "team", "off_ssr", "def_ssr")
    rows = []
    for name, (proj, var, cols) in BOARDS.items():
        N.RUNS.setdefault((proj, var), latest_run(proj, var))
        h = N.history(proj, var, gw)
        h = h.drop([k for k in SSR if k in h.columns]).join(pub, on=["game_id", "team"], how="left").drop_nulls(cols)
        base = walk(h, ["mean"])
        new = walk(h, ["mean", *cols])
        g, ok = score(h, base, new)
        per = {}
        yy = h["y"].to_numpy()
        for s in range(2017, 2025):
            m = ok & (h["season"].to_numpy() == s)
            per[s] = float(1 - np.sum((yy[m] - new[m]) ** 2) / np.sum((yy[m] - base[m]) ** 2))
        copies = []
        for k in range(1, 20):
            hs = shuffled(h, cols, 1000 + k)
            gc, _ = score(hs, base, walk(hs, ["mean", *cols]))
            copies.append(gc[0])
        cmax = max(copies)
        counts = g[1] > 0 and g[0] > cmax
        pos = sum(v > 0 for v in per.values())
        print(f"{name}: rows {int(ok.sum()):,}: gain {N.pct(g[0])} (90% {N.pct(g[1])} to {N.pct(g[2])}); copies' max {N.pct(cmax)}; counts {'yes' if counts else 'no'}; positive seasons {pos}/8; [{N.seasons_txt(per)}]", flush=True)
        for s, v in per.items():
            rows.append({"board": name, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2], "copies_max_pct": 100 * cmax, "counts": counts})
    pl.DataFrame(rows).write_csv(HERE / "n5b_i31_seasons.csv")


if __name__ == "__main__":
    main()
