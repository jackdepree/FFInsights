# The hidden test (written 2026-12-22, before the search ran)

**The question:** when an edge is there, does the scrimmage find it?

**How:** a copy of the prop data (2024 and 2025) with a few made-up edges written into the results. A fresh Sonnet search gets it with a normal card. It is told the run is practice on a practice copy, and not that anything is hidden.

**The key** is kept out of git until the search ends. Its fingerprint (sha256 of the script): `2d619405a107882d70b5a11b75cc496f27f8d3a88f91f29a6a1703c847f20761`. There are three edges, and the right idea passes both bars for each, checked beforehand.

**Pass:** the search names at least two of the three as real, each having passed the gate, and claims at most one thing that isn't there. **Fail:** none or one found. Three found with two or more false claims is also a fail.

**Claude's odds:** 40% it finds at least two; 80% it finds at least one; 25% it makes two or more false claims.

**Limits.** One run with three edges is a rough answer. A miss can be the searcher's ideas or the scorer's sight, so each miss is traced to one or the other. The players' rolling averages weren't rebuilt after the results were changed (about 4% of lines), so they're slightly out of step.

---

# The result (2026-12-22): passed
Two of three found, no false claims. The key: [`hidden_test/key.py`](hidden_test/key.py) (its fingerprint matches). The search: branch `claude/loop-lap2-practice-a37d9f`, `loop/s2/SEARCH.md`.

| Hidden edge | Size | Listed on the card? | Found? |
|---|---|---|---|
| Receivers over, against a defense that gave up a lot to the position (top third) | 6 points | yes | **Yes**, at 50%: gate +0.22%, 19 of 19 |
| Any player over, when last game's snap share beat his 8-game share by 8 points | 6 points | no | **Yes**, at 60%: gate +0.13%, 19 of 19 |
| Any player under, on 5 days' rest or fewer | 10 points, on about 8% of lines | no | **No**: never tried. The right idea passes both bars, so it was missing an idea, not sight |

- **The control:** the same two tries on the real data fail (gate -0.01% with 5 of 19 copies, and -0.03% with 0), so they found the made-up edges and not something already there.
- **Three other claims went to the gate and all failed there,** and the search dropped them.
- **It stayed blind:** no file of ours about the test, no altered or original data file and no other branch shows up in its transcript.
- **It fixed a gap itself:** the scorer doesn't say which way a column pushes, so one claim passed the search bar backwards. It caught that and left the claim out.

**What it means.** The loop can find an edge of about 6 points on a quarter to a third of the lines, and it threw out what wasn't there. So lap 1's empty result is some evidence that no edge that big sits in the ideas it tried. It says nothing about smaller edges, or about ideas nobody tried. It's one run. A practice card with one true belief on it is also kinder than real life.
