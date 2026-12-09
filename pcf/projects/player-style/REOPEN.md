# Player style: the reopening dossier (2026-12-09)

> The CEO, 2026-12-09: "can we reopen the player style expert? ... the effect size was much smaller and the confidence interval actually crossed 0. So I think we need to reassess and maybe shift it a little bit or change how we're measuring the styles or the features, or maybe just restrict the amount of features ... Maybe we can add some more context to the data ... this will feed into the roles and archetypes ... and I think it'll give really good context to downstream experts."
>
> This page is the dossier that comes before any test, the way VOE's reopening started (`docs/COMPLEX_METHODS.md`, §3). It gathers what the build found, names the limits, and lays out the directions. No test has run. The CEO picks a direction, then gives hunches and odds, and the exploration runs.

## 1. Where the build left it (RESULTS.md, F660-F667)

| What | Result | Reading |
|---|---|---|
| **The sort:** which of 82 cells follow a player who moves | 17 on the training seasons; **7 still follow on 2021-2024**: WR depth (kept 94%), screen share (54%), deep share (97%); QB scramble rate (99%); DB road assisted share (95%); TE shotgun share (103%); LB man share on the field (62%) | **A real stable core.** About 4 of the 17 were expected to pass by chance |
| **The target:** movers' next-season yards, beside their own last season and roles-archetypes | **+0.37 points** (−0.96 to +1.88) as a ridge; +1.27 (−0.97 to +3.71) as extra coordinates. Neither beats every shuffled copy | **No forecast gain.** The exploration's +2.1 came from a hand sort with all seasons in view and all-seasons expected values |
| **Shrinking each cell** | +30.9% over the raw rate on the measure's own next season; beats the role mean in 10 of 17 cells | **Works** |
| **The over-expected cells** (YAC over expected, catch over expected) | Lose their portability once the expected model is fit on earlier seasons (kept 51%, −17%) | The portable part was in nflverse's all-seasons model, or in the gap our simpler model left |
| **Intervals** | Cover next season's rate 40% of the time | They describe this season's true rate, not next season |
| **D10** | QB depth keeps 79%, sack rate 54%; combine adds +16% for rookie WR depth; the new QB owns none of a mover's efficiency | One QB cell back in; a rookie row (needs the combine: a data sign-off) |

## 2. Why the gain was small: five causes, from the record

1. **The target asks style to do efficiency's job.**
   - Yards next season are mostly volume and efficiency.
   - P33 says style travels and efficiency doesn't, so a table of style cells shouldn't move yards much.
   - What a mover's style should move is **how he's used on his new team**: his depth, his routes, his share of screens and deep shots.
   - The build's target never asked that.
2. **The baseline already holds the stable cells.** Roles-archetypes' axes include depth of target (`t3_adot`), and they keep 73-98% across a move (F77). The 7 stable cells are mostly information the baseline already has (the build's case against, point 3).
3. **Dilution.** The ridge took all 17 training-sort cells, 10 of which don't hold on later seasons. The 7 that hold were diluted by 10 that are noise there.
4. **Power.** 171 held-out movers (WR 70, RB 52, TE 25, QB 24) can't see a gain under about 3 points. Movers between seasons are the only design used. There are more natural experiments to use:
   - 4,565 within-season team changes (2002-2024);
   - new play-callers (coaches table, 2006-2024);
   - a new QB throwing to the same receiver.
5. **Context isn't removed from the cell.**
   - A receiver's depth is part his, part his QB's, part his scheme's.
   - D10 found the new QB owns none of a mover's depth (F651), which is good news for the cell.
   - The over-expected cells, though, depend on the expected model, and ours is simple (six features).

## 3. The limits (named the dossier ladder's way)

| # | Limit | What it does | Way past it |
|---|---|---|---|
| S1 | Few movers a season | Gains under 3 points are invisible | More designs where the context changes and the player stays: mid-season trades, new QB, new play-caller |
| S2 | Movers aren't random | Teams sign players whose style fits, so "follows him" may partly be "chosen for it" | Compare against what the new team did before he came (did his depth move toward the new team's or stay his?) |
| S3 | The stable cells overlap roles-archetypes | A table that repeats the baseline adds nothing | Ask what the cells add **beyond** the baseline's axes, or make the table the baseline's revision (I701) |
| S4 | Charting is thin | Only the targeted receiver's route; no alignment for non-targets before FTN; no separation in the gateway | FTN (2022 on: motion, alignment hints), NGS separation (I700, needs your sign-off) |
| S5 | Over-expected cells depend on the expected model | A better or worse model changes "his" part | Keep the cells that don't need a model (depth, route shares, scramble rate) as the core |
| S6 | Small samples per player-season | 30 targets is a noisy season | Shrinkage (works: F662), three seasons pooled |

