"""RULES_LAB2.md (I2000): the lab rerun, with each man's chance of finishing set from outside by
rescaling his dice. No play lab file is edited; no number here enters VOE.
`sh .../lab2_run.sh checks|arms` from pcf/ (PYTHONPATH as in lab_run.sh)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import refit10
import shape12
import sim6
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

HERE = Path(__file__).parent
STORE = core.OUT / "lab2"
TEAMS, PLAYS, TRUTH_TEAMS, PLANT = 32, 500, 48, 2.0
ARMS = {"equal": 0.0, "modest": 0.5, "large": 1.0}
KINDS = {"edge": [0, 3], "interior": [1, 2]}
CREDITS = ("sack", "press", "plain")
PRICE_P, PRICE_S = 0.235, 1.617 - 0.235  # expected points: a pressure, and a sack on top of it
LIMIT = 0.061
POCKET = json.loads((HERE.parents[1] / "play-lab/pocket_shape/pocket_1.0.json").read_text())
Q = np.array(refit10.target()["throw_q"], np.float32)


def knobs_of(setting: int) -> dict:
    return dict(zip(POCKET["names"], map(float, POCKET["knobs"][setting]), strict=True))


def shifted(p: float, shift: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-(np.log(p / (1 - p)) + shift)))


def play(setting: int, dr: dict, skill: np.ndarray, shift: np.ndarray) -> dict:
    """skill: plays x 4 x (speed, power). shift: plays x 4, added to the logit of finishing."""
    knobs = knobs_of(setting)
    n = len(dr["u_t"])
    d = dict(dr)
    d["tr"] = dr["tr"].copy()
    d["tr"][:, :4] = skill.astype(np.float32)
    loose = sim6._unblocked(4, d, np.full((n, 1), knobs["bust"], np.float32))[:, :4]
    easy = knobs["ps"] / shifted(knobs["ps"], shift)
    first = np.where(loose, knobs["psf"] / shifted(knobs["psf"], shift), easy)
    d["u_sack"] = dr["u_sack"].copy()
    d["u_sack"][:, :4] = (dr["u_sack"][:, :4] * first).astype(np.float32)
    d["u_again"] = dr["u_again"].copy()
    d["u_again"][:, :4] = (dr["u_again"][:, :4] * easy[..., None]).astype(np.float32)
    o = sim6.run(4, d, Q, knobs, on=shape12.CHANGES)
    assert list(o["kind"][:4]) == [0, 1, 1, 0]
    slot = np.arange(4)[None]
    sack = o["sack"][:, None] & (o["sack_by"][:, None] == slot)
    press = (o["pressure"][:, None] & (o["first"][:, None] == slot)) | sack
    return dict(sack=sack, press=press, team_press=o["pressure"] | o["sack"], team_sack=o["sack"].copy())


def men(seed: int, n: int) -> tuple[np.ndarray, np.ndarray]:
    g = np.random.default_rng([seed, 5])
    return g.standard_normal((n, 4, 2)), g.standard_normal((n, 4))


def per_man(o: dict, key: str, plays: slice = slice(None)) -> np.ndarray:
    return o[key].reshape(TEAMS, PLAYS, 4)[:, plays].sum(1).astype(float)


def credits(o: dict, plays: slice = slice(None)) -> dict:
    s, p = per_man(o, "sack", plays), per_man(o, "press", plays)
    return dict(sack=s, press=p, plain=0.5 * p + 0.5 * s * p.sum() / s.sum())


def checks(setting: int) -> dict:
    dr = shape12.draws(TEAMS * PLAYS, 1000 + setting)
    zero = np.zeros((TEAMS * PLAYS, 4, 2))
    flat = np.zeros((TEAMS * PLAYS, 4))
    base = play(setting, dr, zero, flat)
    out = {}
    for kind, slot in (("edge", 0), ("interior", 1)):
        skill = zero.copy()
        skill[:, slot] = PLANT
        out[f"plant_{kind}"] = float(play(setting, dr, skill, flat)["team_press"].mean() - base["team_press"].mean())
    odd, even = credits(base, slice(0, None, 2)), credits(base, slice(1, None, 2))
    for k in CREDITS:
        for kind, ix in KINDS.items():
            out[f"equal_{k}_{kind}"] = float(np.corrcoef(odd[k][:, ix].ravel(), even[k][:, ix].ravel())[0, 1])
    return out


def terms(skill: np.ndarray, z: np.ndarray, finishing: bool) -> np.ndarray:
    """One man's terms, zero for the average man: (..., k)."""
    sp, po = skill[..., 0], skill[..., 1]
    t = [sp, po, sp * sp, po * po, sp * po]
    if finishing:
        t += [z, z * z, z * sp, z * po]
    return np.stack(t, -1)


