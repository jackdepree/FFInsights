# Rebuttal: the best case, narrowed

## Two facts from the code

**(a) How WAR pays a targeted pass.** Mostly whole, to both men.
- *Player values:* every dropback's EPA (expected points added) goes to the passer (`war/ratings.py:68`) and the same EPA to the receiver (`ratings.py:70-75`), read by `touch` (`ratings.py:80-93`).
- *Forecast:* built on those values. The forward value is a group multiplier times them (`war/sizing.py:91`); no split.
- *Season board:* here the other side is right. `war_season` for QB, WR and TE is overwritten with a 50/50 split (`war/split.py:164`, `204-206`). `war_forward` stays whole (`war/run.py:677-678`).

The multiplier shrinks what the double count does to the forecast. It does not decide who earned what.

**(b) The F1129 plays.** Fixed. Run defense now counts tackles for loss on run plays only (`voe/values.py:126-130`, commit 66653948, 2026-12-25). The old count runs only on request. I did not check that saved histories were rebuilt.

## Their weakest claims

1. **"WAR splits a targeted pass 50/50."** Only one board column does (above).
2. **"VOE's published run defense counts sacks."** The code no longer does.
3. **"A new model on the same columns is the same idea again."** A new *target* from old columns is new, by their own list. Their own F751: a better read of the same plays needs 161 plays where raw EPA needs 556. F1011: receiver points without interceptions travel better.
4. **"A flexible model won't recover credit a simple one misses."** True of their fake-league rows. But a small net beat the lasso in fantasy (H274, +0.59%), while F1035 tied. Say "rarely", not "won't".
5. **Natural experiments as too dirty.** Zero change types passed one yardstick (I1174, I1195). Matched designs did work for a QB (F633, F653), and lineman absences move pressure (F500; announced ones don't, F590).

## Their strongest attack: what is new in my stages

They are right about most of it. Composing the line's pressure part, the QB's after-pressure part and receiver separation tied VOE's sums (I99, I500). A pass cut into earn, catch and after-catch stages described a fake league well and was killed on real movers (I1108). So, stage by stage:

| Stage | New information, variation or target? | Verdict |
|---|---|---|
| Before the snap | None (F25, F41) | **Drop** |
| Throw, catch, after catch | Same columns, tried (I1108) | **Drop** as a forecast split |
| Yards before and after contact | Tried; little or no gain (F15, F118, F562) | **Drop** as a split; keep broken tackles as a back's trait (F1283) |
| Sack after pressure, to the QB | Tried and killed as a forecast (I112) | **Drop** as a forecast; keep as description (F40) |
| Pressure, to the rusher | A process target, with a label free data holds | **Keep** |

The one stage left forecasts sacks better than sacks do (F9) and hits-or-sacks already add to WAR (I820). It is a target, not a split of the whole play.

## Where `failed.md` contradicts my round 1

Plainly:
- **The stage split as a better forecast:** contradicted (I99, I500, I1108). My "one in four" was too high.
- **"Pressure splits sack credit" (my first surest):** true as description only. As a forecast, the QB half failed (I112), and the line's part does not follow movers (I99).
- **"Absences set the size of each position's WAR, traits the order within it":** half contradicted. Position averages from absences did predict held-out games, but sizing players' ratings to them made forecasts worse (VOE brief, third look, F19-F24). In-game knockouts also failed to size players (H247).
- **A published line "pot":** harmless as a label. Credited to the five men and added to values, it lost 2.6 points (I456).
- **"Losing a lineman costs 0.019 EPA":** overstated. With announced absences, EPA per dropback and margin don't move (F656).
- **The search for pairs on stage outcomes:** weaker than I said. Role pairs on pressure and runs added nothing (I721, H211).

## Concede and hold

**I concede:**
- A full stage split of play EPA will probably not forecast better.
- No free split of a blocker or coverage man on one play (I485, H233, F1285).
- Players who always play together need outside change.
- Absences size positions at best, and players only at QB.
- A wide pair search on these columns is likely to tie (F588, F674).

**I still hold:**
1. **The books should balance in what we publish.** Today one pass is paid whole twice in the values and the forecast, and 50/50 on one board column. That is inconsistent whatever forecasts best. It is an accounting fix, not a forecasting claim.
2. **Process targets beat outcome targets for owning credit** (F9, F751, I820). Their own surest ground for hope, too.
3. **Different questions need different methods.** Movers say who owns a trait; matched absences say what a man is worth.
4. **Unit credit where we can't divide,** shown as a label.
5. **Interactions exist** (F1019, F1284). Hunt few, named, and planted-checked. "Can't see" is not "no".

**What would change my mind:** a pressure-based split that loses to hits-and-sacks alone. **What should change theirs:** a process target that adds beyond VOE for a second position, followed across movers.
