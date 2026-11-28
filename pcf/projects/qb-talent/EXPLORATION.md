# qb-talent: the exploration

> **Status:** pre-registered 2026-11-27, before any run (the CEO: "I love all three models please test them. Yes next epa per dropback is a great target. Yes pre register the exploration and run it in this session."). The designs, pass rules and odds below are committed before the scripts run; the results go under "Results", below them, and nothing above that line changes after the run.

**What we expect** is in `BRIEF.md` ("What we expect": FIP for quarterbacks). The results explain in detail only what goes against it.

## The window and the data (technical calls, for veto)

1. **The years:** 2016-2024, regular season; 2025 stays the vault. A stat that starts later is screened on its own years: PFR (bad throws, drops, pressures) and coverage from 2018; FTN's charting 2022-2024.
2. **A dropback** is nflverse's `qb_dropback == 1`, credited to `id` (the dropback's QB, scrambles included), with kneels and spikes out.
3. **The situation's expectation for EPA:** no context-live edition forecasts EPA, so a dropback's EPA is read over the same season's league mean EPA of dropbacks in its cell: down × distance (1-2, 3-6, 7-10, 11+) × field (own 1-19, own 20-49, opponent 49-21, the red zone) × the score (trailing by 9+, within 8, leading by 9+). CPOE is nflverse's own (the throw's situation), on attempts with a value.
4. **Floors:** a QB season counts with 200+ dropbacks (100+ as the second reading); a QB game with 15+ dropbacks.
5. **Movers:** a QB whose main team (most dropbacks) differs between season s and s+1. 33 at the 200 floor.

## The noise ceiling (first)

- **Split halves:** each 200+ QB season's EPA per dropback (over the situation) and CPOE in odd games against even games, stepped up to a full season (Spearman-Brown), with a 90% interval.
- **The hindsight oracle:** the target season's own reliability is the most of its spread any forecast can remove. Last season's rate alone removes about its squared repeat.
- **The fitting noise:** method 1's lasso refit with 20 seeds and shuffled row order; the spread of its gain.

## The target and the scoring (all three methods)

- **The target:** his season-t EPA per dropback over the situation, for QBs with 200+ dropbacks in t-1 and t, for t = 2018-2024 (2016-2017 only fit).
- **Walk-forward:** every fit (k, slopes, lasso, factor weights, item difficulties, loadings) uses seasons before t only.
- **The baseline:** his pulled EPA per dropback from t-1 (stabilization's shrink with k fit on earlier seasons, then the second pull's slope from earlier pairs).
- **The score:** dropback-weighted squared error. The gain is 1 - model / baseline, with a 90% interval from resampling QB pairs (2,000 draws). **"Beats" means the interval is above 0**; a tie goes to the baseline (rule k).
- **The obvious-input check:** every gain is also read against a baseline that adds his pulled CPOE and sack rate.

## Method 1: the two-domain screen (the CEO's method)

**The stats** (each a rate per QB game and per QB season, with its denominator; about 30):
- **Choices:** sack rate; scramble rate; time to throw (participation); intended depth (air yards an attempt); past the sticks (air yards at least the distance); deep (20+ air yards); NGS aggressiveness and air yards to the sticks; FTN throwaways, out of the pocket, first read, checkdowns, QB-fault sacks.
- **The throw:** CPOE (nflverse); NGS CPOE; completion rate; interception rate; PFR bad throws; FTN catchable and interception-worthy.
- **Teammates:** YAC over expected (yards after the catch less nflverse's `xyac_mean_yardage`, per completion); drops (PFR; FTN); receivers' NGS separation (target-weighted); FTN contested and created receptions; pressure rate (participation); PFR pressures.
- **Defense and scheme:** man coverage share; blitz rate (FTN); box count; play action; shotgun.
- **Results and luck:** EPA per dropback; success; first downs; touchdown rate; fumbles lost per dropback; and the H129 side bet's stat, interceptions that weren't interception-worthy (FTN).

**Domain 1, does it follow him:** split-half reliability (odd and even games); the season-to-season repeat for stayers and for movers; the share kept (movers' r over stayers' r) with a 90% interval from resampling QBs; stabilization's k.

**Domain 2, does it move his outcomes:** at the QB-game level (15+ dropbacks), the share of the spread of his game EPA per dropback (over the situation), and apart of his game CPOE, that the stat explains alone (dropback-weighted, out of fold by season), and its unique share beside all the other 2016+ stats (drop-one).

**The corners (pass rules):**
- **Follows him:** stayers' repeat 0.30+ and movers keep 50%+ (point estimates; intervals shown).
- **Matters:** 2%+ of either outcome's spread alone.
- His and matters; his but small; matters but not his; neither.

**H129's rule (as worded):** at least one stat explains 5%+ of the spread of game EPA per dropback, repeats under 0.15 for stayers, and movers keep under 25% of it (movers' r under a quarter of stayers' r, or under 0.04 when stayers' r is itself near 0). **H129 pays** if his EPA per dropback with that stat's effect taken out ("cleaned": less the stat's game-level slope, fit on earlier seasons, times his deviation from the league) forecasts the target better than the raw rate, both pulled the same way. For YAC, nflverse's own expected YAC stands in for the real one as a second cleaning.

