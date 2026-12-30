# Sack times, by the CEO's eye

**Why:** free data gives the time to throw on throws, but it is blank on about 98% of sacks. So the [play lab](../KICKOFF.md) can't check how long its sacks take. These times are the reference.

**Status:** started 2026-12-29 at the CEO's request. A Haiku session takes the dictation into [`sack_times.csv`](sack_times.csv).

## How to time one
- **Start** when the ball is snapped (leaves the center's hands).
- **Stop** when the defender who ends the play first gets his hands on the quarterback.
- If you'd rather stop when he's down, say so once and keep to it. The same rule every time matters more than which rule.

## What to say
"Bears at Packers, week 3, 2024. Second quarter, 8:22. 3.1 seconds."

Say the game once; after that the quarter, clock and seconds are enough. A number from [`LIST.md`](LIST.md) works too: "Number 4, 3.1 seconds."

**Extra, only if you feel like it:** who beat whom, or whose fault it was (the line, the quarterback holding it, the coverage).

## Keeping it fair
- **Don't choose the sacks.** Take the list in order, or every sack in a game you watch. Highlights lean toward the long and the violent ones.
- **Time about 10 of them twice,** on another day without looking at the first number. That shows how exact the times are.
- **About 50 sacks** gives the average to within roughly a third of a second.

## The columns
| Column | Meaning |
|---|---|
| `list_n` | Number on the list, blank if it isn't from it |
| `season`, `week`, `away`, `home`, `quarter`, `clock` | Which play |
| `qb` | Quarterback sacked, if said |
| `seconds` | Snap to the stop |
| `stop_rule` | `hands` or `down` |
| `again` | 1 if this is a second timing |
| `unsure` | 1 if the CEO said so |
| `words` | Anything else they said, word for word |

**Who may use it:** the play lab. Times from 2025 and 2026 games are kept but not used in tests, like the rest of those seasons.

## What came in (2026-12-29)
116 sacks, each matched to one real play in [`matched.csv`](matched.csv): **all 48** by the 2024 Commanders (playoffs included) and **all 68** by the 2025 Broncos in the regular season. Every down the CEO named agrees with the play-by-play. Complete seasons, so not picked, but only two defenses. 2025 stays out of tests. The CEO's own sheet is on branch `claude/sack-times-492d34`.

**Added the same day: the 2023 Ravens,** all 60 regular-season sacks. No clocks were given, so they are matched by game and order: the counts agree in all 17 games, but the order itself can't be checked. Rows 125 and 127 were heard as "code scheme" and are the Colts, whose five sacks need them. They are in `matched_ravens_2023_SEALED.csv` (made by `match_ravens.py`) and **stay sealed as the fresh test for the play lab's next version** ([`V2_BRIEF.md`](../V2_BRIEF.md)).

**Both unsealed by the CEO, 2026-12-29:** "Can you please unseal the ravens sack times and the broncos sack times?" The play lab opens each once, after version 1.2's final settings and its odds are committed, and scores them apart. The Broncos: 63 of 68 sacks, 2025 Weeks 1-16; Week 17 on waits for the same 2026 week (decision 0157). After this neither is a fresh test.
