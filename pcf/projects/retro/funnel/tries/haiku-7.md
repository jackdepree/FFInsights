# haiku-7: the opponent and the game

Direction: who they play, pace, and the script expected, by position. Built only from teams' earlier games (no betting line for the forecast week).

Eight tries, one line each (idea; why football should work):

1. haiku-7_defence_share: a defence's last-8 share of offence targets/carries given to this position, times the team forecast. Why: a defence's allocation to RB/WR/TE is a stable trait; shipped forecast uses no opponent share.
2. haiku-7_game_pace: the team's forecast scaled by how much volume the opponent's defence has faced vs the league. Why: a game with lots of volume against that defence means more targets/carries for everyone.
3. haiku-7_script_margin: team's last-8 mean margin times each position's slope of usage on margin. Why: teams ahead run more, behind pass more; RBs gain on winning teams, WRs/TEs on losing.
4. haiku-7_familiar_foe: a player's share vs this opponent in past meetings, against his own share, shrunk by meeting count. Why: some players have repeated good or bad matchups with the same defence (scheme, coverage).
5. haiku-7_goal_line_allowed: the defence's last-8 rate of inside-20 targets and inside-5 carries, against league, times the player's share. Why: goal-line exposure is concentrated; defences that give many inside-5 carries hand RBs TDs and carries.
6. haiku-7_defence_form: the defence's last-3 share minus its last-8 share, times the team forecast. Why: defences change within a season (injuries, scheme); recent form may beat the long run.
7. haiku-7_venue_split: defence share given to offences playing on the same home-or-away side. Why: home teams script differently; a defence's allocation may differ at home vs away.
8. haiku-7_trailing_carries: a back's carry share when his team led vs trailed, weighted by the team's last-8 win rate. Why: a team's expected script drives carry share; RBs gain more when a team leads.

## Results (haiku stage, 2019-2020, 11,078 games played)

Gain = percent of shipped squared error removed; "both" is targets and carries together with its 90% interval; copies = shuffled copies beaten of 19 (both). Low bar (gain above 0, 10+ of 19 on both): none passed.

| try | targets | carries | both (90%) | copies (both) | low bar | what it suggests |
|---|---|---|---|---|---|---|
| defence_share | +0.00 | +0.03 | +0.00 (-0.04 to +0.05) | 11 | no | a defence's share allocation adds nothing beyond the shipped forecast |
| game_pace | -0.03 | -0.05 | -0.06 (-0.11 to -0.01) | 1 | no | scaling by opponent volume hurts; the shipped forecast already carries pace |
| script_margin | -0.30 | -0.03 | -0.12 (-0.21 to -0.03) | 0 | no | margin-on-share slopes are unstable across weeks |
| familiar_foe | -0.08 | -0.02 | -0.03 (-0.06 to -0.00) | 5 | no | past meetings with the same opponent are noise |
| goal_line_allowed | -0.10 | -0.19 | -0.16 (-0.27 to -0.05) | 0 | no | inside-5 exposure from the defence's rate is not predictive |
| defence_form | -0.04 | -0.00 | -0.03 (-0.07 to +0.00) | 4 | no | the last 3 games are no better than the last 8 for defence shares |
| venue_split | -0.02 | +0.01 | -0.01 (-0.04 to +0.02) | 5 | no | home/away splits of defence shares add nothing |
| trailing_carries | +0.00 | -0.05 | -0.03 (-0.08 to +0.02) | 7 | no | lead/trail carry splits do not help; targets interval is degenerate (carries only) |

None of the eight builds on `haiku-4_pie_active` or `e4_pie`; each is standalone. Rules: only `--stage haiku`, eight scored tries, no edits outside `tries/`, no subagents, no pushes. The `haiku-7` log lines are in the shared `tries.jsonl`.

Most surprising: `script_margin` lost 0.30% on targets with a tight interval, and `goal_line_allowed` lost on carries. Next I would try a script signal that uses each team's pace of plays against its own rushing share, rather than margin.
