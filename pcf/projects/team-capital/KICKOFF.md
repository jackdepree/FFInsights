# Kickoff: team capital allocation (`team-capital`)

**Date:** 2026-12-22 · **From the CEO's own direction**, split off from `prices` the same day · **Layer:** 1 (an expert) · **Cadence:** offseason_events

**Status:** exploring. The exploration started 2026-12-22 in a Sonnet session.

**The split** (the CEO, 2026-12-22): "we can talk about basically two experts ... we should rename both of them. They can't just be named prices because that's ambiguous". "The expert that you proposed was for betting ... and the one I was talking about was more for real football." The other half is [`price-reaction`](../price-reaction/KICKOFF.md). The CEO left the order to Claude ("I truly am indifferent, so you can choose"): this one goes first, because its hunches exist and its data is on disk.

## The question

Where do teams put their money and their picks, by position and by role? Does it follow the value our VOE and WAR measure, and where the two disagree, who is right?

## The CEO's direction (2026-12-22)

> "my hunches on prices are that obviously like some positions are going to have way more capital going into them. And I think that is going to be reflected in our VOE and our WAR metrics. I think those like showing where points, not necessarily like almost causally, but still very associational, where points are allocated will be very highly correlated with the capital that a team invests in positions on like a position and roles and archetypes basis. Like obviously quarterbacks are going to be super highly invested in because they hold a lot of wins above replacement and have a lot of value over expectation. So I think the direction we should go in is we should like obviously do exploration and look at the raw data and try and maybe make some clusters and look at some different methodologies and try and predict different stuff. But then I think we should also say that if our values don't correlate with other known to be true real factors that we've found, then there's something's missing, because I don't believe that all of the professionals are making massive mistakes."

## The usual way

- **Positional value studies** set each position's wins above replacement beside what it costs, and name the bargains. They usually say quarterbacks, tackles, edge rushers and receivers are worth paying, and running backs aren't.
- **Surplus value,** from the research on the draft: what a player produces less what the same production costs on the open market. Rookies on fixed deals give the most.
- **Contract forecasts** find a few similar players at the same age and copy their share of the cap.

## Two analogies

1. **House prices.** Nobody sells a bedroom on its own, but thousands of sales let you work out what a bedroom adds. Player deals can be read the same way: what does the market add for each skill or job?
2. **A shopping receipt.** People tell you they eat well; the receipt says what they buy. A team's cap sheet is its receipt.

## The hunches

| # | The claim | CEO | Claude, on the claim as worded |
|---|---|---|---|
| **H288** | Where teams put their money, by position and by role, is very highly correlated with where VOE and WAR say the value is | 30% | 35% |
| **H289** | Where our values and the professionals' money disagree, our values are missing something | 55% | 45% (first written as 60%) |

**Why H289 dropped from 60%, before any test:** the first number overlooked half of F736. Contracts line up with talent our numbers miss, but adding them to WAR didn't improve its forecast. The claim here looks only at the biggest disagreements, which wasn't tested, so it's still open.

**Why 35% on H288:** quarterbacks alone could make the correlation look high, so the claim has to hold without them too. There WAR has known gaps: receivers nearly vanish on its board, and linemen are mostly their team. With quarterbacks in, I'd say 75%.

