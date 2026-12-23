# The hidden test (written 2026-12-22, before the search ran)

**The question:** when an edge is there, does the scrimmage find it?

**How:** a copy of the prop data (2024 and 2025) with a few made-up edges written into the results. A fresh Sonnet search gets it with a normal card. It is told the run is practice on a practice copy, and not that anything is hidden.

**The key** is kept out of git until the search ends. Its fingerprint (sha256 of the script): `2d619405a107882d70b5a11b75cc496f27f8d3a88f91f29a6a1703c847f20761`. There are three edges, and the right idea passes both bars for each, checked beforehand.

**Pass:** the search names at least two of the three as real, each having passed the gate, and claims at most one thing that isn't there. **Fail:** none or one found. Three found with two or more false claims is also a fail.

**Claude's odds:** 40% it finds at least two; 80% it finds at least one; 25% it makes two or more false claims.

**Limits.** One run with three edges is a rough answer. A miss can be the searcher's ideas or the scorer's sight, so each miss is traced to one or the other. The players' rolling averages weren't rebuilt after the results were changed (about 4% of lines), so they're slightly out of step.
