# Coaching choices: what a play-caller's decisions cause

> **Status:** kickoff opened 2026-12-11 (retro 11's pitch C, from `docs/COMPLEX_METHODS.md`, picked by the CEO: "Let's do coaching choices now"). Step 1 of the kickoff is below: the usual way, two analogies and the data menu. **Next: the CEO's hunches**, recorded here word for word.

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