def truth(setting: int, s: float, skill: np.ndarray, z: np.ndarray) -> dict:
    """The value of the season's men (teams x 4) in this setting and arm, from a run of its own."""
    n = TRUTH_TEAMS * PLAYS
    dr = shape12.draws(n, 2000 + setting)
    new_skill, new_z = men(4000 + setting, n)
    o = play(setting, dr, new_skill, s * new_z)
    t = terms(new_skill, new_z, s > 0)
    X = np.column_stack([np.ones(n), t[:, KINDS["edge"]].sum(1), t[:, KINDS["interior"]].sum(1)])
    y = np.column_stack([o["team_press"], o["team_sack"]]).astype(float)
    k = t.shape[-1]
    mine = terms(skill, z, s > 0)
    out = {}
    for label, rows in (("all", slice(None)), ("a", slice(0, None, 2)), ("b", slice(1, None, 2))):
        coef = np.linalg.lstsq(X[rows], y[rows], rcond=None)[0]
        value = {}
        for i, (kind, ix) in enumerate(KINDS.items()):
            d = mine[:, ix] @ coef[1 + i * k : 1 + (i + 1) * k]  # teams x 2 x (press, sack)
            value[kind] = (PRICE_P * d[..., 0] + PRICE_S * d[..., 1], d[..., 0])
        out[label] = value
    return out


def arms(setting: int) -> dict:
    dr = shape12.draws(TEAMS * PLAYS, 1000 + setting)
    skill, z = men(3000 + setting, TEAMS)
    out = {}
    for arm, s in ARMS.items():
        o = play(setting, dr, np.repeat(skill, PLAYS, 0), np.repeat(s * z, PLAYS, 0))
        v = truth(setting, s, skill, z)
        c, odd, even = credits(o), credits(o, slice(0, None, 2)), credits(o, slice(1, None, 2))
        r = dict(team_press=float(o["team_press"].mean()), sacks_per_press=float(o["sack"].sum() / o["press"].sum()))
        for kind, ix in KINDS.items():
            worth, worth_p = v["all"][kind]  # priced in points; a sack priced as one pressure
            for k in CREDITS:
                r[f"{k}_{kind}"] = float(spearmanr(c[k][:, ix].ravel(), worth.ravel()).statistic)
                r[f"flat_{k}_{kind}"] = float(spearmanr(c[k][:, ix].ravel(), worth_p.ravel()).statistic)
            r[f"truth_halves_{kind}"] = float(np.corrcoef(v["a"][kind][0].ravel(), v["b"][kind][0].ravel())[0, 1])
            x, y = (h["sack"][:, ix].ravel() / np.maximum(h["press"][:, ix].ravel(), 1) for h in (odd, even))
            r[f"finish_repeat_{kind}"] = float(np.corrcoef(x, y)[0, 1])
        out[arm] = r
    return out


