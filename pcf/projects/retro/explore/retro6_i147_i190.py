# ruff: noqa: E501
"""Retro 6, step 3 (2026-11-28): the two ideas homed at this retro, I190 and I147. Discovery only.

I190 (dream, retro 5): our odds, recalibrated by our own record. Odds (written 2026-11-26): 45% it beats Claude's
written odds; 40% it beats the CEO's.
  - The map: each author's past bets (retros 3, 4 and 5, from their calibration scripts) in four bands of stated odds
    (under 35%, 35-55%, 55-75%, 75% and up). A band's recalibrated odds are its past hit rate, smoothed toward the band's
    average stated odds with the weight of 5 bets. Retros 1-2 aren't in scripts with the same shape, so they're left out.
  - Applied to retro 6's bets (retro6_calibration.py): Claude's side bets plus his numbers on the CEO's claims; the
    CEO's first numbers. Beats = a lower Brier score; the 90% interval of the difference resamples bets.
I147 (dream, retro 4): seasons won as a vault-risk test. Odds (written 2026-11-25): 35% that the count separates
holders from reversers clearly; 55% for F62's QB red-zone carries (left unscored: F62's per-season gains weren't saved).
  - The vault has never been opened, so the earlier-seasons check (W14) stands in for it: a later look, out of the
    test window. Cells: aging's build, every (kind, position, comparison) with seasons in both windows
    (build/gains_per_season.csv; the test window 2016-2024, the earlier 2010-2015 or 2015).
  - A cell "counted" if its test seasons' mean gain is above 0. Seasons won = the share of its test seasons above 0.
    It "held" if its earlier seasons' mean gain is above 0.
  - Clearly = the area under the curve (seasons won ranking holders above reversers) has a 90% interval, resampling
    cells, above 0.5. Environment's four shipped and near-shipped inputs (RESULTS.md) are listed beside it.
Run from pcf/:  python projects/retro/explore/retro6_i147_i190.py > projects/retro/explore/retro6_i147_i190.txt
"""

import contextlib
import io
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).parent
rng = np.random.default_rng(20261128)


def load(name: str) -> dict:
    ns: dict = {"__name__": "x"}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile((HERE / name).read_text(encoding="utf-8"), name, "exec"), ns)
    return ns


r3, r4, r5, r6 = (load(f"retro{i}_calibration.py") for i in (3, 4, 5, 6))


def pairs(rows):
    out = []
    for r in rows:
        p, y = r[1], r[2]
        if isinstance(p, (int, float)) and isinstance(y, (int, float)) and y in (0, 1) and 0 <= p <= 1:
            out.append((float(p), int(y)))
    return out


claude_past = pairs(r3["claude_main"] + r3["claude_side"] + r4["claude_main"] + r4["claude_side"] + r5["claude_main"] + r5["claude_main_aging"] + r5["claude_side"] + r5.get("claude_side_aging", []))
ceo_past = pairs(r3["ceo"] + r4["ceo"] + r5["ceo_closed"] + r5["ceo_aging"])
claude_new = pairs(r6["side"] + r6["claude_main"])
ceo_new = pairs(r6["ceo"])
BANDS = [(0, 0.35), (0.35, 0.55), (0.55, 0.75), (0.75, 1.01)]


def fit_map(past, w=5.0):
    m = {}
    for lo, hi in BANDS:
        b = [(p, y) for p, y in past if lo <= p < hi]
        avg = np.mean([p for p, _ in b]) if b else (lo + min(hi, 1)) / 2
        m[(lo, hi)] = ((sum(y for _, y in b) + w * avg) / (len(b) + w), len(b), float(avg))
    return m


def apply(m, p):
    for (lo, hi), (q, _, _) in m.items():
        if lo <= p < hi:
            return q
    return p


