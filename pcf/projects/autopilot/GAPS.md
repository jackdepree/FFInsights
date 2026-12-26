# Gaps in what we know, best first

Made by `gaps.py`. A list to think from, not a verdict. Score = room x see x held x 2 for VOE or WAR (`gaps.py` says how each part is set).

## The top 20

| # | Gap | Where from | Kind | Room | See | Held | VOE/WAR | Score |
|---|---|---|---|---|---|---|---|---|
| 1 | project A poor run defense raises the opponent's carries beside our team carries forecast (yards a carry allowed, last eight games) | I1099 · unwired | combine | 0.80 | 1.00 (player games: 0.5% found) | 0.46 |  | 0.371 |
| 2 | combine qb-talent in the quarterback's seat of WAR's weekly forecast (the CEO's question, 2026-12-26) **In hand:** wiring it in is I1258, WAR's next version. | I1256 · unwired | combine | 0.80 | 0.45 (WAR units, offense: 0.5% found) | 0.46 | x2 | 0.334 |
| 3 | war is built and no finished project reads it: What every player is worth, in points and wins, in one currency across positions (the CEO, 2026-12-13: "the next thing... | war · unread | combine | 0.60 | 0.50 (not measured) | 0.46 | x2 | 0.279 |
| 4 | WAR's weekly forecast misses the offense more when a QB regular is out (1.20 times the other games' squared error, 1.05 to 1.37) **In hand:** I1256 and I1258 work on this seat. | WAR miss: a QB regular is out (o) · war miss | football | 0.82 | 0.45 (WAR units, offense: 0.5% found) | 0.35 | x2 | 0.257 |
| 5 | combine qb-talent's next-season forecast in WAR's board in place of WAR's own quarterback rate | I1259 · couldnt tell | combine | 0.50 | 0.50 (not measured) | 0.46 | x2 | 0.232 |
| 6 | Our quarterback expert's next-season number isn't shown to beat WAR's own | F1177 · couldnt tell | combine | 0.50 | 0.50 (not measured) | 0.46 | x2 | 0.232 |
| 7 | The two line experts add little to WAR beyond the quarterback | F1172 · couldnt tell | football | 0.50 | 0.62 (WAR units, defense: 0.5% found) | 0.35 | x2 | 0.218 |
| 8 | WAR's weekly forecast misses the offense more when a TE regular is out (1.16 times the other games' squared error, 1.02 to 1.30) | WAR miss: a TE regular is out (o) · war miss | football | 0.64 | 0.45 (WAR units, offense: 0.5% found) | 0.35 | x2 | 0.201 |
| 9 | project All of a quarterback's runs in WAR's rating (scrambles and designed runs). Seen first as I832's side reading, +0.042 (+0.011 to +0.071), so it needs a new test | I1242 · couldnt tell | football | 0.50 | 0.50 (not measured) | 0.35 | x2 | 0.175 |
| 10 | Adding a quarterback's runs to his rating may help a little, too little to show | F1139 · couldnt tell | football | 0.50 | 0.50 (not measured) | 0.35 | x2 | 0.175 |
| 11 | A run-only plus-minus can't yet tell run defenders apart well enough to use | F1133 · couldnt tell | football | 0.50 | 0.50 (not measured) | 0.35 | x2 | 0.175 |
| 12 | No richer run-defense credit clearly beats tackles for loss on runs: not stops, not pass rush added, not how runs go with him on the field | F1132 · couldnt tell | football | 0.50 | 0.50 (not measured) | 0.35 | x2 | 0.175 |
| 13 | Snap share, pressure rate and QB hit rate are a moving pass rusher's steadiest stats, with tackles. They aren't hurt less by a move than the rest are | F1122 · couldnt tell | football | 0.50 | 0.50 (not measured) | 0.35 | x2 | 0.175 |
| 14 | Over the rest of a season, past efficiency adds little or nothing to targets and carries once this season's usage is known | F951 · couldnt tell | football | 0.50 | 1.00 (player games: 0.5% found) | 0.35 |  | 0.175 |
| 15 | project Scrambles in WAR's quarterback reader: the QB's EPA a dropback is by passer id, so his scrambles are missing | I832 · couldnt tell | football | 0.50 | 0.50 (not measured) | 0.35 | x2 | 0.175 |
| 16 | Neural nets work on condensed information, not raw data, and work better the more our experts condense: "Maybe because neural nets really just work on condensed... | H275 (CEO's hunch) · couldnt tell | football | 0.50 | 0.50 (not measured; its row says free data can't see it) | 0.35 | x2 | 0.175 |
| 17 | player A top pass-rushing lineman's absence costs points and other defenders' don't, on seasons it never saw | I1252 · couldnt tell | football | 0.50 | 0.90 (plays, pressure on/off: 0.01 found) | 0.35 |  | 0.157 |
| 18 | Runs gain more with a regular interior lineman off the field; a star costing more than an ordinary man is unsettled | F1192 · couldnt tell | football | 0.50 | 0.90 (plays, pressure on/off: 0.01 found) | 0.35 |  | 0.157 |
| 19 | Taking interceptions out of a receiver's value doesn't clearly improve it | F1135 · couldnt tell | football | 0.50 | 0.45 (WAR units, offense: 0.5% found) | 0.35 | x2 | 0.157 |
| 20 | The older data values players just as well as the new: "I want to see if our nuanced and powerful and simple metrics and methods like how often a stat follows a player... | H341 (CEO's hunch) · couldnt tell | football | 0.50 | 0.90 (plays, pressure on/off: 0.01 found) | 0.35 |  | 0.157 |

