# ruff: noqa: E501
"""Night batch N4's log updates (run once, 2026-12-01): idea rows Open -> Graduated / Killed with
their results, the new idea I380, findings F380-F384. Results from n4_team.txt, n4_qb.txt,
n4_board.txt; report N4.md."""

from __future__ import annotations

from pathlib import Path

P = Path(__file__).parents[2]
IDEAS, FINDINGS = P / "IDEAS.md", P / "FINDINGS.md"
SRC = "night batch N4, 2026-12-01, `retro/batches/{s}`; `retro/batches/N4.md`"

GRAD = {
    "I41": "**Graduated, flagged small: carried by 2021 and 2023** (" + SRC.format(s="n4_team.py") + "): a walk-forward shift (the earlier seasons' mean miss on these rows, from 2016) on team-efficiency's defense (next 3, ridge) in a new head coach's games 1-4 of his first season: +4.47% of those rows' squared error (+1.19 to +7.72; 216 rows, 2017-2024), all rows +0.21% (+0.04 to +0.36); the rows' mean miss +0.031 → +0.018 EPA a play. By season 2021 +14.1% and 2023 +14.5%, the other six −2.5% to +3.8%. Not last season's extremes: new coaches inherit worse defenses (+0.029 against the league, 44% in the worst third), but beside last season's level the flag keeps its size (+0.034, +0.020 to +0.048) and the level does nothing (−0.017, −0.060 to +0.023). The histories start in 2016, so no 2007-2015 tuning and no earlier window (disclosed). Claude's medium (half the size, +0.006): failed the right way (the full size held); N4's 45% (the shift clears) and 40% (it survives the level): both came true against the lean; the size (+1%, 80% −1% to +3%): above the range. F380 · **Build: `team-strength`** (the registry's first model reading team-efficiency, Elo and qb-talent together)",
    "I54": "**Graduated, the flat shift** (" + SRC.format(s="n4_team.py") + "): team-efficiency's offense (next 3, ridge) in games 1-4 after an in-season change of starter. (a) A walk-forward flat shift: +3.45% of those rows' squared error (+1.36 to +5.30; 1,000 rows, 2017-2024), all rows +0.95% (+0.41 to +1.47); the gap (mean miss) −0.027 → +0.005 EPA a play; 2018-2021 +4.8% to +9.7% a season, 2022-2024 under 1%. (b) qb-talent v2's next-game forecast of the new starter less the old starter's last one, times a walk-forward slope (+0.19 to +0.43): +1.16% (−1.45 to +3.88), a tie; (a) and (b) together tie against (a) (+1.75%, from 2018), so the simpler shift graduates (rule k). The offense is over-forecast after any change, about equally whoever comes in. Claude's 70% (a new-starter level halves the gap): held by the flat shift, not by a starter's level; N4's 60% (b): failed; 55% (a): held; 80% all rows not worse: held; the gap halved: held (0.027 → 0.005; the row's 0.039 was against every team-game). F381 · **Build: `team-strength`**",
    "I247": "**Graduated** (" + SRC.format(s="n4_qb.py") + "): v2's next-game forecast plus a walk-forward offset on backup starts by the dropbacks seen before the game (under 100, 100-250, 250-400, 400+; the earlier seasons' mean miss in each bin, from 2007), against v2's flat offset: backup starts +2.53% (+0.85 to +4.10; 721 games, 2016-2024), 8 of 9 seasons; every QB game +0.39% (+0.15 to +0.66). The earlier seasons 2010-2015: −1.69% (−3.76 to +0.26), a tie, not a reversal (2015 alone −9.2%). The bins' edges come from the spot-check's look at 2016-2024 (the case against): I380 re-tests it as a smooth prior. Rookies untested. Claude's 55% (clear on backup starts): held; 75% (every game not worse): held; the size (+2%, 80% −1% to +5%): in range. F382 · **Build: `team-strength`** (with I380)",
}
KILL = {
    "I56": "**Killed** (" + SRC.format(s="n4_team.py") + "): a walk-forward off-bye shift on pace's `_full` forecasts, 294 off-bye rows 2017-2024: runs +0.71% (−1.96 to +3.05), dropbacks −0.82% (−3.82 to +2.12), both ties. The runs miss is real (+1.06 runs, +0.43 to +1.72) but swings by season (−5.8% to +6.5%), so a shift fit on earlier seasons doesn't carry. Claude's 30% (runs) and 20% (dropbacks): matched (both failed); the size (+1%, 80% −1% to +3%): in range. F384",
    "I68": "**Killed** (" + SRC.format(s="n4_board.py") + "): Saturday-known inputs (his run of starts through the team's last game; a new in-season starter in starts 1-4) on the passing board, next game, beside participation: every row −0.05% (−0.31 to +0.21), games 2-5 after a change −0.69% (−1.44 to +0.09); copies' best +0.29%; 2018 ties. Those rows are forecast about right (+2.0 yards): the −25 miss is the change game itself, which the board can't see on Saturday. Its Saturday form is I51's probable starting QB (graduated in N1, built in `player-opportunity`). Claude's 60% (the row's) and 30% (this form): matched the 30%; the size (+0.2%, 80% −0.1% to +0.6%): in range. F384",
    "I85": "**Killed** (" + SRC.format(s="n4_team.py") + "): 80% ranges in games 1-4 after an in-season QB change cover 79.9% (Elo's margin, 1,005 games; others 82.3%) and 77.5% (team-efficiency's offense, 1,098 rows; others 80.5%): 2.4 and 3.0 points below the rest, not 4+. A walk-forward widening of those rows ties: Elo 0.00% (its fit factor stays 1.0), offense −0.08% (−0.48 to +0.31) of the range score. Claude's 60% (4+ points below) and 50% (widening helps): both failed; the size (−2%, 80% −5% to +1%): in range. F384",
    "I148": "**Killed** (" + SRC.format(s="n4_team.py") + "): after retro 4's alarm outside known changes (108 rows, 2017-2024), team-efficiency's forecast moved toward the team's last 2 games' EPA a play (weight walk-forward, 0.04-0.26): offense −1.74% (−4.79 to +0.97), defense −4.55% (−8.69 to −1.00, worse). The alarm's half stays unclear, leaning yes (retro 4). Claude's 25%: matched (it failed); the size (+0.5%, 80% −1% to +2%): offense in range, defense below. F384",
    "I240": "**Killed** (" + SRC.format(s="n4_qb.py") + "): rung 2's context fit walk-forward on earlier movers only, against rung 1, next season: floor 200, 42 movers 2010-2024, −31.4% (−70.9 to +0.5); floor 100, 82 movers, −29.5% (−60.3 to −5.1, worse). Eight weights on a few dozen movers is noise; the shipped rung 2 (fit on everyone) gives the same movers +7.1% (a tie). Claude's 30%: matched (it failed); the size (+4%, 80% −5% to +12%): below the range. F384",
    "I245": "**Killed** (" + SRC.format(s="n4_qb.py") + "): next season, QBs with 100-300 dropbacks the season before (84 pairs, 2010-2024): rung 5 (the rating at season end) against rung 1 +0.61% (−9.64 to +9.67); rung 5 fit on thin pairs only −0.19% (−11.40 to +9.78); seasons swing ±30%. 2016-2024 −1.10%, 2010-2015 +3.36% (ties). Claude's 25%: matched (it failed); the size (+3%, 80% −6% to +10%): in range. F384",
}
NEW = (
    "| I380 | `project` **A smooth prior by how much we've seen of him** (N4's I247: its bins clear on 2016-2024, +2.53%, but were drawn from the spot-check's look at those seasons, and 2010-2015 ties at −1.69%): the next-game forecast's pull target falls smoothly with the log of dropbacks seen before the game (and a rookie term), one curve fit walk-forward from 2007, in place of the bins | Claude, night batch N4, 2026-12-01 | "
    "v2 plus the curve against v2 and against I247's bins: next game on backup starts, 2016-2024 and 2010-2015, every QB game not worse; resampled QBs | Claude, 2026-12-01 (before any test): 45% clear over v2 on both windows; +2% of backup starts' squared error (80% −1% to +4%); 50% it ties or beats the bins on 2016-2024 | **Home: `team-strength`'s build** (with I247, which it would replace) · open |"
)
FIND = [
    "| F380 | **A new head coach's defense allows more than forecast in his first 4 games, and it isn't last season's extremes regressing** (flagged small) | Team-game | — | Team-efficiency's defense (next 3): a walk-forward shift +4.47% of those rows' squared error (+1.19 to +7.72), all rows +0.21%; the miss +0.031 EPA a play allowed. Beside last season's level the flag keeps its size (+0.034); the level adds nothing (−0.017) | 2017-2024 (the histories start 2016; no earlier window); carried by 2021 (+14.1%) and 2023 (+14.5%), the other six seasons −2.5% to +3.8% | Held, flagged small (discovery) | I41, night batch N4 (`retro/batches/n4_team.py`) |",
    "| F381 | **After an in-season QB change the offense is over-forecast for 4 games by about the same amount whoever comes in** | Team-game | — | Team-efficiency's offense (next 3): a walk-forward flat shift +3.45% of those rows' squared error (+1.36 to +5.30), all rows +0.95%; the gap −0.027 → +0.005 EPA a play. qb-talent's new-minus-old starter ties (+1.16%), and adds nothing beside the shift | 2017-2024; 2018-2021 carry most (+4.8% to +9.7% a season), 2022-2024 under 1%; no earlier window | Held (discovery) | I54, night batch N4 (`retro/batches/n4_team.py`); with I47, F5 |",
    "| F382 | **A backup's next-game miss depends on how much we'd seen of him: an offset by dropbacks seen beats one flat offset** | Player-game (QB) | — | qb-talent v2 plus a walk-forward offset in four bins of dropbacks seen: backup starts +2.53% (+0.85 to +4.10), every QB game +0.39%; v2's miss by bin −0.069 (under 100) to +0.072 (400+) EPA a dropback | 2016-2024, 8 of 9 seasons; 2010-2015 a tie (−1.69%, −3.76 to +0.26); the bins' edges were seen on 2016-2024 (I380 re-tests) | Held (discovery) | I247, night batch N4 (`retro/batches/n4_qb.py`); with F181, F184 |",
    "| F383 | **Barely-seen backups' earlier dropbacks lean to garbage time, but they play worse there, not better; forced starts don't come against harder defenses** | Player-game (QB) | — | Garbage share (win chance under 10% or over 90%) of earlier dropbacks: backups seen under 100 dropbacks 37.0%, all backup starts 30.7%, usual starters 23.3%; their EPA over the situation there −0.085 against −0.056 elsewhere. Forced starts' opponent +0.0013 EPA a dropback (a tie); the starter's last game before a forced start: hits and sacks +0.007, margin −0.65 (ties). A slope on garbage share ties (+0.10%) | 2016-2024; 2010-2015 the slope ties (−0.46%) | Held (no gain; discovery) | H141 (the CEO's, proposed failed), night batch N4 (`retro/batches/n4_qb.py`) |",
    "| F384 | **Six fixes for misses after a change don't pay: an off-bye shift for pace, Saturday-known starter runs on the passing board, wider ranges after a QB change, a shorter memory after a fast-trait alarm, a movers-only next-season context, the season-end rating for thin QBs** | Team-game, player-game, QB season | — | Pace's runs off a bye +0.71% (a tie; the miss is real, +1.06 runs); passing board −0.05% (games 2-5 after a change are forecast about right, +2.0 yards); ranges after a QB change cover 2.4-3.0 points less, widening ties; shorter memory −1.74% offense, −4.55% defense (worse); movers-only context −31%; thin QBs' rating +0.61% (a tie) | 2016-2024 (the board 2019-2024, QBs 2010-2024) | Held (no gain; discovery) | I56, I68, I85, I148, I240, I245, night batch N4 (`retro/batches/N4.md`) |",
]


