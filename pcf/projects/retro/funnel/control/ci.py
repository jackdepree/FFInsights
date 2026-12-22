"""98% intervals that resample weeks AND players, for a frozen try on stage haiku or sonnet.

Uses the scorer's own functions to get each played row's squared error with and without the try,
then a two-way bootstrap: every week and every player gets a Poisson(1) weight, a row's weight is
the product, and the gain is 1 - weighted error(try) / weighted error(shipped). 1000 draws.
    python control/ci.py control/final_1_carries_slack.py --stage sonnet
"""
import argparse
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402,F401
import core  # noqa: E402
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

c = pl.col


def rows(path, stage):
    assert stage in ("haiku", "sonnet")
    data = core.load_stage(stage)
    sha = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    out = core.run_try(path, data, int(sha, 16))
    mode, use = core.columns_of(out)
    parts = []
    for t in core.fold_tables(data, out):
        s = int(t["s"][0])
        d = core.designs(t, s, mode, use)
        test = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        cols = {}
        for y in core.TARGETS:
            a, b = core.predict_try(t, s, mode, d, y), d[y]["base"]
            cols[f"a_{y}"], cols[f"b_{y}"], cols[y] = a[test], b[test], t[y].to_numpy().astype(float)[test]
        parts.append(t.filter(pl.Series(test)).select("gsis_id", "season", "gw", "pos").with_columns(**{k: pl.Series(v) for k, v in cols.items()}))
    return pl.concat(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("try_file")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--draws", type=int, default=1000)
    a = ap.parse_args()
    j = rows(Path(a.try_file).resolve(), a.stage)
    ea = {"targets": ((j["a_targets"] - j["targets"]) ** 2).to_numpy(), "carries": ((j["a_carries"] - j["carries"]) ** 2).to_numpy()}
    eb = {"targets": ((j["b_targets"] - j["targets"]) ** 2).to_numpy(), "carries": ((j["b_carries"] - j["carries"]) ** 2).to_numpy()}
    o = (j["targets"] + j["carries"]).to_numpy()
    ea["both"] = ((j["a_targets"] + j["a_carries"]).to_numpy() - o) ** 2
    eb["both"] = ((j["b_targets"] + j["b_carries"]).to_numpy() - o) ** 2
    gw, pid = j["gw"].to_numpy(), j["gsis_id"].to_numpy()
    _, gi = np.unique(gw, return_inverse=True)
    _, pi = np.unique(pid, return_inverse=True)
    rng = np.random.default_rng(2026)
    W = rng.poisson(1.0, (a.draws, gi.max() + 1))[:, gi]
    P = rng.poisson(1.0, (a.draws, pi.max() + 1))[:, pi]
    w = (W * P).astype(float)
    season, pos = j["season"].to_numpy(), j["pos"].to_numpy()
    cells = {"all": np.ones(j.height, bool)}
    for s in np.unique(season):
        cells[str(s)] = season == s
    for p in ("RB", "WR", "TE"):
        cells[p] = pos == p
    for s in np.unique(season):
        for p in ("RB", "WR", "TE"):
            cells[f"{s} {p}"] = (season == s) & (pos == p)
    print(f"{Path(a.try_file).name} on {a.stage}: gain %, 98% interval resampling weeks and players ({a.draws} draws)")
    print(f"{'':10} {'targets':>26} {'carries':>26} {'both':>26}")
    for name, m in cells.items():
        line = f"{name:10}"
        for y in ("targets", "carries", "both"):
            if eb[y][m].sum() <= 0 or np.allclose(ea[y][m], eb[y][m]):
                line += f" {'0.00 (0.00 to 0.00)':>26}"
                continue
            g = 100 * (1 - ea[y][m].sum() / eb[y][m].sum())
            wm = w[:, m]
            d = 100 * (1 - (wm * ea[y][m]).sum(1) / (wm * eb[y][m]).sum(1))
            lo, hi = np.percentile(d, [1, 99])
            line += f" {g:+8.2f} ({lo:+6.2f} to {hi:+6.2f})"
        print(line)


if __name__ == "__main__":
    main()
