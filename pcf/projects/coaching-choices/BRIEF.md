# Coaching choices: what a play-caller's decisions cause

> **Status:** kickoff opened 2026-12-11 (retro 11's pitch C, from `docs/COMPLEX_METHODS.md`, picked by the CEO: "Let's do coaching choices now"). Step 1 of the kickoff is below: the usual way, two analogies and the data menu. The CEO's hunches came 2026-12-11 (H222-H224, below and in `HUNCHES.md`). All three methods approved (the CEO, 2026-12-11: "Test all three"); **the first look is done** ([EXPLORATION.md](EXPLORATION.md)): go.

## The usual way

Analysts judge a coach's choice by comparing the win probability of each option: go for it, punt or kick on fourth down; one or two after a touchdown. Each option's chance comes from a model fit on past plays (Romer's 2006 paper started it; today's fourth-down bots and the nflverse win-probability model do it play by play). A call that gives up win probability is called a mistake, and coaches are graded by how much they leave on the table. For play-calling in general (how often to pass), the usual measure is the pass rate over expected on early downs, read as a habit of the coach; coaching changes are judged by before-and-after comparisons of the team's results.

## Two analogies

- **Medicine's "confounding by indication."** Doctors give the strong drug to the sickest patients, so in the raw records the drug looks harmful. Coaches choose too: they go for it when they're losing, or when their offense is good, so the plays where they went aren't like the plays where they didn't. Medicine's answers are matching patients who look alike, natural experiments (something outside the doctor's choice that changes the treatment), and randomized trials when they can be run.
- **A chess engine grading human moves.** The engine says a move gave up a third of a pawn, but the engine's verdict is only as good as its search, and a strong human sometimes plays the "worse" move because it suits them or unsettles the opponent. A fourth-down bot is the engine; whether its verdicts hold for a particular team and opponent is the open question.

## The data menu (plain facts; no ideas yet)

Counts are from [`explore/data_menu.txt`](explore/data_menu.txt) (2024 and before; the 2025 vault stays sealed).

