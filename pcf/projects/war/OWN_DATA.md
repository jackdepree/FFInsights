# Our own data set: can we make one, and is it worth it? (2026-12-28)

**The CEO asked (2026-12-28):** "Is there any feasible or reasonable way that we could make our own proprietary data set? I could help, and maybe we could make some sort of automated workflow ... how much would we have to do it for it to actually be worth it? And what would maximize our investment?" They also lean against Kaggle, "because it seems like it won't really add anything for us because it's non-commercial."

**Short answer: yes, as three small sets, not one big one.** Don't chart whole seasons by hand. Let code guess every play, and spend the CEO's time only where the code is unsure and the answer would change a rating.

## The three sets

| Set | Who does the work | What it gives | State |
|---|---|---|---|
| **1. Things that vanish** | Code, on a schedule | Betting lines, injury notes, news and forecasts, each with the time we saw it. Nobody can rebuild these later | Already running (`collect-odds`, `collect-news`, the ledger) |
| **2. Who was thrown at** (I1599) | Code, from data we already use | One row for each throw since 2018: the defender charged and how sure we are | Starts now |
| **3. The CEO's eye** | The CEO, a little each week | Who was beaten and whether he had help, on the throws set 2 is unsure of. The CEO signed off 2026-12-28 ("Yes, I can start making my own charting"); how: [`CHARTING.md`](CHARTING.md) | The pilot can start |

## How much hand work

Counted from 2024's regular season: 17,103 targeted throws, 63 a game. 11,629 were caught, and a solo tackler is named on 72% of those. Of 5,474 not caught, **3,290 name no defender: 12 a game.** Those 12 are where a person adds the most.

The minutes below assume 40 seconds a throw. That is a guess, and the pilot times it.

| Goal | Throws | Time |
|---|---|---|
| A pilot: is the play clear enough on film, and how long does it take? | 40 | about 30 minutes |
| Know how often the code is right, within 5 points either way | about 300 | about 3 hours |
| Tell whether a new version of the code is 5 points better | about 630 | about 7 hours |
| Every unnamed incompletion in one season | 3,290 | about 37 hours |
| Every throw in one season | 17,103 | about 190 hours |

(300: the usual 95% range around a 75% hit rate. 630: the same throws judged by both versions, which disagree on about 20% of them, 80% chance of seeing the gain.)

**It pays at 300 to 600 throws, spread over a few weeks. It doesn't pay by the season.** The hand labels grade the code and fix its weak spots, and the code then covers every season since 2018.

## What gets the most from each hour
1. **Ask what a perfect answer is worth first** (I1621). Scramble the defenders we do know until 60%, 70%, 80% and 90% are right, and see how much a corner's rating improves with each step. If going from the code's accuracy to 90% changes little, no hand work is worth doing, and we stop.
2. **Label where the code is unsure**, plus a random 20% so the grade is honest.
3. **Hide the code's guess** from the CEO, so it can't lead them.
4. **Allow "can't tell".** Repeat 10% of plays weeks later; if the CEO disagrees with themself often, the label isn't usable.
5. **Ask only what no free source has:** was there safety help, and who was at fault. The CEO's answer to the blame question can't be bought.

## The film problem (needs a decision, and a lawyer before we sell anything)
- **NFL+ has the same catch as Kaggle.** It has the all-22 film, but its terms say "personal, non-commercial use only", and the NFL's site terms bar compiling its content into a database without consent ([subscription terms](https://www.nfl.com/legal/subscriptions_terms/), [site terms](https://www.nfl.com/legal/terms/); read 2026-12-28 by a helper, the site terms only in part).
- **Facts from a game are a different matter from the film.** In *NBA v. Motorola* (1997) a US appeals court let a company sell scores and statistics it had collected from broadcasts ([case](https://law.justia.com/cases/federal/appellate-courts/F3/105/841/598844/)). That was one court and live scores, not coverage charting, and it doesn't cancel terms someone has agreed to.
- **So:** no software reading the video, no downloads. The CEO notes what they see in games they watch on ordinary TV. The TV angle often loses the deep corners, so "can't tell" will be common; the pilot measures it.
- This is a plain reading, not legal advice.

## Not worth it
- **Tracking players from video by computer.** The film can't be used, and the published work that names players well had the NFL's own chip data to lean on.
- **The CEO rating past players from memory.** They know how the careers turned out, so it can't be tested fairly. Picks made now and scored later are fair: about 200 "who is better" picks show a 60% hit rate apart from a coin flip.

## Order
1. Set 2 and the worth-of-accuracy check (I1599, I1621), with H400 to H404, in the coverage session.
2. If accuracy pays: that session's list of unsure throws comes next. The pilot itself starts now with whole quarters ([`CHARTING.md`](CHARTING.md)).
3. If the pilot is clear and quick: 300, then a second go or stop.

## Update (2026-12-28)

Set 2, the table of who was thrown at, came back at 36.6% right against a 70% bet, so it can't stand in for charting: see [`COVERAGE.md`](COVERAGE.md). Set 3 goes ahead as a pilot, aimed at deep help and whose play it was.
