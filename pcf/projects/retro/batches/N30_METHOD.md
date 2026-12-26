# N30: method for H333, H335 and H336

2026-12-24, written and committed **before any outcome was read**. The plan is [`N30_PLAN.md`](N30_PLAN.md); where it left something open it is settled here, with the reason. Changes after this go in the log at the bottom, both versions are reported, and this first version decides.

**Read so far:** table and column names, the position labels, the injury report's label counts for 2023, and the earlier natural-experiments files (method, scripts, change table's columns). No rate, share or injury outcome has been split by anything.

## Shared
- Regular season, 2016-2024, filtered at the read; `pcf.core.seal.seal()` in every script. Contracts: signing year, cap share and player id only (never the year-by-year history). Contracts signed before 2016 are used, because they were in force in 2016.
- **Starter:** mean snap share on his side of 50% or more over the team's last 4 games that season (2+ played), as in natural-experiments. Positions from the weekly roster: QB, RB (FB), WR, TE, OL, DL, LB, DB.
- **Health or suspension:** listed Out or Doubtful; on a reserve list (RES, PUP, RSN); inactive (INA) with an injury on that week's report; named hurt in the play-by-play in the team's previous game; or roster status SUS. A missed game with none of these (healthy scratch, benching, trade, unknown) is never counted as "out".
- Seeds 20261224. Rows are sorted before every group and draw. Intervals are 90%, 2,000 resamples. All three tests compare things that happened. **None of them randomizes anything, so each result says "goes together" unless stated otherwise.**

## H333: some stars lean on teammates

