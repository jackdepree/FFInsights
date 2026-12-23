# Scrimmage 3's search: the instructions

For one Sonnet session, on a branch cut from the scorer's (`claude/loop-lap3-scorer-798fa2`, reviewed at `24206556`). **Started 2026-12-23** (the CEO: "whenever the scrimmage 3 is ready, just go ahead"); every confidence is in. This file, the card and the logs live on `pcf/loop`: read them with `git show pcf/loop:pcf/projects/...`. Then read the scorer's `README.md`, `DATA_DICTIONARY.md` and `PROOF.md`.

**The job:** find a design that splits the credit for a pass better than VOE's receiver value does. At most 24 scored tries, in four rounds of up to six. Never edit `scorer/`. Never open 2025 or 2026.

## First, is it true?
One football check each for H301 and H304-H309, on 2018-2022 where the data allows: an interval, shuffled copies, and a planted effect to show it could have been seen. H308 and H309 use 2022 on, and man against zone is compared within a season only. The rows in `HUNCHES.md` say what each measures. These aren't tries. Do them before any try, so a check can't be bent to fit one.

## Then the rounds
1. **The catch chain (I1108), plain first.** Earning the throw, a catchable ball, the catch, the yards after, each pulled toward average by its own amount. Before 2022 "catchable" isn't charted, so the plain version uses our completion chance. Then the best outcome to feed it (I1112).
2. **Who pays:** H308's and H309's rules as versions of the chain. They need charting, so they're `--thin` and can't enter the stack. Try the nearest version that doesn't need charting beside them (a ball with a low completion chance, for example), and say that it's a stand-in.
3. **Who he is:** body type and rookies (H304-H306, I1110, I1111), and the role (H307, I1113).
4. **The exploratory one:** learned profiles (I1109), and whatever the first three rounds' misses point to.

After each round, write three to five lines in `SEARCH.md`: what passed, where it missed (position, season, volume, team change or only a passer change), and what the next round does about it. A round is written only after the last one is read.

## Rules
- One line before each try: the claim, the direction, your odds. A fresh subagent reads each round's code against its claims before it's scored.
- **What passes joins the opponent** (`--with`). At the end, `--drop-each`, and drop what no longer helps.
- **Every run has `proofs/shrunk.py` in its stack, from the first try on.** The proof showed that repeating a receiver's own points a target, which the opponent already knows, "gains" about 1%, and only the direction check stops it. With it in the opponent, no design can win that way.
- About 7% of random credit passes the search: expect one or two lucky passes in 24.
- **The gate, once, at the end:** the finished stack and at most three single pieces. It sees a gain of about 2.2% four times in five and a true 1% less than half the time. So report sizes with ranges; a fail is "not shown".
- A design using who was on the field play by play sets `NEW_ERA_ONLY = True`.
- Judge 1's match with true skill is reported for every try. A design that finds true skill better and gains nothing on moves is worth a line: it may still be the better description.
- The CEO's names (Beckham, St. Brown, McLaurin, White, Treadwell, Jameson Williams), and McVay's and Reid's offenses, are printed at the end as descriptions. They never choose a measure.

**Leaves behind,** committed on the session's branch, not pushed: `tries/`, `real/` and `SEARCH.md` with every try in one table, what each round taught, the gate, the football answers, and what couldn't be seen. Don't write to `HUNCHES.md`, `IDEAS.md` or `FINDINGS.md`: end `SEARCH.md` with a table the strategy chat can log from, one row for every hunch, idea and new pattern (id, real?, pays?, size with its range, seasons, players counted, script).
