# ruff: noqa: E501
"""Retro 6 (2026-11-28): calibration of the CEO's and Claude's odds since retro 5, from HUNCHES.md, IDEAS.md,
environment's exploration, build (build/ODDS.md, RESULTS.md) and spot-check, aging's build (BRIEF.md's frame,
RESULTS.md) and spot-check, night batch N1 (retro/batches/N1.md), retro 5's group A, and qb-talent's exploration
(five looks, on the unmerged branch `pcf/qb-talent`: its EXPLORATION.md odds tables).

As at retros 3-5: "held in part" counts as 1; a "held by its rule" result counts as 1 for the bet as written; bets
the tests never answered are left out (aging's vault bets and I188's 50%, environment's vault bets and "the shipped
totals rung beats all 19 copies" (the close shipped), H128's in-sample side (not reported), qb-talent's open I196-I199).
N1's word odds read as the charter says: low 60%, medium 75%, high 90%.
Sizes (W15, new this round): a middle and an 80% range, scored by whether the result landed in the range.
Run from pcf/:  python projects/retro/explore/retro6_calibration.py > projects/retro/explore/retro6_calibration.txt
"""

import numpy as np

# The CEO's first number, written before the test: (row, odds, held, kind)
ceo = [
    ("H123 conditions add up, 3+ of them (environment)", 0.80, 1, "claim"),
    ("H124 roles under rain and wind", 0.70, 0, "claim"),
    ("H125 pace moves with the weather", 0.70, 0, "claim"),
    ("H126 home field is conditional", 0.30, 0, "claim"),
    ("H127 where the largest effects are", 0.60, 0, "claim"),
    ("H128 roles and schemes as a weather matchup", 0.30, 0, "claim"),
    ("H129 high impact, no predictive power (qb-talent; held with the CEO's controls)", 0.70, 1, "claim"),
    ("H130 the conditional model (qb-talent)", 0.45, 0, "method"),
]
ceo_retest = [  # the CEO's odds for the fourth look's re-test, scored apart (a second number on the same hunches)
    ("H129 with the controls", 0.25, 1),
    ("H130 with the controls", 0.25, 0),
]
ceo_after = [("H136 separate runs and passes (given after the fifth look's tie; still open, the build re-tests)", 0.60, None)]
# Claude's number on the CEO's claim as worded (W6)
claude_main = [
    ("H123", 0.95, 1, "claim"), ("H124", 0.10, 0, "claim"), ("H125", 0.15, 0, "claim"), ("H126", 0.20, 0, "claim"),
    ("H127", 0.85, 0, "claim"), ("H128", 0.15, 0, "claim"), ("H129", 0.85, 1, "claim"), ("H130", 0.35, 0, "method"),
]
# Claude's side bets, ideas and build odds: (row, odds, came true, source)
side = [
    # environment's exploration
    ("H123 side a, 3+ beside the obvious inputs", 0.35, 1, "env-explore"),
    ("H123 side b, beyond the close out of sample", 0.15, 0, "env-explore"),
    ("H127 exactly the CEO's four", 0.20, 0, "env-explore"),
    ("H127 3+ of the four", 0.55, 0, "env-explore"),
    ("H126 side, the cold mix by a point in sample", 0.30, 1, "env-explore"),
    ("H126 side, out of sample", 0.10, 0, "env-explore"),
    ("H124 any one kind", 0.35, 0, "env-explore"),
    ("The spread of outcomes, 3%+", 0.50, 0, "env-explore"),
    ("Method 3, team slopes repeat", 0.30, 0, "env-explore"),
    ("Method 3, slopes forecast", 0.10, 0, "env-explore"),
    ("Method 3, QB slopes repeat", 0.20, 0, "env-explore"),
    ("Forecast wind r 0.8+", 0.75, 1, "env-explore"),
    ("Forecast wind miss 3 mph or less", 0.60, 1, "env-explore"),
    # environment's build (build/ODDS.md)
    ("Totals beside the close, clear", 0.45, 0, "env-build"),
    ("Wind bands tie the straight line", 0.70, 1, "env-build"),
    ("Trees tie or lose", 0.85, 1, "env-build"),
    ("H128 clear (Claude's build copy)", 0.15, 0, "env-build"),
    ("I195 the cold mix out of sample", 0.20, 0, "env-build"),
    ("The total's 80% range covers 75-85%", 0.75, 1, "env-build"),
    ("Points beside implied points, the tax clear", 0.35, 0, "env-build"),
    ("A conditions-dependent width beats a constant one", 0.25, 0, "env-build"),
    ("The earlier-seasons check, totals above 0", 0.55, 1, "env-build"),
    ("The forecast's error added keeps the gain above 0", 0.70, 1, "env-build"),
    ("I194 against ESPN's closes, same sign and half the size", 0.60, 1, "env-build"),
    ("I56 in its build form", 0.30, 0, "env-build"),
    ("I210 the leftover larger beside the opener", 0.55, 1, "env-build"),
    ("I210 the total falls from open to close on model unders", 0.45, 1, "env-build"),
    ("I194 clear (the ideas table)", 0.40, 0, "env-build"),
    # environment's spot-check
    ("Spot 1 the forecast seasons above 52.4%", 0.45, 1, "env-spot"),
    ("Spot 2 the forecast's miss added, above 55%", 0.50, 1, "env-spot"),
    ("Spot 3 the close alone above 52.4%", 0.65, 1, "env-spot"),
    ("Spot 4 the weather drives the bets", 0.70, 1, "env-spot"),
    ("Spot 5 no bunching", 0.60, 1, "env-spot"),
    ("Spot 6 leave one out", 0.70, 1, "env-spot"),
    ("Spot 7 the real price", 0.55, 1, "env-spot"),
    ("Spot 8 ESPN BET's close within 1 bet", 0.75, 1, "env-spot"),
    ("Spot 9 thresholds rise without a reversal", 0.50, 0, "env-spot"),
    # aging's build
    ("I157 wear in efficiency at 29+", 0.30, 0, "aging-build"),
    ("I158 stars keep their jobs (pass 1)", 0.45, 1, "aging-build"),
    ("I158 the gap closes (pass 2)", 0.35, 0, "aging-build"),
    ("I188 about a minute a claim", 0.70, 1, "aging-build"),
    # aging's spot-check
    ("Spot A the denominator is more than half", 0.65, 1, "aging-spot"),
    ("Spot B the median is more than a fifth", 0.15, 0, "aging-spot"),
    ("Spot C the chain is more than half", 0.20, 0, "aging-spot"),
    ("The fix: bias within 5% at 8+ of 11", 0.70, 0, "aging-spot"),
    # night batch N1 (word odds: low 60, medium 75, high 90)
    ("I11 the bye miss fades (low)", 0.60, 0, "N1"),
    ("I15 margin-adjusted share ties (high)", 0.90, 1, "N1"),
    ("I16 tendencies repeat, no gain (medium)", 0.75, 1, "N1"),
    ("I138 recalibrated active passes on Questionable rows", 0.70, 1, "N1"),
    ("I51 a probable starting QB holds (medium)", 0.75, 1, "N1"),
    ("I191 usage momentum counts on a board", 0.30, 1, "N1"),
    # retro 5's group A (run 2026-11-27)
    ("I187 coverage under 75% on 2+ kinds", 0.60, 0, "retro5-A"),
    ("I187 widening pays", 0.35, 0, "retro5-A"),
    ("I192 travel beside Elo", 0.30, 0, "retro5-A"),
    ("I193 a lead back carries his split", 0.35, 0, "retro5-A"),
    # qb-talent's exploration (branch pcf/qb-talent): first look
    ("H129 pays (the cleaned rate)", 0.40, 0, "qb-explore"),
    ("H129 side: not-interception-worthy interceptions", 0.60, 0, "qb-explore"),
    ("H129 side: YAC over expected", 0.60, 0, "qb-explore"),
    ("H130 for movers above 0", 0.45, 0, "qb-explore"),
    ("The one-step ridge beats the baseline", 0.30, 0, "qb-explore"),
    ("The screened score beats the baseline", 0.45, 0, "qb-explore"),
    ("Sacks and depth both his and matter", 0.75, 0, "qb-explore"),
    ("YAC over expected matters but not his", 0.55, 1, "qb-explore"),
    ("D of 2+ wins", 0.70, 0, "qb-explore"),
    ("The choice and throw split", 0.40, 0, "qb-explore"),
    ("The abilities repeat better than EPA", 0.55, 1, "qb-explore"),
    ("They beat method 1's score", 0.25, 0, "qb-explore"),
    # fourth look
    ("H129 meets its rule with the controls (Claude)", 0.20, 1, "qb-explore"),
    ("H130 beats the baseline with the controls (Claude)", 0.30, 0, "qb-explore"),
    # fifth look
    ("a pooling, next season", 0.55, 0, "qb-fifth"),
    ("b the split, next season", 0.30, 0, "qb-fifth"),
    ("c caps, next season", 0.40, 0, "qb-fifth"),
    ("d the rating, next season", 0.30, 0, "qb-fifth"),
    ("The game baseline beats the league average", 0.95, 1, "qb-fifth"),
    ("a, next game", 0.40, 1, "qb-fifth"),
    ("b, next game", 0.25, 0, "qb-fifth"),
    ("c, next game", 0.40, 0, "qb-fifth"),
    ("d with the opponent, next game", 0.55, 1, "qb-fifth"),
    ("d without the opponent, next game", 0.35, 1, "qb-fifth"),
    ("Movers keep half of designed runs a game", 0.60, 0, "qb-fifth"),
    ("His pulled run rate beats the league average", 0.45, 0, "qb-fifth"),
    ("Separate beats together (I225)", 0.30, 0, "qb-fifth"),
]
# Sizes (W15): (row, in the 80% range?, source)
sizes = [
    ("env-x H123 size", 1, "env-explore"), ("env-x side b size", 0, "env-explore"), ("env-x H126 size", 1, "env-explore"),
    ("env-x H124 size", 0, "env-explore"), ("env-x spread size", 1, "env-explore"), ("env-x method 3 size", 1, "env-explore"),
    ("env-x forecast wind r", 1, "env-explore"), ("env-x forecast miss", 1, "env-explore"),
    ("env totals +0.7 (0 to 1.4): +0.50", 1, "env-build"), ("env forecast 80% (40-110): 68%", 1, "env-build"),
    ("env dropbacks +1.0 (0.3-2): +0.88", 1, "env-build"), ("env runs +0.8 (0.2-1.5): -0.61", 0, "env-build"),
    ("env PROE +1.5 (0.5-2.5): +3.97", 0, "env-build"), ("env yards a play +1.0 (0.3-2): +2.30", 0, "env-build"),
    ("env all games a fifth of bad weather", 0, "env-build"), ("env wind bet 55% (48-61): 60.2%", 1, "env-build"),
    ("env H128 +0.1 (-0.2 to 0.4): -0.40", 0, "env-build"), ("env I195 +0.1 (-0.2 to 0.4): +0.01", 1, "env-build"),
    ("env yardstick +0.2 (0 to 0.5): +2.16", 0, "env-build"), ("env points +0.3 (-0.1 to 0.8): +0.27", 1, "env-build"),
    ("env width +0.2 (-0.1 to 0.5): -0.08", 1, "env-build"), ("env earlier +0.3 (-0.4 to 1.0): +0.23", 1, "env-build"),
    ("env forecast error 75% (50-95): 78%", 1, "env-build"), ("env I56 +1% (-0.5 to 3): +0.03", 1, "env-build"),
    ("env I210 -0.35 (-0.6 to -0.1): -0.27", 1, "env-build"), ("env I210 CLV 55% (40-70): 73% of 11", 0, "env-build"),
    ("env spot 1", 1, "env-spot"), ("env spot 2", 1, "env-spot"), ("env spot 3", 1, "env-spot"), ("env spot 7", 0, "env-spot"),
    ("aging usage +3 (1-5): +1.7 to +6.8 at 12 of 15", 1, "aging-build"), ("aging age +0.8 (0-1.5), clear at 2-4: clear at 5", 0, "aging-build"),
    ("aging mileage +1.5 (0.5-2.5), RB and WR: TE only", 0, "aging-build"), ("aging stars +3 (1-5): ties", 0, "aging-build"),
    ("aging still playing +3 (1-5): +12.7 to +17.4", 0, "aging-build"), ("aging seasons left +5 (2-10): +12 to +33", 0, "aging-build"),
    ("aging snaps left ranges 75-85%", 1, "aging-build"), ("aging downstream +0.3 (0-1): a tie", 1, "aging-build"),
    ("aging I157 0.3-1%: below", 0, "aging-build"), ("aging spot fix +5 (1-12): 3 of 11 positions", 0, "aging-spot"),
    ("N1 I138 1.5%: 4.0%", 0, "N1"), ("N1 I51: just above", 0, "N1"), ("N1 I191 0.1-0.4: 0.28", 1, "N1"),
    ("qb H129 pays +2 (0-5): -2.6", 0, "qb-explore"), ("qb H130 +1 (0-3): +2.0", 1, "qb-explore"),
    ("qb ridge +1 (-2 to 4): +2.6", 1, "qb-explore"), ("qb screened +3 (0-7): -15.4", 0, "qb-explore"),
    ("qb abilities beat m1 +1 (-2 to 3): -2.7", 0, "qb-explore"), ("qb H129 pay with controls 0 (-2 to 2): -2.0", 1, "qb-explore"),
    ("qb H130 controls +1 (-1 to 3): +3.8", 0, "qb-explore"),
    ("qb5 a +3 (1-6): +0.2", 0, "qb-fifth"), ("qb5 b +1 (-1 to 3): -4.9", 0, "qb-fifth"), ("qb5 c +1.5 (0-4): +0.2", 1, "qb-fifth"),
    ("qb5 d +1 (-2 to 4): +3.3", 1, "qb-fifth"), ("qb5 reliability 0.09 (0.06-0.12): 0.22", 0, "qb-fifth"),
    ("qb5 game base +4 (2-7): +4.6", 1, "qb-fifth"), ("qb5 a game +0.3 (-0.2 to 1): +0.7", 1, "qb-fifth"),
    ("qb5 b game +0.1 (-0.3 to 0.5): -0.7", 0, "qb-fifth"), ("qb5 c game +0.5 (0-1.5): +0.0", 1, "qb-fifth"),
    ("qb5 d with +1 (0.2-2): +2.7", 0, "qb-fifth"), ("qb5 d without +0.3 (-0.5 to 1): +0.8", 1, "qb-fifth"),
    ("qb5 run real 35% (15-55): 16%", 1, "qb-fifth"), ("qb5 carries r 0.75 (0.6-0.85): 0.93", 0, "qb-fifth"),
    ("qb5 run rate +4 (-2 to 10): +0.3", 1, "qb-fifth"), ("qb5 separate +0.5 (-0.5 to 2): -0.3", 1, "qb-fifth"),
]