**Stars.** Absences in 2017-2024 (2016 is only the look-back: the plan asks for the last completed season, and 2015 is outside the seasons allowed).
- Groups: WR, TE, RB, interior rushers (DT, NT), edge rushers (DE, plus an OLB with sacks + QB hits on 1.5% or more of his pass snaps in the window; off-ball linebackers aren't rushers).
- **Window:** season `s-1` plus season `s` before the first game of that unit's absence. **Starter pool:** players of the group with 4+ games and mean snap share 50%+ in the window; an RB also counts if he led his team in carries in the window's latest season.
- **Box rank:** percentile in the pool of the natural-experiments box score a game. **Value rank:** percentile in the same pool of our saved value for `s-1` (WAR `forward_points`, else VOE job values; the two sources ranked apart).
- **Star:** box rank 0.75 or more. **Leaner:** a star whose value rank is at least 0.20 below his box rank. **Full star:** value rank 0.75 or more and not a leaner (the plan's two definitions can overlap at the very top; the 20-point gap takes the player). Stars in neither, or with no value, are left out.

**Teammate links.** Receiver (WR, TE): `QB`, `receiver` (another of his team's top three WR/TE by targets a game). Back: `QB`, `lineman` (a starting OL). Rusher: `rusher` (another starting rusher). A key teammate is judged over the games he played for this team in `s` and `s-1` (4+ games), so that week 1 injuries count: top three by targets, OL or rusher with 50%+ snaps; the QB is the team's passer with the most starts in season `s`.
- **Out:** that key teammate did not play (QB: did not start) for health or suspension. **In:** every key teammate of that link played. Other games are dropped for that link.

**The number.** For each unit (star, season, link), over games where the star played for the team:
`delta = (rate with out − rate in the same season's in games) / usual rate`.
- Rate: receiving yards a target; rushing yards a carry; sacks + QB hits a pass snap (participation; a sack also counts as a hit, as in the box score).
- **Opponent held:** each game's rate less (what that opponent allowed per chance in its other games that season, less the league's mean that season). For backs the allowed rate is on RB carries.
- **Usual rate:** his rate over `s-1` and the in games of `s`.
- A unit needs, on each side, 5 targets, 10 carries or 25 pass snaps; 3+ in games; and a usual rate on 20 targets, 40 carries or 100 pass snaps.
- Weight: `n_out × n_in / (n_out + n_in)`, in games.

**Pooled gap** = leaners' mean delta less full stars' mean delta, taken within each position group and averaged over groups by the leaners' weight (a group needs both kinds). Link units are stacked; the bootstrap is **by player**. Negative = leaners lose more.
- **Held** if the pooled gap is below zero and its 90% interval is too. Each link is reported alone and decides nothing.
- **Cap: 15% of usual rate.** Smallest visible = 2.49 × SE (80% power, 90% two-sided interval), with SE the larger of the spread of the gap over 500 circular shifts of each unit's out/in labels and the median player-bootstrap SE on those shifts. Above 15: "couldn't see it", and the real gap is never computed.
- **Fake dates** (if run): in games only, a fake out block of the unit's real length (leaving 3+ in games), 500 draws. Pass: at most 15% of draws clear zero, and the mean fake gap is under 3.75%.
- **Planted:** −15% on leaners' out games (fake draws: share found, 80% wanted; real table: the estimate must move by 15).
- **The CEO's five** (Gibbs, Cook, Chase, Carter, Mafe) are read after the verdict, one line each: group at each season, and rate with and without each link. They set nothing.

## H335: a slump raises injury risk

**Slump.** For each team, side and game `g`: points added a play (`team_game.efficiency`; for defense, what the opponent's offense added), each game less the opponent's mean on the matching stat over its previous 16 games (8+). `recent` = mean of the team's 3 games before `g`; `older` = the 16 before those (8+; crosses seasons; this puts the sample in 2017-2024). Slump = how much worse `recent` is than `older`, divided by its standard deviation over all team-game-sides. Positive = deeper slump.

**Who.** Starters (all eight positions) of game `g` who play it, with the team having a next regular-season game. Excluded: any injury on the report for game `g` or the team's 3 games before (report or practice injury, or a status; "Illness" and "Not injury related" are not injuries), or named hurt in those 3 games (a new injury can't be a continuation).

**New injury:** named hurt in game `g`, or misses the team's next game for health (above, illness-only excluded; suspension doesn't count). Reported beside: without in-game mentions after which he played half his usual snaps in that game.

**Model.** Linear probability: injury on slump, position, age and age², usual snap share, past injuries (team games in the previous 16 where he was named hurt or out for health), week dummies, season dummies. The effect is the slump coefficient as a share of the mean injury rate ("% more injuries per 1 SD"). QBs add team pass plays, QB hits and sacks a game over the previous 3 games. Bootstrap **by team-season**.
- **Held** (all positions pooled) if the effect is above zero, its 90% interval is too, **and** it beats 1,000 shuffles of the slump between weeks within a team-season and side (share at or above the real value under 5%). Position groups beside.
- **Cap: 15% per SD.** Smallest visible = 2.49 × SE from shuffled weeks (larger of the shuffle spread and the median cluster SE on 200 shuffles). Above 15: stop that row. Planted: extra risk of 15% per SD written into the outcomes, found 80% of the time.
- **Strain, QBs only, reported apart.** (a) Over the 3 games before `g` against his previous starts (4-16): designed runs a game, scrambles a dropback, time to throw, hits-or-sacks a dropback. Each change is regressed on the slump (by team-season interval). (b) The QB slump coefficient with and without those four changes, beside position-free controls (age, snaps, injuries, week, season, pass plays): the difference and its interval. **"Strain" needs all of:** the QB risk clear, at least one of runs, scrambles or time held clearly up in slumps (hits rise mechanically, so they don't count), and the coefficient clearly shrinking. Otherwise the verdict says "goes together". Even with all three it is consistent with strain, not proof. If the QB risk can't be seen (cap 15), that is said, and (a) is still reported.

## H336: a good lineman out means more play action and screens

**Good lineman.** OL starter of this team-season (50%+ snaps over games played for the team, 2+ games in `s`; or a starter here in `s-1` and fewer games in `s`) who ranks in the top third of that season's starting linemen by **pay** (cap share of his latest contract signed by season `s`) **or** by **our value** for `s-1` (WAR, else VOE; 2017 on).
**Game.** `out`: at least one good lineman missed for health or suspension. `other`: no good lineman missed that way (an ordinary lineman may be out). Games where a good lineman missed for another reason are dropped.
**Same QB and caller.** Comparisons are inside a segment of one team-season: one starting QB, one head coach (schedule) and no offensive coordinator change (the change dates in natural-experiments' table). A segment needs both kinds of game. A play call handed off without a firing can't be seen.

**Shares over expected**, all in points. Expected = the same season's share in every **other** team's plays in the same cell (down, distance, field zone, score, time), shrunk toward down and distance. Same season, not earlier ones, because play action and screens have no earlier charted season, and only the within-team contrast is used.
- Play action and screens: share of dropbacks (FTN, 2022-2024). Runs: designed runs of all runs and dropbacks. Deep: share of throws with 20+ air yards. No kneels, spikes or two-point tries.

**The number.** Each segment's share over expected in out games less other games (plays pooled), averaged with weight `n_out × n_other / (n_out + n_other)`. **Sum** = Δ play action + Δ screens − Δ runs − Δ deep. Bootstrap **by team-season**.
- **Primary: 2022-2024**, where all four exist. **Held** if play action and screens rise, runs and deep throws fall, and the sum's 90% interval is above zero. **Partly** if the sum is clear but a sign is wrong (named). Otherwise failed.
- Beside, deciding nothing: 2016-2021 with throws behind the line for screens and no play action; any starting lineman out against full-line games.
- **Cap: 3 points on any one share.** Smallest visible for each share = 2.49 × SE (circular shifts of out/other labels inside segments, 500 draws; larger of spread and median cluster SE). If any of the four is above 3 the test stops: the claim is about all four.
- Fake dates: other games only, fake out games, 500 draws; the sum clears zero in at most 15%, mean under 0.75 point. Planted: +3 on play action and screens, −3 on runs and deep.

## Log of changes after this file
**Where the code differs from the text above.** The first two were written into the code before it first ran; none was chosen from a real effect.
1. **H333, "in":** the code counts a game as "in" when every key teammate of the link played **or missed it while on the game's roster with no health or suspension reason** (a healthy scratch or a demoted backup); a QB link still needs the main QB to start. Read strictly ("every key teammate played"), a demoted old starter would empty the in games. The strict reading was run afterwards for the smallest visible gap only (`n30_h333_visible_strict.csv`): pooled 29.5 against 28.8, the same stop.
2. **H335, strain (a):** the regression of each strain change on the slump also holds week and season.
3. **H335, strain (b)** (the shrinking) was not run, as written: the QB risk can't be seen at the cap.
4. **H333, "offense links only":** a smallest-visible number added after seeing the pooled one. It decides nothing and no gap was read.

## Addition, 2026-12-24: H333 second run, offense links only (I1196)
Written and committed **before the run**, on the rule in the last section of the strategy chat's `N30_REVIEW.md` (commit dfce03d4). **No real gap between leaners and full stars had been read**, for any link: the code had no `run` mode. What had been read: the noise numbers (the choice of links was made from them alone) and, after the first verdict, the five named players' rates with and without a teammate. Three of them are on offense; they are single player-seasons, not the gap.

- **Links:** a receiver or back with his QB out; a receiver with another top receiver out; a back with a lineman out. Stars, windows, rates, units, weights and seed as above. Pass rushers are left out and stay "couldn't see it".
- **Held** if the pooled gap (leaners less full stars, within WR, TE and RB, stacked over the three links) is below zero and its 90% interval, by player, is too. Each link is reported alone and decides nothing. Any verdict covers offense only.
- **First, fake dates and the planted 15%.** In games only; in each unit a fake out block of consecutive in games, as long as the unit's real out count. Settled here: where that would leave fewer than 3 in games, the block is shortened to leave 3, and a unit with no room is dropped from that draw. 500 draws. Pass: at most 15% of draws clear zero on either side, and the mean fake gap is within 3.75 of zero. Planted: 15% of usual rate taken off leaners' fake out games; found (interval below zero) in 80% of draws.
- **Smallest visible:** 8.9% of usual rate (already measured).
- **Also reported:** each group's own change with the teammate out, leaners and full stars apart, weighted over positions by the leaners' weight so that the two subtract to the gap.
- Claude's odds before the run (the review's copy of I1196): 25% that it holds; middle -2% of usual rate, 80% -9 to +4.
