# ruff: noqa: E501
"""Retro 7 (2026-12-01): calibration of the CEO's and Claude's odds since retro 6.

Sources: HUNCHES.md (H135, H137-H162; H158-H162 from the unmerged branch `pcf/game-script`), qb-talent's build
(build/ODDS.md, RESULTS.md, its spot-check), line-play's and dline-play's builds (build/ODDS.md against RESULTS.md's
"Claude's bets, scored"), player-opportunity's build (RESULTS.md's bets and backlog), night batches N2, N12, N4 (with
the CEO's asks) and N7 (with the coordinator re-run), all in retro/batches/.

As at retros 3-6: "held in part" counts as 1; a bet the tests never answered is left out (H141, still open; H157,
closed untested; H136, given after a result, is scored apart; H147's coach-difference side, too few coach changes;
I246's 65%, void as run; I258 and the vault bets, not run; N7's "head coach changed, DC kept" 45%, 10 pairs).
qb-talent's 36 build bets: RESULTS.md lists the five that went against the lean and the three at 50%; every other
went with its lean, so it is coded from the odds' side. Sizes: in the 80% range or not, as each report placed it.
New this round: every CEO claim is tagged additive or conditional (P2) before scoring, by its wording, and every
size is tagged "new" (a new column of information) or "method" (a re-read of the same data) for P17 and W19.
Run from pcf/:  python projects/retro/explore/retro7_calibration.py > projects/retro/explore/retro7_calibration.txt
"""

import numpy as np

# The CEO's first number, written before the test: (row, odds, held, kind, shape)
# kind: claim or method (the row's own label, or a claim about how to measure); shape: additive or conditional
ceo = [
    ("H135 starters play more off a bye because they rested", 0.75, 0, "claim", "conditional"),
    ("H137 plus-minus finds the line's weakest link", 0.30, 0, "method", "conditional"),
    ("H138 lines together longer are better", 0.70, 1, "claim", "additive"),
    ("H139 the link is within a line, not between lines", 0.30, 0, "claim", "conditional"),
    ("H140 the QB's pressure-to-sack against the line's pressure: two features", 0.40, 1, "method", "additive"),
    ("H142 designed opportunities repeat, undesigned are noise", 0.60, 1, "claim", "additive"),
    ("H143 ability confounds undesigned opportunity", 0.70, 0, "claim", "conditional"),
    ("H144 opportunity chances, like participation's snaps", 0.30, 0, "method", "additive"),
    ("H145 team first, then the player's share", 0.70, 1, "method", "additive"),
    ("H146 the closest role takes a missing starter's snaps", 0.40, 1, "claim", "conditional"),
    ("H147 schemes design the spread, not random opportunity", 0.70, 0, "claim", "conditional"),
    ("H148 the backcast", 0.25, 1, "method", "additive"),
    ("H149 a front's pressure is its top two rushers", 0.70, 1, "claim", "additive"),
    ("H150 run defense is the weakest link", 0.60, 0, "claim", "conditional"),
    ("H151 non-blitz pressure is more consistent than blitz", 0.70, 0, "claim", "conditional"),
    ("H152 interactions on blitzes", 0.30, 0, "claim", "conditional"),
    ("H153 sacks depend on the offense as much as the defense", 0.40, 1, "claim", "additive"),
    ("H154 sacks per pressure don't repeat past 0.20", 0.40, 0, "claim", "conditional"),
    ("H155 fast pressures are the line's blown assignments", 0.30, 0, "method", "conditional"),
    ("H156 pressure binned by time to throw", 0.60, 1, "method", "additive"),
    ("H158 the replayed (earned) margin forecasts better", 0.75, 0, "claim", "additive"),
    ("H159 the quarters share the day", 0.60, 1, "claim", "additive"),
    ("H160 momentum after a swing", 0.65, 0, "claim", "conditional"),
    ("H161 halftime adjustments repeat with the coach", 0.60, 0, "claim", "conditional"),
    ("H162 coaches give up value on their calls (real)", 0.70, 1, "claim", "additive"),
]
ceo_second = [("H162 ... and we can measure it", 0.35, 1)]  # a second number on the same hunch, scored apart
ceo_after = [("H136 separate runs and passes (given after the fifth look's tie)", 0.60, 0)]
# Claude's number on the CEO's claim as worded (W6), in the same order
claude_main_odds = [0.40, 0.25, 0.80, 0.35, 0.50, 0.65, 0.60, 0.45, 0.60, 0.35, 0.35, 0.20, 0.60, 0.25, 0.80, 0.15, 0.75, 0.75, 0.20, 0.35, 0.65, 0.70, 0.25, 0.20, 0.55]
claude_main = [(r[0][:4], p, r[2], r[3], r[4]) for r, p in zip(ceo, claude_main_odds, strict=True)]

