"""The line check, for gate passes only: does the column's push on our forecast say anything the
closing receiving-yards line doesn't? 2024 and 2025 weeks 1-13 (used by scrimmage 1, so a clue
and not proof).

    python line_check.py <try file> [--by <session>]      a try that passed the gate
    python line_check.py proofs/<file>.py --proof         a made-up column (proofs/ only)

The column's own term in the lasso (coefficient x its distance from the training mean, fit on
seasons before the one being bet) is the "shift" in yards. It is then asked of each line: does the
shift tell which side wins (log loss beside the running over rate, weights from earlier weeks
only), and do his yards minus the line move with it?
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import hashlib
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

import build
import core
from build import VOLUME
from pcf.baselines.crude.model import variant, with_experts
from pcf.validation import backtest

c = pl.col
PRIOR = 200.0  # the opponent's pseudo-lines at 50%
LAM = 50.0  # the ridge penalty on the standardised shift


def shifts(data: dict, values: pl.DataFrame) -> pl.DataFrame:
    """Each line's shift in yards, per column summed, and each column's coefficient sign by fit."""
    P = core.panel(data, values)
    core.checks(data, P)
    cols = P["cols"]
    F = core.filled(P, P["X"])
    feats = P["feats"].with_columns(pl.Series(x, F[:, i]) for i, x in enumerate(cols))
    expert = with_experts(variant("receiving", "next", "lasso"), ("participation",), extra=(VOLUME, *cols))()
    pool = feats.join(data["outcomes"], on=core.KEYS, how="inner")
    lines = data["lines"].select("gsis_id", "game_id", "season", "week", "gw", "team", "close", "y", "over", position="pos")
    lines = lines.join(values, on=core.KEYS, how="left", maintain_order="left")
    out, signs = [], {x: [] for x in cols}
    for season in (2024, paths.LINE_SEASON):
        at = datetime(season, 8, 1, tzinfo=UTC)
        model, _ = backtest.fit_at(expert, pool, at, season)
        lasso = model["lasso"]
        part = lines.filter(c("season") == season)
        shift = np.zeros(part.height)
        for x in cols:
            j = expert.columns.index(x)
            v = part[x].to_numpy().astype(float)
            for p in part["position"].unique().to_list():
                here = (part["position"].to_numpy() == p) & np.isnan(v)
                earlier = feats.filter((c("season") < season) & (c("position") == p))[x]
                v[here] = earlier.median() if earlier.len() else 0.0
            signs[x].append(int(np.sign(lasso["coef"][j])))
            shift += lasso["coef"][j] * (v - lasso["mu"][j]) / lasso["sd"][j]
        out.append(part.with_columns(shift=pl.Series(shift)))
    return pl.concat(out).sort("gw", "game_id", "gsis_id"), signs


def _walk_logit(gw: np.ndarray, over: np.ndarray, s: np.ndarray):
    """(opponent's chance, the chance with the shift), each week fit on earlier weeks only."""
    p0, p = np.full(len(gw), 0.5), np.full(len(gw), 0.5)
    for w in np.unique(gw):
        tr, te = gw < w, gw == w
        p0[te] = (over[tr].sum() + PRIOR * 0.5) / (tr.sum() + PRIOR)
        p[te] = p0[te]
        if tr.sum() < 100 or s[tr].std() < 1e-12:
            continue
        mu, sd = s[tr].mean(), s[tr].std()
        z = np.clip((s - mu) / sd, -4, 4)
        off, b = np.log(p0[tr] / (1 - p0[tr])), 0.0
        for _ in range(20):
            q = 1 / (1 + np.exp(-(off + z[tr] * b)))
            step = (z[tr] @ (over[tr] - q) - LAM * b) / ((z[tr] ** 2 * q * (1 - q)).sum() + LAM)
            b += step
            if abs(step) < 1e-9:
                break
        p[te] = 1 / (1 + np.exp(-(np.log(p0[te] / (1 - p0[te])) + z[te] * b)))
    return p0, p


def _loss(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def line_score(t: pl.DataFrame, direction: dict, signs: dict, copies: int = core.COPIES) -> dict:
    gw, over, s = t["gw"].to_numpy(), t["over"].to_numpy().astype(float), t["shift"].to_numpy()
    games = t["game_id"].to_numpy().astype(str)
    p0, p = _walk_logit(gw, over, s)
    base, new = _loss(p0, over), _loss(p, over)
    res = {"lines": t.height, "gain": core.resample(base - new, base, games), "over_rate": float(100 * over.mean())}
    # yards his result missed the line by, per yard of shift
    miss = (t["y"] - t["close"]).to_numpy().astype(float)
    u, inv = np.unique(games, return_inverse=True)
    x = s - s.mean()
    num, den = np.bincount(inv, x * (miss - miss.mean())), np.bincount(inv, x * x)
    draws = np.random.default_rng(core.SEED).multinomial(len(u), np.full(len(u), 1 / len(u)), size=core.DRAWS)
    boot = (draws @ num) / (draws @ den)
    res["yards_per_yard"] = [float(num.sum() / den.sum()), *[float(q) for q in np.quantile(boot, [0.05, 0.95])]]
    big = np.abs(s) >= np.quantile(np.abs(s), 0.75)
    for name, m in (("all", np.ones(len(s), bool)), ("top quarter of shifts", big)):
        win = ((s > 0) == (over == 1))[m]
        res[name] = [float(100 * win.mean()), int(m.sum())]
    mini = {"feats": t.select("season", "position", "team", "gsis_id", "week", "game_id"), "cols": ["shift"], "X": s[:, None]}
    how = core.level(mini)
    gains = []
    for k in range(copies):
        sk = core.donor_shuffle(mini, core.SEED + 1000 + k, how)[:, 0]
        pk = _walk_logit(gw, over, np.nan_to_num(sk))[1]
        gains.append(float(100 * (1 - _loss(pk, over).sum() / base.sum())))
    res["copies_beaten"] = int(sum(res["gain"][0] > g + 1e-9 for g in gains))
    res["copies"] = copies
    # did the fits behind the shift push the way the try declared?
    res["direction_ok"] = all(set(signs[x]) <= {0, direction[x]} for x in signs) and any(any(v) for v in signs.values())
    return res


def show(res: dict) -> None:
    g, y = res["gain"], res["yards_per_yard"]
    print(f"\n{res['lines']:,} closing receiving-yards lines, 2024 and 2025 weeks 1-13; overs won {res['over_rate']:.1f}%.")
    print(f"Log-loss gain over the running over rate (90%, games drawn whole): {g[0]:+.3f}% ({g[1]:+.3f} to {g[2]:+.3f}); "
          f"copies beaten {res['copies_beaten']} of {res['copies']}")
    print(f"Yards over the line per yard of shift (1 = the line ignores it, 0 = the line has it): {y[0]:+.2f} ({y[1]:+.2f} to {y[2]:+.2f})")
    print(f"Betting the side the shift leans to: {res['all'][0]:.1f}% on {res['all'][1]:,}; "
          f"top quarter of shifts {res['top quarter of shifts'][0]:.1f}% on {res['top quarter of shifts'][1]:,} (break-even 52.4%)")
    if not res["direction_ok"]:
        print("WRONG DIRECTION (or no push) in the fits before 2024 or 2025: read the numbers above as a failure.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("try_file")
    ap.add_argument("--by", default="-")
    ap.add_argument("--proof", action="store_true", help="a made-up column from proofs/")
    a = ap.parse_args(argv)
    path = Path(a.try_file).resolve()
    build.main([])
    sha = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    idea = core.check_file(path)
    if a.proof:
        if path.parent != paths.HERE / "proofs":
            print("REFUSED: --proof takes only a file in scorer/proofs/ (made-up columns).")
            return 2
    elif not any(r["try_sha"] == sha and r["stage"] == "gate" and r.get("pass") for r in core.read_log()):
        print("REFUSED: the line check takes only a try (this exact file) that passed the gate.")
        return 2
    data = core.load_stage("line")
    values, direction, _ = core.run_try(path, data, int(sha, 16))
    table, signs = shifts(data, values)
    res = line_score(table, direction, signs)
    show(res)
    core.append({"at": datetime.now(UTC).isoformat(timespec="seconds"), "stage": "proof-line" if a.proof else "line",
                 "by": a.by, "try": path.stem, "try_sha": sha, "idea": idea, "status": "line", "result": res,
                 "scorer": core.scorer_hash()})  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
