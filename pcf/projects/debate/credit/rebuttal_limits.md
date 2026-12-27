# Rebuttal from the limits side

## 1. Their weakest claims

- **"Split a sack at the pressure: rushers before, the QB after."** Their own caveat bites hard: on 2023+ data the QB's after-pressure part repeats 0.08 (F45). "Before" isn't the rushers' alone either: the QB owns part of the pressure (H82, F305). A composed value using line and QB pressure parts tied VOE beside it, lost alone, and those parts didn't follow movers (F513).
- **"Absences set the size; test 3 checks value lost against value credited."** A starter's job value barely relates to what one missed game costs, r about 0.02 (F624). A lineman absence's size doesn't follow his own number (F502). Absences can size a position, maybe not a man. Sized unit values do better (F743, flagged).
- **"The books balance."** Any rule that sums to the play passes, right or wrong.
- **"After the catch to the receiver."** On movers we can't yet say (F1265, H311). VOE's shipped receiver value keeps 22% across a move (F626). Depth-based splitting didn't beat 50/50 (H364).
- **"Linemen: credit the line, then divide where a man goes missing."** An absence shows what the line loses with this backup, not what each of five did on a play.
- **F821 and F815** are in neither pack, so I couldn't check them.

## 2. The code

**(a) A targeted pass today. They are right and I was wrong.**

- **Player values:** the passer gets the dropback's whole EPA and the targeted receiver gets the same EPA (`war/ratings.py:62-77`, then `touch`, `:80`). Linemen and defenders also get plus-minus on that EPA.
- **Forecast:** built from those unsplit rates (`war/run.py:254-255`, `:265`). `forward_points` and the saved history's `season_points` are unsplit too (`war/sizing.py:92-94`, `war/run.py:777`).
- **Season board:** only here is it split 50/50. `war/split.py:202-207` overwrites `war_season` for QB, WR and TE in the board file.

So "WAR splits a pass 50/50" is true of one printed column.

**(b) F1129.** The code is fixed. Run defense counts tackles for loss on run plays only by default (`voe/values.py:126-130`, `:170`; `voe/run.py:487`; commit 66653948). WAR reads version 3 of VOE's job values, commented as runs only (`war/data.py:40`). Sacks still count as pass rush. My "published run defense counts sacks" is out of date. I did not open the saved outputs.

## 3. Their strongest point against me

**Sack split at the pressure (F9, F40, F41).** It breaks "free data can't split a play" for one case: we can value a step, and after-pressure followed the QB, out of sample. It survives in part: F40 is old provider only and not forecast-tested, and it doesn't say which lineman lost.

**Pairings (F1019, F1284, H356, H360).** These break "not so far" on interactions. What survives: they are small or descriptive, none splits credit, and F1019 isn't a forecast. H356's gain also came with the other regular tackle.

**Lineman absences (F500; also F1190, H374).** These break "the quarterback absence is the clear exception". What survives: unit effects, injuries cluster (F500), and announced absences moved pressure +0.02 against +0.85 unannounced (F590).

## 4. Round 1 claims that `held.md` contradicts

- **"Zero kinds of change were clean enough."** Contradicted as I wrote it. One method recovered three known absence effects, weakly (I1173), and QB and lineman absences show effects (F633, F653, F500). The zero belongs to one table and its yardstick (I1174, I1195), not to natural experiments.
- **"Not so far" on interactions.** Wrong. Interactions have been found (F1019, H360, F1284; I1119, small and flagged).
- **"A flexible model doesn't help."** Too broad. A small neural net beat a lasso by 0.59% (H274). That was a forecast, not a credit split.
- **The 50/50 split and the sack-counting run defense:** wrong and stale, as above.

## 5. Concede and hold

**I concede:**
- A play can be split by **stage**, and some stages follow a player.
- Some interactions are real.
- Non-QB absences can be measured.
- Paying QB and receiver the whole play is what WAR's values and forecast do, and nothing I read shows it is right.
- "Credit follows the man" holds better for named defensive events than I implied (F9, F1144).

**I hold:**
- An unnamed job on one play can't be assigned to a man (I485, H233, F446). A shared pot is the honest answer.
- Real is not the same as pays. Composed and learned splits have not beaten the simple numbers (F513, F47, F1013, I814).
- Run stuffs and 8-yard runs can't be given to line or back yet (F1285).
- Rules that change with the data provider are a standing risk (F45, F522).

**The one test that would convince me of the stage split:** lock it, then run it on next season's roster changes. Value each player from earlier seasons only, with the provider handled, and add up each new roster. It must forecast pass offense and defense better than both today's numbers and a plain pressure-rate version, interval above zero on 2019-2024, not reversed on 2016-2018. First plant a gain of the size expected and show the test finds it. If it can't, the answer is "can't see".
