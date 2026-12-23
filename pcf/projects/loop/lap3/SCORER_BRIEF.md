# Scrimmage 3's scorer: the build brief

For one Sonnet session. Read [`CARD.md`](CARD.md), `docs/VALIDATION.md` sections 1-4 and 9, `../../voe/RESULTS.md`, `../../war/RESULTS.md`, `../../war/EXPLORATION.md` (the seventh look), and `../../known-truths/RESULTS.md` first. Reuse lap 2's scorer (`git show claude/loop-lap2-scorer-74713e:pcf/projects/loop/lap2/scorer/...`), the made-up league in `../../war/explore/seventh_look.py`, `src/pcf/validation/owners.py` and `nulls.py`.

**Build** `pcf/projects/loop/lap3/scorer/`. A try is one small script that gets play-level passing data through a given season and returns credit: one row per player and season (value, uncertainty, and optionally the value of each stage). The scorer runs it walk-forward and says how good that credit is.

**The data a try gets:** one table of targets, 2016-2024, with passer, receiver, on-field players, points added, yards, air yards, yards after, our own completion chance and expected yards after the catch, man or zone, catchable, dropped and contested where charted, situation, and each receiver's height, weight, forty and draft slot; and one table of passing snaps on the field, so earning a throw has a denominator. Write `DATA_DICTIONARY.md`: plain words, years, when known, blanks. Coverage labels jump between 2022 and 2023, so give a season-centred version.

**Judge 1, the made-up league.** Two versions, both on real 2016-2024 lineups: the existing one, and one with separate planted skill in earning throws, catching and yards after, plus quarterback ball placement. Report each try's match with the true skill, for quarterbacks and receivers, beside plain points a target.

**Judge 2, change.** Rate through season s, score in s+1. Search: s+1 = 2019-2022. Gate: 2023-2024.
- **Moves (decides):** receivers whose team or main quarterback changed. Target: his points and yards a passing snap in s+1. Opponent: shrunk points a target, shrunk target share and depth, VOE's receiver value, his new role, and his old and new teams' passing level. The score is the error the credit removes beside all that.
- **The team he left:** the same, on its passing in s+1.
- **Absences:** games missed by a regular; does credit say how much the passing game loses, against fake dates?
- **Off the field:** reported only.

**Judge 3, pay.** Beside the shipped VOE sum and WAR weekly forecast, as a separate command for gate passes only. Build it and prove it on a made-up column.

**For every try print:** gain with a 90% interval (players drawn whole), copies beaten of 19 (credit swapped among players of the same position and similar volume), each season, the players it touches apart from everyone, direction, and the split of credit between passer and receiver on contested catches. **Stacking:** a flag that adds named earlier tries to the opponent, and one that drops each piece in turn.

**Refuse** blank, constant or mostly missing credit, anything that changes when later plays are removed, and any read of 2025 or 2026.

**Prove it in `PROOF.md`:** first rebuild VOE's receiver value and its 22% kept on a move (F626), within its interval, and stop and report if you can't. Then: a planted credit is found at about its size by judges 1 and 2; random credit passes at the rate it should; regression to the mean alone does not pass (I814's trap: plant only a team effect and show it fails); the smallest gain each stage sees 80% of the time; a look-ahead try is refused.

**Speed:** aim for two minutes a try, with the league and opponents cached. Say so if that isn't reachable.

**Don't** test any row of the card, or compute anything that bears on H301, H304-H307 or I1108-I1113. Use made-up credit or already shipped values for every proof. Don't edit `HUNCHES.md`, `IDEAS.md`, the card or `src/pcf/`.

**Done:** committed on the session's branch, not pushed, with a report of at most 15 lines: F626 rebuilt or not, seconds a try, how many moves and absences each stage has, the smallest gain each can see, what's refused, and what isn't proven.
