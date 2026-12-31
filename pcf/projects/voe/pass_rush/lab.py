"""RULES.md's lab test (I1986): pocket 1.0, four rushers, 30 settings. Rates only, the truth known.
`python .../lab.py checks <worker> <workers>`, then `... report checks`; `league` the same way.
Needs PYTHONPATH=projects/play-lab/pocket_shape;projects/play-lab/explore;src. The lab's numbers
never enter VOE."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import refit10
import shape12
import sim6
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

HERE = Path(__file__).parent
STORE = core.OUT / "lab"
TEAMS, PLAYS, DICE, SKILL_SEED, PLANT = 32, 500, 41, 42, 2.0
SLOTS = {"edge": [0, 3], "interior": [1, 2]}
CREDITS = ("sack", "press", "plain")
POCKET = json.loads((HERE.parents[1] / "play-lab/pocket_shape/pocket_1.0.json").read_text())
Q = np.array(refit10.target()["throw_q"], np.float32)


def league(setting: int, skill: np.ndarray) -> dict:
    """skill: teams x 4 x 2 (speed, power), fixed for the season. Returns per-play arrays by team."""
    dr = shape12.draws(TEAMS * PLAYS, DICE)
    tr = dr["tr"].copy()
    tr[:, :4] = np.repeat(skill, PLAYS, axis=0).astype(np.float32)
    dr["tr"] = tr
    knobs = dict(zip(POCKET["names"], map(float, POCKET["knobs"][setting]), strict=True))
    o = sim6.run(4, dr, Q, knobs, on=shape12.CHANGES)
    assert list(o["kind"][:4]) == [0, 1, 1, 0]
    slot = np.arange(4)[None]
    sack = (o["sack"][:, None] & (o["sack_by"][:, None] == slot)).reshape(TEAMS, PLAYS, 4)
    first = (o["pressure"][:, None] & (o["first"][:, None] == slot)).reshape(TEAMS, PLAYS, 4)
    press = first | sack
    return dict(sack=sack, press=press, team=o["pressure"].reshape(TEAMS, PLAYS))


def rates(o: dict, plays: slice = slice(None)) -> dict:
    s = o["sack"][:, plays].mean(1)
    p = o["press"][:, plays].mean(1)
    return dict(sack=s, press=p, plain=(s + p) / 2)


def truth(skill: np.ndarray) -> np.ndarray:
    """The lab's own blend of speed and power for each spot."""
    w = np.array([sim6.FIXED["w_edge"], sim6.FIXED["w_in"], sim6.FIXED["w_in"], sim6.FIXED["w_edge"]])
    return w * skill[..., 0] + (1 - w) * skill[..., 1]


def checks(setting: int) -> dict:
    zero = np.zeros((TEAMS, 4, 2))
    base = league(setting, zero)
    out = dict(base_team=float(base["team"].mean()))
    for name, slot in (("edge", 0), ("interior", 1)):
        skill = zero.copy()
        skill[:, slot] = PLANT
        o = league(setting, skill)
        out[f"plant_{name}"] = float(o["team"].mean() - base["team"].mean())
        out[f"share_{name}"] = float(o["press"][..., slot].mean() - base["press"][..., slot].mean())
    odd, even = rates(base, slice(0, None, 2)), rates(base, slice(1, None, 2))
    for k in CREDITS:
        for pos, ix in SLOTS.items():
            out[f"equal_{k}_{pos}"] = float(np.corrcoef(odd[k][:, ix].ravel(), even[k][:, ix].ravel())[0, 1])
    return out


def ranked(setting: int) -> dict:
    out = {}
    for spread in (1.0, 0.5):  # 0.5 is a labelled second reading: men closer together
        skill = np.random.default_rng(SKILL_SEED).standard_normal((TEAMS, 4, 2)) * spread
        o = league(setting, skill)
        r, t = rates(o), truth(skill)
        for k in CREDITS:
            for pos, ix in SLOTS.items():
                out[f"{spread}_{k}_{pos}"] = float(spearmanr(r[k][:, ix].ravel(), t[:, ix].ravel()).statistic)
        out[f"{spread}_press_rate"] = float(o["team"].mean())
    return out


def report(what: str) -> None:
    rows = [json.loads((STORE / f"{what}_{i}.json").read_text()) for i in range(30)]
    get = lambda k: np.array([r[k] for r in rows])  # noqa: E731
    spread = lambda a, d=3: f"middle {np.median(a):+.{d}f} (30 settings {a.min():+.{d}f} to {a.max():+.{d}f})"  # noqa: E731
    if what == "checks":
        print(f"team pressure rate with equal men, median {np.median(get('base_team')):.3f}")
        ok1 = True
        for pos in SLOTS:
            up = get(f"plant_{pos}")
            ok1 &= (up > 0).sum() >= 27
            print(f"check 1, {pos} man +{PLANT:.0f}: team pressure {spread(up)}, rises in {(up > 0).sum()} of 30; his own share {spread(get('share_' + pos))}")
        ok2 = True
        for k in CREDITS:
            for pos in SLOTS:
                a = get(f"equal_{k}_{pos}")
                ok2 &= abs(a.mean()) <= 0.10
                print(f"check 2, equal men, {k} {pos}: odd against even r, mean over settings {a.mean():+.3f} ({a.min():+.2f} to {a.max():+.2f})")
        print(f"check 1 {'PASSED' if ok1 else 'FAILED'}; check 2 {'PASSED' if ok2 else 'FAILED'}")
        return
    for sd in (1.0, 0.5):
        print(f"\nmen's spread {sd} (team pressure rate, median {np.median(get(f'{sd}_press_rate')):.3f})")
        each = {k: (get(f"{sd}_{k}_edge") + get(f"{sd}_{k}_interior")) / 2 for k in CREDITS}
        for k in CREDITS:
            print(f"  {k:5s} rank correlation with truth: {spread(each[k])} | edge {np.median(get(f'{sd}_{k}_edge')):.3f}, interior {np.median(get(f'{sd}_{k}_interior')):.3f}")
        for k in ("press", "plain"):
            d = each[k] - each["sack"]
            print(f"  {k} less sack: {spread(d)}; ahead in {(d > 0).sum()} of 30")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report(sys.argv[2])
    else:
        STORE.mkdir(parents=True, exist_ok=True)
        f = checks if sys.argv[1] == "checks" else ranked
        for i in range(int(sys.argv[2]), 30, int(sys.argv[3])):
            path = STORE / f"{sys.argv[1]}_{i}.json"
            if not path.exists():
                path.write_text(json.dumps(f(i)))
                print(sys.argv[1], i, flush=True)
