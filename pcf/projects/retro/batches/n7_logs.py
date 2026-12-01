# ruff: noqa: E501
"""Night batch N7's log updates (run once, 2026-12-01): idea rows Open -> Graduated / Killed,
findings F385-F389, CONSISTENCY rows, NIGHT_BATCHES. Results from n7.txt; report N7.md."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from n4_logs import cells  # noqa: E402

P = Path(__file__).parents[2]
SRC = "night batch N7, 2026-12-01, `retro/batches/n7.py`; `retro/batches/N7.md`"

GRAD = {
    "I21": "**Graduated, a finding** (" + SRC + "): team-season pairs with the main QB kept, 2006-2024 (299 coach kept, 58 changed), each trait centred by season. The drop in season-to-season r when the head coach changes: shotgun +0.53 (+0.31 to +0.73; stayers 0.75, changers 0.22), no-huddle +0.30 (+0.01 to +0.85), fourth-down go rate over expected +0.40 (+0.20 to +0.56; 0.40 against 0.00) clear; pass rate over expected +0.18 (−0.07 to +0.48) ties (0.57 against 0.38); EPA a play +0.01 ties (0.47 against 0.46). The movers design (31 head coaches who changed teams) carries shotgun 0.41, no-huddle 0.54 and fourth-down go 0.12, above the changers on 3 of 4 tendencies (wide intervals): it agrees. Coordinators can't be seen, so the drops are lower bounds. Claude's high (holds and agrees): held; N7's 75% pass rate: failed; 75% shotgun: held; 50% no-huddle: held; 40% fourth-down go: held (against the lean); 70% efficiency ties: held; 65% movers agree: held; shotgun's drop (0.25, 80% 0.05 to 0.45): above the range. F385 · the fourth-down go rate over expected joins N10's list (I141); the CEO is asked whether `game-script` takes it",
    "I93": "**Graduated in part: the call over expected as a team trait** (" + SRC + "): (2) a team's play action over expected (FTN, against a situation model without the team's habit) repeats season to season at r 0.59 (+0.42 to +0.73; 64 pairs, 2022→2023 and 2023→2024). (1) **The propensity reweighting is killed:** on 54,195 pass attempts (2022-2024; 21.7% play action), play action's plain effect on air yards is about 0 (+0.11, −0.10 to +0.33), so there was nothing to shrink; weighted by the propensity (down, distance, field, score, quarter, shotgun, the team's play-action rate) it is −0.35 (−0.65 to −0.02). Completion +2.6 points plain, +2.7 weighted (no shrink). Claude's 55% (depth shrinks a third+): failed (no depth effect); 60% (the call over expected repeats 0.3+): held. F389 · the trait joins N10's list (I141)",
}
KILL = {
    "I251": "**Killed: the claim as worded** (" + SRC + "): the defense's part of the faced pass rate over expected and shotgun (each play less the offense's season average), its last 8 games of t against its first 8 of t+1, targets 2010-2024, 480 pairs. Head coach kept (380): r +0.19 (+0.09 to +0.28) and +0.24 (+0.16 to +0.32), clear of 0; changed (100): +0.01 and +0.09. The gap +0.18 (−0.00 to +0.35) and +0.15 (−0.01 to +0.31) just touches 0. The claim needed the stayers' carry near 0 like the changers'; it isn't, so a defense's scheme follows its coach in part (or the coordinator a staying head coach keeps: free data can't tell). Across seasons it is far weaker than within one (F190), a refinement of F129. Claude's 60% (the claim holds): failed; 25% (the stayers 0.15+ higher on 1+ rate): came true on the point (both), the intervals touching 0; the gap (+0.05, 80% −0.10 to +0.20): at the top of the range. F386",
    "I71": "**Killed as a forecast input; the calls kept as consistent traits** (" + SRC + "): schemes-v2's charted calls over the usual repeat season to season (teams resampled, 2016-2024): box r 0.47 (+0.36 to +0.56), blitz 0.49, pass rushers 0.46, man 0.53, two-high 0.47 (coverage from 2018). On the yardstick's team board (next game, 2019-2024) the opponent defense's last-season calls beside schemes-v2's group: −0.25% (−0.78 to +0.31), copies' best +0.05%; alone −0.46% (−0.82 to −0.09, worse); 2018 +1.02% (clear, outside the test window). Claude's 50% (repeats at 0.3+): held; 30% (adds 0.5%+): failed; N7's 30% (the board counts): failed; the size (+0.2%, 80% −0.2% to +0.8%): just below the range. F387 · the five calls join N10's list (I141)",
    "I88": "**Killed** (" + SRC + "): weeks 1-4 pass rate over expected and fourth-down go rate over expected, each less the head coach's habit from his earlier seasons, against team-efficiency's offense miss (next 3) on the team's 5th game: a walk-forward slope fit from 2016, 256 rows 2017-2024, −4.53% (−12.74 to +2.14), a tie; r with the miss 0.00 and −0.11. Claude's 20%: matched (it failed); the size (+1%, 80% −2% to +4%): below the range. F388",
}
FIND = [
    "| F385 | **What follows a head coach is how a team plays, not how well: shotgun, no-huddle and fourth-down aggressiveness lose their season-to-season carry when the coach changes (the QB kept); efficiency doesn't** | Team-season | Stayers' r: shotgun 0.75, no-huddle 0.72, fourth-down go over expected 0.40, pass rate over expected 0.57, EPA a play 0.47; changers 0.22, 0.43, 0.00, 0.38, 0.46 | Not a forecast; the drop: shotgun +0.53, no-huddle +0.30, fourth-down go +0.40 (clear), pass rate +0.18 and efficiency +0.01 (ties) | 2006-2024, 357 pairs (58 changed); coach movers agree on 3 of 4 tendencies (31, wide); coordinators unseen, so lower bounds | Held (discovery) | I21, night batch N7 (`retro/batches/n7.py`); with H10, schemes-v2 F3, F4 |",
    "| F386 | **A defense's faced tendency carries into the next season when its head coach stays, and not when he changes** | Team-season (defense) | The defense's part of the faced pass rate over expected r 0.19 (coach kept) against 0.01 (changed); shotgun 0.24 against 0.09 | Not a forecast; the gap +0.18 (−0.00 to +0.35) and +0.15 (−0.01 to +0.31) | Targets 2010-2024, 480 pairs (100 changed); far weaker than within a season (F190); refines F129's \"not across seasons\" | Held, small (discovery) | I251 (the CEO's read, killed as worded), night batch N7 (`retro/batches/n7.py`); with F129, F190 |",
    "| F387 | **A defense's calls over the usual (box, blitz, rushers, man, two-high) are consistent traits, but last season's calls don't move a team's yards next game** | Team-season (defense) | Season r 0.46-0.53 (lows 0.36-0.41) | Team yards board, the opponent's last-season calls beside schemes: −0.25% (−0.78 to +0.31); alone −0.46% (worse) | 2016-2024 (coverage 2018 on); 2018 +1.02% (outside the test window) | Held (no gain; discovery) | I71, night batch N7 (`retro/batches/n7.py`); schemes-v2's charted table |",
    "| F388 | **Early-season aggressiveness beyond the coach's habit says nothing about the offense's later miss** | Team-season | — | Team-efficiency's offense miss on the 5th game (next 3): −4.53% (−12.74 to +2.14); r 0.00 (pass rate over expected), −0.11 (fourth-down go) | 2017-2024, 256 team-seasons | Held (no gain; discovery) | I88, night batch N7 (`retro/batches/n7.py`) |",
    "| F389 | **Play action doesn't lengthen throws once the situation is matched; it raises completion by about 2.6 points either way, and a team's play action over expected is a trait** | Play, team-season | Play action over expected season r 0.59 (+0.42 to +0.73) | Air yards: plain +0.11 (a tie), propensity-weighted −0.35 (−0.65 to −0.02); completion +2.6 points plain, +2.7 weighted | 2022-2024 (FTN), 54,195 attempts, 64 team pairs | Held (discovery) | I93, night batch N7 (`retro/batches/n7.py`) |",
]
CONS = """