# Claude's side bets, ideas and build odds: (row, odds, came true, source)
side = [
    # the explorations' side bets, from the hunch rows
    ("H135 I220's correction pays off a bye", 0.35, 0, "explorations"),
    ("H137 backups' plus-minus below starters'", 0.55, 1, "explorations"),
    ("H137 most backups (70%+) below zero", 0.25, 0, "explorations"),
    ("H137 the weakest value adds beside the average", 0.25, 0, "explorations"),
    ("H138 continuity adds beyond the same five's quality", 0.35, 0, "explorations"),
    ("H140 two parts beat the plain sack rate on sacks", 0.45, 0, "explorations"),
    ("H140 two parts beat the plain rate on passing yards", 0.25, 1, "explorations"),
    ("H142 undesigned counted for less beats plain targets", 0.45, 1, "explorations"),
    ("H143 efficiency adds to undesigned targets", 0.35, 0, "explorations"),
    ("H144 summed variance is better calibrated", 0.50, 0, "explorations"),
    ("H145 the game's total first beats direct", 0.30, 0, "explorations"),
    ("H146 stand-in's undesigned follows efficiency", 0.45, 0, "explorations"),
    ("H147 designed spread repeats season to season", 0.60, 1, "explorations"),
    ("H149 gravity: the second rusher worse without the star", 0.45, 1, "explorations"),
    ("H151 more consistent on equal samples", 0.50, 0, "explorations"),
    ("H156 binned more consistent alone", 0.45, 1, "explorations"),
    ("H158 the earned margin adds beside Elo", 0.45, 0, "explorations"),
    ("H158 ... beside the closing spread", 0.20, 0, "explorations"),
    ("H162 measurable (80%+ agreement)", 0.50, 1, "explorations"),
    # qb-talent's build (ODDS.md; RESULTS.md names the five against the lean and the three at 50%)
    ("qb rung 1 beats the league", 0.97, 1, "qb-build"), ("qb rung 1 beats 19 copies", 0.97, 1, "qb-build"),
    ("qb rung 2 next-season context", 0.30, 0, "qb-build"), ("qb rung 3 credit split", 0.45, 0, "qb-build"),
    ("qb rung 4", 0.35, 0, "qb-build"), ("qb rung 5 season-end rating", 0.25, 0, "qb-build"),
    ("qb some rung above 1 ships", 0.50, 0, "qb-build"), ("qb shipped rung reverses 2010-2015", 0.10, 0, "qb-build"),
    ("qb range coverage starters 75-85%", 0.55, 1, "qb-build"), ("qb range coverage under 300", 0.45, 0, "qb-build"),
    ("qb 100 floor same verdicts", 0.70, 1, "qb-build"), ("qb in-season rung 2 (I221)", 0.92, 1, "qb-build"),
    ("qb rating beats rung 2 next game", 0.60, 0, "qb-build"), ("qb rating rest of season", 0.40, 0, "qb-build"),
    ("qb drifts within a factor of 3", 0.60, 0, "qb-build"), ("qb in-season reverses", 0.08, 0, "qb-build"),
    ("qb rating's range 75-85%", 0.50, 1, "qb-build"), ("qb I199 market slope clear", 0.90, 1, "qb-build"),
    ("qb I199 interval includes 1", 0.50, 0, "qb-build"), ("qb margin slope clear", 0.70, 1, "qb-build"),
    ("qb test and earlier slopes agree", 0.85, 1, "qb-build"), ("qb H136 as worded", 0.15, 0, "qb-build"),
    ("qb designed-run spread shows", 0.25, 0, "qb-build"), ("qb stayers' run r above 0.15", 0.20, 0, "qb-build"),
    ("qb pulled run rate beats league", 0.15, 0, "qb-build"), ("qb designed runs repeat 0.85+", 0.85, 1, "qb-build"),
    ("qb I196", 0.45, 0, "qb-build"), ("qb I197", 0.35, 0, "qb-build"), ("qb I198 movers keep half", 0.65, 0, "qb-build"),
    ("qb I221 pool alone next game", 0.40, 1, "qb-build"), ("qb I221 next season", 0.55, 1, "qb-build"),
    ("qb I224 next game with opponent", 0.55, 1, "qb-build"), ("qb I224 next season", 0.30, 0, "qb-build"),
    ("qb yardstick next game", 0.45, 1, "qb-build"), ("qb yardstick rest of season", 0.35, 0, "qb-build"),
    ("qb team-efficiency's misses shrink", 0.40, 0, "qb-build"),
    # qb-talent's spot-check
    ("qb-spot the miss is real", 0.85, 1, "qb-spot"), ("qb-spot holds 2010-2015", 0.75, 1, "qb-spot"),
    ("qb-spot injury starts miss more", 0.55, 1, "qb-spot"), ("qb-spot relief below zero", 0.60, 1, "qb-spot"),
    ("qb-spot averaged level lower", 0.85, 1, "qb-spot"), ("qb-spot offset clear every QB game", 0.55, 1, "qb-spot"),
    ("qb-spot spread's slope falls", 0.70, 0, "qb-spot"), ("qb-spot margin slope within 0.15", 0.60, 1, "qb-spot"),
    ("qb-spot yardstick clears", 0.65, 0, "qb-spot"), ("qb-spot tag no longer flags", 0.75, 1, "qb-spot"),
    # line-play's build (B10's event, a reversal, didn't happen)
    ("lp B1", 0.85, 1, "line-build"), ("lp B2", 0.60, 1, "line-build"), ("lp B3", 0.55, 1, "line-build"),
    ("lp B4", 0.30, 0, "line-build"), ("lp B5", 0.70, 1, "line-build"), ("lp B6 run next game", 0.35, 1, "line-build"),
    ("lp B7", 0.60, 1, "line-build"), ("lp B8", 0.25, 0, "line-build"), ("lp B9", 0.30, 0, "line-build"),
    ("lp B10 reversal", 0.10, 0, "line-build"), ("lp B11 PFR clears", 0.35, 0, "line-build"),
    ("lp B12 stand-in r 0.5+ a game", 0.45, 1, "line-build"), ("lp B13", 0.85, 1, "line-build"),
    ("lp B14", 0.85, 1, "line-build"), ("lp B15", 0.80, 1, "line-build"), ("lp B16", 0.60, 1, "line-build"),
    ("lp B17", 0.40, 0, "line-build"), ("lp B18", 0.45, 0, "line-build"), ("lp B19", 0.55, 1, "line-build"),
    ("lp B20", 0.65, 1, "line-build"), ("lp B21 run rung 1", 0.30, 1, "line-build"),
    ("lp I300 the starter's part", 0.40, 1, "line-build"), ("lp I301", 0.30, 0, "line-build"), ("lp I302", 0.45, 0, "line-build"),
    # dline-play's build (B11's event, a reversal, didn't happen; B22's event, trees run, did)
    ("dl B1", 0.70, 1, "dline-build"), ("dl B2 / I260", 0.65, 0, "dline-build"), ("dl B3", 0.55, 1, "dline-build"),
    ("dl B4", 0.55, 0, "dline-build"), ("dl B5", 0.45, 0, "dline-build"), ("dl B6", 0.25, 0, "dline-build"),
    ("dl B7 rung 4", 0.40, 1, "dline-build"), ("dl B8", 0.80, 1, "dline-build"), ("dl B9", 0.30, 0, "dline-build"),
    ("dl B10 rushing board", 0.35, 1, "dline-build"), ("dl B11 reversal", 0.10, 0, "dline-build"),
    ("dl B12", 0.90, 1, "dline-build"), ("dl B13", 0.25, 0, "dline-build"), ("dl B14", 0.65, 0, "dline-build"),
    ("dl B15", 0.55, 0, "dline-build"), ("dl B16 the front's part of the sack", 0.30, 1, "dline-build"),
    ("dl B17", 0.70, 1, "dline-build"), ("dl B18", 0.60, 1, "dline-build"), ("dl B19", 0.75, 1, "dline-build"),
    ("dl B20", 0.25, 0, "dline-build"), ("dl B21", 0.20, 0, "dline-build"), ("dl B22 trees run", 0.25, 1, "dline-build"),
    ("dl B23", 0.75, 1, "dline-build"), ("dl I261", 0.30, 0, "dline-build"), ("dl I303", 0.25, 0, "dline-build"),
    # player-opportunity's build: the bets and the backlog
    ("po B1", 0.65, 1, "po-build"), ("po B2", 0.80, 1, "po-build"), ("po B3", 0.80, 1, "po-build"),
    ("po B4", 0.60, 1, "po-build"), ("po B5", 0.55, 1, "po-build"), ("po B6", 0.40, 0, "po-build"),
    ("po B7 ranges 75-85% every position", 0.65, 0, "po-build"), ("po B8 reversal", 0.10, 0, "po-build"),
    ("po B9", 0.90, 1, "po-build"), ("po B10", 0.45, 1, "po-build"), ("po B11", 0.95, 1, "po-build"),
    ("po I5 the miss is clear", 0.35, 1, "po-build"), ("po I5 the fix clears", 0.20, 0, "po-build"),
    ("po I138 clears on listed rows", 0.65, 1, "po-build"), ("po I51 team targets", 0.30, 0, "po-build"),
    ("po I51 players' targets", 0.20, 0, "po-build"), ("po I220", 0.35, 0, "po-build"),
    ("po I183 team targets", 0.45, 0, "po-build"), ("po I183 players", 0.25, 0, "po-build"),
    ("po I252 earlier seasons", 0.70, 1, "po-build"), ("po I252 both halves", 0.55, 1, "po-build"),
    ("po I189 k by role", 0.35, 0, "po-build"), ("po I213 team carries", 0.55, 0, "po-build"),
    ("po I214 weather part", 0.35, 0, "po-build"), ("po I214 schedule part", 0.20, 0, "po-build"),
    ("po I215 2022-2024", 0.25, 0, "po-build"), ("po I253 read 1", 0.45, 0, "po-build"), ("po I253 read 2", 0.30, 1, "po-build"),
    ("po I257 they tie", 0.60, 1, "po-build"), ("po I259", 0.90, 1, "po-build"), ("po I191 counts again", 0.35, 1, "po-build"),
    # N2
    ("N2 I186", 0.35, 0, "N2"), ("N2 I189", 0.30, 1, "N2"), ("N2 I183", 0.35, 1, "N2"), ("N2 I173", 0.40, 0, "N2"),
    ("N2 I203 (retro 6's 30%)", 0.30, 1, "N2"), ("N2 I229 an era term", 0.45, 0, "N2"), ("N2 I229 the tie stands for both", 0.30, 0, "N2"),
    # N12
    ("N12 I212", 0.30, 0, "N12"), ("N12 I213 runs (retro 6's 70%)", 0.70, 1, "N12"), ("N12 I213 taxes barely move", 0.80, 1, "N12"),
    ("N12 I228", 0.40, 0, "N12"), ("N12 I214 both parts count", 0.75, 1, "N12"), ("N12 I214 schedule adds beside pace", 0.60, 0, "N12"),
    ("N12 I215 passing", 0.60, 1, "N12"), ("N12 I215 rushing", 0.45, 0, "N12"), ("N12 I215 receiving", 0.35, 1, "N12"),
    # N4 and the CEO's asks
    ("N4 I41 the shift clears", 0.45, 1, "N4"), ("N4 I41 survives last season's level", 0.40, 1, "N4"),
    ("N4 I54 (a) flat", 0.55, 1, "N4"), ("N4 I54 (b) qb-talent's", 0.60, 0, "N4"), ("N4 I54 all rows not worse", 0.80, 1, "N4"),
    ("N4 I54 the gap halves", 0.70, 1, "N4"), ("N4 I56 runs", 0.30, 0, "N4"), ("N4 I56 dropbacks", 0.20, 0, "N4"),
    ("N4 I68", 0.30, 0, "N4"), ("N4 I85 coverage 4+ below", 0.60, 0, "N4"), ("N4 I85 widening helps", 0.50, 0, "N4"),
    ("N4 I148", 0.25, 0, "N4"), ("N4 I247 backup starts", 0.55, 1, "N4"), ("N4 I247 all QB games", 0.75, 1, "N4"),
    ("N4 I240", 0.30, 0, "N4"), ("N4 I245", 0.25, 0, "N4"),
    ("N4 H141 (1) garbage-time lean", 0.80, 1, "N4"), ("N4 H141 (2) forced starts face better defenses", 0.35, 0, "N4"),
    ("N4 H141 (3) harder spots", 0.50, 0, "N4"),
    ("N4 I247 gradient weaker before 2016", 0.60, 1, "N4"), ("N4 I247 2015 carries the tie", 0.30, 0, "N4"),
    ("N4 I247 two bins as good", 0.40, 1, "N4"), ("N4 H141(5) pass rate lower", 0.70, 1, "N4"),
    ("N4 H141(5) air yards lower", 0.55, 1, "N4"), ("N4 H141(5) deep share lower", 0.50, 0, "N4"),
    ("N4 H141(5) shotgun shifts", 0.35, 0, "N4"), ("N4 H141(5) play action shifts", 0.35, 0, "N4"),
    ("N4 H141(5) depth shift with the miss", 0.30, 0, "N4"), ("N4 I381 one measure shifts", 0.65, 1, "N4"),
    ("N4 I381 air yards lower", 0.50, 1, "N4"),
    # N7 and the coordinator re-run
    ("N7 I21 row", 0.90, 1, "N7"), ("N7 I21 pass rate drop", 0.75, 0, "N7"), ("N7 I21 shotgun drop", 0.75, 1, "N7"),
    ("N7 I21 no-huddle drop", 0.50, 1, "N7"), ("N7 I21 fourth-down go drop", 0.40, 1, "N7"),
    ("N7 I21 efficiency ties", 0.70, 1, "N7"), ("N7 I21 movers agree", 0.65, 1, "N7"),
    ("N7 I251 as worded", 0.60, 0, "N7"), ("N7 I251 stayers 0.15+ higher", 0.25, 1, "N7"),
    ("N7 I71 one repeats 0.3+", 0.50, 1, "N7"), ("N7 I71 adds 0.5%+", 0.30, 0, "N7"), ("N7 I71 board", 0.30, 0, "N7"),
    ("N7 I88", 0.20, 0, "N7"), ("N7 I93 depth shrinks a third", 0.55, 0, "N7"), ("N7 I93 repeats 0.3+", 0.60, 1, "N7"),
    ("N7 DC 0.10+ higher", 0.50, 1, "N7"), ("N7 DC gap clears", 0.30, 1, "N7"), ("N7 DC within head coach kept", 0.25, 0, "N7"),
    ("N7 a cross group under 30", 0.60, 1, "N7"), ("N7 DC slope clears beside the head coach's", 0.30, 1, "N7"),
]

