# ruff: noqa: E501, E402
"""known-truths' AKM look: I861's obvious-input check (2026-12-15). The same walk-forward forecast with (a) the two-way model, (b) the player-only ridge,
(c) no model at all: every player counts 1, so the net is arrivals' snap share minus departures'."""
import sys
import types
from pathlib import Path

p = Path(__file__).with_name("akm.py")
src = p.read_text(encoding="utf-8")
head = src.split('out(f"\\n== I854')[0]
sec = src[src.index('team_plays = D.group_by'):src.index('out("  point-in-time note')]
sys.path.insert(0, str(p.parent))
for mode in ("two-way", "player-only", "snaps only"):
    mod = types.ModuleType("akm"); mod.__file__ = str(p)
    exec(compile(head, str(p), "exec"), mod.__dict__)
    mod.RF = {"alpha": 10000}
    s = sec.replace("Xw, mw = build(W)", f"Xw, mw = build(W, team={mode == 'two-way'})")
    if mode == "snaps only":
        s = s.replace('eff = lambda p: Rw[side].get(p, 0.0) * (1 if side == "off" else -1)', "eff = lambda p: 1.0")
    s = s.replace("out(f\"  fit through {s}  {tick()}\")", "pass")
    mod.out(f"\n== {mode}")
    exec(compile(s, str(p), "exec"), mod.__dict__)