**The score:** a lasso of the pulled t-1 stats, on the 2016+ stats, with its penalty chosen by an inner walk on earlier seasons. The stats that enter are those passing both domains on seasons before t (selection inside the walk). The all-stats lasso is read beside it. PFR's stats join for t = 2019-2024 as a second reading; FTN's stats are screened only (two target seasons are too few to fit).

**Claude's odds:**
- the screened score beats the baseline: **45%**, about +3% of the squared error (80% 0 to +7%);
- H129 as worded: **85%** (in `HUNCHES.md`); its pay test: **40%**, about +2% (80% 0 to +5%);
- sacks and depth land in "his and matters": **75%**; YAC over expected in "matters but not his": **55%**.

## Method 2: the factor model (H130)

**His teammates' quality, measured without him** (each from the teammates' previous season, so a receiver who stays with him is still partly him; the call is for veto):
- **Receivers:** the target-weighted mean, over the receivers he threw to, of each receiver's last-season NGS separation, YAC over expected and catch rate over expected (catches less nflverse's `cp`).
- **The line:** his team's pressure rate on throws out in under 2.5 seconds (pressure that came before a QB could hold the ball), and the team's designed-run EPA a carry (non-QB runs).
- **The defenses faced:** the dropback-weighted mean of his opponents' EPA per dropback allowed to other teams that season.

**His alpha:** his season EPA per dropback regressed on those factors (dropback-weighted, fit on seasons before t); the residual is his part.

**H130's test:** next season forecast (a) from his pulled t-1 alpha alone, and (b) plus the factor weights times his season-t teammates' quality (receivers weighted by their t-1 targets; who is on his team in t read from season t's targets, a stand-in for the opening roster, flagged as a small leak). Against the baseline, all QBs, and movers apart. **H130 holds** if (a) or (b) beats the baseline (interval above 0), all QBs.

**The one-step version:** a play-level ridge on each season's dropbacks: EPA over the situation on indicators for the QB, the targeted receiver (none on sacks and scrambles), his offense (team-season) and the defense (team-season), the penalty picked by an inner walk. His coefficient, pulled by the second pull's slope, forecasts t; scored the same way.

**Claude's odds:** H130 **35%** (in `HUNCHES.md`), about +1% (80% 0 to +3%); movers' gain above 0 in point: 45%. The one-step ridge beats the baseline: **30%**, about +1% (80% -2% to +4%).

## Method 3, exploratory: latent abilities (item response theory)

**The items** (each dropback's scored answers, 2016+): sacked; scrambled; ball out in under 2.5 seconds; past the sticks; deep (20+ air yards); completed; intercepted; pressured. The pass items count on attempts only, sacks and scrambles on every dropback.

**Each item's difficulty:** a league logistic model per item and season, on the situation (cell 3's down, distance, field and score), the pressure (not for the pressure item), the coverage (man, zone or unknown) and shotgun. It enters as an offset.

**The model:** logit P(answer) = offset + loading_item · ability_QB-season, with D abilities per QB season (D = 1, 2, 3), abilities drawn from N(0, 1), fit by maximum a posteriori (L-BFGS).
- **D is picked by the held-out log-likelihood:** fit on odd games, scored on even games.
- **For D = 2,** the loadings are rotated (varimax) to read them.

**The pass rules:**
- **The split appears** if D of 2+ beats D = 1 on held-out log-likelihood by more than the spread over 5 seeds, and after rotation one dimension's two largest loadings are among {sacked, scrambled, out quickly, past the sticks, deep} (a choice) and the other's among {completed, intercepted} (a throw).
- **The abilities repeat better** if the main ability's season-to-season r beats EPA per dropback's (interval of the difference above 0, resampling QBs).
- **They forecast better** if an ordinary least squares of the target on the t-1 abilities (fit on earlier pairs) beats method 1's score (interval above 0).

**Claude's odds:**
- D of 2+ wins: **70%**;
- the choice and throw split, as defined: **40%**;
- abilities repeat better than EPA per dropback: **55%**;
- they beat method 1's score: **25%**, about +1% (80% -2% to +3%).

## The backlog (a quick read, as the charter asks)

The open ideas that touch QBs have homes elsewhere (I51 and I54/I68/I85 in N1 and N4, I120 in N3, I158 in aging's build). **I99** (the QB measured on the outcome nearest his job: the after-pressure part and CPOE) is partly read by method 1's screen, which carries CPOE and the sack rate; I99 stays open in N8 (it covers every position).

## Results

(After the run.)