# Sizes (W15, shaped by W19 since 2026-11-28): (row, in the 80% range?, source, kind: new information or method)
sizes = [
    # the explorations, from the hunch rows
    ("H135 0.3-2.5 points: +0.12", 0, "explorations", "method"), ("H137 -0.5 to 2%: -0.02", 1, "explorations", "method"),
    ("H139 -0.5 to 2.5 points: +0.13", 1, "explorations", "new"), ("H140 sacks -1 to 6: +0.52", 1, "explorations", "method"),
    ("H140 yards -0.3 to 0.8: +0.37", 1, "explorations", "method"), ("H142 -0.2 to 1.2: +0.15", 1, "explorations", "new"),
    ("H143 r 0 to 0.30: -0.02", 0, "explorations", "new"), ("H143 -0.2 to 0.6: -0.08", 1, "explorations", "new"),
    ("H144 -0.5 to 1.5: -3.7", 0, "explorations", "method"), ("H145 -0.3 to 2.5: +0.51", 1, "explorations", "method"),
    ("H146 -0.3 to 1.0: +0.62", 1, "explorations", "new"), ("H147 r 0.2-0.6: 0.35", 1, "explorations", "new"),
    ("H148 -0.3 to 0.6: +0.07", 1, "explorations", "method"), ("H149 -2 to 10: +3.4", 1, "explorations", "method"),
    ("H150 -8 to 4: -2.6", 1, "explorations", "method"), ("H151 0.03-0.30: +0.04", 1, "explorations", "method"),
    ("H152 -1 to 2: -0.13", 1, "explorations", "method"), ("H153 45-75%: 81%", 0, "explorations", "new"),
    ("H154 0-45%: 18%", 1, "explorations", "method"), ("H155 -0.06 to 0.03: +0.009", 1, "explorations", "method"),
    ("H156 -2 to 5: +2.1", 1, "explorations", "method"), ("H158 -0.5 to 4: -0.93", 0, "explorations", "method"),
    ("H158 Elo -0.3 to 1.5: -0.06", 1, "explorations", "method"), ("H159 0.02-0.15: 0.035", 1, "explorations", "new"),
    ("H160 -0.03 to 0.06: 0.000", 1, "explorations", "new"), ("H161 -0.08 to 0.15: 0.070", 1, "explorations", "new"),
    ("H162 r 0.1-0.5: 0.37", 1, "explorations", "new"),
]
# Counts as each report placed them (qb-talent and its spot-check name only the misses), and the rest by row
sizes += [(f"qb-build in {i}", 1, "qb-build", "") for i in range(23)] + [(f"qb-build out {i}", 0, "qb-build", "") for i in range(5)]
sizes += [(f"qb-spot in {i}", 1, "qb-spot", "") for i in range(9)] + [(f"qb-spot out {i}", 0, "qb-spot", "") for i in range(3)]
sizes += [  # line-play: outside B6, B16, B21 (runs, above), I300 (above), I301 (above, a tie), I302 (below)
    ("lp B1", 1, "line-build", "new"), ("lp B2", 1, "line-build", "new"), ("lp B3", 1, "line-build", "method"),
    ("lp B4", 1, "line-build", "method"), ("lp B5", 1, "line-build", "new"), ("lp B6 above", 0, "line-build", "new"),
    ("lp B7", 1, "line-build", "new"), ("lp B8", 1, "line-build", "new"), ("lp B9", 1, "line-build", "new"),
    ("lp B11", 1, "line-build", "new"), ("lp B12", 1, "line-build", "new"), ("lp B13", 1, "line-build", "new"),
    ("lp B14", 1, "line-build", "new"), ("lp B15", 1, "line-build", "new"), ("lp B16 above", 0, "line-build", "new"),
    ("lp B17", 1, "line-build", "method"), ("lp B20", 1, "line-build", "method"), ("lp B21 above", 0, "line-build", "new"),
    ("lp I300 above", 0, "line-build", "new"), ("lp I301 above", 0, "line-build", "method"), ("lp I302 below", 0, "line-build", "method"),
    # dline-play: outside B7 and B23 (both above)
    ("dl B1", 1, "dline-build", "new"), ("dl B2", 1, "dline-build", "method"), ("dl B3", 1, "dline-build", "new"),
    ("dl B4", 1, "dline-build", "method"), ("dl B5", 1, "dline-build", "method"), ("dl B6", 1, "dline-build", "method"),
    ("dl B7 above", 0, "dline-build", "new"), ("dl B8", 1, "dline-build", "new"), ("dl B9", 1, "dline-build", "new"),
    ("dl B10", 1, "dline-build", "new"), ("dl B12", 1, "dline-build", "new"), ("dl B13", 1, "dline-build", "new"),
    ("dl B14", 1, "dline-build", "new"), ("dl B15", 1, "dline-build", "new"), ("dl B16", 1, "dline-build", "new"),
    ("dl B17", 1, "dline-build", "method"), ("dl B19", 1, "dline-build", "method"), ("dl B20", 1, "dline-build", "new"),
    ("dl B21", 1, "dline-build", "method"), ("dl B23 above", 0, "dline-build", "new"), ("dl I261", 1, "dline-build", "new"),
    ("dl I303", 1, "dline-build", "method"),
    # player-opportunity: B1, B4, B5 above; the backlog as RESULTS placed them
    ("po B1 above", 0, "po-build", "new"), ("po B2", 1, "po-build", "new"), ("po B3", 1, "po-build", "new"),
    ("po B4 above", 0, "po-build", "new"), ("po B5 above", 0, "po-build", "method"), ("po B6", 1, "po-build", "new"),
    ("po I5", 1, "po-build", "method"), ("po I138 listed rows", 1, "po-build", "new"), ("po I138 all rows above", 0, "po-build", "new"),
    ("po I51", 1, "po-build", "new"), ("po I183", 1, "po-build", "new"), ("po I252", 1, "po-build", "new"),
    ("po I189 below", 0, "po-build", "method"), ("po I213", 1, "po-build", "method"), ("po I214", 1, "po-build", "new"),
    ("po I215", 1, "po-build", "new"), ("po I257 below", 0, "po-build", "method"), ("po I191", 1, "po-build", "method"),
    # the night batches
    ("N2 I189 above", 0, "N2", "method"), ("N2 I183", 1, "N2", "new"), ("N2 I203", 1, "N2", "new"), ("N2 I173 below", 0, "N2", "method"),
    ("N12 I212 below", 0, "N12", "new"), ("N12 I213", 1, "N12", "method"), ("N12 I215 passing above", 0, "N12", "new"),
    ("N12 I215 receiving below", 0, "N12", "new"),
    ("N4 I41 above", 0, "N4", "new"), ("N4 I56", 1, "N4", "method"), ("N4 I68", 1, "N4", "new"), ("N4 I85", 1, "N4", "method"),
    ("N4 I148 below", 0, "N4", "method"), ("N4 I247", 1, "N4", "method"), ("N4 I240 below", 0, "N4", "method"),
    ("N4 I245", 1, "N4", "method"), ("N4 H141(5) pass rate", 1, "N4", "new"), ("N4 H141(5) air yards", 1, "N4", "new"),
    ("N4 I381", 1, "N4", "new"),
    ("N7 I21 shotgun above", 0, "N7", "new"), ("N7 I251 gap", 1, "N7", "new"), ("N7 I71 board below", 0, "N7", "new"),
    ("N7 I88 below", 0, "N7", "method"), ("N7 I93 shrink below", 0, "N7", "method"), ("N7 DC gap", 1, "N7", "new"),
]


