# Lap 1's search: the instructions

For one Sonnet session. Read [`CARD.md`](CARD.md) whole, then `scorer/README.md` sections 1-3 and 5, then `scorer/DATA_DICTIONARY.md`.

**The job:** find something that beats the closing line on player props. At most **40 scored tries** on the search stage, at most **five** on the gate, at most **two** frozen. Never open anything from 2026. Never edit `scorer/`.

**Order**
1. **H291-H296** and their plain twins (I1092-I1097), about 28 tries. One try, one claim, so a pass says which claim did it. Try each translation on the card before a second form of any.
2. **Your own ideas** from the card's starting points, about 12 tries.

**Rules**
- Before each try, write one line in `SEARCH.md`: the claim, which way it should push, and your odds. Then run it. A result that contradicts the direction you wrote isn't a pass for that claim.
- An error or a rejected file doesn't count as a try. A rerun with a changed setting does.
- No tuning by hand on 2024: two forms of one claim at most, unless the first passed.
- The random bar: 20% of random columns pass the search stage. Say so beside every pass.
- The gate goes to the best five by the search's gain, at the end, all at once.
- A claim about football gets a second answer, apart from the money: **is it real?** Measure it on player games from 2016 to 2024, without lines, with an interval and shuffled copies. One cheap check each for H291-H294 and H296. H295 is about the market, so its check is on the lines: is the closing line's error larger after a Questionable tag than after an Out? These don't count as tries.
- Every "nothing there" on those checks gets a planted effect, to show it could have been seen.
- Split a result by quarterback, position or stat only to describe it, never to rescue it.

**Leaves behind, committed on the session's branch, not pushed:** `tries/`, `real/` (the football checks), and `SEARCH.md`: every try in one table (claim, direction, odds, gain, copies beaten, the quarter that moves furthest, pass or not), the gate's results, the football answers, what's frozen and its file's hash, what looked good and died, and what the scorer couldn't see. Don't write to `HUNCHES.md` or `IDEAS.md`: the strategy chat does that.

**Notes from the scorer's review**
- `joined_this_season` is also 1 for rookies (about 40% of those rows): `years_exp` tells a new veteran from a rookie.
- `top_tgt_out` is 1 on about 5% of team-games, and there are 50 to 60 real QB changes a season. Expect wide intervals there, and say so.
- H294's backup is an expected QB other than the team's main passer of its recent games. The starter returning doesn't count.
- H291 scores each QB on earlier games only. Names picked after the fact aren't a test; how the CEO's four rank is a description.
- The open-to-close move was already seen on 2024 and 2025: label any try built on it as not blind.