def report(what: str) -> None:
    rows = [json.loads((STORE / f"{what}_{i}.json").read_text()) for i in range(30)]
    spread = lambda a, d=3: f"{np.median(a):+.{d}f} (30 settings {a.min():+.{d}f} to {a.max():+.{d}f})"  # noqa: E731
    if what == "checks":
        ok1 = ok2 = True
        for kind in KINDS:
            up = np.array([r[f"plant_{kind}"] for r in rows])
            ok1 &= (up > 0).sum() >= 27
            print(f"check 1, {kind} man +{PLANT:.0f}: team pressure {spread(up)}, rises in {(up > 0).sum()} of 30")
        for k in CREDITS:
            for kind in KINDS:
                a = np.array([r[f"equal_{k}_{kind}"] for r in rows])
                ok2 &= abs(a.mean()) <= LIMIT
                print(f"check 2, equal men, {k} {kind}: odd against even r, mean over settings {a.mean():+.3f} (limit {LIMIT})")
        print(f"check 1 {'PASSED' if ok1 else 'FAILED'}; check 2 {'PASSED' if ok2 else 'FAILED'}")
        return
    for arm in ARMS:
        get = lambda key: np.array([r[arm][key] for r in rows])  # noqa: E731, B023
        print(f"\n{arm} finishing: team pressure {np.median(get('team_press')):.3f}, sacks per pressure {np.median(get('sacks_per_press')):.3f}")
        for label, prefix in (("truth in points", ""), ("labelled: a sack priced as one pressure", "flat_")):
            each = {k: (get(f"{prefix}{k}_edge") + get(f"{prefix}{k}_interior")) / 2 for k in CREDITS}
            print(f"  {label}")
            for k in CREDITS:
                print(f"    {k:5s} rank correlation: {np.median(each[k]):.3f} | edge {np.median(get(f'{prefix}{k}_edge')):.3f}, interior {np.median(get(f'{prefix}{k}_interior')):.3f}")
            for name, d in (("half and half less pressures", each["plain"] - each["press"]), ("half and half less sacks", each["plain"] - each["sack"])):
                print(f"    {name}: {spread(d)}; ahead in {(d > 0).sum()} of 30")
            for kind in KINDS:
                d = get(f"{prefix}plain_{kind}") - get(f"{prefix}press_{kind}")
                print(f"    half and half less pressures, {kind}: {spread(d)}; ahead in {(d > 0).sum()} of 30")
        for kind in KINDS:
            print(f"  {kind}: truth, one half of its run against the other r {np.median(get(f'truth_halves_{kind}')):.3f}; sacks per pressure, odd against even r {np.median(get(f'finish_repeat_{kind}')):+.3f}")


def timing() -> None:
    """The rescaling is exact (the same boost to every man = `ps` raised), and one setting's time.
    No result is printed."""
    n = 2000
    dr = shape12.draws(n, 7)
    skill, _ = men(7, n)
    mine = play(0, dr, skill, np.full((n, 4), 0.7))
    knobs = knobs_of(0)
    raised = dict(knobs, ps=float(shifted(knobs["ps"], 0.7)), psf=float(shifted(knobs["psf"], 0.7)))
    d = dict(dr, tr=dr["tr"].copy())
    d["tr"][:, :4] = skill.astype(np.float32)
    o = sim6.run(4, d, Q, raised, on=shape12.CHANGES)
    print(f"rescaled dice against raised ps: {int((mine['team_sack'] != o['sack']).sum())} of {n} plays differ")
    ranges = [(k, min(r[POCKET["names"].index(k)] for r in POCKET["knobs"]), max(r[POCKET["names"].index(k)] for r in POCKET["knobs"])) for k in ("ps", "psf")]
    print("ranges", ranges)
    for name, f in (("checks", checks), ("arms", arms)):
        t = time.time()
        f(0)
        print(f"one setting of {name}: {time.time() - t:.0f} s")


if __name__ == "__main__":
    if sys.argv[1] == "timing":
        timing()
    elif sys.argv[1] == "report":
        report(sys.argv[2])
    else:
        STORE.mkdir(parents=True, exist_ok=True)
        f = checks if sys.argv[1] == "checks" else arms
        for i in range(int(sys.argv[2]), 30, int(sys.argv[3])):
            path = STORE / f"{sys.argv[1]}_{i}.json"
            if not path.exists():
                path.write_text(json.dumps(f(i)))
                print(sys.argv[1], i, flush=True)
