# What a try may read

A try is one function, `credit(data)`. `data` holds three polars tables: `data["targets"]`,
`data["snaps"]` and `data["players"]`. Nothing else is readable: no files, no network. Regular
season only, 2016 on. **The try is only ever handed seasons up to the one it is crediting**, and
search tries never see a season after 2021 (the gate: after 2023).

**When known** says when a column exists. Credit for season s is made after season s, so
everything from season s is fair; "after the season" also means it can't feed an in-season use.

## `targets`: one row a pass with a named receiver (about 17,000 a season)

Sacks, spikes and two-point tries are out. Interceptions are in.

| Column | In plain words | Years | When known | Blank when |
|---|---|---|---|---|
| `game_id`, `play_id` | the play | all | after the game | never |
| `season`, `week` | | all | before | never |
| `team`, `opponent` | the offense, the defense (current club codes) | all | before | never |
| `passer_id`, `receiver_id` | gsis ids of who threw it and who it was thrown to | all | after the game | never (passer rarely) |
| `complete`, `interception`, `first_down` | 1 or 0 | all | after the game | never |
| `yards` | yards gained on the play | all | after the game | never |
| `air_yards` | how far past the line the ball was aimed | all | after the game | rarely |
| `yac` | yards after the catch | all | after the game | the pass wasn't caught |
| `epa` | **points added**: expected points after the play minus before (nflverse) | all | after the game | never |
| `epa_over_sit` | `epa` minus what an average play adds in that down, distance, spot, clock and score (our model, fit on earlier seasons) | all | after the game | never |
| `voe_outcome` | VOE's version: `epa` smoothed for luck, minus the situation. It is what VOE's receiver value averages | all | after the game | never |
| `pcf_cp` | **our** chance this pass is completed (fit on earlier seasons) | all | after the game | rarely |
| `pcf_xyac` | **our** expected yards after the catch for this throw | all | after the game | rarely |
| `down`, `ydstogo`, `yardline_100`, `goal_to_go`, `qtr`, `half_seconds`, `score_diff`, `wp` | the situation: yards to the end zone, seconds left in the half, offense's lead and win chance | all | at the snap | rarely |
| `pass_location`, `pass_length` | left, middle, right; short or deep (the stadium's scorer decides, F621) | all | after the game | some throws |
| `man` | 1 man coverage, 0 zone | 2018 on | **after the season** | before 2018, and about 0.3% after |
| `man_centred` | `man` minus that season's share of man, because **the labels jump between 2022 and 2023**. Compare this across seasons, not `man` | 2018 on | after the season | as `man` |
| `coverage` | the coverage called (Cover 1, Cover 3, ...) | 2018 on | after the season | as `man` |
| `catchable`, `contested`, `dropped`, `created_catch` | charting by hand: the ball could be caught; a defender was on the receiver; a drop; the receiver made a catch the throw didn't give him | **2022 on** | after the game (charted days later) | before 2022 |
| `offense_players`, `defense_players` | gsis ids on the field, `;`-separated | all | after the season | rarely |
| `rec_position` | the receiver's listed position | all | before | rarely |
| `rec_height`, `rec_weight` | inches, pounds (today's listed values, not that season's) | all | before | rarely |
| `rec_forty` | 40-yard time at the combine, seconds | all | before the draft | about 25%: he didn't run it |
| `rec_draft_slot` | overall pick number | all | before | undrafted |

## `snaps`: one row a player on the field for a dropback (about 120,000 a season)

QBs, running backs, receivers and tight ends only. A dropback is a throw, a sack or a scramble
(spikes and two-point tries out). This is the denominator for earning a throw.

| Column | In plain words | When known | Blank |
|---|---|---|---|
| `game_id`, `play_id`, `season`, `week`, `team`, `gsis_id` | | after the season (who was on the field) | never |
| `position` | the position group he lined up as: QB, RB, WR, TE | after the season | never |
| `targeted` | 1 if the pass went to him | after the game | never |

A player on the field may be blocking, not running a route: free data can't say.

## `players`: one row a player

`gsis_id, name, position, height, weight, forty, draft_slot, birth_date`. All known before a season,
except that height and weight are today's listed values. `name` is for reading your own output:
**don't choose a measure from names** (the card).

## The old seasons (the gate only)

At the gate the try also runs on 2009-2021, to forecast moves into 2010-2016 (the README). Same
three tables, same columns, with these differences:

| | What's different |
|---|---|
| Coverage, charting, on-field lists (`man`, `man_centred`, `coverage`, `catchable`, `contested`, `dropped`, `created_catch`, `offense_players`, `defense_players`) | blank in every season, 2016-2021 included |
| `snaps` | one row for every dropback of his team in a game he played, **whether or not he was on the field**; position from the weekly roster |
| `epa_over_sit`, `voe_outcome`, `pcf_cp`, `pcf_xyac`, 2009-2015 | rebuilt, every model fit on earlier seasons only: the situation model on the six before, the luck smoothing on up to six from 2006, completion and yards after on up to ten from 2006. 2016 rebuilt this way matches `epa_over_sit` and `pcf_cp` exactly and `voe_outcome` at r 0.9997 |
| Targets | 2009 on; a few percent of attempts name no receiver and aren't here |

## What none of these say

Who covered whom, routes run by players who weren't thrown to, separation (Next Gen has it only for
games with five or more targets, and it isn't in these tables), blocking, or motion.