def brier(rows, p=1, y=2):
    return float(np.mean([(r[p] - r[y]) ** 2 for r in rows])) if rows else float("nan")


def line(label, rr):
    return f"  {label:22s} bets {len(rr):3d}, held {sum(r[2] for r in rr):3d} ({np.mean([r[2] for r in rr]):.0%}), average odds {np.mean([r[1] for r in rr]):.0%}, Brier {brier(rr):.3f}"


print(f"THE CEO'S FIRST NUMBERS ({len(ceo)} hunches with a verdict)")
print(line("all", ceo))
for kind in ("claim", "method"):
    print(line(kind + "s", [r for r in ceo if r[3] == kind]))
for shape in ("additive", "conditional"):
    print(line(shape, [r for r in ceo if r[4] == shape]))
print(line("conditional claims", [r for r in ceo if r[4] == "conditional" and r[3] == "claim"]))
for band, lo, hi in (("under 50%", 0, 0.5), ("50-70%", 0.5, 0.71), ("75% and up", 0.71, 1.01)):
    print(line("odds " + band, [r for r in ceo if lo <= r[1] < hi]))
print(f"  second number, H162 measurable: 35%, held. Given after a result: {ceo_after[0][0]}: 60%, failed")
print("  by project:")
for proj, ids in (("line-play", "H137 H138 H139 H140"), ("player-opportunity", "H135 H142 H143 H144 H145 H146 H147 H148"),
                  ("dline-play", "H149 H150 H151 H152 H153 H154 H155 H156"), ("game-replay", "H158 H159 H160 H161 H162")):
    print(line(proj, [r for r in ceo if r[0][:4] in ids.split()]))

