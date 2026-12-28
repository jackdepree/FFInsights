# Screens, checkdowns and the charge: rules before any answer (H386, H387, H388)

2026-12-27. Committed before any outcome is opened. Confidences are the hunch rows' (H386 35%, Claude 30%; H387 25%, Claude 25%; H388 40%, Claude 20%). The causal tests' 12 shared rules apply ([`../causal/RULES.md`](../causal/RULES.md)). No change to `src/`. 2016-2024 only.

**Seen before writing:** column names; per season, how often time to throw, the pressure flag and the on-field list are filled, and time to throw's quartiles; the counts of FTN's `read_thrown` values; and, for throws to backs in 2022-2024, the share flagged screen and charted checkdown (`CHK`) at each depth. No EPA, yards after the catch, rating or correlation.

## The plays
- Regular season, dropbacks, no two-point tries, a named targeted receiver, EPA known. **A back** is rostered RB or FB that season.
- **Screen (H386):** FTN `is_screen_pass`, to a back. 2022-2024 only.
- **Checkdown (H387, H388), the deciding definition:** a throw to a back 0 to 5 yards past the line (`air_yards`), 2016-2024, completed or not. Before 2022 screens aren't charted; at 0-5 yards about 2-3% of backs' targets are screens, so the depth floor stands in for the screen flag. In 2022-2024 flagged screens are also taken out.
- **What it misses:** checkdowns caught behind the line (a large share: about half of charted checkdowns to backs fall outside 0-5, mostly behind the line), any short designed throw it lets in, and checkdowns to tight ends and receivers. It can't see whether the quarterback read downfield first.
- **Shown beside it:** (D2) FTN's own `CHK`, not a screen, 2022-2024; (D3) not a screen, 5 yards or less including behind the line, 2022-2024.

## H386 and H387: who the gain follows
- **Claim.** When the back, the quarterback or the team changes, what these throws gain stays with the claimed owner. The team is the franchise: line, caller, blocking receivers and scheme together. They can't be told apart.
- **Outcome (deciding):** EPA minus what the situation expects (least squares on the same kind of play: season, down x distance, yard line, half clock, score). Reported: yards after the catch over expected (`yards_after_catch - xyac_mean_yardage`, completions).
- **Estimate.** For every pair of plays from different games, seasons the same or next to each other, the product of the two residuals is regressed on: same team, same back, same quarterback. The three slopes are the variance that follows each. Shares are each slope (floored at 0) over their sum.
- **Range:** 90%, leaving one team out at a time (32 jackknife). Shares' ranges are drawn from that. Game bootstrap shown beside it.
- **The one deciding number:** D = owner's slope - the mean of the other two (above 0 = the owner gets more than an even third). Owner: the **team** for H386, the **back** for H387.
  - **Held:** D's range wholly above 0 and the owner's slope is the largest.
  - **Failed:** H = owner's slope - (the other two added) has its range wholly below 0 (the owner clearly gets under half; the CEO said 50% or more).
  - **Unclear:** anything else.
- **Plain comparison:** an even split, a third each.
- **What would fool us:** a team and its quarterback move together, so they're told apart only by the changes; backs and quarterbacks who move are not picked at random (cheaper, worse, hurt); a caller gives screens to the back who is good at them; opponents aren't adjusted; "team" holds the receivers' blocks and the caller.

### Planted check (before opening)
Made-up outcomes on the real plays' own team, back, quarterback, game and season: a fixed effect for each team, back and quarterback, plus the real residuals shuffled. Carried variance 2% of the play-to-play variance (1% and 4% shown). Splits (team / back / quarterback): **screens** CEO 54/33/13, Claude 55/30/15, even; **checkdowns** CEO 13/60/27, Claude 35/30/35, even. 300 draws each.
- **Can see it:** under the CEO's split, at 2%, "held" is found at least 60% of the time, **and** under the even split "held" is found at most 5% and "failed"'s false alarm (owner at exactly half, rest split) at most about 5-7%.
- Else: **"can't see it"**, and that hunch's real answer isn't opened. "Failed" under Claude's split is reported.
- One sharper design may be tried before opening, only this: for H387, D3 on 2022-2024 is **not** a substitute; the only fallback is weighting each pair by 1/sqrt(plays of the back x plays of the quarterback), so a few busy men don't decide. It is used only if the plain one can't see and this one can.

## H388: the charge
- **Claim.** A receiver whose dropbacks end in checkdowns to backs has failed to get open, so a charge for it makes his rating carry better.
- **Who ran a route:** not named in free data. Stand-in: every **WR and TE on the field** on that dropback (participation). A tight end kept in to block is charged too.
- **The charge:** on each checkdown (deciding definition above), each such man takes c x (1 / their number) x (1 - d if fast pressure). Equal shares (the CEO).
- **Fast pressure:** `was_pressure` and `time_to_throw` of **2.5 seconds or less**. About the fastest quarter of pressured throws. Fixed now.
- **Today's rating:** WAR's receiver input: (EPA a target - the position's 25th percentile among men with 50+ targets) x targets / offensive plays on the field. It is that reading only, not the whole of WAR. **Charged:** today's - c x (his charges / plays on the field).
- **Both sizes on earlier seasons only:** for the pair (s, s+1), c in {0, .1, .25, .5, 1, 2, 4} and d in {0, .25, .5, .75, 1} are those with the best mean season-to-season correlation (WR and TE apart, then averaged by pairs) over all pairs ending in s or before, all receivers. Scored pairs: s = 2018-2023.
- **Groups:** WR and TE apart, each value taken from its season-and-position mean. Men with 200+ plays on the field in both seasons. **Mover:** main team differs.
- **The one deciding number:** change in next-season correlation, charged minus today's, **movers**, WR and TE averaged by pairs. 90% range, teams of season s resampled (2,000).
  - **Held:** range wholly above 0 **and** above the 95th percentile of the random-dropback null.
  - **Failed:** the range's top is below +0.01 (not even Claude's middle).
  - **Unclear:** anything else.
- **Plain comparison:** today's rating (c = 0). If every earlier-season fit picks c = 0, the charge is never used: that is **failed**, said as such.
- **Null:** the same number of charges, with their fast-pressure flags, on random dropbacks of the season (200 draws). Also shown: random dropbacks of the same team (keeps the team's checkdown count).
- **The trap:** the charge is mostly the quarterback's and offense's checkdown habit, which carries for men who stay. Controls, shown: (a) team-season mean charge rate taken off; (b) both seasons' ratings with the team's quarterback EPA a dropback regressed out. All receivers and movers, each season.
- **The discount alone:** chosen d against d = 0 at the same c.

### Planted check (before opening)
Real season-s ratings and both seasons' real charges; next season's "today" rating is made up: as strongly tied to this season's as today's rating really carries for movers, minus beta x this season's charge, so that at a fixed charge size (c x sd of charge = a quarter of sd of rating) the gain in correlation averages 0, +0.01 (Claude's middle) or +0.03 (what a claim of "carries better" needs to matter). 300 draws; "found" = the team range wholly above 0.
- **Open** if +0.03 is found 60%+ and the 0 world is found at most about 5%. If +0.01 isn't found 60%, a "not held" says nothing about gains that small, and it's said.
- If movers can't see +0.03, the one fallback, checked the same way: **all receivers**, with the team-season mean charge rate taken off (the within-team part). If neither sees it: "can't see it", not opened.

## What this can't show
No route data, no coverage of who was open, no blocking. The split for "team" lumps the CEO's blockers with play design. A held result here changes no model; only the CEO does.
