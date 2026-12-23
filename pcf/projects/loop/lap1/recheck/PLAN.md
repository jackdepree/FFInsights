# Lap 1: three football checks redone by Opus (2026-12-22, written before running)

The search's results had been read first, so these aren't blind to them; the measures and pass rules below were fixed before any of these numbers. No line, no 2026.

1. **H291, lift.** The search scored a receiver against his own last eight games, which already hold his QB, so a steady lift reads as zero. Instead: receivers whose main QB changes from one season to the next (30+ targets both seasons). Each QB's lift = his effect on yards per target in a model with one effect per receiver and one per QB, fit on earlier seasons only and **without the receiver being predicted**. Does (new QB's lift - old QB's lift) predict the receiver's change in yards per target? **Real if** the slope's 90% interval is above zero and 95% of shuffled copies are beaten. Planted check: outcomes with a known QB effect added.
   Also: is spreading the ball a QB's trait (this season's evenness against next season's)? The CEO's four are ranked on both as a description.
2. **H291, dependence.** Split the QB change: a backup in for the main passer, against the main passer coming back. **Dependence predicts** a drop in the first and none, or a rise, in the second.
3. **H292, calls.** Does a team send a bigger share of its targets to a position than it usually does when this defense has been poor against that position (yards per target allowed, last eight, against the league)? The same for carries as a share of plays against a poor run defense (yards per carry). **Real if** the interval is above zero. **The counter:** does a defense's poor last three games against a position, beyond its last eight, fade in the next one? Real if the extra from the last three is zero or below while the last eight stays positive.

## Added after the CEO's reply (2026-12-22, written before running)
The CEO: "The measure that comes to mind for receivers would be yards per passing snap rather than per target, unless you are including all targets throughout the team." and "purdy is special in the case that he is a perfect fit for Kyle shanahan's offense."

4. **Lift on yards per passing snap.** Check 1 again with a receiver's yards per passing snap he was on the field for (150+ such snaps both seasons), same model, same pass rule. The version that wins as our measure is the one whose lift gap explains more of the change, read as correlation.
5. **Purdy or Shanahan** (a description, no pass rule): the ranking with the head coach as a third effect, and Shanahan's other quarterbacks in the same model without it. One coach and few quarterbacks can't settle it.
6. **Could the scorer see a rare thing?** Planted edges on N random lines of 2024, always toward the over, for N = 70, 200, 250, 500 and 1,000: how often each passes the search bar.

## Added 2026-12-22, written before running
The CEO: "I would be curious about the reciprocal of the lift measure where we look at receivers that leave a qb, I think that may help Brady for example."

7. **The leaving side.** Same receivers and model as check 1, the two sides apart: the change in yards per target on the new QB's lift and on the old QB's lift. **Leaving matters if** the old QB's slope is below zero with its 90% interval (losing a lifter costs).
8. **Each QB by his leavers** (a description): how far receivers fall, in yards per target, in the season after they part from him, against the average receiver who changes QB with the same yards per target the season before (falling back to average is expected). QBs with five or more leavers; the CEO's four named; a 90% range on each.