print("\nCLAUDE ON THE CEO'S CLAIMS AS WORDED (W6)")
print(line("all", claude_main))
for shape in ("additive", "conditional"):
    print(line(shape, [r for r in claude_main if r[4] == shape]))
closer = ["CEO" if (a[1] - a[2]) ** 2 < (b[1] - b[2]) ** 2 else "Claude" if (a[1] - a[2]) ** 2 > (b[1] - b[2]) ** 2 else "level" for a, b in zip(ceo, claude_main, strict=True)]
print(f"  head to head on the same {len(ceo)}: CEO closer {closer.count('CEO')}, Claude {closer.count('Claude')}, level {closer.count('level')}")
for a, b, w in zip(ceo, claude_main, closer, strict=True):
    print(f"    {a[0][:62]:62s} {a[4][:4]}  CEO {a[1]:.0%}  Claude {b[1]:.0%}  {'held' if a[2] else 'failed'}  -> {w}")

print("\nCLAUDE'S SIDE BETS, IDEAS AND BUILD ODDS")
print(line("all", side))
print("  by band:")
for lo, hi in ((0, 0.35), (0.35, 0.55), (0.55, 0.75), (0.75, 1.01)):
    rr = [r for r in side if lo <= r[1] < hi]
    print(f"    {lo:.0%} to {min(hi, 1):.0%}: {len(rr):3d} bets, came true {np.mean([r[2] for r in rr]):.0%}, average odds {np.mean([r[1] for r in rr]):.0%}")
