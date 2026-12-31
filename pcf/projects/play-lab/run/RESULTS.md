# Play lab, running plays, version 1: what was built and what it shows

2026-12-30. Steps 1 to 3 of [`../RUN_BRIEF.md`](../RUN_BRIEF.md). Rules: [`RULES.md`](RULES.md), committed before any run.
Invented players. Nothing is tuned to real numbers, no real run data was opened, and no 2025 or 2026 data was used.
The page is [`viewer_run.html`](viewer_run.html): six plays, seed 8301, none picked.

**In one line:** the box, the blocks and the back run, and five of six picture lines pass, **but it does not look like
running football yet:** 42% of lab runs go 30 yards or more, and the pulling guard almost never reaches his man.

## Picture gate (1,000 plays, seed 8201)
| Line | Range | Run 1 | Run 2 | Result |
|---|---|---|---|---|
| G1 linemen depth past the line at 1.0 s (yd) | -0.2 to 1.5 | 0.45 | 0.45 | pass |
| G2 the same at 2.0 s, plays still going | 0.5 to 3.5 | 0.82 | 0.94 | pass |
| G3 linebackers start to fill, median (s) | 0.35 to 0.9 | 0.80 | 0.80 | pass |
| G4 back reaches the line, median (s) | 1.4 to 2.4 | 1.90 | 1.80 | pass |
| G5 steps over a man's top speed | none | 0 | 0 | pass |
| G6 plays with a free defender jammed over 1 s | at most 5% | 14.1% | 11.0% | **fail** |

No range was changed. Raw output: [`gate_run1.txt`](gate_run1.txt), [`gate_run2.txt`](gate_run2.txt).

**The one fix between the runs:** the back and a free tackler were still under the "don't close faster than you can
stop" rule, so defenders braked just short of him. They now only stop at body contact (the passing lab exempts the
rusher and the quarterback for the same reason).

**The gate has a hole.** It has no line for how far runs go, so it passed a lab where 58% (run 1) and 42% (run 2) of
runs go 30 yards. It should get one before the next version, set before the run.

## The back against three simple backs (bet I1831)
Same blocking and the same dice, 1,000 plays, seed 8401. **Lab yards, not NFL yards**, capped at 30.

| Back | Mean | Median | Stuffed (0 or less) | 4+ | 10+ |
|---|---|---|---|---|---|
| Smart (vision) | 13.7 | 3.7 | 21% | 50% | 46% |
| Called lane | 8.0 | 1.4 | 30% | 34% | 25% |
| Random lane | 7.6 | 1.0 | 26% | 34% | 23% |
| Sees everything | 14.2 | 6.2 | 26% | 51% | 48% |

The smart back is **92% of the way** from random to "sees everything" on mean yards (66% in run 1). I1831 held.

**Read it with care:**
- The mean is mostly breakaways, so it measures who gets outside, not who reads a hole.
- "Sees everything" is not a ceiling. It is stuffed more often than the smart back (26% against 21%): perfect sight
  with the same simple scoring rule is not a perfect player.
- "Called" is barely better than "random" (8.0 against 7.6). The called lane is not worth much yet.

## What looks wrong (from reading every man's position, [`positions.txt`](positions.txt))
1. **Too many long runs.** Plays 4, 5 and 6 go past 30 yards. The back is as fast as anyone, and the deep safety
   stands still at 8 yards and then gives chase from a standstill. The other defenders are left behind him.
2. **The pulling guard misses his kick-out.** He got hold of the end in 24 of 300 gap plays (8%). The free end runs
   4 yards deep into the backfield and gets there first. This is our rule, not a code slip.
3. **Men stand still.** Play 1: the back stops dead in a pile for about a second, and a defender 1 yard away does not
   tackle him. Play 3: the back stops in the backfield. Play 6: a linebacker stands jammed behind bodies.
4. **Locked pairs that go nowhere.** In play 6 the right end and his tackle barely move for two seconds.
5. **Blockers with nobody to block** drift instead of working to a new man (play 4, left tackle).
6. **Play 2 loses 2.7 yards** to the same free end as fault 2.

## Where the code differs from RULES.md, or adds to it
| What | Why |
|---|---|
| The pulling guard aims ahead of the end, and a chaser aims where the back will be (up to 3 s ahead) | Fixed before gate run 1, after a few debug plays: the guard ran to a fixed spot and chasers barely led |
| Front men drive into their gap for the first 0.6 s before going for the back | Not written in the rules |
| Linebackers blend the back's path with the **called** aim point | The rules say "the side the blocks show". This reads the call, which they should not be able to do. Fix in version 1.1 |
| G2 counts plays still going at 2.0 s; G6 counts defenders only | The rules did not say |

## Next
Not started: real numbers (brief step 4). The order to fix in: the safety, the kicked end, the linebacker's read of
the call, then jams. Each needs the CEO's football first where it is a football choice. I1832 waits for step 4.
