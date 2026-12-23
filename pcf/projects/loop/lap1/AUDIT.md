# Audit of lap 1 (Opus, 2026-12-22)

The CEO: "What is your audit of this most recent scrimmage run?" Code and output: [`recheck/`](recheck).

**In one line:** the result stands (nothing beat the line), the seal on 2026 held, and the checking worked. Two of the tests were broken, though, and both were found by hand after the fact.

## What held up
- **No leak.** The tries read nothing from their own week or later, and nothing from 2026. `scorer/` was unchanged during the search.
- **Numbers reproduce.** Opus reran ten tries on 2024 and two on 2025: every gain matched the log.
- **Rare things could be seen, if big.** An edge of 10 points on about 200 lines passes the search bar 92% of the time, 5 points half the time (`rare.txt`). The searcher had doubted this.
- **The log was honest:** it reported the empty gate pass against itself.

## What broke
| Fault | Effect | Fixed |
|---|---|---|
| Try 14 (a player's own Questionable tag) left "no tag" blank, so the tag was never compared with anything | H295's first test was void | Rerun as try 35: -0.04%, 0 of 19 copies. The verdict stands. No other try has the fault (`blanks.txt`) |
| The lift check compared a receiver with an average that already held his QB | It read "nothing" where there is something | Redone: lift is real |
| A forecast with no 2025 values passed the gate | A false pass | Caught by the searcher |
| Opus's own coach table held only season openers | One ranking was meaningless | Caught and fixed before it was used |

## What it cost
See [`COSTS.md`](../COSTS.md). The search itself was the smallest part; the managing chat was the largest.

## What can't be said
- One lap proves nothing about the loop. 2025 weeks 1-13 has now been read five times for props, so it's a weaker gate next time.
- Edges under about 4 points may exist and weren't visible.

## Does the loop provably serve our goals?
**Not yet.**
- **For:** the pilot that led to it found a gain on carries that held on unseen seasons (+1.21%). It uses free data only, and an honest "no" costs little.
- **Against:** no gain for betting so far, and no test that the loop finds something when there's something to find.
- **The keep rule doesn't fit betting.** "Two of three laps must hold" would drop the loop about 97% of the time if each betting lap has the 10% chance the card gave it.

**The proof we can buy: a hidden plant.** Opus hides a made-up edge of known size in a copy of the data, and a fresh search session looks for it without being told. If it's found, the loop can find; if not, an empty lap means little.
