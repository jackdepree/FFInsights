# Gaps in what we know, found by code

Made by `gaps.py`. A list to think from, not a verdict.

## 1. Built, but no finished project reads it

- `player-pace-retro`: 0 planned reader(s). Between seasons: each player-season's on-field pace over expected and pass rate over expected, and his...
- `context-v2`: 0 planned reader(s). The CEO's kickoff, 2026-11-20, after skill-over-expected's H84: "I am just disappointed that this expert can...
- `vacated-offseason`: 0 planned reader(s). Between seasons (the CEO, 2026-11-24): after departures, free agency and the draft, each stayer's next-season...
- `roles-archetypes-v2`: 0 planned reader(s). A revision of roles-archetypes, kicked off 2026-12-09 on the CEO's go ("Okay, yeah, we can kick off the roles...
- `draft-slot`: 0 planned reader(s). What a draft pick causes (retro 11's pitch B, from docs/COMPLEX_METHODS.md; picked by the CEO 2026-12-10:...
- `coaching-choices`: 1 planned reader(s). What a play-caller's decisions cause (retro 11's pitch C, from docs/COMPLEX_METHODS.md; picked by the CEO...
- `war`: 6 planned reader(s). What every player is worth, in points and wins, in one currency across positions (the CEO, 2026-12-13: "the...

## 2. We looked and couldn't tell

84 findings and ideas, 40 hunches. The newest of each:

- F1305: An offense's edge on its opening drives is noise for a team
- F1300: A quarterback's throw depth is less his when the offensive coordinator changes: its season repeat falls from +0.59 to +0.22
- F1285: A joint split of run credit can't yet say whether the line or the back owns a stuff or an 8-yard run
- F1284: Defenses put fewer men in the box against a two-way tight end
- F1283: A back's broken tackles and yards after contact follow him to a new team; his yards before contact beside his teammates' aren't shown to
- F1282: A back doesn't gain more beside a more running QB within a season, with the call held
- F1267: A new QB's lift doesn't move a receiver's season projection by enough to see
- F1265: Yards after a short catch over expected are mostly the receiver's (pooled; movers alone can't say)
- F1262: A quarterback-coach pair's own part isn't shown (yards a target above the receivers' work with other passers)
- I1248: player Take the team's part out of a quarterback's value, read from how his team's other quarterbacks did
- I1247: player Part of a back's run belongs to a running quarterback
- I1246: player Who changes a run when he changes: the back, the line, the quarterback, the caller, each swapped while the others stay
- H369: What a top receiver gives beyond his targets, in this order: "Coverage Gravity & Drawing the Safety (Highest Impact)", "Quarterback Comfort &...
- H368: Who earns a normal 5-yard run: "the offensive line carries the largest share of the credit (~45%), followed by the running back (~30%), the play call...
- H365: Most of a running quarterback's value is what his legs open up: "the indirect gravity accounts for roughly 60% to 70% of the total offensive lift,...
- H362: Clear-out routes help the throws underneath: "A fast outside receiver runs a vertical streak at full speed to carry the cornerback and safety 25...
- H359: Stops in a light box are the linebacker's own: "High solo stop rate in two-high safety shells (6-man boxes) where no extra defender is rolled down."...
- H355: Tackles for loss are the scheme's: "Because tackles for loss (TFLs) often rely on scheme or unblocked blitzes, evaluating run defense is better done...
- H347: Cushion is the scheme's and the alignment's: "I am 40% confident that cushion comes from scheme and alignment rather than separation."
- H344: What follows a receiver the least: "I am 20% confident that target share, screen share, and drop share follow the receiver the least."
- H341: The older data values players just as well as the new: "I want to see if our nuanced and powerful and simple metrics and methods like how often a...
- H334: Some stars go unnoticed, because the box score doesn't track what they do: "Some stars go unnoticed based on the box score because of the nature of...
- H322: When rushers outnumber blockers, a fast pressure belongs to the play caller: "the credit goes to the play caller when pass rushers exceed blocker...
- H321: The play caller sets the read order the QB must follow: "The play caller dictates the read order that the qb must follow"

## 3. It worked, and nothing uses it yet

- I1256: combine qb-talent in the quarterback's seat of WAR's weekly forecast (the CEO's question, 2026-12-26)
- I1099: project A poor run defense raises the opponent's carries beside our team carries forecast (yards a carry allowed, last eight games)
- I560: project QB carry share beside qb-talent's designed runs on QB rushing: is it already held? (F561)
- I342: project Rookies' level, not their slope (player-opportunity's build, F349: rookies are under-forecast by about 0.15 opportunities a game in both...
- I431: project Rung 0's cone from earlier seasons' misses (game-replay's build, 2026-12-02: the normal is humped in the middle, 83% coverage): empirical...
- I214: project Two taxes: the weather's and the schedule's (environment#F157: the schedule facts carry about a third of the yardstick gain): save the tax as...
- I612: project The plain twin of F594: the passer's and receivers' own earlier depth of target beside context-live's air-yards expectation gets the...
- I961: project A QB rushing row for player-opportunity (his carries per team game), so I710's carry share has a row to be tested in
- I1060: project The QB rushing row's carries as an input of the QB rushing yards forecast (I961's row; F952: +2.8% added to today's forecast, without a pass...

## 4. Findings by position and question

| Position | Forecasts | Whose is it | Causes |
|---|---|---|---|
| Quarterbacks | 86 | 38 | 9 |
| Backs | 64 | 31 | 9 |
| Receivers | 65 | 45 | 4 |
| Tight ends | 41 | 18 | 2 |
| Offensive line | 39 | 23 | 10 |
| Pass rush and front | 18 | 12 | 5 |
| Linebackers | 5 | 8 | 1 |
| Corners and safeties | 5 | 10 | 1 |

## 5. How often each kind of idea has held (Claude's ideas, retro 16)

- combine: 3 of 4
- football: 7 of 20
- column: 4 of 34
- method: 1 of 13
- range: 0 of 1
