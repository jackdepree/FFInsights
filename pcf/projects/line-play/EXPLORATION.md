# line-play: the exploration

> **Status:** run 2026-11-28, **GO** (the line's pressure is a real team trait, and run blocking is a second, separate one). Pass rules in `BRIEF.md` ("The pass rules"), written before any run (commit 53c6319). Scripts and outputs in `explore/`: `first_look` (the noise ceiling, H138, H139), `second_look` (H137, method 3, H140), `third_look` (run blocking, not pre-registered).

**What we expect** is in `BRIEF.md` (the rowing eight). Only what went against it is explained in detail below.

## The window and the data (technical calls, for veto)

1. **The years:** 2016-2024, regular season. 2025 stays the vault. Continuity is counted from 2016, so its tests use 2018-2024 (2017 for the within-five test). PFR's yards before contact start in 2018.
2. **A dropback** is `qb_dropback == 1`, with spikes out, joined to participation.
   - **Pressure** = the pressure flag, or a sack (the flag is empty on every sack before 2023).
   - Dropbacks with no flag and no sack are left out (175,139 kept).
3. **Expected pressure** is the league's rate in the same season × down × distance (3 bands) × pass rushers (3-7, or unknown) × shotgun.
   - **Over expected (poe)** = pressure minus that, minus the defense's habit (its season's mean over expected, with this game left out).
   - The 2023 provider change (F45) is inside the season cells.
4. **The line:** the offensive linemen on the field (C, LT, LG, RG, RT, G, T). A game's **starting five** = the five with the most offensive snaps in it.
   - That five is known at kickoff, not before, so a live version needs the expected starters. It's a stand-in.
5. **Continuity** (before each game, for this team):
   - snaps the same five played together;
   - games the same five started;
   - pair games: the mean over the ten pairs of starters of games both started.
6. **The simple forecast:** the line's poe over its previous 8 games, pulled toward 0 by 400 dropbacks. The 400 is a fixed guess, not fit; the build tunes it with `pcf.validation.stabilize`.
7. **Walk-forward:** every forecast is fit on earlier seasons only, and 2019-2024 are scored. Gains are shares of the weighted squared error, with 90% intervals from resampling team-seasons.
8. **The plus-minus** is a ridge per season on each dropback's poe: the linemen on the field and the passer, no intercept.
   - One strength for all seasons (1,000), picked on held-out games.
   - A lineman's value = points of pressure rate he prevents per dropback.
   - **Starters:** 60%+ of the team's offensive snaps. **Backups:** under 40%, with 50+ dropbacks on the field.
9. **Method 3's bend** is a soft minimum, −τ log(mean(exp(−v/τ))). It is the CES family written for values below zero: a large τ is the mean, a small τ the minimum. Its τ is picked on the training seasons at each step.
10. **H140's features**, all known before the game:
    - the passer's plain sack rate (pulled to the league by 200 dropbacks);
    - his sacks per pressure (pulled by 60 pressures);
    - the line's previous-8 poe.

    The passer is the game's main passer, a stand-in for the probable starter.

## The noise ceiling (first)

**Pass protection** (poe per dropback):
- **Split halves (odd against even weeks):** r 0.59 for a team-season, 0.74 stepped up to a full season.
- **Season to season:** r 0.38 (256 pairs).
- **Spread between team-seasons:** sd 4.5 points of pressure rate.
- **A single game is mostly coin flips:** the hindsight oracle (the rest of its season) removes only **+5.8%** of a game's squared error against the league average.
- **The previous-8 forecast already takes +5.0% of it**, about 86% of the room. So at the game level, any new input has under 1% of the error left to win. The CEO's sizes (1-4%) are most of the whole room.

