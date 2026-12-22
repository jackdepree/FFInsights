# haiku-2 notes (compression direction)

Each line: the idea, why football says it should work (written before scoring), then the score and one sentence after.

- pca_pos: Per-position PCA of each player's last 8 games of team-target share, team-carry share and snap share, keeping 2 components; the components are the features. Football: a WR's usage shape (steady target share vs. boom-bust) differs from an RB's, so one pooled axis mixes them and per-position axes keep the shape that matters for each role.
RESULT pca_pos: targets +0.10% (-0.07 to +0.25), carries +0.01% (-0.11 to +0.13), both +0.18% (+0.04 to +0.31), copies targets 19, carries 12, both 19; low bar PASS. Suggests the WR usage shape carries a little (WR both +0.43%) while RB and TE don't gain, so per-position axes help only where the role varies.

- ae_bottleneck: A seeded 2-unit tanh autoencoder (sklearn MLP) reconstructs each player's last 8 games of target share, carry share and snap share; its 2 bottleneck codes are the features. Football: a player's usage is a few numbers in disguise (volume, role, trend), and a nonlinear squeeze may find the role shape that a linear PCA line misses.
RESULT ae_bottleneck: targets +0.06% (-0.03 to +0.15), carries +0.11% (-0.09 to +0.30), both +0.09% (-0.04 to +0.22), copies targets 19, carries 17, both 19; low bar PASS. Suggests a nonlinear 2-number squeeze finds a little carry signal (mostly WR carries, +0.53%), but the interval includes 0 for every row, so it is not a find yet.

- km_profile: KMeans (k=8, seeded) on earlier players' 8-game windows; each cluster's average next-game target and carry share is the forecast for any player in it. Football: players with the same recent usage shape (steady target hog, backfield share, fading snaps) tend to take the same next-week share, so a cluster mean borrows strength across similar players instead of only the player's own history.
RESULT km_profile: targets +0.16% (-0.01 to +0.33), carries +0.04% (-0.03 to +0.12), both +0.08% (-0.00 to +0.16), copies targets 19, carries 13, both 19; low bar PASS. Suggests usage-shape clusters borrow a little strength across similar players, most for WR carries (+0.93%, interval just above 0); the both-interval still touches 0.

- trend_slope: Two numbers per player: the least-squares slope of his target share and carry share over his last 8 games. Football: a role that is rising (new starter, injured teammate, coach trusting him more) keeps rising for a week or two, while a fading role keeps fading; a linear trend is the simplest compression of that and might carry signal the level alone misses.
RESULT trend_slope: targets +0.01% (-0.02 to +0.05), carries -0.21% (-0.43 to +0.06), both -0.14% (-0.25 to -0.03), copies targets 17, carries 1, both 1; low bar FAIL. Suggests a player's recent trend in usage adds nothing the shipped forecast lacks, and on carries it hurts: the last 8 games' slope is noise beside the level.