| Source | What it has | Years and level | Known before kickoff? |
|---|---|---|---|
| **Play by play** (nflverse `pbp`) | Every play: down, distance, field position, score, clock, timeouts, play type, yards, EPA, win probability before the play (`wp`, and `vegas_wp`, which starts from the spread), win probability added (`wpa`), `xpass` (expected pass rate, from 2001), shotgun, no-huddle, penalties | 1.23 million plays 1999-2024, play level | Situations yes; outcomes after the play |
| **Fourth downs** (from pbp) | 98,400 regular-season fourth downs that ended in a go, punt or field goal (about 3,800 a season); 13,900 go attempts, half converted | 1999-2024 | The situation, yes |
| **How often teams go** | 12-14% of fourth downs through 2016, then 16% (2019), 19% (2022), 20% (2024). On 4th and 1-2 between the 30s before the last 10 minutes: 29% (1999-2008) against 50% (2018-2024) | season | |
| **Two-point tries** (from pbp) | 2,235 tries, 47% converted; about 50-90 a season before 2015 (when the extra point moved back), 105-135 a season since | 1999-2024, play | |
| **Head coaches** (pbp, `home_coach`, `away_coach`) | 168 head coaches named | 1999-2024, game | Yes |
| **Coaching staffs** (Wikipedia, signed off 2026-12-01) | Head coach, offensive and defensive coordinator per team-season, with mid-season changes: head coach changed between seasons 125 times and mid-season 46 times; offensive coordinator 182 and 14; defensive coordinator 153 and 8. About 90 team-seasons list no coordinator (often the head coach held the role) | 2006-2024, team-season | Opening staff yes; a mid-season change only from its date |
| **Weather** (pbp `wind`, `temp`; Open-Meteo, signed off) | 5,051 outdoor or open-roof games; pbp wind on 4,803 (median 8 mph, 90th percentile 15; 630 games at 15+ mph). Open-Meteo's observed weather (1999 on) and archived forecasts (2022 on), already read by `environment` | game | Forecast yes (2022 on); observed after |
| **The market** (schedules' spread and total; our odds collection) | Closing spread and total every game; opening lines and props from our own collection (2022 on, partial) | game | Yes |
| **Officials** (nflverse) | Referee crew per game | 2015-2024 | Two days before |
| **Expert outputs PCF already has** | `tendencies` (team habits: shotgun, no-huddle, man rate), `pace`, `game-script` (chance of leading or trailing), `environment` (weather taxes), `team-strength` (EPA per play adjusted for schedule), Elo | various | Each has its known-at |

**What free data can't see:**
- **Who calls the plays.** The staff table names the coordinator, not whether he or the head coach calls them.
- **The coach's reasons:** injuries he knew about, the game plan, what he thought of the opponent.
- **A fourth-down bot's own recommendations** for past plays: nflverse's play by play doesn't carry them; they'd be rebuilt from its win-probability model.
- **The win-probability model's own fit:** it's trained on the same plays, including the choices coaches made, so its verdict on a rare choice rests on few plays like it.

## The CEO's hunches (2026-12-11, word for word)

> "I am 40% confident that some coaches are predictable and some coaches are unpredictable on whether or not they go for it and on whether or not the play is pass or run. I would like for this expert's foundation to be a simple model that predicts the variance of win percent on each play; we might already have this. This model will take the down, expected points, time left, score differential, timeouts left, and win percentage to then predict the average variance on the win percent change on a given play. This model will be used to select the sample for the expert, or at least this model will weigh those snaps more heavily when they go for it more often. I am 25% confident that this win percent variance model will create a foundation for a feature that is more stable than simply fourth down go for it percent from season to season or team to team on the coach level. I also want to explore the change in win percent on conditions if the given play succeeds, I am not sure how exactly to explore this idea. My idea is that we can create conditions on success and on pass/rush choices to determine the estimated win percent change or to estimate the win percent variance for those upcoming next few plays. Please ask me more questions as you explore."
>
> The CEO, the same day: "h224; 25% i think we can run tests on both the head coach and the offensive coordinator. i would also want to explore defensive play calls like blitzing and zone/man coverage."
>
> H224 sharpened, the same day: "I wonder if we use the leverage model to predict the upcoming plays on assumed conditions then if we check if increasing win percent variance is more likely to lead to a win or if decreasing future win percent variance increases win likelihood."

| # | The claim | The CEO | Claude (as worded) | Data wall |
|---|---|---|---|---|
| **H222** | Some coaches are predictable and some aren't, on going for it and on pass or run | 40% | 20% (both choices; pass-or-run holds 60%, fourth downs hold 25%) | Observable; who calls the plays isn't |
| **H223** | A feature built on the win-chance-variance model is more stable than the plain fourth-down go rate, season to season and team to team | 25% | 20% | Observable |
| **H224** | Conditioning on success and on pass or run estimates the win-chance change, or its variance, over the next few plays. **Sharpened:** do choices that raise future win-chance variance (or lower it) lead to more wins? | 25% | 35% (either direction); I746, the conditional bold-play version, 30% | Observable |

**The foundation already exists.** `play.leverage` (the snap-leverage project) is the CEO's model: the expected squared change in win chance on a snap, from the situation before it (quarter, clock, score, down, distance, field position, both teams' timeouts, the win chance). It's fit on earlier seasons only, and tracks the real swing at r 0.54-0.58 in every held-out season. It uses down, distance and field position in place of expected points, which is built from them (a technical call). This expert reads it; it doesn't rebuild it.

**The CEO's directions (2026-12-11):**
- **Both units:** H222's tests run on head coaches and on offensive coordinators (the staff table, 2006-2024); defensive calls on defensive coordinators.
- **Defense too: blitz and man or zone coverage.** It stays Claude's idea, not a hunch (the CEO, 2026-12-11: "Your idea only"). I747 (40%) tests whether a defensive coordinator's calls are readable, with H222's measure, and whether a readable defense gives up more.

**The data menu, defensive calls** (added 2026-12-11, [`explore/data_menu.txt`](explore/data_menu.txt)):

| Source | What it has | Years | Known |
|---|---|---|---|
| **Participation** (nflverse, from NGS) | Pass rushers on most dropbacks (2016 on); man or zone and the coverage shell (cover 0, 1, 2, 3, 4, 6...) on most dropbacks (2018 on: 88,000 zone and 52,000 man plays labelled); defenders in the box, defensive personnel | 2016-2024, play | After the season |
| **FTN charting** | Blitzers and pass rushers on every play (13% of plays have a blitzer) | 2022-2024, play | Weekly, after the game |
| **What PCF already knows** | A defense's call levels (box, blitz, rushers, man, two-high) are consistent traits but don't move next game's yards (F387); they follow the defensive coordinator (F565); the zone rate is the scheme's and doesn't clearly follow a coordinator to a new team (F622) | | |

## The football claims first, then the methods (2-3 ways, one exploratory)

