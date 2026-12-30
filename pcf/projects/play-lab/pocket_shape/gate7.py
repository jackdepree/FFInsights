"""The seven-line gate for 1.4 (RULES_SHAPE7.md): the QB line skips plays in which he left.

``python gate7.py`` runs once.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import shape2 as shape
import shape3
import shape7
import sim3
import sim6
from real import OUT

PLAYS = 1500
TIMES = (1.5, 2.5, 3.5)
LINES = {"depth": (4.5, 8.5), "width": (3.3, 6.0), "dist": (2.5, 5.5), "behind": (0.25, 0.60), "past": (1.5, 3.5), "inner": (2.0, 4.5), "qb home": (0.90, 1.0)}
QB_NEAR = 3.0
LEFT: list = []


def settings() -> list[dict]:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    return [{k: v for k, v in s.items() if k in ("bust", "R", "d", "ps")} for s in kept[::20]][:10]


def qb_home(dr: dict, q: np.ndarray, knobs: dict, on: tuple) -> float:
    """Share of plays not sacked by 4 s with the QB near his set spot then; sacks on."""
    o = sim6.run(4, dr, q, {**knobs, "lr": 1e-6}, on=on, record=True)
    t = np.array([x["t"] for x in o["frames"]])
    i = min(int(np.searchsorted(t, 4.0 - 1e-6)), len(t) - 1)
    qb = o["frames"][i]["q"]
    far = np.hypot(qb[:, 0], qb[:, 1] - sim6.FIXED["qb_set"])
    left = o["t_esc"] <= 4.0
    LEFT.append(float(left.mean()))
    return float((far <= QB_NEAR)[~(o["sack"] & (o["time"] <= 4.0)) & ~left].mean())


def measure(on: tuple) -> dict:
    q = np.array([8.0], np.float32)
    dr = dict(sim3.draws(PLAYS, 3), **shape.draws(PLAYS, 3))
    res = {}
    for knobs in settings():
        o = sim6.run(4, dr, q, {**knobs, "lr": 1e-6, "ps": 0.0}, on=on, record=True)
        res.setdefault("qb home", []).append(qb_home(dr, q, knobs, on))
        f = o["frames"]
        t = np.array([x["t"] for x in f])
        r = np.stack([x["r"] for x in f])
        qb = np.stack([x["q"] for x in f])
        free = np.stack([x["free"] for x in f])
        edge = (o["kind"] == 0) & (np.arange(6) < 4)
        blocked = edge[None] & ~o["loose0"]
        for at in TIMES:
            i = int(np.searchsorted(t, at - 1e-6))
            p = r[i][blocked]
            d = np.linalg.norm(r[i] - qb[i][:, None], axis=-1)[blocked]
            for name, v in (("depth", -p[:, 1]), ("width", np.abs(p[:, 0])), ("dist", d)):
                res.setdefault(f"{name} {at}", []).append(np.median(v))
        upto = t <= 4.0
        behind = (r[upto, ..., 1] <= qb[upto][:, :, None, 1]).any(0)
        res.setdefault("behind", []).append(behind[blocked].mean())
        path = shape.pick_path(dr["u_path"], o["kind"])
        out = blocked & (path == 1) & behind
        d_all = np.linalg.norm(r[upto] - qb[upto][:, :, None], axis=-1)
        d_behind = np.where(r[upto, ..., 1] <= qb[upto][:, :, None, 1], d_all, np.inf).min(0)
        res.setdefault("past", []).append(np.median(d_behind[out]) if out.any() else np.nan)
        deep = np.where(r[upto, ..., 1] <= qb[upto][:, :, None, 1], qb[upto][:, :, None, 1] - r[upto, ..., 1], 0).max(0)
        res.setdefault("deep", []).append(np.median(deep[out]) if out.any() else np.nan)
        held = np.stack([x["latched"] | x["h_latched"] for x in f])[t <= 2.5].any(0)
        res.setdefault("held", []).append(held[blocked & (path == 1)].mean())
        inner = (o["kind"] == 1) & (np.arange(6) < 4)
        inside = inner[None] & ~o["loose0"]
        i = int(np.searchsorted(t, 2.5 - 1e-6))
        res.setdefault("inner", []).append(np.median(-r[i][inside][:, 1]))
        res.setdefault("inner beaten", []).append(free[upto].any(0)[inside].mean())
    return {k: (float(np.median(v)), float(min(v)), float(max(v))) for k, v in res.items()}


def show(label: str, m: dict) -> None:
    cells = " | ".join(
        f"{at}s depth {m[f'depth {at}'][0]:4.1f} width {m[f'width {at}'][0]:3.1f} from QB {m[f'dist {at}'][0]:4.1f}"
        for at in TIMES
    )
    print(f"{label:22} {cells} | behind {100 * m['behind'][0]:3.0f}% | inside man beaten {100 * m['inner beaten'][0]:3.0f}% | outside held {100 * m['held'][0]:3.0f}% | passes {m['past'][0]:.1f} yd behind")


def gate(m: dict) -> None:
    got = dict(inner=m["inner"], depth=m["depth 2.5"], width=m["width 2.5"], dist=m["dist 2.5"], behind=m["behind"], past=m["past"])
    got["qb home"] = m["qb home"]
    ok = 0
    for name, (lo, hi) in LINES.items():
        mid, low, high = got[name]
        inside = lo <= mid <= hi
        ok += inside
        print(f"  {name:6} {mid:5.2f} (settings {low:.2f} to {high:.2f}) must be {lo} to {hi}: {'pass' if inside else 'FAIL'}")
    print("GATE", "PASSES" if ok == len(LINES) else f"FAILS ({ok} of {len(LINES)})")


def main() -> None:
    m = measure(shape7.CHANGES)
    show("1.4", m)
    print(f"  left the pocket by 4 s: {100 * np.median(LEFT):.0f}% of plays")
    print(f"  interior blocked depth 2.5s {m['inner'][0]:.2f} | QB within {QB_NEAR:.0f} yd at 4s {100 * m['qb home'][0]:.0f}%")
    gate(m)
    print(f"  beside 'past' (not a line): depth alone, the farthest behind him, {m['deep'][0]:.2f} yd")


def switches() -> None:
    """Each 1.4 switch off once, same luck: measurements, not gate runs."""
    for off in ("cost", "counter"):
        LEFT.clear()
        m = measure(tuple(c for c in shape7.CHANGES if c != off))
        cells = " | ".join(f"{k} {m[k if k in m else k + ' 2.5'][0]:.2f}" for k in (*LINES, "deep"))
        print(f"without {off}: {cells} | left by 4 s {100 * np.median(LEFT):.0f}%")


if __name__ == "__main__":
    switches() if "switches" in sys.argv else main()
