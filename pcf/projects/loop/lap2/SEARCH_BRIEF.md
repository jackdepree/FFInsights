# Scrimmage 2's search: the instructions

For one Sonnet session, on a branch cut from the scorer's (`claude/loop-lap2-scorer-74713e`). Read [`CARD.md`](CARD.md), then `scorer/README.md`, `scorer/DATA_DICTIONARY.md` and `scorer/PROOF.md` sections 3, 4 and "Not proven". The claims, word for word, are H298-H303 in `HUNCHES.md` and I1100-I1107 in `IDEAS.md`.

**The job:** find something that improves our forecast of a receiver's next-game yards. At most **40 scored tries** on the search stage and **five** on the gate. The line check only for gate passes. Never open anything from 2026. Never edit `scorer/`.

**Order**
1. **H298-H303** and I1098, H297, I1100-I1107: about 22 tries. Each claim as worded comes first, then its plain twin.
2. **Untouched tables:** list every table and group of columns in the dictionary that no try has used, and give each one plain try: about 10.
3. **Your own ideas:** the rest.

**Rules**
- Before each try, write one line in `SEARCH.md`: the claim, the direction and your odds. Write a batch of five or so, and **have a fresh subagent read each try's code against its claim before any of the batch is scored**: does it measure what it says, is anything blank or stale, is the direction right? Fix what it finds first.
- One claim, one try. A second form only if the first passed. A changed setting counts as a try; an error or a refusal doesn't.
- **By luck, about 9% of random columns pass the search and 4% the gate.** Of 40 tries, expect three or four lucky passes. Say so beside every pass.
- The gate takes the best five by search gain, at the end, all at once.
- A gain above zero means nothing alone (70% of random columns get one at the gate). Read the copies.
- Names (Kelce, Brady, the CEO's five receivers) are descriptions. They never choose a measure or its settings.
- A flat line check isn't evidence against a gate pass: it sees only effects of about 2 yards or more.

**Separation and cushion need care** (found in the scorer's review)
- Next Gen rows exist only for games with five targets. Carried forward from his last known game, separation covers 81% of receiver rows, 63% of tight end rows and 1% of running back rows: 50% of all rows the model fits on, just enough to be refused as mostly missing.
- So write them as **the distance from his position's average over earlier weeks, with 0 where he has none**, and print the share of real values for receivers and tight ends. Never write a raw 0 for separation.
- Say in the try's first line that running backs are left at 0.
- "Has a Next Gen row" is itself a sign of being targeted. For any separation try that passes, run one more with only that sign, to see which of the two did it.

**H298:** sack rate from the quarterback's earlier games, by the starter in `pregame`, beside his accuracy. **H301:** cushion against his own usual, for the claim about deep throws and 40+ yard catches; his next opponent's usual cushion, for the forecast. **H302:** the pair (expected yards, and the gap) is the claim; a pass on the gap alone is not a pass for it. **H303:** leave out men back from injury, and report them apart.

**Is it real?** Each of H298-H303 and I1107 also gets one football check, on 2016-2022 only, apart from the forecast: an interval, shuffled copies, and a planted effect to show it could have been seen. These don't count as tries. Never look at 2023 or later in them. H297 and I1098 already have checks from lap 1.

**Leaves behind,** committed on the session's branch, not pushed: `tries/`, `real/`, and `SEARCH.md`, with every try in one table (claim, direction, odds, gain, copies beaten, pass or not), what the reader caught, the gate, the football answers, what looked good and died, and what couldn't be seen. Don't write to `HUNCHES.md` or `IDEAS.md`.