1. **Situation models, then each coach's residual (the usual way).** The chance of going for it and of passing, from the situation, fit on earlier seasons; each coach's average (aggressiveness) and his surprise (how far his calls stray from his own average in a given spot), with shrinkage for small samples. Assumes the situation model sees what the coach sees; costs a session.
2. **Leverage-weighted (the CEO's foundation).** The same choices, each weighted by `play.leverage`, or the sample cut to high-stakes snaps; and for H224, each snap's stakes split into the win chance if it succeeds and if it fails. Assumes the win-chance model is right in rare spots (it's fit on what coaches chose, so its verdict on rare calls rests on few plays like them).
3. **Exploratory: game theory's mixed strategies (I745).** In a zero-sum game the best play-caller is unpredictable in a precise sense: his pass and his run should be worth the same in each spot, and a readable caller should be punished. Tests whether predictability costs EPA (the "pays?" side of H222). Assumes defenses adjust within a season; the data can't see the defense's call, only its result.

## What we expect (W16)

**A poker player's tell.** Some players are readable, and the trait is real, but it only costs them against opponents who adjust. We expect play-callers to differ in how readable their pass-or-run calls are, a little, and the trait to repeat weakly (the sample is big enough); fourth downs to be too few a season to show a readable coach apart from luck; the plain go rate to stay more stable than a weighted one, because it carries the team's situation (bad teams trail and go); and readability to cost little or nothing in EPA, because a defense's adjustment is small. It would feed `play-caller` (parked) and the game simulator's calling policy, overlap `tendencies` (team habits) and `game-script` (leading or trailing), and shouldn't redo either: their outputs are the situation it holds fixed.

## The CEO's vision for the expert (2026-12-11, after the first look, word for word)

> "I think hunch 222 is held. I think you found some very interesting trends, and it seems like they're pretty stable between teams. And when a coach changes, I know there's not that many opportunities for evaluation. You said there's only 11 examples, but I think it's interesting just to see those results. And, you know, you can still track coordinators because if an offensive coordinator is playing for a team or they're coaching for a team and then they go to a new team as the next head coach, that's still like a change, and we can still see if those play calls are stable. So I think the direction of this expert is a retroactive and proactive mix. So I think the retroactive part really tries to look at past plays and say, okay, how aggressive is a coach? What kind of pattern do they fall into? Are they predictable? Do they consistently increase the chance of winning because of their play calls and not because of the talent that's on the field? I think that's a pretty hard question to answer. I don't really know how exactly to answer it. And then the proactive part would be more along the lines of predicting, coaching combinations or opposing coaching combinations. So if you have one head coach who is extremely aggressive, but they consistently are unpredictable, and then they go up against another coach who is very safe, not aggressive, and they are very predictable, what does that mean for the game's outcome? That would be an interesting analysis too. So I think that's kind of the direction I want to go in. I think the direction you laid out in the brief too is pretty good. I want to hear your vision, your input on my vision, and keep asking me questions."

## Claude's input on the vision (2026-12-11)

**Agreed: two halves, a coach card looking back and a coach matchup looking ahead.** What each would hold, and where the first look already points:

**1. Looking back: the coach card** (cadence `retrospective`, refreshed at hirings as `offseason_events`, then weekly in season with shrinkage).
- **Aggressiveness:** the plain go rate and the pass rate over expected (stable: r +0.52 for the go rate).
- **Pattern and readability:** pass-or-run surprise (r +0.57, the head coach's); fourth-down surprise (weak, +0.11); for defensive coordinators, rush-number readability (+0.27).
- **"Winning with his calls, not his talent" (the CEO's hard question).** The standard answer is poker's: **grade the decision, not the result.** For every fourth down, the win chance of the call he made against the alternatives, each priced with **league-average execution** (the league's conversion rate from that spot, its punt net, its field-goal make rate at that distance, fit on earlier seasons). His talent changes how often the call works; it doesn't change what the call was worth with an average team. Summed over a season, that's his **decision value** in win chance (I750). Talent can still leak in: a coach with a great offense is *right* to go more often, so the card reports decision value both with league-average execution and with his own offense's (the second shows what he should have done with his team).
- **The causal checks:** the head-coach change is the natural experiment (the first look's whose-trait test); the CEO's coordinator-to-head-coach path adds movers (I749). A coach's decision value is causal by construction only if the execution model is right, so it gets the movers' check too.

**2. Looking ahead: coach matchups** (cadence `in_season`).
- **The plain twin first** (P36: interactions have gone 0 for 7): does each coach's card, added side by side, move the margin beyond the spread or the total beyond the closing total? Then the CEO's combination (aggressive and unreadable against safe and readable) as an interaction on top (I751).
- **Below the margin (W32):** the pass rate and plays in the game, and fourth-down attempts, which a matchup should move even when the margin doesn't.
- **What we expect:** the market prices coaches (P31), so the margin is a high bar; the calls themselves (how many fourth downs he goes for, how often he passes) are where a matchup should show.

**What it feeds:** the game simulator's calling policy (I748: each coach's own policy), `play-caller` (parked; this expert would replace it), totals and props through the play-volume side.
