# Player or team: kickoff

**Status:** kickoff, 2026-12-24. The CEO: "Yes we can point voe and war at the fake league first. Yes we can start with defenders." No code yet. The CEO's first hunches came 2026-12-25 (H343 to H346). Tested and closed the same day (three held, H344 unclear): [`PICKS_REVIEW.md`](PICKS_REVIEW.md).

**The question:** how much of a defender's value is his, and how much is the team around him? It serves VOE and WAR, "the most black box-like product we have".

## A correction to the pitch
The pitch (retro 15's audit session, repeated by the strategy chat) said our fake league never planted a team effect. **It did.** known-truths' two-way look (I854 to I860, F752) planted team-seasons beside player skill on real lineups:
- It found the players no better than the simple model (rank r 0.697 against 0.693) and the planted teams only at 0.57.
- With no team planted, adding team columns still took 23% of a skill spread away from the players.
- On real plays it cut movers' carry from 0.13 to 0.02.

So "who was on the field, and what the play was worth" can't split a player from his team. Bigger nets on the same data lost too (I845, I849, I851). **Running that again is the wrong project.** What has to change is the data we feed it, not only the method.

## What's different this time
1. **Plant skill in the job, not in the play's value.** A rusher's pressures, hits and sacks; a tackler's stops. Pass rush is our best known truth: it repeats 0.72 and movers keep 94% (F441). A lineman's pressure plus-minus also carries better than his points one (0.298 against 0.158, F735).
2. **Follow careers, not one season at a time.** Every team a man played for, in one model.
3. **Plant four things:** the player, his linemates, the coach, and the match (he fits here). Three versions of football: mostly player, mostly team, and mostly the men beside him.
4. **Join it to points with a chain** ([`../maps/CHAINS.md`](../maps/CHAINS.md)): rusher → pressure → sack or bad throw → points.

## The methods
| | Method | Why it might work | Why it might not |
|---|---|---|---|
| Bar | VOE's job rate, shrunk toward his position group | It already follows movers | Can't say what the team gave him |
| Proven | Player, team and coach layers over whole careers | Moves tell them apart | Few coaches move (10 in nine years, I859) |
| Proven | Both ends of a move: does the old team lose what the new one gains? | Two checks on one man | Teams replace him, so the loss is hidden |
| Proven | Games he misses, by who is beside him | The team stays put | One man's absence is small |
| Bold | The genetics method: resemblance between men who share a team, a coach, or neither | It splits family from individual without naming the cause | Needs many shared links |
| Bold | Similar players grouped (the CEO's idea) | More data on each kind of player | A group hides what makes one man special |
| Bold | Tracking data (Big Data Bowl) as the teacher: get-off, time to pressure | Sees the job itself | A few weeks a year. **Needs the CEO's yes on the file first** |

**Tempting but bad:** a bigger net on play value, or more team columns. Both have lost.

## Steps
1. The CEO's hunches, with a confidence.
2. The fake league, its rules written first. A method passes only if it finds the planted player and stays quiet when only the team was planted.
3. Winners on real movers, 2016-2024: next season's job rate at the new team, against the bar.
4. A map of which jobs can be split at all. "Can't be split" counts as an answer.

**Claude's odds:** some method beats the bar at the split in the fake league, 45%; it then forecasts real movers better, 20% (pass rush already keeps 94%, which leaves little room); the map finds at least one defensive job we can split and one we can't, 70%.

## The CEO's picks, 2026-12-25 (H343 to H346)
> "I am 30% confident that yards per route run, separation, and depth of target follow a receiver the most. I am 20% confident that target share, screen share, and drop share follow the receiver the least. I am 30% confident that pressure rate, qb hit rate, and snap share of pass plays follow the pass rusher the most. I am 25% confident that sacks, time to throw, and tackles for loss follow the pass rusher the least."

**The fixed lists, set before anything is measured:**
- **Receivers (WR and TE):** yards per route run, separation, depth of target, target share, screen share, drop share, yards per target, yards per catch, 20+ yard catch rate, cushion, share of receiving yards, catch rate.
- **Pass rushers (linemen, and outside linebackers who mostly rush):** pressure rate, QB hit rate, share of his team's pass-play snaps, sacks, time to throw, tackles for loss, tackles, how often he rushes when he's on the field.

**How it's read:** the correlation between his last season on the old team and his first on the new one, 2016-2024, on the same players where the sources allow. Also reported: the share of the stay-put repeat that survives the move (so a stat that's just noisy isn't mistaken for the team's), the numbers inside each position, and how many of the three are exactly in the top or bottom three.

**Our readings of three terms** (shown to the CEO 2026-12-25, who answered "Yes, merge the family tree branch and start testing my picks"). The full rules are in [`PICKS_RULES.md`](PICKS_RULES.md):
- *Drop share:* his part of his team's drops. Drops per catchable ball is shown beside it.
- *Time to throw:* how long the QB held the ball on dropbacks this rusher was on the field for. We have no free timing of the rusher himself.
- *Screen share:* the part of his own targets that are screens.

Receivers' screen share, separation, yards per route run and the other passing-yard stats are still unread in the grid model's sealed part, so those are fresh. The rest was partly seen; each hunch's row says what.

## The CEO on the results, 2026-12-25 (H347, H348)
> "I am 40% confident that cushion comes from scheme and alignment rather than separation. Tackles probably follow a rusher better because the tackles could have been sacks and tackles for loss but the opposing offense performed well and did not give the pass rusher opportunity to get the bigger play."

Later the same day (H348 to H350):
> "H348; 30%. I am 20% confident that target share will predict receptions per pass play next season. I am 20% confident that qb hit rate predicts sack rate for the next season. Please start the link grid, then start the tests of these hunches too."

The rules for all four are in [`RULES_H347_H350.md`](RULES_H347_H350.md). How each would be read is in its row in [`HUNCHES.md`](../HUNCHES.md).

## What we need from the CEO
When a good defender changes teams, what goes with him and what stays behind?