## Where WAR's saved weekly forecast misses (2018-2024)

Squared error in the slice over the other games of the same side: 1.00 is average, 90% interval with teams resampled. "Regular" = at least half the unit's snaps in the team's earlier games that season, not on the active list this game. The direction of the miss is left out.

| Slice | Side | Games | Error against the rest | Share of all squared error |
|---|---|---|---|---|
| a QB regular is out | offense | 352 | 1.20 (1.05 to 1.37) | 11% |
| a RB regular is out | offense | 217 | 1.07 (0.89 to 1.25) | 6% |
| a WR regular is out | offense | 700 | 0.96 (0.86 to 1.08) | 18% |
| a TE regular is out | offense | 305 | 1.16 (1.02 to 1.30) | 9% |
| a OL regular is out | offense | 1,411 | 0.98 (0.90 to 1.06) | 38% |
| a DL regular is out | defense | 498 | 1.06 (0.95 to 1.17) | 14% |
| a LB regular is out | defense | 750 | 0.93 (0.85 to 1.02) | 19% |
| a DB regular is out | defense | 1,445 | 0.96 (0.88 to 1.05) | 38% |
| week 1 | offense | 224 | 1.06 (0.91 to 1.23) | 6% |
| weeks 2-4 | offense | 666 | 1.08 (0.93 to 1.23) | 19% |
| weeks 5-9 | offense | 1,006 | 1.00 (0.92 to 1.08) | 27% |
| weeks 10-14 | offense | 1,016 | 0.91 (0.83 to 1.00) | 26% |
| weeks 15 on | offense | 798 | 1.03 (0.93 to 1.13) | 22% |
| 2018 | offense | 512 | 0.97 (0.85 to 1.09) | 13% |
| 2019 | offense | 512 | 1.15 (1.01 to 1.29) | 16% |
| 2020 | offense | 512 | 1.06 (0.92 to 1.21) | 14% |
| 2021 | offense | 544 | 1.05 (0.93 to 1.20) | 15% |
| 2022 | offense | 542 | 0.77 (0.68 to 0.86) | 12% |
| 2023 | offense | 544 | 0.99 (0.90 to 1.09) | 15% |
| 2024 | offense | 544 | 1.04 (0.95 to 1.13) | 15% |
| week 1 | defense | 224 | 0.93 (0.78 to 1.10) | 6% |
| weeks 2-4 | defense | 666 | 1.05 (0.94 to 1.18) | 19% |
| weeks 5-9 | defense | 1,006 | 1.01 (0.93 to 1.10) | 27% |
| weeks 10-14 | defense | 1,016 | 0.93 (0.85 to 1.00) | 26% |
| weeks 15 on | defense | 798 | 1.05 (0.95 to 1.16) | 22% |
| 2018 | defense | 512 | 1.07 (0.99 to 1.15) | 15% |
| 2019 | defense | 512 | 1.06 (0.94 to 1.19) | 15% |
| 2020 | defense | 512 | 1.02 (0.92 to 1.12) | 14% |
| 2021 | defense | 544 | 1.05 (0.91 to 1.20) | 15% |
| 2022 | defense | 542 | 0.74 (0.67 to 0.82) | 11% |
| 2023 | defense | 544 | 1.01 (0.90 to 1.12) | 15% |
| 2024 | defense | 544 | 1.07 (0.97 to 1.17) | 16% |
| a backup quarterback starts | offense | 643 | 1.06 (0.96 to 1.17) | 18% |

