# Build bets: roles-archetypes v2 (written and committed before any run, 2026-12-10)

Claude's odds and pass rules for the five tests the brief sets ("The build: question, design and tests"). Nothing here was run when it was written. Fit seasons 2016-2020 (frozen); test seasons 2021-2024 carry every verdict; the history is walk-forward (fit through the season before). The 2025 vault stays sealed.

## Definitions (fixed now, so the result can't move them)

- **Inputs:** the 25 per-snap rates of the fourth look plus two chance-of-a-pass columns (I716), for everyone, not just backs and linemen, since the embedding is position-less: *pass share over chance* (his pass-snap share minus what the chance of a pass on his snaps predicts) and *sub-package share over chance*. Chance of a pass is refit on the three seasons before (W27). Each rate is multiplied by e = n / (n + k), n = the count of events its rate is made of (own dropbacks, targets, carries, tackles; snaps for the situation shares), k = 10 for event rates and 20 for shares. Halves use their own n.
- **Codes:** K = 8. Columns are divided by their fit-season spread and not centred (PCA centres inside its own fit).
- **The gate:** a code's weight on rate j is its non-negative correlation with that rate on the fit seasons. A player's **applies** for a code is the weight-averaged exposure e over the rates, 0 to 1. A code is **active** when 5%+ of player-seasons have applies >= 0.5. The **value** is the code minus its mean among applies >= 0.5 rows (fit seasons, frozen), and is 0 when applies < 0.05. Repeat and mover checks read only applies >= 0.5 rows, centred by position and season (position is used to read, never to fit).
- **The ladder:** PCA, then NMF, then the autoencoder (ReLU gate, sparsity penalty, three seeds; the seed is picked by fit seasons' halves repeat only). Per rung: H = median halves r over active codes; F = share of active codes that follow movers (player-style's movers design: stayers 0.2+, movers keep half, movers' 90% interval above zero). **A rung beats the one below** only if H is higher by 0.03 or more **and** F is not lower by more than one code's worth (1 / number of active codes). Anything else is a tie and goes to the simpler rung (PCA, then NMF, then the autoencoder). The CEO, 2026-12-10: "If autoencoder ties pca then choose the simpler model." Position recovery from the codes is reported, not a bar.
- **Whose-is-it:** code = player + team-season + match. Player and team-season shares come from the worker-and-firm fit on movers, bias-corrected by the odd and even weeks' covariance; the **match share** = stayers' season-to-season repeat minus movers' (median over active codes). Each player's own part is an empirical-Bayes estimate (shrunk by the variance shares) with a 90% interval, using seasons through the one scored.

## The five tests, odds and rules

| # | Test | Pass rule | My odds | Expected size (middle, 80% range) |
|---|---|---|---|---|
| T1 | Codes repeat | at least 2/3 of active codes have halves r >= 0.5 (test seasons, applies rows) | 55% | share of active codes repeating 0.67 (0.5 to 0.87) |
| T2 | Codes follow movers | at least half of active codes follow movers | 85% | share following 0.75 (0.5 to 1.0) |
| T3 | Beats shuffled copies | the chosen rung's median season-to-season r of codes beats the best of 19 copies (each column shuffled across players within season and position, the rung refit) | 95% | real 0.45 against copies' best 0.08 |
| T4 | The player's part travels | for movers, the player's part (through the last season) predicts next season's code with a lower squared error than the raw last-season code; 90% interval (resampling players) above zero | 60% | +4% of squared error (-2% to +12%) |
| T5 | Downstream | on the crude forecaster's receiving and rushing rest-of-season boards (beside participation), v2's gain alone beats v1's role table: v2's lower bound above v1's point gain. Otherwise a tie, and the tie goes to v1 | beat 12%, tie 68%, lose 20% | receiving v2 +0.2% against v1 +0.34%; rushing +0.3% against +0.74% |

The build **passes** if T1 to T4 hold; T5 decides whether v2's table replaces v1's downstream (a tie: v1's table stays the input, v2 ships as the position-less map and the portable part).

## Other bets

- **Which rung wins:** PCA 55%, NMF 25%, autoencoder 20%. The autoencoder ships only if it beats both by the rule above.
- **Match share** (stayers' minus movers' repeat): median 0.10 (80% 0.03 to 0.20). Team-season share median 0.05 (0.01 to 0.12). Player share median 0.48 (0.40 to 0.58).
- **Gate:** at least 6 of the 8 codes active under the 5% rule: 70%.
- **Position recovery** from the codes on 2021-2024: 80-90% (80% range 75-92%), reported.
- **Matchup interactions** are not in the core; nothing is run on them.