def cells(line: str) -> list[str]:
    p = line.rstrip("\n").split(" | ")
    p[0] = p[0].lstrip("| ").strip()
    p[-1] = p[-1].rstrip(" |")
    return p


def main() -> None:
    lines = IDEAS.read_text(encoding="utf-8").split("\n")
    o, g, k = lines.index("## Open"), lines.index("## Graduated"), lines.index("## Killed")
    moved = {"g": [], "k": []}
    keep = []
    for i, ln in enumerate(lines):
        idx = ln.split(" | ")[0].lstrip("| ").strip() if ln.startswith("| I") else None
        if idx and o < i < g and (idx in GRAD or idx in KILL):
            c = cells(ln)
            assert len(c) == 6, (idx, len(c))
            merged = f"| {c[0]} | {c[1]} (source: {c[2]}; how we'd know: {c[3]}; expected: {c[4]}; status before: {c[5]}) | {GRAD.get(idx) or KILL[idx]} | |"
            moved["g" if idx in GRAD else "k"].append(merged)
            continue
        keep.append(ln)
    assert len(moved["g"]) == 3 and len(moved["k"]) == 6, moved
    lines = keep
    g = lines.index("## Graduated")
    # new idea at the end of Open's table
    j = g - 1
    while lines[j].strip() == "":
        j -= 1
    lines.insert(j + 1, NEW)
    g = lines.index("## Graduated")
    sep = next(i for i in range(g, len(lines)) if lines[i].startswith("|---"))
    lines[sep + 1:sep + 1] = moved["g"]
    k = lines.index("## Killed")
    sep = next(i for i in range(k, len(lines)) if lines[i].startswith("|---"))
    lines[sep + 1:sep + 1] = moved["k"]
    IDEAS.write_text("\n".join(lines), encoding="utf-8")
    f = FINDINGS.read_text(encoding="utf-8").rstrip("\n").split("\n")
    last = max(i for i, ln in enumerate(f) if ln.startswith("| F"))
    f[last + 1:last + 1] = FIND
    FINDINGS.write_text("\n".join(f) + "\n", encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