def brier(rows, p=1, y=2):
    return float(np.mean([(r[p] - r[y]) ** 2 for r in rows])) if rows else float("nan")


print("THE CEO'S FIRST NUMBERS (8 hunches with a verdict)")
for kind in ("claim", "method", None):
    rr = [r for r in ceo if kind is None or r[3] == kind]
    print(f"  {kind or 'all':7s} bets {len(rr)}, held {sum(r[2] for r in rr)}, average odds {np.mean([r[1] for r in rr]):.0%}, Brier {brier(rr):.3f}")
print(f"  the re-test numbers (H129, H130 with the controls): Brier {brier(ceo_retest):.3f}; held {sum(r[2] for r in ceo_retest)} of 2 at 25%")
print("  given after the result, scored apart when settled:", ceo_after[0][0])
for band, lo, hi in (("under 50%", 0, 0.5), ("50-70%", 0.5, 0.71), ("75% and up", 0.71, 1.01)):
    rr = [r for r in ceo if lo <= r[1] < hi]
    print(f"  CEO odds {band:10s} {len(rr)} bets, held {sum(r[2] for r in rr)}")

print("\nCLAUDE ON THE CEO'S CLAIMS AS WORDED (W6)")
print(f"  bets {len(claude_main)}, held {sum(r[2] for r in claude_main)}, average odds {np.mean([r[1] for r in claude_main]):.0%}, Brier {brier(claude_main):.3f}")
closer = [("CEO" if (a[1] - a[2]) ** 2 < (b[1] - b[2]) ** 2 else "Claude" if (a[1] - a[2]) ** 2 > (b[1] - b[2]) ** 2 else "level") for a, b in zip(ceo, claude_main, strict=True)]
print(f"  head to head on the same 8: CEO closer {closer.count('CEO')}, Claude {closer.count('Claude')}, level {closer.count('level')}")
for a, b, w in zip(ceo, claude_main, closer, strict=True):
    print(f"    {a[0][:60]:60s} CEO {a[1]:.0%}  Claude {b[1]:.0%}  {'held' if a[2] else 'failed'}  -> {w}")

