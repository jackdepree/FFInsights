# The case for the limits

## Main argument

The CEO's doubt is fair: nothing shows that credit can't be pulled from the noise, or that interactions don't exist. What our record shows is narrower. On free data, a single play mostly doesn't say which player did it, and a cleverer model on the same columns hasn't changed that. The limit is what we observe and how players vary, more than the method.

## What we do now

VOE credits a named job: passer, carrier, target, the rusher with the sack or hit, the defender with the breakup or tackle for loss. WAR rates skill players on points per touch, splits a targeted pass 50/50 between passer and receiver, and uses plus-minus (a regression on who was on the field) for linemen and defenders. A split is mostly a rule we chose.

## CEO's position: false, or too small to see?

**"We can't parse each play's noise."** For one play, no test of ours can check a split, because nobody sees the true one. Over many plays, skill shows. At 0.04 points (EPA, the change in expected points) per play, about 2,000 plays are needed to see half the true difference between players. At 0.14 it takes 46 to 193 (F751). So big, named, high-volume effects are findable.

It is too small to see for much else. A lineman's pass rating halves only agree with each other at around 52,000 plays (H233). We can't yet say whether line or back owns a run stuffed or broken for 8 yards: a planted (deliberately faked) line-first split was found 7 times in 20 (F1285). That is "can't see", not "equal".

Some claims are close to false at the size tested. A weakest-man effect on stuffs of 0.5 would be found 95% of the time, and we got -0.05 (H337). A star receiver lifting teammates by 0.03 points a target was caught 10 times in 12 when planted, and we found +0.003 (F1137).

**"Complex methods can find interactions."** Not so far. Values split by situation, named matchups and pair-finding models tied plain sums (F588). A simple neural net did worse than the linear model, and its player values didn't repeat (H92). None of three play-level interactions was clear (I433). That is strong against "a bigger model finds more on these columns", weak against "no interaction exists": on I433's pass-line pair, the range still allows about 0.01 points a play.

## The patterns behind the failures

1. **Teammates move together.** Grouping plays with the same 22 men gave 1.19 plays a group (H76). On real plays the team carries most of what looks like player carry (I847). Splitting player and team effects cut movers' carry from 0.130 to 0.016 (I856).
2. **No name, no credit.** Free sources don't name the blocker or the man in coverage (I485). Run-side credit for linemen did not repeat, though the planted check passed (H253, I811).
3. **Flexible models add variance.** On fake leagues where we know the truth, a joint ability model got back a median 39% of a true difference (I798). A multi-task net recovered 49% of planted skill against a simple ridge's 71% (I849). A learned credit engine recovered 2 to 4% (I810).
4. **A fit gain can be fake.** A learned credit rule's win over VOE was regression to the mean (I814).
5. **Columns mislead.** VOE's published run defense counts sacks as run stops: 40% of that credit (F1129).

## Method by method

**Double machine learning** (predict the outcome and who plays from the situation, then compare the leftovers). It assumes that, after the columns we control for, who is on the field is as good as random. Football breaks this: coaches substitute for reasons we don't record (health, the matchup, the call). A regular starter also has almost no off-plays. Our tries were small or tied (H42), and on/off for rotating players repeated only 0.07 (I77, F452). *To work:* heavy rotation unrelated to the play, plus a fake-rotation check. *What changes my mind:* a rotation value that follows a player to a new team.

**Natural experiments** (injuries, suspensions, rotations as accidents). They assume the absence is a surprise and nothing else changes. Teams plan around announced absences: quicker passes, same margin (F656). Players play worse in the games before an injury (H245). Injuries in a game moved results +0.013, not clearly, though a missed quarterback game did cost (H72). Zero kinds of change were clean enough to see the effect we wanted (I1174, I1195). The quarterback absence is the clear exception (F633). *To work:* a large effect, many cases, a fake-date check that comes out zero. *What changes my mind:* any non-quarterback group passing that bar.

**Tracking ghosts** (compare a real player with a modeled average one in the same spot). It assumes the model of the average player is right, and that the others would have played the same with him swapped. In football the offense and defense react. Free history has no tracking beyond a few Big Data Bowl weeks, for experiments only, so a ghost value can't ship live or be checked over careers. *What changes my mind:* a ghost measure whose player ranking repeats across weeks and lines up with a free stand-in.

**Causal forests** (trees that find which situations have bigger effects). They need the same random-enough assignment as double machine learning, plus far more data, because they cut it into pieces. They do not fix a missing name. Not tried (I1520). *To work:* a clearly random change, such as injuries, with thousands of cases. *What changes my mind:* a planted conditional effect of realistic size that a forest finds and a plain interaction term misses.

**Plus-minus and player-plus-coach models.** They assume enough shuffling to separate people, and that players add up. Lineups barely shuffle (H76, I856). Scheme fit can't be tested: player-by-coach is player-by-team-season (I862).

## What a new attempt must do differently

A new model on the same columns is the same idea again. A new attempt needs at least one of:

- **New information:** a charted or tracked label, used to teach a split that free columns can then copy.
- **New variation:** a real shuffle, shown to be unrelated to the outcome.
- **A new target:** pressure, throws drawn or time to throw, not points, since process is less noisy.

And it must plant an effect of the expected size first, report "can't see" apart from "false", compare with the plain split, and ask whether the value follows the player when he moves.

## Surest and least sure

Surest:

1. Free data can't split an unnamed job (block, coverage) on one play (I485, H233, F1285).
2. A more flexible model on the same columns won't recover credit a simple one misses (I798, I849, I810, H92).
3. Men who always play together can't be pulled apart without outside change (H76, I856, I847).

All three fall if a method beats the simple split on a fake league with real lineups, then carries for real movers.

Least sure: that interactions aren't worth chasing. Several tests had too little data to see modest ones. A process target or tracking labels could show one.
