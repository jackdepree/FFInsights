# Night batch D8, retro 8's dreams (I580-I584, I586): odds and pass rules, written before any run (2026-12-07)

The first odds and sizes of each idea are the ones in `IDEAS.md` (retro 8, 2026-12-06). Where a pass rule below is stricter than the ledger's wording (it asks for an interval), or adds a second outcome (W32), the extra odds are written here, now. Nothing was run first. Looked at before writing: code, column names, role names, table shapes, the league's pressure rate by season, and a few 2022 trade rows.

**For every idea:** `seal()` first; seasons stop at 2024; every fitted weight comes from earlier seasons; no fit has a seed, so there's no five-seed interval (decision 0083); per-season gains are saved; a tie goes to the simpler side. Gains are the share of squared error removed, with 90% intervals.

## I580: a unit measured against teams with the same archetype mix

**Odds (ledger):** 25% it clearly adds to next game's margin; +0.3% (80% −0.3% to +1.0%).

- **Mix:** for each team before each game, the snap shares of last season's roles (roles-archetypes, completed seasons only) over the team's earlier games this season; before its first game, over its own last season. Offense and defense apart. A player with no role last season counts as "no role".
- **Peers:** the 8 other teams that week with the nearest mix (distance between share vectors).
- **Relative rating:** team-efficiency's rating minus the peers' mean rating, offense and defense.
- **Margin (primary):** regular season, 2019-2024, fit on 2017 onward. Base: Elo's margin and team-efficiency's two rating differences (home minus away). Added: the two relative-rating differences.
- **Second outcome (W32): next game's EPA a play,** the offense's, from its rating and the opponent's defense rating, with its relative offense and the opponent's relative defense added. **Odds now:** 20%; +0.1% (80% −0.2% to +0.5%).
- **Pass:** the interval (weeks resampled) is above 0 and the gain beats all 19 copies (peers drawn at random that week).

## I581: the zone rate follows the defensive coordinator

**Odds (ledger):** 45% it follows him at r 0.3+; r 0.3 (80% 0.05 to 0.55).

- **Zone rate:** H181's measure for a whole defense: on each target, the defenders' mean of (ball went to his zone − his position's rate that season); a team-season's average.
- **Moves:** an opening DC in season s (2017-2024) who was another team's DC in one of the three seasons before. His most recent such season is the "old" value.
- **Pass:** r(old team's rate, new team's rate in s), each less its season's mean, is at least 0.30, with a 90% interval above 0 (coordinators resampled). Under 15 moves reads "unclear".
- **Odds now for that stricter pass:** 25%.
- **Obvious input:** the new team's own rate in s−1, alone and beside the DC's old value.
- **Margin (W32):** this is an ownership fit, not a forecast of a game (as N16's I562), so it names no margin. The second outcome is the new team's EPA a pass allowed: the DC's old zone rate beside the team's own last season (reported, no bet on it: odds it moves it 10%).

## I582: the rusher and the caller, added

**Odds (ledger):** 35% both parts clearly add; +0.4% (80% −0.2% to +1.2%).

- **Target:** next game's pressure rate made, as sacks and hits a dropback (play-by-play: known after each game and one definition across years, unlike participation's flag, F522).
- **Base:** the defense's rate so far (pulled toward its last season's), the opposing offense's rate allowed so far (the same), and the league's.
- **Rushers:** each defender's share of the team's defensive snaps in its earlier games this season (before its first game: last season's snaps) times his pass-rush job value last season (VOE, over his position group), summed.
- **Caller:** the opening DC's blitz rate (5+ rushers) over up to three completed seasons as a DC, weights 1, 0.5, 0.25; the league's last season where he has none.
- **Pass:** in 2019-2024 (fit on 2017 onward), each part's removal from the both-parts model costs, with the interval (weeks resampled) above 0.
- **Obvious input:** the team's own blitz rate last season in place of, and beside, the DC's.
- **Second outcome (W32): next game's margin** beside Elo, with the two parts as home-minus-away differences. **Odds now:** 8%; +0.05% (80% −0.3% to +0.4%).
- Reported beside it: the same on participation's pressure flag.

## I583: an absence costs the gap to the backup

**Odds (ledger):** 40% the gap beats the starter's value; r +0.25 against +0.10 (80% 0.05 to 0.45).

- **Absences:** whole games (under 5 snaps) missed by a starter between his first and last game of a season, 2017-2024. Starters: by position group, the top 1 QB, 1 RB, 3 WR, 1 TE, 4 DL, 3 LB, 5 DB by snaps. No linemen (their value is their line's, F446).
- **Cost:** the side's EPA over expected a play in the games he played that season, less the game he missed, both against the opponent's other games. Positive means worse without him.
- **Value:** VOE's job values from the season before, in expected points a team play (his job's chances as a share of plays).
- **Backup:** the same group's non-starter with the most snaps for the team in earlier games that season (knowable before kickoff); a backup with no value last season gets his group's 25th percentile.
- **Gap:** the starter's value less the backup's, at the starter's share.
- **Pass:** r(gap, cost) is above r(value, cost), and the difference's 90% interval (team-seasons resampled) is above 0.
- **Odds now for that stricter pass:** 12%.
- **Margin (W32):** the same two correlations with the game's margin in place of the side's EPA. Odds the gap passes there: 8%.

## I584: is F443's gain only the roster's mix?

**Odds (ledger):** 25% the gain survives the shuffle (F443 breaks); if it holds, the shuffle loses about 4 points (80% 2 to 7).

- **The test:** VOE's roster-change test on defense, 2019-2024, jobs measured over the league (R1) against over the position group (R2c); F443 is R2c's +3.5 points.
- **Shuffle:** within season and position group, players swap values, one swap for both rungs, so every team keeps its group shares. 20 copies.
- **"The gain"** is read two ways, both written now: R2c's lead over R1, and R2c's own gain.
- **Breaks:** the real lead of R2c over R1 does not exceed all 20 shuffled leads. **Holds** if it does.
- **Second outcome:** the same lead on pass plays and on run plays apart.
- **Obvious input:** R1 with the team's position-group snap shares added: does that close the lead?

## I586: deadline trades as cleaner movers

**Odds (ledger):** 30% in-season movers' kept shares land within 15 points of offseason movers', for pass rush and receivers; the gap itself (80% −25 to +25 points).

- **In-season movers:** players traded between week 1 and the deadline (`load_trades`, 2017-2024), who appear for the old team before and the new team after.
- **Same windows for everyone:** "before" is last season plus this season's weeks before the split; "after" is the rest of this season. Offseason movers and stayers use the median trade week as the split.
- **Rates:** VOE's job values' raw rates (pass rush over the position group; receivers' EPA over expected a target). Floors: 200 pass snaps before and 100 after; 30 targets before and 15 after.
- **Kept share:** movers' repeat over stayers' repeat (`owners.kept`).
- **Pass:** both gaps are within 15 points. Under 20 in-season movers for a job reads "unclear: too few", and the bet isn't scored as held.
- **Odds now that either job has under 20:** 70%.