## Coaches and calls (night batch N7, 2026-12-01)

Season r is year t against t+1, each trait centred by season, teams resampled (`retro/batches/n7.py`, F385-F389).

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Shotgun rate (team, regular season) | night batch N7 (I21) | Share of runs and passes from shotgun | | 0.75 coach kept, 0.22 changed (main QB kept) | **trait of the head coach** | Not tested here (schemes-v2 forecasts it) | Coach movers 0.41 |
| No-huddle rate | night batch N7 (I21) | Share of runs and passes without a huddle | | 0.72 coach kept, 0.43 changed | **trait of the head coach** | Not tested here | Coach movers 0.54 |
| Fourth-down go rate over expected | night batch N7 (I21) | Go for it, less the season's rate for the same distance, field position and score bucket | | 0.40 coach kept, 0.00 changed | **trait of the head coach, entirely** | No for the offense's later miss (I88) | N10's list; asked for `game-script` |
| Pass rate over expected (nflverse `pass_oe`) | night batch N7 (I21) | Mean pass over expected on runs and passes | | 0.57 coach kept, 0.38 changed | trait, partly the coach's | Not tested here | The drop ties (+0.18) |
| The defense's part of the faced pass rate over expected and shotgun | night batch N7 (I251) | Each play less the offense's season average, by defense; last 8 games against the next season's first 8 | (within a season: F190) | 0.19 and 0.24 coach kept, 0.01 and 0.09 changed | trait of the coach (or his coordinator) and the season, weak across seasons | Within a season yes (F190) | |
| A defense's box, blitz, rushers, man, two-high over the usual | night batch N7 (I71) | Schemes-v2's charted calls over the league's usual for the look | | 0.47, 0.49, 0.46, 0.53, 0.47 | **trait of the defense** | No on the team yards board (−0.25%) | N10's list |
| A team's play action over expected | night batch N7 (I93) | FTN play action less a situation model's chance | | 0.59 (2022-2024, 64 pairs) | **trait of the offense** | Not tested on a board | N10's list |
"""


def main() -> None:
    ideas = P / "IDEAS.md"
    lines = ideas.read_text(encoding="utf-8").split("\n")
    o, g = lines.index("## Open"), lines.index("## Graduated")
    moved = {"g": [], "k": []}
    keep = []
    for i, ln in enumerate(lines):
        idx = ln.split(" | ")[0].lstrip("| ").strip() if ln.startswith("| I") else None
        if idx and o < i < g and (idx in GRAD or idx in KILL):
            c = cells(ln)
            assert len(c) == 6, (idx, len(c))
            moved["g" if idx in GRAD else "k"].append(f"| {c[0]} | {c[1]} (source: {c[2]}; how we'd know: {c[3]}; expected: {c[4]}; status before: {c[5]}) | {GRAD.get(idx) or KILL[idx]} | |")
            continue
        keep.append(ln)
    assert len(moved["g"]) == 2 and len(moved["k"]) == 3, moved
    lines = keep
    for sec, key in (("## Graduated", "g"), ("## Killed", "k")):
        s = lines.index(sec)
        sep = next(i for i in range(s, len(lines)) if lines[i].startswith("|---"))
        lines[sep + 1:sep + 1] = moved[key]
    ideas.write_text("\n".join(lines), encoding="utf-8")
    f = (P / "FINDINGS.md").read_text(encoding="utf-8").rstrip("\n").split("\n")
    last = max(i for i, ln in enumerate(f) if ln.startswith("| F"))
    f[last + 1:last + 1] = FIND
    (P / "FINDINGS.md").write_text("\n".join(f) + "\n", encoding="utf-8")
    cp = P / "CONSISTENCY.md"
    cp.write_text(cp.read_text(encoding="utf-8").rstrip("\n") + CONS, encoding="utf-8")
    nb = P / "NIGHT_BATCHES.md"
    s = nb.read_text(encoding="utf-8")
    old = "| N7 | **Coaches and calls** |"
    assert s.count(old) == 1
    s = s.replace(old, "| N7 | **Coaches and calls** (**run 2026-12-01**, [`retro/batches/N7.md`](retro/batches/N7.md): I21 graduated (a finding), I93 graduated in part (the call over expected as a trait); I71 (as a forecast input), I88 and the CEO's I251 (as worded) killed; the consistent calls join N10's list) |")
    old10 = "I141 (every real-but-unpaid measure scored on every board it wasn't built for)"
    assert s.count(old10) == 1
    s = s.replace(old10, old10[:-1] + "; from N7, 2026-12-01: a defense's five calls over the usual, a team's play action over expected, a coach's fourth-down go rate over expected)")
    nb.write_text(s, encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
