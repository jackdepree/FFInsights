# ruff: noqa: E501
"""Retro 8 (2026-12-06): calibration since retro 7.

Sources: HUNCHES.md (H163-H182; H171 has no number and is left out; H172-H174 have no verdict in their rows, scored as
the exploration found them, failed, pending the CEO's close; H179-H182 are the VOE build's proposed verdicts, failed,
pending the CEO's close). Claude's ideas: every IDEAS.md row closed 2026-12-01 to 2026-12-06 whose "expected" cell
gives Claude's percentage before the test (the first percentage in it), graduated or held (in part counts) = 1,
killed = 0. Tags (additive or conditional; claim or method) written by the claim's wording, after the results (case
against). Sizes: the sixth look's ten VOE ideas, read by hand against their 80% ranges.
Run from pcf/:  python projects/retro/explore/retro8_calibration.py > projects/retro/explore/retro8_calibration.txt
"""

import re

import numpy as np

# (row, CEO odds, held, kind, shape, Claude's odds on the claim as worded)
H = [
    ("H163 leading teams' calls carry less spread", 0.90, 1, "claim", "additive", 0.92),
    ("H164 safer calls when leading win more", 0.60, 0, "claim", "conditional", 0.30),
    ("H165 a coach's risk habit repeats and travels", 0.80, 0, "claim", "additive", 0.45),
    ("H166 top-down and bottom-up combined beat both", 0.75, 0, "method", "additive", 0.50),
    ("H167 bottom-up unit ratings add to the margin", 0.30, 0, "method", "additive", 0.25),
    ("H168 where the views differ, top-down misses less", 0.40, 1, "claim", "conditional", 0.60),
    ("H169 a weighting scheme beats both", 0.10, 0, "method", "additive", 0.20),
    ("H170 named changes move the named unit", 0.90, 0, "claim", "conditional", 0.70),
    ("H172 run categories give stable features", 0.30, 0, "method", "conditional", 0.20),
    ("H173 categories x the opposing line", 0.30, 0, "method", "conditional", 0.15),
    ("H174 runs toward run specialists fail more", 0.40, 0, "claim", "conditional", 0.25),
    ("H175 bins beyond down give a strong predictor", 0.60, 0, "method", "conditional", 0.20),
    ("H176 adjust the front for the rusher", 0.40, 1, "claim", "additive", 0.45),
    ("H177 binned measures net of the rusher", 0.25, 0, "method", "conditional", 0.10),
    ("H178 smoothed EPA for VOE", 0.40, 0, "method", "additive", 0.35),
    ("H179 targets against a defender show coverage", 0.60, 0, "claim", "additive", 0.40),
    ("H180 each lineman by on-off simulation", 0.40, 0, "method", "additive", 0.25),
    ("H181 the ball's destination is the defense's error", 0.60, 0, "claim", "additive", 0.45),
    ("H182 the run gap credits the lineman there", 0.70, 0, "claim", "conditional", 0.30),
]


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def line(label, rows, pi, yi):
    if not rows:
        return
    p = [r[pi] for r in rows]
    y = [r[yi] for r in rows]
    print(f"  {label:34} n {len(rows):3}  held {sum(y):3} ({100 * np.mean(y):3.0f}%)  average odds {100 * np.mean(p):3.0f}%  Brier {brier(p, y):.3f}")


print("== The CEO's hunches (first number, before the test) ==")
line("all", H, 1, 2)
for k in ["claim", "method"]:
    line(k, [r for r in H if r[3] == k], 1, 2)
for k in ["additive", "conditional"]:
    line(k, [r for r in H if r[4] == k], 1, 2)
line("pending the CEO's close (H172-174, H179-182)", [r for r in H if r[0][:4] in ("H172", "H173", "H174", "H179", "H180", "H181", "H182")], 1, 2)
print("\n== Claude's number on the same claims ==")
line("all", H, 5, 2)
for k in ["additive", "conditional"]:
    line(k, [r for r in H if r[4] == k], 5, 2)
print("  coin flip at 50% on all:            Brier 0.250")

print("\n== Claude's ideas closed 2026-12-01 to 2026-12-06 ==")
rows = []
for x in open("projects/IDEAS.md", encoding="utf-8"):
    m = re.match(r"\| I(\d+)\w? \|", x)
    if not m:
        continue
    f = [c.strip() for c in x.split("|")]
    st, ex, org = f[-2], f[-3], f[2]
    if not re.search(r"2026-12-0[1-6]", st) or not re.search(r"graduat|killed|held|confirmed", st, re.I):
        continue
    pm = re.search(r"(\d{1,2})%", ex)
    if not pm or "Claude" not in ex:
        continue
    verdict = st.split("·", 1)[1] if "·" in st else st
    vm = re.search(r"graduat|held|confirmed|killed|not planned", verdict, re.I)
    if not vm:
        continue
    y = 0 if vm.group(0).lower() in ("killed", "not planned") else 1
    o = "dream" if "dream" in org else ("retro" if re.search(r"`retro", org) else "project")
    rows.append((int(m.group(1)), int(pm.group(1)) / 100, y, o))
line("all", rows, 1, 2)
for o in ["project", "retro", "dream"]:
    line(o, [r for r in rows if r[3] == o], 1, 2)
for lo, hi in [(0, 0.35), (0.35, 0.56), (0.56, 1.01)]:
    line(f"odds {int(100 * lo)}-{int(100 * hi) - 1}%", [r for r in rows if lo <= r[1] < hi], 1, 2)

print("\n== Sizes: the sixth look's VOE ideas against their 80% ranges (by hand) ==")
S = [("I445", 0.85, -3, 5), ("I446", -1.18, -3, 4), ("I447", 2.45, -2, 6), ("I448", -1.39, -1, 4), ("I449", 5.86, -2, 3),
     ("I450", 1.02, -2, 3), ("I451", 0.73, -1, 2), ("I452", 1.92, -3, 3), ("I453", 0.05, -0.5, 2), ("I454", 3.52, -1, 2)]
inside = [lo <= v <= hi for _, v, lo, hi in S]
print(f"  {sum(inside)} of {len(S)} inside ({100 * np.mean(inside):.0f}%); outside: " + ", ".join(f"{n} {v:+.2f} ({lo} to {hi})" for (n, v, lo, hi), ok in zip(S, inside, strict=True) if not ok))