## The rest (126 more)

From 65 findings, 25 ideas and 41 hunches that couldn't tell, 6 ideas that worked and aren't wired in (3 more were since decided by a batch), and built experts nobody reads.

| # | Gap | Source | Score |
|---|---|---|---|
| 21 | Some stars go unnoticed, because the box score doesn't track what they do: "Some stars go unnoticed based on the box score because of the nature of the tracked stats and... | H334 (CEO's hunch) | 0.157 |
| 22 | project QB carry share beside qb-talent's designed runs on QB rushing: is it already held? (F561) | I560 | 0.140 |
| 23 | project Rung 0's cone from earlier seasons' misses (game-replay's build, 2026-12-02: the normal is humped in the middle, 83% coverage): empirical q10, q50, q90 of... | I431 | 0.140 |
| 24 | project Rookies' level, not their slope (player-opportunity's build, F349: rookies are under-forecast by about 0.15 opportunities a game in both halves of the season;... | I342 | 0.140 |
| 25 | project Two taxes: the weather's and the schedule's (environment#F157: the schedule facts carry about a third of the yardstick gain): save the tax as a weather part... | I214 | 0.140 |
| 26 | context-v2 is built and no finished project reads it: The CEO's kickoff, 2026-11-20, after skill-over-expected's H84: "I am just disappointed that this expert can only... | context-v2 | 0.139 |
| 27 | roles-archetypes-v2 is built and no finished project reads it: A revision of roles-archetypes, kicked off 2026-12-09 on the CEO's go ("Okay, yeah, we can kick off the... | roles-archetypes-v2 | 0.139 |
| 28 | coaching-choices is built and no finished project reads it: What a play-caller's decisions cause (retro 11's pitch C, from docs/COMPLEX_METHODS.md; picked by the CEO... | coaching-choices | 0.139 |
| 29 | draft-slot is built and no finished project reads it: What a draft pick causes (retro 11's pitch B, from docs/COMPLEX_METHODS.md; picked by the CEO 2026-12-10: 'The next... | draft-slot | 0.139 |
| 30 | player-pace-retro is built and no finished project reads it: Between seasons: each player-season's on-field pace over expected and pass rate over expected, and his... | player-pace-retro | 0.139 |
| 31 | vacated-offseason is built and no finished project reads it: Between seasons (the CEO, 2026-11-24): after departures, free agency and the draft, each stayer's... | vacated-offseason | 0.139 |
| 32 | A joint split of run credit can't yet say whether the line or the back owns a stuff or an 8-yard run | F1285 | 0.116 |
| 33 | project The surprise in the deal (joins the CEO's A and B). Forecast a player's deal from his play, age, wear and role; what he got above or below that is what teams... | I1089 | 0.116 |
| 34 | An offense's edge on its opening drives is noise for a team | F1305 | 0.087 |
| 35 | A quarterback's throw depth is less his when the offensive coordinator changes: its season repeat falls from +0.59 to +0.22 | F1300 | 0.087 |
| 36 | player A defender's own pressure gap repeats | I1297 | 0.087 |
| 37 | Defenses put fewer men in the box against a two-way tight end | F1284 | 0.087 |
| 38 | A back's broken tackles and yards after contact follow him to a new team; his yards before contact beside his teammates' aren't shown to | F1283 | 0.087 |
| 39 | A back doesn't gain more beside a more running QB within a season, with the call held | F1282 | 0.087 |
| 40 | A new QB's lift doesn't move a receiver's season projection by enough to see | F1267 | 0.087 |
| 41 | Yards after a short catch over expected are mostly the receiver's (pooled; movers alone can't say) | F1265 | 0.087 |
| 42 | A quarterback-coach pair's own part isn't shown (yards a target above the receivers' work with other passers) | F1262 | 0.087 |
| 43 | player Take the team's part out of a quarterback's value, read from how his team's other quarterbacks did | I1248 | 0.087 |
| 44 | player Part of a back's run belongs to a running quarterback | I1247 | 0.087 |
| 45 | player Who changes a run when he changes: the back, the line, the quarterback, the caller, each swapped while the others stay | I1246 | 0.087 |
| 46 | project Difficulty: how obvious an idea was, how much it built on and how much computing it needed forecast whether it holds | I1218 | 0.087 |
| 47 | project The tree: what an idea grew from, and how its siblings did, forecasts whether it holds | I1217 | 0.087 |
| 48 | project The grid: what we know about some stats forecasts what we'd find for others (repeats, follows the player, forecasts) | I1216 | 0.087 |
| 49 | project The stats that need no lineup travel before 2016 as they do after | I1202 | 0.087 |
| 50 | project Guessed lineups value players about as well as true ones | I1201 | 0.087 |
| 51 | How outside runs go with a wide receiver on the field doesn't repeat | F1138 | 0.087 |
| 52 | project Leads shrink after halftime mostly because the leader's offense scores less, not because its defense allows more | I1135 | 0.087 |
| 53 | The simple rule didn't clearly rank new ideas better than Claude's odds | F1131 | 0.087 |
| 54 | project Pass protection falls off late when the offense has had long drives, or the front has few fresh linemen | I1127 | 0.087 |
| 55 | A receiver's cushion on a new team follows neither him nor the team clearly; his separation follows him | F1124 | 0.087 |
| 56 | Sacks, tackles for loss and time to throw tell the least about a pass rusher's next season on a new team, mostly because they barely repeat for anyone | F1123 | 0.087 |
| 57 | Target share follows a receiver best of twelve stats; cushion least | F1121 | 0.087 |
| 58 | dream, retro 14, opus The opening script is the play-caller's signature (lens f): Coaches script their first plays. How much better an offense does on its first two... | I1077 | 0.087 |
| 59 | dream, retro 14, opus A missing cornerback moves the ball, he doesn't cost yards (lens b): A missing starting defensive back didn't raise passing yards allowed (I942).... | I1073 | 0.087 |
| 60 | Whose fault an uncatchable throw is stays open on moves: passers lean toward owning it | F1015 | 0.087 |
| 61 | An open catch follows a receiver only while he stays put, and a defense's rate of allowing them barely repeats | F1014 | 0.087 |
| 62 | No split of a pass's credit beat simple stats for receivers who changed team or QB in 22 designs: catch chain, learned profiles, draft slot, body, role, passer out,... | F1013 | 0.087 |
| 63 | How often a receiver earns a throw is the part of his credit nearest to traveling; three seasons pooled is the best version found | F1012 | 0.087 |
| 64 | Slender receivers may be thrown to a little less against man, with no loss of yards a target | F1009 | 0.087 |
| 65 | A rookie receiver's skills may say more than his body, mostly yards after the catch beyond expected | F1006 | 0.087 |
| 66 | Two dozen small inputs add nothing visible to next game's receiving yards beside F347's volume forecast: rest, division games, age, depth chart, team total, spread,... | F1002 | 0.087 |
| 67 | A receiver who lost snaps wins back about 30% of the drop, however well he plays | F999 | 0.087 |
| 68 | Yards expected from separation don't forecast better than his plain average | F998 | 0.087 |
| 69 | Defenders lined up closer go with deeper throws; the 40-yard catch isn't clear | F997 | 0.087 |
| 70 | A receiver open more than he's thrown to stays that way, and it doesn't bring more targets next season | F996 | 0.087 |
| 71 | How open a receiver gets is largely his own; how much the new team adds is unclear | F995 | 0.087 |
| 72 | No simple edge against player prop lines showed in 35 tries, the wait on a Questionable teammate included | F993 | 0.087 |
| 73 | Teams run more against a poor run defense, and don't shift who they throw to | F991 | 0.087 |
| 74 | A backup QB costs his receivers about 8% of their yards; the main man's return shows no clear rebound | F989 | 0.087 |
| 75 | The same lift measured per passing snap doesn't carry: yards a snap mostly follow how often a man is thrown to | F987 | 0.087 |
| 76 | Whether predictability (R² 0.20-0.80) marks the stats that repeat can't be seen with today's 18 stats (H260 on the CEO's meaning): only 3 are in the band on single plays | F980 | 0.087 |
| 77 | project A starting lineman leaving early as an in-game update to live pressure (the dressed absences' effect, F900) | I969 | 0.087 |
| 78 | A two-parameter recalibration does not make the QB rest-of-season 1+ thrown-touchdown chance publishable; the Poisson chance from today's mean is far off (F902) | F955 | 0.087 |
| 79 | Which passers need wider ranges than today's is not shown from their own past misses | F954 | 0.087 |
| 80 | QB carry share adds to QB rushing yards beside today's forecast, but its gain inside the carries row does not hold on 2017-2018 (F561, F671) | F953 | 0.087 |

66 lower ones are not printed.

## What our saved tables can see (planted checks, `see.py`)

| Table | Planted size: how often found |
|---|---|
| WAR units, offense | 0.25%: 12%, 0.5%: 45%, 1%: 75% |
| WAR units, defense | 0.25%: 35%, 0.5%: 62%, 1%: 90% |
| player games | 0.25%: 100%, 0.5%: 100%, 1%: 100% |
| plays, pressure on/off | 0.005: 48%, 0.01: 90%, 0.015: 100% |
| plays, yards a run on/off | 0.05: 32%, 0.1: 65%, 0.15: 85% |

## Findings by position and question (keyword counts, rough)

| Position | Forecasts | Whose is it | Causes |
|---|---|---|---|
| Quarterbacks | 88 | 38 | 9 |
| Backs | 64 | 31 | 9 |
| Receivers | 66 | 45 | 4 |
| Tight ends | 42 | 18 | 2 |
| Offensive line | 44 | 23 | 10 |
| Pass rush and front | 22 | 12 | 5 |
| Linebackers | 5 | 8 | 1 |
| Corners and safeties | 5 | 10 | 1 |

## How often each kind of idea has held (Claude's ideas, `score.py`)

- cause: 1 of 1 (used as 0.50)
- combine: 12 of 25 (used as 0.46)
- football: 64 of 183 (used as 0.35)
- range: 0 of 1 (used as 0.25)
- column: 13 of 54 (used as 0.25)
- method: 1 of 15 (used as 0.11)
