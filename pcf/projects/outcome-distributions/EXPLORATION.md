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
