# Exploration: outcome distributions (`outcome-distributions`)

*In progress. The summary and results go above this section when the runs finish.*

## Named before running (step 6, written 2026-12-21 before any step 6 test)

Roles are last completed season's labels from `roles-archetypes`. A defense's mix of roles is the share of its defensive snaps, over its previous four games, played by each labelled role. Everything is known before kickoff.

**H281: six pairings** (a player's role × the opposing defense's share of a role), on q10 and q90 only, against the two pieces added without pairing, with opponents shuffled within the week:

1. deep threat × pass rushers
2. deep threat × base defensive backs
3. slot receiver × slot defenders
4. passing-down back × box linebackers
5. early-down back × run defenders
6. inline tight end × box linebackers

The six are tested together as one block; single pairings are printed and counted as six looks.

**H282: three combinations**, on q10 and q90, against the same pieces added without combining, with the teammate piece shuffled:

1. receivers: the QB's past air yards per attempt × the receiver's past average depth of target
2. backs: the back's share of work that is targets × the QB's past scrambles per dropback
3. receivers: the player's projected targets × whether another receiver on his team is projected for 6 or more

Plus one open search: a small quantile tree (depth 3 or less) on the same teammate pieces, refit each season on earlier ones.

## Fixed before the main tests (step 8, written 2026-12-21 before any step 8 score)

**Which pieces go in.** A single-player piece is used only if, on 2022-2023, its 90% interval is above zero and it beats all 19 copies (I1028 has no shuffled copies: its interval alone). A tie between players is used only if it passed the same way in step 3.

**Main test 1 (I1025).** Three bases: R1, the I992 blend and the ECR bar. Primary: each base gets the new quantile lines on its **own** middle, fit on its own earlier misses (where fewer than 200 earlier rows of a position exist, the base keeps its old range; the bar and the blend only have forecasts from 2022). Secondary: the same change in q10, q50 and q90 that R1 gets, added to each base. Reported: each base before and after, and each of our two tracks against the bar **with the same new ranges**; q10, q50 and q90 apart; coverage; 2024 alone and 2022-2024.

**Main test 2 (I1026).** All of these are stand-ins; no salaries or contests are held.
- **Weeks and players:** every week of 2022-2024 in the yardstick rows. Pool: the week's top 20 QB, 40 RB, 50 WR and 20 TE by ECR position rank among players who played (a DFS user knows the inactives).
- **Lineup:** QB, 2 RB, 3 WR, TE, 1 FLEX (RB, WR or TE). No defense.
- **Price stand-in:** floor + (top − floor) × exp(−(rank − 1) / k) by ECR position rank. QB 8000/5000, k 10; RB 9000/4000, k 12; WR 9000/3500, k 18; TE 7000/3000, k 8 (top/floor). Cap 47,000; a valid lineup also spends at least 42,000.
- **Candidates:** 20,000 random valid lineups a week, the same for both methods. The **bar** is the score the top 1% of them actually reached.
- **Picking:** 4,000 joint draws of every pool player, single-player ranges unchanged; teammates tied by role-pair correlations from earlier weeks, or independent; opponents always independent. The target score is the 99th percentile of the independent draws over all candidates (known before kickoff). Each method picks 20 lineups by its chance of reaching the target, no two sharing more than 6 players.
- **Scored:** the share of picked lineups that clear the actual bar (tied against independent), their mean actual score, and the range score of lineup totals (all candidates, and the picked ones). Intervals resample weeks.
- **Best ball, secondary:** 300 random rosters a week (2 QB, 4 RB, 5 WR, 2 TE from the same pool), scored by their best lineup; range score of the weekly total, tied against independent.
