# Draft slot: what a draft pick causes

> **Status:** kickoff opened 2026-12-10 (retro 11's pitch B, picked by the CEO: "The next kickoff that I would like to do is draft slot causes"). Step 1 of the kickoff is below: the usual way, two analogies and the data menu. **Waiting on the CEO's hunches**, which go here word for word. The pitch itself is in [`docs/COMPLEX_METHODS.md`](../../docs/COMPLEX_METHODS.md), §5 B.

## The usual way

Teams, analysts and dynasty players read draft capital as a measure of talent: a higher pick gets more snaps, more targets and a longer career, and draft-capital models (the rookie models behind dynasty rankings, NFL draft value charts such as Jimmy Johnson's and the Massey-Thaler surplus curves) treat that as the scouts' signal coming true. The academic side asks the causal version: does where a player was picked change how he's used, beyond how good he is? Economists answer it with a regression discontinuity: players picked just either side of a cut (the round line, or the round-1 contract with its fifth-year option) are nearly the same players, so any jump in playing time at the cut is the pick's effect, not the talent's. The best-known result is Camerer and Weber (1999) in the NBA: higher picks got more minutes than their play earned (a sunk-cost effect); later NFL work (Massey and Thaler) found teams overvalue the top picks.

## Two analogies

- **College admissions at a test-score cutoff:** students one point above and one point below a scholarship line are the same students, so the gap in their later earnings is the scholarship's effect. The round line is our scholarship line.
- **The sunk-cost fallacy in a business:** a company keeps funding the project it paid most for. A team may keep playing the first-round pick it paid for, and the question is whether that shows in snaps, and for how long.

## The data menu (plain facts; no ideas yet)

| Source | Level | Years | Main columns | Known when |
|---|---|---|---|---|
| Draft picks (`load_draft_picks`) | player | 1980 on; 6,387 picks 2000-2024 (6,109 with a `gsis_id`) | season, round (7 a year), pick, team, position, college, age at the draft; career summaries (games, seasons started, Pro Bowls, All-Pro, approximate value `w_av`, `car_av`, `dr_av`) | The day after the draft; the career summaries are hindsight and can't be inputs |
| Contracts (`load_contracts`, OverTheCap) | player-contract | Signing years through 2026; 54,222 rows | years, value, average a year, guaranteed money, cap share, draft round and overall pick; season and contract history | Our snapshot date (only the year signed is in the row) |
| Combine (`load_combine`) | player | 2000 on; 8,320 rows through 2024 | height, weight, 40, bench, vertical, broad jump, cone, shuttle; draft team, round, pick | The day after the combine |
| Snap counts (`load_snap_counts`) | player-game | 2013 on | offensive, defensive and special-teams snaps and shares | The day after the game |
| Participation and play-by-play | play | 2016 on (participation); 1999 on (play-by-play) | who was on the field; every play's outcome, EPA | After the season (participation); the day after (play-by-play) |
| Weekly rosters and depth charts | player-week | 2002 on (rosters); 2001 on (depth charts) | status, position, depth order | The start of the week |
| Player stats, NGS (receiving now signed off), PFR advanced | player-game, player-week | 1999 on; 2016 on; 2018 on | production, separation, coverage | The day after |
| Trades and transactions | transaction | 2002 on | who moved, when | The trade date |
| Our own experts | player-season | Their walk-forward histories | roles-archetypes v2 codes, VOE job values, qb-talent, aging's survival, availability | Each history's own known-at |

**What free data can't see:** the team's draft board (where a player was ranked before the pick), college film grades, medical flags at the combine, and practice reps. A pick's rookie contract is set by the 2011 wage scale, so before 2011 the contract jump at the round line was different.

## The CEO's hunches

*(to come, word for word)*
