# Night batch D13, Haiku's four dreams (I922, I923, I924, I927)

**Run 2026-12-18 and 2026-12-21** in one of the sessions started by the build chat (the CEO asked for N24 and D13). The odds and
pass rules were committed first ([`D13_haiku_bets.md`](D13_haiku_bets.md), commit 742f5c6). The PC restarted on 2026-12-18:
I922's and I923's outputs from before it were complete (checked, then committed) and are reused; I924 and I927 ran after it.
Every script starts with `seal()` and filters to 2024 at the read; the 2025 vault stays closed. No package code changed,
no MLflow runs (discovery). Code: [`d13h_common.py`](d13h_common.py), [`d13_haiku_i922.py`](d13_haiku_i922.py),
[`d13_haiku_i923.py`](d13_haiku_i923.py), [`d13_haiku_i924.py`](d13_haiku_i924.py), [`d13_haiku_i927.py`](d13_haiku_i927.py);
output and gains per season beside each (`.txt`, `_seasons.csv`).

## In short

- **None of the dreams' claims came true.** Three add nothing; the fourth (I924) attacked F9 and F9 survived.
- **I922, the new starter's time to throw: no.** It adds -0.24% beside the flat shift (90% -0.72 to +0.23).
- **I923, injury aftershocks: no.** A new injury doesn't raise the next weeks' new-injury rate. The later bump is the same man going out again.
- **I924, pressure is one charter's habit: no.** A second charter ranks the rushers much the same way.
- **I927, rushing OLBs and stuff rate: no.** -0.01% (90% -0.21 to +0.19).
- All four planted checks passed, so each "no" is one the test could have seen otherwise.

## Verdicts against the odds

| Bet | Odds (written first) | Result | Size bet (middle, 80%) | Size result |
|---|---|---|---|---|
| I922 term cuts the 4-game error 5%+ | 25% | **No** | +2% (-1 to +5) | -0.24%: inside |
| I922 planted check passes (added) | 80% | **Yes** | | |
| I923 pass rule | 25% | **No** | +2% (-1 to +6) | -0.00%: inside |
| I923 lag-1 bump above zero (added) | 40% | **No** (-0.012) | | |
| I924 cross-source r at least 0.6 ("it holds") | 30% | **Yes** | 0.65 (0.45 to 0.80) | 0.90: above |
| I924 B repeats 0.5+ (added) | 45% | **Yes** (0.60) | | |
| I924 disattenuated r at least 0.6 (added) | 55% | **Yes** (1.42, over 1: see case against) | | |
| I927 pass rule | 25% | **No** | +1.0% (-0.3 to +2.5) | -0.01%: inside |
| I927 reaches the 2% bar (added) | 8% | **No** | | |

## I922: the new starter's time to throw

1,098 team-games (games 1-4 after an in-season change), 361 new starter-seasons; 704 rows have 150+ of his earlier dropbacks. Walk-forward, test 2018-2024 (888 rows).

| Reading | Result |
|---|---|
| Gain in squared error beside the flat shift | **-0.24%** (90% -0.72 to +0.23) |
| Pooled slope of the miss, EPA a play per sd (sd 0.107 s) | +0.0037 (-0.0030 to +0.0108) |
| Completion rate over expected, points per sd (second outcome) | -0.145 (-0.607 to +0.321): sign disagrees with EPA |
| 19 copies' best | +0.07% |
| Planted -0.05 EPA a play per sd | slope 105% back, gain +13.8%; nothing planted -0.24% |

By season: -0.4, -0.2, -0.7, +0.3, +0.1, +0.5, -1.1. **Killed** (F918). The planted -0.05 is a large effect; the interval's top (+0.2%) is far under the 5% bar.

## I923: aftershocks

50,160 team-position-games, 2013-2024, eight position groups; a new onset is a starter listed Out who wasn't the game before.

| Reading | Result |
|---|---|
| Cluster term, walk-forward gain 2015-2024 | **-0.00%** (-0.01 to +0.00); 2015-18 -0.01%, 2019-24 +0.00% |
| Decay exponent (grid -0.5 to 3) | -0.50 (-0.50 to +3.00): pinned at the edge, no decay to measure |
| Extra onsets the next game per onset (base 0.044) | **-0.012** (-0.020 to -0.003) |
| Games 2-4 later, all onsets | +0.016 (+0.010 to +0.022) |
| Games 2-4 later, without men who had an onset in the 6 games before (added) | **-0.009** (-0.014 to -0.005) |
| Team's offense miss on its summed cluster term (second outcome) | -0.0032 EPA a play (-0.0069 to +0.0007) |
| Planted +5% chance after an onset, in a shuffled world | lag-1 +0.054 (+0.008 with none); gain +0.26% |

