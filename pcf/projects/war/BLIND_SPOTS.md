# Where WAR gets teams most wrong: the CEO's document (2026-12-27)

Asked "Which teams or games does a rating like WAR get most wrong, in your eyes?", the CEO sent a document in two parts: four blind spots of WAR models, and four fixes with free data. Its key lines, word for word, against what we already know. Counts are from [`blind_spots.py`](blind_spots.py) ([output](blind_spots.txt)), 2021-2024.

## The four blind spots

| Claim | What we know | Now |
|---|---|---|
| **Bend-don't-break defenses:** "WAR undervalues disciplined safeties who keep a lid on the defense and overvalues boom-or-bust corners" | Not tested. On 1st and 10 a 4-yard gain already counts for the defense (-0.10 points), 6 yards against it (+0.17) | **H391** |
| **Heavy motion and play action:** "Quarterbacks and receivers inside elite schemed ecosystems have inflated WAR" | Play action adds 3.8 points of completion (F1020). A QB's completion over expected is mostly not his: movers keep a third or less (F186). Not tested as a player's value | **H392** |
| **Blowouts:** "trailing quarterbacks and slot receivers still farm empty WAR" | **Mostly no.** Dropbacks down 17+ in the 4th are worse than usual (-0.09 points against +0.02). Garbage yards count less, but splitting them out gains nothing (F51); weighting plays by leverage doesn't help WAR (F738) | I1544, a cheap last look |
| **Weather:** "In 25 mph winds or heavy snow ... quarterbacks get crushed in WAR" | WAR doesn't adjust for wind. Winds of 15+ mph are 6% of dropbacks and cost about 0.06 points each | **H393** |
| **Short fields:** a turnover at the 10 "hands the offense a free +4.5 EPA touchdown drive" | **No.** Points added are counted from where the drive starts: drives from inside the 10 gain +0.07, all others +0.03 | Closed by the count |

## The four fixes

| Fix | State |
|---|---|
| Drop plays with win chance under 5% or over 95% | 15% of all plays. Not tried exactly; its cousins gained nothing (F51, F738). I1544 |
| Use who was on the field; on/off splits | **WAR already does** (2016 on). A tackle's or rusher's on/off is tested (F1190); a corner's prevented throws is I1521 |
| Split a pass into its parts (completion over expected, air yards, yards after the catch) | **VOE already does** (I452). WAR counts the whole play, with a back's targets at half since version 7. Screens and checkdowns are being tested now (H386-H388) |
| **Cap one play at 3.5 to 4 points** | **The best lead.** Capped points travel better with receivers who move (0.29 against 0.19, F1011), but a capped VOE receiver value tied (I1116). Never tried in WAR or at other positions. 2.0% of plays pass 3.5. **I1543** |
| Next Gen Stats separation, time to throw | Separation is the receiver's own but doesn't forecast his yards (F503, F998). Time to throw is partly the QB's (F21) and not in his WAR value |
