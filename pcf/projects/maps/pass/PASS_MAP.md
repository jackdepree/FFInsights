# The pass map (draft 1, 2026-12-23)

**Status:** draft, waiting for the CEO's corrections; then it is frozen. Written from the CEO's account ([`CEO_ACCOUNT.md`](CEO_ACCOUNT.md)) and a debate between two Sonnet sessions (branches `claude/pass-map-a-efb8f2` and `claude/pass-map-b-11fd86`, folder `maps/pass/debate/`). Every F and H below was opened by Opus. "Kept" is how much of a habit goes with a player who changes teams.

## In one line
**A pass is priced before the snap and drawn after it.** The calls and the players set the odds. What happens after the snap decides this one play, and most of that doesn't repeat.

- Before the snap we can explain about 4% of what decides pressure, 1% of sacks and 5% of completions, against 17.5% of how long he holds the ball and 18.5% of how deep he throws (F25). So the calls shape the play far more than they decide it.
- That doesn't prove the rest is luck: disguise, alignment and who blocks whom aren't in free data.

## The chain

| Step | What happens | Whose it is | What we know | How sure |
|---|---|---|---|---|
| **1. The two calls** | Offense and defense each commit before the snap | Pass or run: head coach, partly the QB (F721, F844). Blitz and coverage: defensive coordinator (F565) | Each side's call matters, and they add up. **We have found nothing extra from the combination** on pressure, completion or yards (H65). One pairing did show: passing into eight-man boxes, +0.12 points a play, which carried nothing to games (H14) | Good on who calls it; thin on pairings |
| **2. The plan's answer** | Coaches bend the call to cover a weakness | Offense | A lineman announced out: ball out 0.024 s sooner, more quick passes, points unchanged (F656). A backup QB: fewer and shorter passes (F390). Defenses answer a good receiving tight end with more defensive backs (F859) | Good, small sizes |
| **3. The rush** | Pressure arrives or it doesn't | Offense more than defense (71% of the true differences between teams, H153); part is the QB's own (F305). A rusher's pressures are his (F9); a lineman's are his line's (F10) | Next game's pressure: offense +2.8%, defense +1.1% beside it (F313) | Good |
| **4. The fork** | Throw, scramble, throw it away, or take the sack | **The QB** | Scrambling is the surest QB habit we have (kept 99% to 103%, F186, F661). Sacks per dropback are partly his (kept 54%, F650). Of 100 dropbacks in 2024: 88 throws, 7 sacks, 5 scrambles | Scrambles strong; sacks fair |
| **5. The read** | He finds a man, or moves on | Unknown | Never tested for the result of the throw. 2024 charting: first read 48%, designed throw 10%, checkdown 13%, scramble drill 9%, second read 7%, no label 13%. First-read and designed targets repeat more for a receiver than the rest (0.61 against 0.29, H142) | **The gap** |
| **6. Getting open** | The receiver separates | Largely the receiver (F995) | Separation goes with him (F503) but hasn't helped forecast his yards (F503, F995). Seen only on throws he got (F996) | Fair |
| **7. The throw** | Where, how deep, how accurate | Depth: the receiver (kept 82%, F640), and perhaps the QB (F650, unclear). Bad throws: the QB (F186) | Target share and depth are the most reliable things a receiver takes with him (F1) | Strong for the receiver |
| **8. The catch** | Caught, dropped, broken up, picked off | Mixed | Contested catches don't repeat (F643); drops aren't the QB's (F186); interceptions barely are (0.14, F186) | Weak |
| **9. The run after** | Yards after the catch | The receiver more than the QB (F186), how much is contested | See conflict 2 | Unsettled |

## Where our findings disagree
1. **Is a QB's sack habit in avoiding pressure or in handling it?** On the old charting it was in handling it (0.48); since 2023 that repeats 0.08 and the habit sits in avoiding it (0.47) (F45). A change in who charts pressure may be why.
2. **Do yards after the catch follow a receiver?** Yes by one reading (his share kept 75%, F641; 0.54 for movers, F981), no on 2021-2024 once expected yards are fit only on earlier seasons (F661). The same recheck takes catches over expected from 78% kept (F14) to nothing.
3. **Is openness his?** Average separation follows him (F995); open catches don't (F1014).
4. **"Pressure is the biggest fork" is partly bookkeeping.** All but 1 of 2024's 1,392 sacks were charted as pressure, so knowing there was pressure has to help explain sacks (F27, F41). Pressure matters, but those sizes are inflated.

## The CEO's account against the evidence
| The CEO says | The evidence today |
|---|---|
| The two calls together decide first (H313) | First in time, yes, and both calls matter. The *combination* has shown almost nothing so far. Never tried: points on a pass by pair of calls, and whether the pair changes the read |
| Two reads at once, the third is lost (H314) | Never looked at. A catch: he moves to his second read *because* the first was covered, so worse results there wouldn't prove he saw it late |
| A bad month is bad scheme matchups (H315) | Leans against: a team gives back about two thirds of a hot or cold eight games (F555), and pairings don't carry to games |
| Trust makes the gains (H316) | Never looked at directly. Target share carries through a QB change (0.68 against 0.72, F490), which leans against |

## What free data can't show
Who blocked or covered whom · the open man who wasn't thrown to · where the QB looked · the throw the offense meant to make · disguise and checks at the line · how long the QB had on a sack.

## Where to dig: the calls may meet in the read
Both sides reached this on their own in the last round, and neither had it at first. We have looked for the chess match in points and results. A good defensive call may show earlier: **the first read is taken away.** The QB then goes to the next man or the checkdown, and his choice blurs the result. If so, steps 1 and 5 are linked, and that joins the CEO's first and second indicators.

| Next test | Settles | Claude's odds |
|---|---|---|
| **I1119:** does the pair of calls change whether the ball goes to the first read or as designed, beyond each call alone? | Steps 1 and 5; H313's mechanism | 22% |
| **I1120:** split a QB's sacks into avoiding and handling pressure on one charting source, 2018-2025 | Conflict 1 | 55% that avoiding travels at least as well |
| **I1121:** does a QB's rate of going off script travel, and do his results there? | Step 4; whether playmaking is a skill | 60% that the rate travels and the results don't |

**The case against this map:** it explains a play better than it forecasts one. Most of what it knows after the snap has not improved a forecast, and the most interesting step, the read, rests on a charter's judgement since 2022.