**Killed** (F919, F920). **The dream's 2% bar couldn't be met by anything this size:** even the planted +5% only gives +0.26%, because onsets are rare and random. The lag estimates are the real test.

## I924: a second charter (null fixed first)

1,724 rusher-seasons (1,240 DL, 484 OLB), 2018-2024, 150+ dropbacks on the field. **A** is PFR's pressures a dropback; **B** is the play-by-play's sacks and QB hits credited to him. Both have season and position means removed.

| Reading | All | DL | OLB |
|---|---|---|---|
| Cross-source r | **0.904** (0.894 to 0.915) | 0.894 | 0.925 |
| A repeats season to season | 0.678 | 0.640 | 0.765 |
| B repeats | 0.597 | 0.558 | 0.722 |

- Same-team swap null: mean r +0.10, 90th percentile +0.12. Planted +4 points on 20 rushers in A: found +4.0 (+0.0 with none).
- **Added after the run, and the reading to trust:** A contains B's sacks and hits, so 0.90 is partly the same events twice. PFR's **hurries** alone (nothing B counts) against B: same season 0.48; a season apart **0.44 and 0.47** (1,073 pairs), against hurries' own repeat of 0.45: 0.84 after dividing out the repeats.
- **The pass rule held, so F9 stands; the dream's claim is refuted** (F921). The F34/F44 change in participation's flag can't touch this: neither source is that flag.

## I927: rushing OLBs and stuff rate

3,215 defense-games, 2018-2024; the term is the previous game's OLBs' rush share; baseline is a refit of F317's inputs.

| Reading | Result |
|---|---|
| Gain in squared error, test 2019-2024 | **-0.01%** (-0.21 to +0.19); by season -0.1, +0.2, +0.1, -0.6, +0.1, +0.3 |
| Yards a designed run allowed (second outcome) | -0.07% (-0.50 to +0.35) |
| 19 copies' best | +0.20% |
| Planted -0.020 of stuff rate a sd | slope 103% back, gain +4.8%; nothing planted -0.17% |

**Killed** (F922).

## Closed rows

| # | Result |
|---|---|
| I922 | **Killed** (F918) |
| I923 | **Killed** (F919, F920) |
| I924 | **Claim refuted; the pass rule held** (F921, F9 confirmed) |
| I927 | **Killed** (F922) |

The IDEAS rows are still under Open: the verdicts are appended at the end of `IDEAS.md` for the build chat to move. No new ideas (I977-I979 unused). Nothing new for `CONSISTENCY.md` from these.

## The case against

- **I922:** time to throw is partly the old offense's (F21), and a new starter with little history gets 0 (394 of 1,098 rows have under 150 dropbacks). The slope could differ for backups and returning starters, which I didn't split.
- **I923:** "starters" are picked by that season's snaps, so a man hurt early and gone for the year may rank as a backup and drop out. That removes some real onsets and could push the next-game estimate down. Only game-day Out counts: in-game injuries and men moved to reserve aren't seen. The planted check's "nothing planted" reading (+0.008) sat near its 0.01 limit.
- **I924:** A and B share games and dropbacks, and both are human charters who may share habits. The season-apart reading also carries a rusher's steady usage. A disattenuated r above 1 (1.42) says the 0.90 is shared events, not two views agreeing that well.
- **I927:** "OLB" is the depth chart's label, which mixes 3-4 edge rushers and 4-3 linebackers. The front's own stuff rate comes mostly from the linemen, so a null was likely.

## Technical calls (for the CEO to veto)

1. I922's second outcome is the completion rate over expected, since no completion forecast exists; the plant went on the outcome, not on time to throw.
2. I923 counts new onsets only, starts in 2013, and starters are the top by season snaps (QB 1, RB 1, WR 3, TE 1, OL 5, DL 4, LB 3, DB 4).
3. I924's second source is the play-by-play's sacks and QB hits, not participation's flag (which names no rusher); the null is a same-team swap; correlations are within season and position.
4. I927's baseline is a refit on `d_st`, `o_st` and `prior_st`, not F317's saved forecast.
5. Added after first runs, and marked so: I923's lag intervals and first-onset variant; I924's hurries-only reading.

## For the retro's by-model scoring

**Haiku: n run 4, n paid 1.** The 1 is I924, counted because its pre-written pass rule held; it paid as a confirmation of F9, and the dream's own claim was wrong. **If a dream must be right to have paid, it is 0 of 4.** That call is open for the CEO.
