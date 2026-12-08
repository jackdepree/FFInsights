# Night batch D9 (retro 9's dreams: I600-I607, I610): odds and pass rules, written before any run (2026-12-07)

The odds and sizes in **Odds** are the ones in `IDEAS.md` (written at retro 9). Odds marked "second outcome" are written now (W32). Nothing below was run first. Looked at before writing: earlier code, column names, positions, which seasons carry man/zone charting and which positions participation forecasts. **No QBR value has been read.**

**Common to every idea:** test seasons 2019-2024 unless said; every fit on earlier seasons only; every script starts with `seal()`; gains per season saved; all fits are lassos or ridges with no seed, so the five-seed interval doesn't apply; a tie (a 90% interval that includes zero) goes to the simpler side. A "gain" is the share of squared error removed.

## I600: a QB's carry share against his group

**Odds:** 30% the group-relative share clearly beats the raw one; +0.3% (80% −0.3% to +1.0%).

- **The group:** roles-archetypes names no QB role, so the group is **all QBs** (the fallback N16 used where there is no role). This is the position-group form, not a role form.
- **Raw:** his carries over (attempts + sacks + carries), his previous 16 games with 5+ attempts, at least 4 (F561's own-QB form).
- **Group-relative, shrunk:** `n / (n + k) × (his share − the QBs' average that week)`, n his dropbacks and carries in the window, k estimated on earlier seasons only. A QB with no history gets 0 (the group's average).
- **Pass:** on the QB rushing board, next game, the forecast with the relative share beats the forecast with the raw share (90% interval above 0), and the relative share beats all 19 copies against the crude forecast.
- **Reported:** each beside the experts; the shrunk share without the group taken off (is any gain the pull or the group).

## I601: the replacement's value

**Odds:** 20% it clearly adds beside Elo; +0.1% (80% −0.5% to +0.6%). **Second outcome** (unit EPA): 20%; +0.1% (80% −0.4% to +0.8%).

- **Who replaces (known before kickoff):** per position group (QB, RB, WR, TE, DL, LB, DB), the usual snap share (last 3 appearances) of players listed Out or Doubtful is poured into the available players of that group with a usual share under 50%, in order of usual share, each up to 100%.
- **Value:** the share poured × the replacement's last-season VOE value, by shipped job (qb, back, receiver; rush, run_d), home and away.
- **Pass (margin):** beside Elo, next game's margin, walk-forward, season-weeks resampled: 90% interval above 0.
- **Second outcome:** each team's offensive EPA a play in the game, beside its team-efficiency rating and the opponent's defensive rating: own offense's and opponent defense's replacement values.
- **Reported:** beside Elo and the change flags (the eighth look's base); the missing value in the same frames; replacement and missing together; for skill players, participation's forecast rise in share as the replacement rule.

## I602: the head coach's man rate plus the secondary's coverage value

**Odds:** 30% the pair clearly adds; +0.3% (80% −0.3% to +1.0%). **Second outcome** (margin beside Elo): 12%; 0.0% (80% −0.4% to +0.4%).

- **Man rate:** this game's head coach's team's man rate over expected in his latest completed season as a head coach (charting from 2018; a coach with none gets 0).
- **Coverage value:** VOE's last-season `cover` values over this week's lineup, snap weighted.
- **Target:** the defense's EPA a pass allowed over this game and its next 2 (regular season).
- **Base:** team-efficiency's `def_pass` rating going into the game. **Tests 2020-2024**, fit from 2019 (the first season with a coach's man rate), not 2019-2024.
- **Pass:** both added together beat the base (90% interval above 0, team-seasons resampled) and beat 19 copies (shuffled among teams within week).
- **Reported:** each alone.

## I603: an absence matched on form

**Odds:** QB 45% a clear cost once matched; −0.06 EPA a play (80% −0.12 to 0.00). Backs 20%; −0.01 (80% −0.04 to +0.02). **Second outcome** (margin, QB): 55%; −3 points (80% −6 to 0).

- **Absence:** the team's main passer (most dropbacks) or lead back (most carries among backs) over its previous 3 games of the season takes no offensive snap. Needs 3 earlier games that season. Regular season 2016-2024.
- **Matched games:** the same team, the same or an adjacent season, no absence of that position, with last-8-game offensive EPA a play within 0.04 of the absence game's; the 8 nearest at most. An absence with no match is dropped and counted.
- **Measure:** the team's EPA a play in the absence game less its matched games' mean; 90% interval from resampled team-seasons.
- **Pass:** the interval is below 0.
- **Second outcome:** the same difference on the game margin.
- **Reported (obvious check):** the unmatched before-and-after (the game less the last-8 EPA); the difference adjusted for the opponent's defensive rating.

## I604: depth as safety stock

**Odds:** 25% depth clearly softens the miss; +0.5 points of margin per sd (80% −0.3 to +1.3). **Second outcome** (unit EPA): 20%; +0.005 EPA a play per sd (80% −0.005 to +0.015).

- **Groups and starters:** QB (1 starter, job qb), backs (1, back), receivers WR+TE (4, receiver), front DL+LB (7, rush + run_d), by usual snap share.
- **A starter out:** one of those is listed Out or Doubtful.
- **Depth:** the mean last-season VOE value of the first two available players behind the starters. The wording was "second and third players", which is the same for QBs and backs; for receivers and the front those are starters, so the literal form is reported beside it.
- **Measure:** margin less Elo's forecast (from the team's side) on depth, in sd units, group means taken out; season-weeks resampled; 19 copies of depth shuffled among teams within season-week and group.
- **Pass:** on starter-out team-games, the slope's 90% interval is above 0 and it beats all 19 copies. **It is only a buffer** if the slope is also clearly larger than on team-games with all starters in (reported either way).
- **Second outcome:** the unit's EPA a play less team-efficiency's expectation (offense for QB, backs, receivers; EPA prevented for the front).

## I605: bottom-up with Elo's preseason prior

**Odds:** 20% F585 breaks (a tie or better); −3% against top-down (80% −6% to +0.5%). **Second outcome** (team's offensive EPA a play, bottom-up plus the prior against top-down): 25%; −3% (80% −6% to +1%).

- **Prior:** each team's Elo rating before its first game of the season (Elo's own preseason rating), home and away.
- **Primary:** bottom-up with VOE (the seventh look's frame) plus the prior, against top-down fit from 2016.
- **F585 breaks** if the 90% interval of that gain includes 0 or is above it.
- **Reported:** without VOE; what the prior adds to bottom-up; the prior alone against top-down.

## I606: the market overreacts to the injury report

**Odds:** 12% clear and beats its copies; +0.2 points per sd (80% −0.2 to +0.6). **Second outcome** (a team's offensive EPA a play against the market's expectation): 8%; 0.000 per sd (80% −0.006 to +0.006).

- **Measure:** (home margin − closing spread) on (home missing value − away's), shipped VOE jobs summed, 2019-2024, season-weeks resampled; 19 copies shuffled within season-week.
- **Pass:** slope above 0 (90%) and above all 19 copies. Positive means the team missing more beats the spread.
- **Second outcome:** a team's offensive EPA a play, less a walk-forward fit on closing spread and total, on its own offense's missing value less the opponent defense's.
- **Reported:** the market plus missing value as a walk-forward forecast; how often the team missing more covers, in the top fifth of gaps.

## I607: ESPN's QBR as a QB input

**Odds:** 25% it clearly adds; +0.2% (80% −0.3% to +0.8%). A player idea, so no second outcome.

- **Input:** his QBR over his previous 8 regular-season games, weighted by QB plays; games of earlier weeks only.
- **Base:** participation plus qb-talent's next-game forecast (F535's form, N14's code), passing board, next game.
- **Pass:** 90% interval above 0 over that base, and above all 19 copies.
- **Reported:** beside the crude forecast and participation alone; range score; coverage of the input on played and unplayed rows.

## I610: team inputs scored below the margin

**Odds:** 35% VOE's sums clearly add on a team board; +0.4% (80% −0.2% to +1.2%). The missing value (written now): 15%; 0.0% (80% −0.4% to +0.5%). **Second outcome** (margin beside Elo): 10%; −0.3% (80% −1.0% to +0.4%).

- **Inputs:** (a) VOE's job sums: own qb, back, receiver and the opponent's rush, run_d; (b) the missing value, the same jobs.
- **Boards:** team yards, next game and rest of season (yards allowed is the same forecast mirrored).
- **Pass:** on either board, beside the crude forecast **and** beside every expert group, the 90% interval is above 0 and the gain beats all 19 copies. "Beside the experts" is the obvious-input check.