**Run blocking** (yards before contact a carry, over the season's league average):
- **Split halves:** r 0.38 (0.55 for a full season).
- **Season to season:** r 0.44 (192 pairs).
- **Spread:** sd 0.37 yards a carry.
- **At the game level the room is near 0** (the oracle +0.16%, previous 8 +0.26%). One game's carries are too few.
- **Pass protection and run blocking are separate traits:** r −0.03 between the same line's two rates in a season.

**Fitting noise:** the ridge's held-out gain changes by less than 0.1% across strengths 300-3,000. The intervals above are mostly game-to-game luck, not fitting noise.

**A re-run changed the numbers slightly (W18).** The first run picked the starting five at random when two linemen tied on snaps. Ties are now broken by id, and two runs in a row match exactly. The fix moved results by at most 0.03 points of pressure rate and 0.02% of error (H139's rows went from 2,368 to 2,373), and changed no verdict.

## The hunches

| Hunch | The CEO | Claude | Pass rule | Result | Proposed verdict |
|---|---|---|---|---|---|
| **H137** plus-minus finds the weakest link | 30% | 25% | Backups clearly below starters, and the five's weakest adds beyond their mean | **Part 1 held:** starters minus backups +0.13 points of pressure rate (+0.08 to +0.18). But only 54% of backups are below 0 (55% with 200+ dropbacks), not "almost always". **Part 2 failed:** the minimum beside the mean −0.02% (−0.07% to +0.04%) | **failed** (real? partly: backups are worse, there's no weakest link; pays? no) |
| **H138** longer together, better | 70% | 80% | Continuity goes with less pressure, clear, nothing held fixed | **Held.** Pair games: −1.82 points per log unit (−2.46 to −1.17). The top fifth (22 pair games) allows 3.2 points less pressure over expected than the bottom fifth (4). Snaps and games of the same five agree. Games the five started, as a forecast, +0.23% (+0.00% to +0.45%): on the edge, read as a tie. As a forecast beside the previous 8: snaps of the five +0.30% (+0.10% to +0.53%), and pair games tie (+0.30%, −0.30% to +0.90%). On runs: snaps of the five +0.013 yards a carry per log unit (just clear) | **held** (real? yes; pays? small: +0.3%, under the CEO's 1-4%) |
| **H139** within the same five, more snaps together, less pressure | 30% | 35% | The slope within a five (week of season out) clearly below 0 | **Failed.** +0.08 points per log unit (−0.20 to +0.34): the wrong sign, and a tie. Within a five's season +0.15; pair games +0.27 (wide). From 200 to 1,000 snaps together: +0.13 points, against Claude's −1 point. On runs +0.02 yards (a tie). 2,373 games by 337 fives | **failed** (real? no: H138's link is between lines, not learning within one; pays? no) |
| **H140** the QB's sacks per pressure and the line's pressure as two features | 40% | 50% | The two parts clearly improve next games' sacks, or passing yards, beside the plain sack rate | **Sacks:** +0.52% (−0.19% to +1.27%), a tie. The line's part alone beside the plain rate +0.67% (+0.08% to +1.22%); the QB's sacks per pressure adds nothing beyond his plain rate. **Passing yards:** +0.37% (+0.07% to +0.67%) beside the plain rate, so the rule is met. But the plain rate itself costs −0.50% against crude, so the two parts only win back part of that. Against crude: −0.13% (a tie); with 19 shuffled copies −0.08%, doesn't count | **held as worded, flagged** (the rule is met on yards only by undoing the plain rate's loss; nothing beats crude). Real? yes; pays? the line's part, on sacks |

## The methods

1. **The line's own rate** (method 1): the previous 8 games of poe remove +4.5% of a game's squared error against the league average (+2.7% to +6.3%). That is the baseline. Its pull (400 dropbacks) isn't tuned yet.
2. **Seat racing** (method 2, the ridge plus-minus):
   - **A lineman's value is his line's, again.** Stayers repeat 0.21 season to season, movers 0.02 (479 pairs), the same as F10.
   - **The QB's part of the pressure repeats 0.38** (510 pairs), as much as the line's own team rate. That agrees with H82 (the pressure is half the QB's).
   - **The five's mean value** from the season before: alone, against the league average, +1.49% (+0.30% to +2.64%). Beside the previous 8, +0.21% (−0.01% to +0.41%), a tie.
3. **The production function** (method 3, exploratory):
   - The bend picked **the mean in every season** (τ = 100), so the soft minimum ties the mean exactly.
   - **A reading after the run** (not pre-registered) tried the other side, the strongest link (the five's best, a soft maximum). It ties too (−0.04% to −0.11%).
   - **The line adds up as its average.** It is neither a levee nor a one-star team, and the tie goes to the mean (rule k).

## Against the frame (the rowing eight)

What matched, one line each:
- the line is a team trait (0.38);
- linemen are faint and are their line (movers 0.02);
- the QB owns the step from pressure to sack (H82, again);
- continuity is small beside talent (+0.3%).

What went against it:
- **The game-level room is tiny** (5.8% for pressure, near 0 for yards before contact), and the previous 8 take most of it. The frame said "a team trait", but didn't say how little of one game it explains. Every input after the line's own rate fights for under 1% of a game's error. The season level has more room (a season repeats 0.38-0.44), so the build should score the line's rating on next season and on rest-of-season too, not only next game.
- **Run blocking is a second, separate trait** (r −0.03 with pass protection). The frame had one line. The expert needs two ratings.
- **Raw continuity is larger than expected** (3.2 points top fifth to bottom), but it is between lines, not within a line. Good, healthy lines stay together; staying together doesn't make a line better (H139). That is the CEO's own caveat in H138, measured.

## The backlog (ideas that fit this data)

- **I81** (linemen's absences on pressure; N8): not run here. Its fixed-effect design is a session of its own. The five's mean value carries the same information here (absences change the five), and it ties beside the previous 8.
- **I99** (the outcome nearest each job; N8): the line on pressure is that outcome. This exploration is its line-play part, so N8 can read it.
- **I171** (the owner split for movers): the movers' 0.02 says a lineman's own value doesn't travel. Untested here as a forecast.

## The case against

- **The starting five is the one that played.** At kickoff the starters are mostly known, but a live forecast needs the expected starters. The +0.30% for snaps of the five may shrink with that.
- **The previous-8 pull (400) wasn't tuned.** A tuned pull could take more of the room, leaving even less for the five's values and continuity, or less, leaving more.
- **H140's yards result passes the rule for the wrong reason.** It's read as held only as worded, with the flag in its row.
- **H139's test can't see learning that happens within a game or a few practices,** only across snaps counted in games. And lines that stay together for a long time are rare: few fives pass 1,000 snaps.
- **The pressure flag changed provider in 2023.** The season cells take out its level, not a change in what counts as pressure for one line against another.
- **Method 3's bend is fit on the ridge's values,** which are noisy (r 0.16 season to season). A weakest link could hide in noise this large. With real per-lineman grades (paid), the bend might differ.

## Go / no-go

**GO.** Pass protection is a real team trait: it repeats 0.38, and its previous 8 games remove 4.5% of a game's error. Run blocking repeats 0.44 between seasons. Both are real, and neither is the other.

**What the build would be** (to agree in the brief):
- **Two line ratings**, pressure over expected and yards before contact, each the line's own shrunk rate, opponent-adjusted, with tuned pulls. Scored on next game, rest of season and next season.
- **The five's mean value and the five's snaps together** as the second rung (both about +0.2-0.3% beside the previous 8).
- **No weakest link, no strongest link** (the mean ships).
- **The line's part of the sack** for the QB's and team's sack forecasts: it adds +0.67% beside the QB's plain sack rate.