**What the data can't see:** the money is the player's price, not only his value. Rookie deals are fixed by draft slot, stars are capped by the franchise tag, and supply matters (a good quarterback is rare; a good running back isn't). So a mismatch can mean our value is wrong, or that the price isn't about value.

**Free data can observe both claims.** No stand-in is needed.

### Pass rules

- **H288:** each group's share of veteran cap money against its share of value above replacement, 2016-2024. **Held** if the rank correlation is 0.7 or more **without quarterbacks** (a stand-in for "very highly"), and players' roles inside a position line up too, beyond shuffled copies. Expected: 0.5 (80% between 0.1 and 0.8). It reads WAR's sized board, since unsized values can't be compared across positions (F742). Rookie deals are left out of the money and reported apart.
- **H289:** where a player's pay and our value disagree most (the widest fifth), using deals signed before the season, next season's results land closer to the pay. Held if pay adds to our value there on held-out seasons, interval above zero. Expected: +0.2% of squared error (80% -0.4% to +1.0%). Reported by position.
- **One planted check first** (W37), and every number is reported with and without quarterbacks.

## Claude's ideas

The CEO asked for these before giving more hunches (2026-12-22: "please list your ideas and I'll come up with some more hunches"). Tests are in [`IDEAS.md`](../IDEAS.md). None had been run when the odds were written.

**No CEO odds on these.** A 40% logged on 2026-12-22 was withdrawn the same day: it was meant for hunches they thought still lacked a number, and there were none ("that 40%, you can just be erased").

| # | The claim | Claude | Expected size |
|---|---|---|---|
| I1080 | **The role sets the price, not the position.** Within a position, what a player is used for (slot or outside, passing downs or early downs, deep or short) says more about his next veteran deal than his production alone | 65% | +3% of squared error (80% +0.5% to +7%) |
| I1081 | **Teams pay for what repeats.** Two players with the same season: the one whose value came from things that repeat year to year gets the bigger deal. Teams already discount luck | 55% | the repeating part earns 1.5 times as much per unit (80% 0.8 to 3) |
| I1082 | **The winner's curse.** A free agent who changes teams was, by definition, bid on highest by the team that liked him most. He plays worse next season than a re-signed player with the same pay, age and last-season value | 55% | -0.10 standard deviations of value (80% -0.25 to +0.05) |
| I1083 | **All the capital, not only the cash.** Picks and money are two ways to pay. A position's cap money and its draft picks together line up with its value better than the cap money alone | 50% | +0.10 of rank correlation (80% -0.10 to +0.30) |
| I1084 | **Money in the room forecasts the room.** A unit's share of its team's cap (line, receivers, pass rush, secondary) says something about how it plays next season that its last season and our ratings don't | 35% | +0.7% of squared error (80% -0.7% to +2.5%) |
| I1085 | **A front office has a type.** Where a team puts its **new** veteran money repeats from year to year beyond its needs. Some teams always buy linemen | 45% | r +0.10 (80% -0.03 to +0.25) |
| I1086 | **Money arrives late.** When a position starts to matter more (or less) on the field, its share of the cap follows one to three years later | 30% | one point of value share moves cap share 0.2 points within three years (80% -0.2 to +0.7) |
| I1087 | **Exploratory: clusters that never see the pay.** Group players by what they do and how well, across positions. Those groups explain next deals beyond position and our named roles, so the market is pricing jobs we haven't named | 35% | +0.7% of squared error (80% -0.7% to +2.5%) |

**Tempting but bad:** "teams that spend more win more." The cap makes every team spend about the same, so there's almost nothing to compare. Where the money goes can differ; how much can't.

## Ways to look at it (methods, together)

1. **Side by side:** money share and value share by position and by role, season by season. Simple; ten or so groups, so one odd group moves it a lot.
2. **Player by player:** forecast a player's next veteran deal from our values and his role, on held-out years. Many more rows; it learns what the market pays for, including its habits.
3. **Exploratory: clusters** (the CEO's push, I1087). It can find roles we haven't named, and it can also find groups that mean nothing, so it's checked against shuffled copies.

## The data menu (W30)

| Source | What it has | Years |
|---|---|---|
| **Contracts** (OverTheCap, through nflverse) | 54,343 deals: average a year, share of the cap, guarantees, length, draft round | Thin before 2011; about 2,000 or more a year from 2016 |
| **Year-by-year cap table** inside each contract row | Cap number, share of the cap and cash paid, by season and team | Same |
| **VOE and WAR** | Value by player and unit | 2016-2024 |
| **Roles** (`roles-archetypes`) | Six usage rates per side, and named roles | Same |
| **Draft picks, trades, transactions** | Other forms of capital: picks spent, and moves by day | Picks and trades for decades; transactions 2010 on |

**Known when:** deals carry only the year they were signed. The transactions log gives days for many of them.

## What we already know about pay

- **Contracts carry talent our numbers miss** (F736): small, but there in all eight seasons. **It didn't improve the forecast**, though (+0.01%, -0.25 to +0.26).
- **They didn't help** as a starting guess for players with little history (F746).
- **Teams pay edge rushers for the passing-down role** (F85).
- **Pay says who plays next season** (F862), mostly pay itself, not the guarantees.
- **The CEO keeps contracts out of WAR,** which is what makes this a fair test: WAR has never seen the money.

**Its neighbour, `team-intent`** (later): that one asks what a team's spending says about one player's coming role. This one asks where the money goes across positions and roles, and whether it matches value. I1076 (night batch D14) is `team-intent`'s.

## What we expect

**A home appraiser's second opinion.** Our values are one appraiser, the league's money is another. They work from different evidence, so they should agree on the big things and differ on the details, and each should know something the other doesn't.

- **Agree:** quarterbacks far on top; tackles, edge rushers and receivers above guards, safeties and backs.
- **Disagree most:** receivers (our board nearly loses them) and linemen (ours is mostly the team).
- **The money knows a little we don't,** mostly about players with few games.
- **It feeds** WAR (as a check, never an input: the CEO's 2026-12-14 ruling), team strength, dynasty and `team-intent`. It shouldn't redo aging, draft-slot or snaps.

## The exploration's order

1. **The raw data.** What a row is, duplicates, missing years, how many deals by position and year; veteran against rookie deals. Show the CEO real rows.
2. **The noise ceiling.** How much of a veteran's next deal could anything explain? How steady are position shares from year to year?
3. **The planted check** (W37), before any shuffled copy is trusted.
4. **H288, then H289,** by the pass rules above.
5. **The ideas,** in this order: I1080, I1081, I1087, I1082, I1083, I1084, I1085, I1086. Each beside the obvious input (last season's production and age). Any that doesn't fit the time box is listed with its reason.
6. **`EXPLORATION.md`:** a verdict for each, the case against, and go or no-go.

**Timing traps**
- A deal carries only its year. A deal signed in October is not known in September. "Signed before the season" means an earlier year; same-year deals count only where the transactions log dates them before Week 1.
- Each contract row holds later years' cap numbers and restructures. Use what was signed, not what it became.
- 2025 is the vault: no 2025 results, and no deal signed in 2025 as something to forecast.
- Everything fitted is fit on earlier seasons only (W27).
- WAR is comparable across positions only on its sized board (F742).

## The direction (the CEO, 2026-12-22, after the exploration)

**Both halves, as one expert.** "I think the team capital project should be both A and B because they're kind of the same ... you're both predicting contracts and you're using contracts to predict performance."

- **A. Pay as a second opinion:** a veteran's pay sharpens our forecast of his next season.
- **B. The contract forecaster:** his next deal, from what the CEO listed: "their performance and obviously their age and how much cumulative stress they've had on their body and so on, and their role and everything else".
- **How they join:** B says what a player should earn. What he got above or below that is what teams know and we don't, and A uses it (I1089).

**What the exploration says about each.** A is small and steady (+1.3% beside snaps). B already explains about 71% of a deal's size with playing time, production, draft slot and the last deal. The role label adds nothing beyond those, and cumulative wear hasn't been tested. WAR still never sees the money (the CEO's 2026-12-14 ruling).

**The circle to avoid:** B reads his play, A reads B, so nothing in A may flow back into the play measures B reads. Every forecast is made from earlier seasons only.

## H290: teams overpay cornerbacks

**The CEO's words:** "teams honestly overpay cornerbacks. Not because cornerbacks aren't important, but because cornerbacks are so variable and unstable from season to season ... They can go from really good to really bad really fast. So it seems like paying them is actually a misstep."

It is three claims, and it holds only if all three do:

1. **Corners are unstable.** Season to season, a corner's play repeats less than the average of the other positions, among players with a starter's snaps in both years. Interval of the difference below zero.
2. **The money buys less.** A dollar of veteran pay buys less next season at corner than at **every** other position without quarterbacks. Held if corner is lowest and its gap to the average is clear of zero.
3. **That is why.** Give corners the average position's repeat, and most of the gap in 2 goes.

**What to measure, since our value nearly loses corners:** next to WAR's value, two outcomes that don't need it: does a paid corner keep a starter's snaps next season, and his own numbers (targets a coverage snap, catch rate allowed, 2018 on). If only WAR shows the gap, the finding is about WAR, not corners. Movers and stayers apart. Planted check first (W37). Corners and safeties are kept apart.

**The case against it, before any test:** a corner's targets repeat well (F591, 0.57 within position), and receivers show nearly the same gap between money and our value. What has no spread at all is a corner's yards per target (F591), which may be why corners look unstable.
