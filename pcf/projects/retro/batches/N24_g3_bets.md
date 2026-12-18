# N24 group 3 (line absences and QB touchdowns): odds, design calls and pass rules, written before any run (2026-12-18)

Session `claude/n24-line-92448c`, numbers F900-F905 and I968-I970. Every season stops at 2024 (`seal()`, decision 0079); the 2025 vault stays closed. Odds are copied from `IDEAS.md` (with their dates) unless marked **new**. Sizes are a middle and an 80% range. W38 applies: these are small increments. Intervals are 90%. A tie goes to the shipped (simpler) model. **Nothing is shipped from this batch**: a pass means "graduates to the expert's next build".

Run order: I611 (it decides what I510a's column may mean), then I510a, then I550.

## I611: split the unannounced lineman absences (line-play; retrospective pressure rate)

**Design.** N8's absence frame (`n8b_lib.build("offense")`): a team's usual five linemen (regular, 6+ games at 50% of the maximum snaps) in the weeks between their first and last game, missing = under 5 offensive snaps. Pressure over expected a team-game, weighted by dropbacks, team-season fixed effects, teams-seasons resampled (1,000 draws), the same fit as F590. Each missing man is given **one** kind, in this order:
1. **inactive**: `player_game.game_status` = `INA` (known one hour before kickoff);
2. **dressed**: `ACT`, played under 5 snaps (hurt early, benched, or a depth man's token snaps);
3. **other**: no status row (not on the game's roster: injured reserve, released, traded).

The fit has all three kinds plus N8's backup term, so each is "beside the others". `game_status` starts in **2019**, so the window is **2019-2024** (six seasons; the N17 split's 2016-2024 is not reproduced). The Saturday-announced split (F590) is run in the same window as the comparison.

**Pass rule (fixed now).** "The inactives alone are clear" if their slope's 90% interval is above 0 **and** no more than 2 of the 6 seasons have the wrong sign. Reading: dressed's slope above inactives' (point estimate).

**Planted-effect check (W37).** For each kind that comes out not clear, +0.85 points of pressure rate a man of that kind is added to the outcome (F590's size), the fit is rerun, and it must recover it with the interval above 0. A kind whose planted effect isn't found is "couldn't be tested", not "no effect".

**Odds (copied, 2026-12-07):** 35% the inactives alone are clear; +0.4 points a man (80% -0.2 to +1.0). **New:** 65% the dressed ones' slope is the larger.

## I510a: the lineman-absence column in VOE's offense roster sums

**Design.** N17's frame (`n17_voe.py`): VOE's shipped sums (decision 0076), the roster-change test 2019-2024, earlier seasons 2017-2018 as the reversal check, teams resampled. One column "absence" = the team's mean usual linemen missing a game that season (N8's definition, who actually played, so **retrospective**), beside the shipped QB, back and receiver sums. Two forms:
- **fixed**: 0.49 points a man (I81's all-season slope) times the count, the rest of the test fitting its own weight as usual;
- **walk-forward**: I81's slope fit on earlier seasons only (2017 on) times the count (N17's "primary").

N17 noted its registered primary rescaled the count with a slope that changes each season and was a poor design. **This run registers the fixed form as the verdict and the walk-forward form as the comparison** (a change from N17 and from I510's row, made now, before the run; the N17 numbers were seen). Both are rerun on identical data and seasons, so they should **reproduce N17** (fixed +4.08, 1.28 to 6.68; walk-forward -0.76, -5.68 to +3.85) up to the resample seed. If they don't, that is a finding about N17.
- **Third form (new, because of I611):** the column built from only the *inactive* kind (known an hour before kickoff), fixed 0.49, and from only the dressed kind. Reading unless I611's pass rule is met, then it is the condition for "usable pre-game".

**Pass rule (fixed now).** Fixed form: interval above 0 on 2019-2024, beats all 20 shuffled copies (team-season counts shuffled within season), and no reversal on 2017-2018 (earlier interval's upper end above 0). **Graduates** (as a retrospective VOE column, flagged "describes a game, not a pre-game fact") if it passes. If I611's inactives are clear and the inactive-only column also passes, the column is also usable pre-game. Walk-forward beats fixed only if its gain over fixed has an interval above 0 (otherwise the simpler fixed form stands).

**Planted-effect check (W37).** If the fixed form's interval includes 0 or the shuffle test fails: +3 points of a team's own error is planted on a copy of the column's target (the roster-change test's outcome scaled by the column's z-score) and recovered. 

**Odds.** Row's (copied, 2026-12-06): 55% it clears without reversing, +3 points (80% -1 to +6). **New:** 75% the fixed form reproduces N17's +4.08 within 0.5 points and passes; 30% the walk-forward form's gain over fixed has an interval above 0; 35% the inactive-only column passes.

## I550: a QB's rest-of-season thrown touchdowns from a distribution of games started (td-expert)

**Design.** The saved rest-of-season thrown walk (`walk_thrown_rest_volume`, mean and outcome for each QB at each Saturday, absence counting 0, `saved_thrown_rest` features and targets). Shipped: negative binomial around the mean, spread (alpha, power) fit per cell (position and window of games left) on **earlier seasons' rows only**, the shipped chance of 1+. New: the same mean `m` is kept, and the distribution is rebuilt as two parts that sum to it:
- **games started S** over the L games left: beta-binomial, its mean share of games a logistic regression on his share of his team's games started this season (shrunk by 4 games to last season's), last season's share, a flag for no start yet this season, and his depth rank; a dispersion fit by maximum likelihood; all fit on earlier seasons' rows. "Started" = threw 10+ passes in the game (the data has no start flag; a reading beside this definition uses 1+ throws);
- **count per start**: mean `r = m / E[S]` (so the total mean is unchanged), negative binomial per start with one dispersion fit on earlier seasons' games.
Chance of 0 = sum over s of P(S=s) times the chance of 0 in s starts. This differs from I120's design (the card's unfairness: a QB with no start yet was a non-starter; here the start share has a prior and the baseline is the shipped negative binomial, not a Poisson).

**Test.** Binary log loss of the 1+ chance (QB-seasons resampled, `pcf.validation.compare`), every season with at least 2 earlier seasons in the walk, rest of season. Reading: slope and error of the 1+ chance as I120's bar (slope 0.9-1.1, error under 3 points).

**Pass rule (fixed now).** **Passes** if the log loss gain's 90% interval is above 0 **and** no more than 2 seasons are negative. I120's bar is reported as the card's bar (it is not the verdict).

**Planted-effect check (W37).** If it doesn't pass: outcomes are simulated from the two-part process itself at each row's fitted parameters (true structure present), and the same comparison must find the two-part form ahead with the interval above 0. If it doesn't, the test couldn't see the structure.

**Odds (copied, 2026-12-06):** 30% it meets I120's bar (slope 0.9-1.1, error under 3 points); log loss +0.5% (80% -2% to +3%). **New:** 25% the log loss gain's interval is above 0 (W38: F552 found no better than a negative binomial).

## New ideas

Numbers I968-I970, written with the results.