print("I190: OUR ODDS, RECALIBRATED BY OUR OWN RECORD (fit on retros 3-5, scored on retro 6)")
for who, past, new, odds in (("Claude", claude_past, claude_new, 0.45), ("the CEO", ceo_past, ceo_new, 0.40)):
    m = fit_map(past)
    print(f"\n{who}: {len(past)} past bets, {len(new)} new")
    for (lo, hi), (q, n, avg) in m.items():
        print(f"  band {lo:.0%}-{min(hi, 1):.0%}: {n:3d} past bets at {avg:.0%} stated -> recalibrated {q:.0%}")
    p = np.array([a for a, _ in new])
    y = np.array([b for _, b in new])
    q = np.array([apply(m, a) for a in p])
    bw, br = np.mean((p - y) ** 2), np.mean((q - y) ** 2)
    d = []
    for _ in range(2000):
        i = rng.integers(0, len(y), len(y))
        d.append(np.mean((p[i] - y[i]) ** 2) - np.mean((q[i] - y[i]) ** 2))
    lo_, hi_ = np.percentile(d, [5, 95])
    print(f"  Brier written {bw:.3f}, recalibrated {br:.3f}; written minus recalibrated {bw - br:+.3f} (90% {lo_:+.3f} to {hi_:+.3f})")
    print(f"  the bet ({odds:.0%} it beats the written odds): {'came true' if br < bw else 'failed'}")

print("\n\nI147: SEASONS WON AS A VAULT-RISK TEST (the earlier-seasons check standing in for the vault; aging's cells)")
a = pl.read_csv(HERE.parent.parent / "aging" / "build" / "gains_per_season.csv")
cells = []
for key, g in a.group_by("kind", "pos", "comparison"):
    t = g.filter(pl.col("window") != "earlier")["gain"].to_numpy()
    e = g.filter(pl.col("window") == "earlier")["gain"].to_numpy()
    if len(t) >= 5 and len(e) >= 1:
        cells.append((key, t.mean(), (t > 0).mean(), len(t), e.mean(), len(e)))
print(f"cells with both windows: {len(cells)}; windows seen: {sorted(a['window'].unique().to_list())}")
counted = [c_ for c_ in cells if c_[1] > 0]
held = np.array([c_[4] > 0 for c_ in counted])
won = np.array([c_[2] for c_ in counted])
print(f"counted on the test seasons (mean gain above 0): {len(counted)}; held on the earlier seasons: {held.sum()}; reversed: {(~held).sum()}")


def auc(s, h):
    pos, neg = s[h], s[~h]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(np.mean([(x > z) + 0.5 * (x == z) for x in pos for z in neg]))


A = auc(won, held)
boot = [auc(won[i], held[i]) for i in (rng.integers(0, len(won), len(won)) for _ in range(2000))]
lo_, hi_ = np.nanpercentile(boot, [5, 95])
print(f"seasons won, holders: median {np.median(won[held]):.2f} (n {held.sum()}); reversers: median {np.median(won[~held]) if (~held).any() else float('nan'):.2f} (n {(~held).sum()})")
print(f"AUC {A:.2f} (90% {lo_:.2f} to {hi_:.2f}); the bet (35% it separates clearly): {'came true' if lo_ > 0.5 else 'failed'}")
print("\nthe cells (test mean gain, seasons won, earlier mean gain):")
for (k, mean_t, w_, n_t, mean_e, n_e) in sorted(counted, key=lambda z: -z[2]):
    print(f"  {'/'.join(map(str, k)):45s} test {mean_t:+.4f}  won {w_:.0%} of {n_t}  earlier {mean_e:+.4f} ({n_e} seasons)  {'held' if mean_e > 0 else 'REVERSED'}")
print("\nenvironment beside it (RESULTS.md, the shipped and near-shipped rungs): seasons won of 9, earlier-seasons gain 2008-2015")
for name, w_, e_ in (("dropbacks (shipped)", 6, -0.01), ("pass rate over expected (shipped)", 7, 0.92), ("yards a play (shipped)", 7, 0.31), ("totals linear (not shipped)", 6, 0.23)):
    print(f"  {name:38s} won {w_} of 9; earlier {e_:+.2f}%  {'held' if e_ > 0 else 'REVERSED (to about 0)'}")

# a reading after the run (not pre-registered): the touch kind only, whose earlier window has 6 seasons (the snap
# kind's has one, 2015, so its "reversals" are one season's noise)
tc = [c_ for c_ in counted if c_[0][0] == "touch"]
th = np.array([c_[4] > 0 for c_ in tc])
tw = np.array([c_[2] for c_ in tc])
bt = [auc(tw[i], th[i]) for i in (rng.integers(0, len(tw), len(tw)) for _ in range(2000))]
print(f"\n(reading after the run) touch only, 6 earlier seasons: {len(tc)} counted, {(~th).sum()} reversed; AUC {auc(tw, th):.2f} (90% {np.nanpercentile(bt, 5):.2f} to {np.nanpercentile(bt, 95):.2f})")