print("\nCLAUDE'S SIDE BETS, IDEAS AND BUILD ODDS")
print(f"  bets {len(side)}, came true {sum(r[2] for r in side)} ({np.mean([r[2] for r in side]):.0%}), average odds {np.mean([r[1] for r in side]):.0%}, Brier {brier(side):.3f}")
print("  by band:")
for lo, hi in ((0, 0.35), (0.35, 0.55), (0.55, 0.75), (0.75, 1.01)):
    rr = [r for r in side if lo <= r[1] < hi]
    print(f"    {lo:.0%} to {hi if hi < 1 else 1:.0%}: {len(rr):3d} bets, came true {np.mean([r[2] for r in rr]):.0%}, average odds {np.mean([r[1] for r in rr]):.0%}")
print("  by source:")
for src in dict.fromkeys(r[3] for r in side):
    rr = [r for r in side if r[3] == src]
    print(f"    {src:12s} {len(rr):3d} bets, came true {sum(r[2] for r in rr):2d}, average odds {np.mean([r[1] for r in rr]):.0%}, Brier {brier(rr):.3f}")
conf_fail = [r for r in side if r[1] >= 0.7 and r[2] == 0]
print(f"  confident (70%+) and failed: {len(conf_fail)}: " + "; ".join(f"{r[0]} ({r[1]:.0%})" for r in conf_fail))
low_true = [r for r in side if r[1] <= 0.35 and r[2] == 1]
print(f"  low (35% or under) and came true: {len(low_true)}: " + "; ".join(f"{r[0]} ({r[1]:.0%})" for r in low_true))

print("\nSIZES (W15: a middle and an 80% range; nominal coverage 80%)")
print(f"  {len(sizes)} sizes, in the range {sum(s[1] for s in sizes)} ({np.mean([s[1] for s in sizes]):.0%})")
for src in dict.fromkeys(s[2] for s in sizes):
    ss = [s for s in sizes if s[2] == src]
    print(f"    {src:12s} {sum(s[1] for s in ss):2d} of {len(ss):2d}")