## 4. Directions for the reopening (unranked; the CEO picks one or a mix)

These are methods and designs, not football claims, so they don't stand in for your hunches.

**R1. Narrow the table to the stable core.**
- **What:** the 7 cells that held on later seasons, plus QB depth from D10, against the 17.
- **The test:** do they add beyond roles-archetypes' axes, and does a slimmer table make roles-archetypes v2 better (I701)?
- **Cost:** about an hour.
- **Odds:** 35% it adds with the interval above zero; about +0.5 points (80% −0.8 to +2).
- **Its weakness:** it can't fix S1 or S3.

**R2. Change the target to what style should forecast: the mover's usage on his new team.**
- **What:** his first 8 games' depth, route mix, screen and deep shares, target share by depth, compared with his old team's and his new team's rates.
- **The test:** does his old style, beside the new team's habits, beat the new team's habits alone? That's a "does it follow him" forecast, not a yards forecast.
- **Feeds:** player-opportunity's movers and the game simulator's routes.
- **Sign-off:** this changes what the target means, so it needs your sign-off (the brief's target was yards).
- **Odds:** 60% it beats the new team's habits alone; a gain of about 15% of the error (80% 5% to 30%).
- **Its weakness:** it's closer to usage, which roles-archetypes partly owns.

**R3. More natural experiments: the context moves, the player stays.**
- **What:** add three designs to the movers test:
  - mid-season team changes;
  - a new starting QB with the same receiver;
  - a new play-caller with the same player.

  Each asks how much of a cell stays with the player when his context changes. Done as difference-in-differences against players whose context didn't change, with two designs that must agree.
- **Odds:** 55% it confirms the stable core with intervals about half as wide; 25% it finds a cell the movers test missed.
- **Its weakness:**
  - a new QB or play-caller usually comes with other changes;
  - the coaches table starts in 2006, and the QB design needs starts.

**R4. Take the context out of each cell first.**
- **What:** measure each cell net of his QB, his scheme and the situation, with a mixed model: player, team-season and QB effects, fit on earlier seasons. Then sort the context-free cells again.
- **Odds:** 30% it raises the share kept for the cells that failed (YAC, catch over expected).
- **Its weakness:** I673's two-way player effect kept only 36% (killed), and P4 says the cleverer model usually ties.

**R5. (Exploratory) a learned style from the plays themselves.**
- **What:** describe each receiver's season by the distribution of his targets (depth, field side, down, formation, routes on FTN seasons) and compress it into a few numbers with a small autoencoder fit on earlier seasons. Then sort those numbers for portability like any cell. It's the one place a net has rows: about 30,000 targets a season.
- **Odds:** 20% it finds a portable axis the hand-made cells miss.
- **Its weakness:** P4, and it's hard to name what it found.

**The tempting but bad one: more cells.** Going from 82 to 150 candidate cells and letting the lasso choose.
- It looks thorough.
- It makes the multiple-testing tail longer (more false passes).
- It dilutes the stable core further.
- It's the opposite of what the build's held-out re-check said.

## 5. Data sign-offs that some directions need

- **NGS receiving in the gateway** (I700): separation, cushion, intended air yards. It helps R1, R4 and R5.
- **The combine in the gateway** (I690): the rookie row. That's a separate rookie job, not part of R1-R5.

## 6. What stays as built

The shipped table (run `a4b17b67`), its shrinkage (+30.9%) and the stable core (F661) stay. The reopening revises it; it doesn't throw it away.

## 7. Results, R5 first (2026-12-09; odds and rules in IDEAS I704-I708, commit 7071293, before the run)

**R5, a learned style (I704): promising by the rule, but thin.** Script `explore/reopen.py r5`, output `explore/reopen_r5.txt`.
- The input: each pass-catcher's season of targets (30+), as 13 shares (depth bins, field side, down, shotgun, red zone), from 2009-2024 play-by-play. The autoencoder and PCA were each fit on seasons through 2020 and compressed the shares to 3 numbers.
- **Reconstruction** on 2021-2024: the autoencoder kept 48-54% of the variance (it varied by seed), and PCA kept 49%. The net learned nothing PCA didn't.
- **Does an axis follow the player?** Of 18 axis-by-group tests, the one that passed the full rule was **RB pc0** (catches behind the line against downfield):
  - movers kept 66% on training pairs and 100% on held-out pairs;
  - the held-out lower bound was +0.08, so it barely passed;
  - its largest overlap with a hand measure was r 0.58 (air_target), under the 0.7 bar.
- **Near misses:** WR ae2 followed on both sets (movers kept 74% and 113%) but overlapped roles' depth at r 0.73, just over the bar. RB ae1 followed on both but overlapped air_target at r 0.70.
- **Target gain** on held-out movers (171):
  - PCA block +1.14 points (−1.66 to +3.88), beating 16 of 19 shuffled copies;
  - autoencoder block +0.33 (−1.87 to +2.27).
  - Neither counts. The autoencoder lost to PCA by 0.81, so a tie or loss goes to PCA.
- **Reading:**
  - The pass came from the follow rule, not the forecast.
  - With 18 tries, one narrow pass is close to what chance alone would give.
  - What's real is that the learned axes mostly rediscover depth, which roles-archetypes already holds. The one new thing is an RB's receiving style, which the hand cells don't cover well.
  - The rule says stop at the first promising direction. Given how thin this pass is, the CEO decides whether to stop or go on to R3.

**R3, the context moves while the player stays (I705): promising by the rule, but the rule turned out lenient.** Script `explore/reopen.py r3`, output `explore/reopen_r3.txt` and `reopen_r3_cells.csv`.
- **The designs:**
  - stayers whose team's main QB changed the next season (174 of 480 team-seasons);
  - stayers whose opening head coach or play-caller changed (303 of 576; play-caller is the opening offensive coordinator, else the head coach, from Wikipedia staff);
  - players traded within a season, comparing the rate on the first team with the second, against the same season's odd and even halves.
- **A new QB or a new play-caller barely dents style.**
  - On held-out pairs, 49 of 82 cells keep half or more of their repeat through a new QB, and 58 of 82 through a new coach. By comparison, 7 of 17 held for movers.
  - The rule's rescue clause fires for 5 of the 10 cells that failed the movers re-check: WR yards after the catch and YAC over expected, RB depth, DL road assisted tackles and LB dime share.
  - But passing these designs is far easier than moving teams, so the rescue mostly says what doesn't break style.
- **Mid-season trades are too few:** 16 or fewer per cell. Only 4 cells follow, so this design is inconclusive.
- **Target gain**, the build's rung 3 scored on the enlarged held-out set (movers plus context-changers, 591 rows):
  - +0.53 points (−0.26 to +1.40), beating 18 of 19 shuffled copies. Not clear.
  - The interval is 58% as wide as the movers-only one, close to the halving the idea expected.
  - By subset: stayers with a new QB +0.80 (−0.94 to +2.62); with a new coach +0.59 (−0.78 to +1.76); movers +0.37; unchanged stayers −0.20.
- **Reading:**
  - Style belongs to the player as against his QB and his play-caller: neither one resets it.
  - What breaks a style when a player changes teams is something else the new team brings, such as teammates, target competition or role.
  - That points at R2 (usage on the new team) and at a roster-competition design, more than at more context designs.
  - The rescue clause was written before the run, and it passed as written. In hindsight it was too easy, and that is noted for the retro's scoring.

**R2, the target is the mover's usage on his new team (I708): promising, and the clearest of the three, but roles-archetypes already carries most of it.** This ran on the CEO's go, 2026-12-09 ("Please continue with r2"), ahead of R1. Script `explore/reopen.py r2`, output `explore/reopen_r2.txt`; the side check is in `reopen_r2_side.txt`.
- **The target:** next season's rate for pass-catchers (WR, TE, RB, 30+ targets) on whatever team they play for.
  - The measures are depth of target, screen share, and targets a dropback while on the field. That last one stands in for target share a route, since free data has no routes-run count.
  - The tests are walk-forward, 2021-2024, with 113 held-out movers per measure.
- **Against the pass rule:** the comparison is the new team's own rate against the new team's rate plus the mover's own.

  | measure | the new team's rate alone | the mover's own alone | the mover's rate added | copies beaten |
  |---|---|---|---|---|
  | depth of target | −2.0% | 31.7% | **+32.4 points** (+19.2 to +43.7) | 19 of 19 |
  | targets a dropback | −4.0% | 20.0% | **+23.1** (+11.8 to +33.9) | 19 of 19 |
  | screen share | 7.5% | 17.6% | +14.2 (−5.6 to +26.5) | 19 of 19 |

  Two of three pass, so R2 is promising.
- **The football finding:** the player brings his usage, and the new team's habits don't impose theirs.
  - A team that threw deep last season tells you nothing about how deep its new receiver will be targeted. His own last season tells you about a third of it.
  - Movers keep 76% of the stayers' predictability on depth, and about half on target rate.
- **The side check, run after the rule:** the mover's own rate beside roles-archetypes' table (which already holds depth, t3, and target share, t1) and the new team's rate:
  - depth +1.86 (−1.63 to +6.23), beating 18 of 19 copies;
  - screen share +2.60 (−7.49 to +9.44), beating 19 of 19;
  - targets a dropback −1.88.
  - All three are ties.
  - **So the usage that style predicts is real, and roles-archetypes already delivers it.** Screen share is the one place style leans past roles, and it isn't clear.

## 8. Where the reopening stands (2026-12-09)

R5, R3 and R2 each passed their committed rule, and none adds clearly beside roles-archetypes. Together they say one thing:
- **Style is real and belongs to the player.** It survives a new QB, a new play-caller and, for usage, a new team.
- **Most of what is portable, roles-archetypes already holds:** depth and target share.
- **The leftovers are small:**
  - screen share for WRs and RBs;
  - an RB's receiving style (behind the line or downfield);
  - QB scramble rate and QB depth;
  - a few defensive cells roles-archetypes doesn't cover, such as DB road assisted tackles and LB man share.
- **Not run:** R1 (the narrow table, I706) and R4 (context taken out, I707). Both stay open with this reopening as their home.
- **Choices for the CEO:**
  - fold the leftover cells into roles-archetypes' next revision as its missing columns, and close player-style as a separate forecaster;
  - keep player-style as a descriptive expert, the "coherent story" kind, whose table explains rather than forecasts;
  - run R1 and R4 first.

**R4, the context taken out of each cell (I707): not promising; killed.** This ran on the CEO's request, 2026-12-09 ("can you test R4"). Script `explore/reopen.py r4`, output `explore/reopen_r4.txt` and `reopen_r4_cells.csv`.
- **The method:**
  - On every target, the passer's own lean is taken out. The lean is his rate on his other receivers that season, leave-receiver-out, shrunk with 50 targets toward the league's season mean.
  - It applies to the six pass-catcher measures: depth, yards after the catch, YAC over expected, catch over expected, screen share and deep share.
  - The defensive and on-field cells can't be treated this way and stay unchanged.
- **Results:**
  - **One of the 10 failed cells comes back:** RB depth, where movers keep 141% (lower bound +0.26). The rule needed 2.
  - **Cells following on held-out pairs:** 7 of 18 raw against 6 of 18 context-free.
  - **Small sharpening where style was already strong:** WR depth movers +0.62 → +0.68, WR deep share +0.53 → +0.57.
  - **Target:** the context-free table +0.38 (−1.19 to +2.11), beating 18 of 19 copies; against the raw table +0.00.
- **Reading:** the passer isn't what breaks a style when a player moves. This agrees with R3: a new QB doesn't reset it either.

## 9. The CEO's direction (2026-12-09)

The CEO, verbatim: "What if we folded these leftover measures into roles and archetypes, and we stop it from being a forecaster? And what if we use this as a descriptive expert, like an exploratory expert that is just like, it's not even an expert, it's more of just a project, an exploratory project that looks at these measures, these consistencies, these predictions, see if there's any validity, see if there's any real football happening, and we can build off of it from other experts like the roles and archetypes. So like what we learn from here, we will apply in the roles and archetypes expert. So it's not really like feeding in outputs like directly, but just taking the knowledge and adjusting roles and archetypes."

**What changes:**
- **Player-style is an exploratory project, not a forecaster.** No new forecasting runs. The registry note says so.
- **The table it shipped (a4b17b67) stays readable**, so nothing downstream breaks. It is no longer revised as a forecaster.
- **Its knowledge goes into roles-archetypes, not its outputs.** Roles-archetypes recomputes any measure it takes inside its own walk-forward (rule e holds without a cross-project feed). The fold is idea I709, homed to a roles-archetypes v2 revision, to open on the CEO's go.
- **What the fold carries:** the leftover cells, plus the four findings:
  1. style belongs to the player against his QB, his play-caller and his passer's lean (R3, R4);
  2. usage follows the player, and the new team's habits predict nothing (R2);
  3. depth and target share are already in roles (the R2 side check);
  4. a learned compression only rediscovers depth (R5).
- **Still open, homed here:** R1 (I706). Its question, whether a narrower table forecasts better, matters less now that the project isn't a forecaster. Claude would close it as not planned at the next retro unless the CEO wants it run.
