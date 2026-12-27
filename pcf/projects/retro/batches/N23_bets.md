# N23 bets: low-power reruns (I883, I786b, I789b)

Written 2026-12-27, before any scored run. Power checks only have been run: no effect of any of the three has been read
(for I786b none will be). Odds and ranges are the rows' own, unchanged.

| Idea | Odds | Middle (80% range) |
|---|---|---|
| I883 | 35% clear | +0.2% of margin squared error (-0.2% to +0.5%) |
| I786b | 25% that it adds | +0.2% of the snap-share range score (-0.5% to +1.0%) |
| I789b | 8% that it adds on one-score wins | +0.05% log loss (-0.15% to +0.3%) |

## I883: a shift per kind of change on Elo's margin, Saturday-known only

- **Design.** N21's C1: each kind's (QB, HC, OC, DC, line, receiver) mean miss in earlier seasons, while the change is
  at most 8 games old, home minus away, added to Elo. 2016-2024, and 2011-2015 as the earlier check. 19 copies move
  the flags among team games of the same season.
- **Saturday flags.** A new quarterback is *expected* when I51 gives the last starter under a 50% chance, or the week's
  depth chart lists another as QB1 (known at week start), or, before 2014, the last starter is Out, Doubtful or off the
  roster. After that game the real count carries on. This calls 64% of real first starts, and 72% of calls are right.
  Coordinator changes compare this opener with last season's finisher; N21's blanking of mid-season changes (hindsight)
  is dropped. Week 1 has no quarterback flag.
- **Pass rule.** The 90% interval of the gain over Elo (weeks resampled) is above zero on 2016-2024, the gain beats all
  19 copies, and 2011-2015's interval is not below zero. A pass is then read beside the closing spread (W22).
- **Power** (`n23_i883_power.txt`; planted: a new QB and a new head coach, with shifts in N21's ratio): nothing planted
  passes 0% of 300 draws; a true +0.2% gain passes **5%**; +0.5% passes 22%. **The design can't see the expected size.**
  So a miss reads "not shown", never "the changes don't matter".

## I786b: the coach's pass lean beside draft-slot's prior

- **Power** (`n23_i786b.txt`; residuals shuffled within class first, so the real relationship is never computed): 514
  rookie WR and TE rows with a lean, classes 2014-2024, is all there is. A planted 0.05 sd (0.96 points of snap share)
  is found in **36%** of draws even with the most generous design (one coefficient fit on every row); nothing planted 6%.
  A walk-forward test would see less. About 2,000 rows would be needed for 84%.
- **So the real result is not read.** The idea closes as "can't be seen".

## I789b: a head coach's readability beside the closing spread

- **Design.** A score test, not D12's refit. The base (home win on the closing spread, logistic, fit on earlier seasons'
  one-score games) is fixed; the card difference (home minus away, coaching-choices' forecast from earlier seasons) is
  set beside what the base missed. Nothing is fit for the card. The number is a logit per sd of the card difference
  (positive: the less readable coach beats the spread). 2,501 one-score games, 2006-2024. Margin the same way, in points.
- **Pass rule.** The 90% interval is above zero on 2006-2024, one-sided as claimed, and the slope beats all 19 copies
  (coaches' values moved to other coaches of the same season). One-score wins decide; margin is reported.
  2019-2024 were read in D12, so 2006-2018 is shown apart. "Pays" is the walk-forward log-loss gain, 2011-2024.
- **Power** (`n23_i789b_power.txt`, 500 draws): planted +0.1 logit per sd is recovered (+0.101 on average) and passes
  **67%**; nothing planted 4%. Margin: 0.8 points per sd passes 97%, nothing 3%. So a miss on wins is missed 1 time in 3
  when the effect is real: if the interval still holds +0.1, the verdict is "not shown"; if it ends below +0.1, the
  claimed size is ruled out.