print("  by source:")
for src in dict.fromkeys(r[3] for r in side):
    print(line(src, [r for r in side if r[3] == src]))
conf_fail = [r for r in side if r[1] >= 0.7 and r[2] == 0]
print(f"  confident (70%+) and failed: {len(conf_fail)}: " + "; ".join(f"{r[0]} ({r[1]:.0%})" for r in conf_fail))
low_true = [r for r in side if r[1] <= 0.35 and r[2] == 1]
print(f"  low (35% or under) and came true: {len(low_true)}: " + "; ".join(f"{r[0]} ({r[1]:.0%})" for r in low_true))

print("\nSIZES (W15 with W19's shapes; nominal coverage 80%)")
print(f"  {len(sizes)} sizes, in the range {sum(s[1] for s in sizes)} ({np.mean([s[1] for s in sizes]):.0%})")
for src in dict.fromkeys(s[2] for s in sizes):
    ss = [s for s in sizes if s[2] == src]
    print(f"    {src:14s} {sum(s[1] for s in ss):2d} of {len(ss):2d}")
for kind in ("new", "method"):
    ss = [s for s in sizes if s[3] == kind]
    print(f"  {kind:7s} {sum(s[1] for s in ss):2d} of {len(ss):2d} in the range; missed: " + "; ".join(s[0] for s in ss if s[1] == 0))
