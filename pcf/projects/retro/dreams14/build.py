"""Writes opus.md (the dreams, with ids, lenses and odds) and dreams_blind.md (shuffled, without them)."""
import csv, pathlib, random
H = pathlib.Path(__file__).parent
D = [
("I1070","a","Smooth ranges for a back's workload",
 "The smooth range method that beat stepped ranges for fantasy points (I1028) also fixes player-opportunity's too-narrow ranges for running backs' carries (F346: 72% held where 80% was promised).",
 "player-opportunity's saved walk-forward forecasts, next game, running backs, 2019-2024. For each test season, fit straight quantile lines (10th and 90th) of actual carries on the forecast, on earlier seasons only.",
 "Range score for carries better than the shipped negative binomial ranges, 90% interval (by player) above zero, and randomized coverage between 77% and 83%. Second outcome: the same for backs' targets plus carries.",
 "19 copies with each season's forecasts shuffled among backs within a week must do worse. Planted: actual carries spread 10% wider around the forecast in the test seasons' training rows; the lines must widen by about 10%.",
 "60%. Middle +1.0% of range score (80% -0.3% to +2.5%)", "N27"),
("I1071","a","Efficiency earns work on defense too",
 "A pass rusher's pressures per dropback, shrunk and pooled over three seasons, raise the forecast of his share of defensive snaps next season, as pooled efficiency did for receivers' and backs' work (F885).",
 "PFR pressures and nflverse snap counts, 2018-2024. Defensive linemen and outside linebackers with 150+ pass-rush snaps last season; test seasons 2021-2024, walk-forward.",
 "Squared error of next-season snap share, beside last season's share, age, draft pick and position: 90% interval by player above zero. Second outcome: next-season sacks per game beside the same columns.",
 "19 copies with the pressure rate shuffled among players of the same position and last-season snap-share fifth. Planted: +3 points of next-season share per standard deviation of the rate; must come back within 1 point.",
 "50%. Middle +1.2% of squared error (80% -0.3% to +3.0%)", "D14"),
("I1072","b","Late games on dead teams teach us less",
 "Weighting last season toward its end made player values worse (F889). The reason is that games by teams already out of the playoffs are worth less as evidence, so counting those games at half weight improves player values.",
 "VOE's saved play tables, the pcf.data.standings elimination flag (known before each game), 2018-2024. Rebuild last season's receiver and back job values with eliminated teams' games at half weight.",
 "VOE's roster-change test, 2019-2024: error lower than equal weights, 90% interval above zero, and better than half-weighting the same number of random late games. Second outcome: the player's own next-season targets and carries.",
 "19 copies giving the half weights to randomly chosen non-eliminated teams' games in the same weeks. Planted: random noise added to eliminated games' player results at twice their usual spread; the weighting must then win.",
 "20%. Middle +0.3 points of last season's error (80% -1.0 to +1.8)", "D14"),
("I1073","b","A missing cornerback moves the ball, he doesn't cost yards",
 "A missing starting defensive back didn't raise passing yards allowed (I942). Instead the offense throws to a different place: the opposing wide receivers' share of targets rises, at the expense of tight ends and backs.",
 "Snap counts, weekly rosters' game-day inactives and play-by-play, 2016-2024. A starting cornerback is one with 70%+ of snaps in each of his previous four games.",
 "Opposing wide receivers' target share over expected (their own last-8 share and the defense's last-8 share allowed) is 1.5+ points higher with a starting cornerback inactive, 90% interval by defense-season above zero. Second outcome: receiving yards of the opposing wide receivers on the yardstick.",
 "19 copies moving each absence to another game of the same defense and season. Planted: +2 points of wide receiver share in absence games; must come back within 0.7.",
 "30%. Middle +0.7 points of share (80% -0.4 to +2.0)", "D14"),
("I1074","c","The coach's nerve is the kicker's workload",
 "A head coach's fourth-down go rate over expected, which stays with him (F385), adds to the closing total when forecasting how many field goals his kicker tries next game.",
 "Play-by-play, schedules (coaches, closing lines), 2010-2024. The go rate over expected from games before this one only, pulled toward the league.",
 "Poisson error of next-game field goal attempts, beside the closing team total and the kicker's last-8 attempts, walk-forward 2016-2024: 90% interval by game above zero. Second outcome: the kicker's fantasy points.",
 "19 copies giving each coach another coach's rate from the same season. Planted: -0.15 attempts a game per standard deviation of the rate; must come back within 0.05.",
 "45%. Middle +0.4% of Poisson error (80% -0.1% to +1.0%)", "kicker-dst's build"),
("I1075","d","Siblings: two receivers, one quarterback",
 "Geneticists compare siblings because they share a home. Two receivers with the same quarterback in the same season share his arm, so a receiver's catches over expected minus his teammates' is a cleaner read of his own skill than the raw number.",
 "Play-by-play completion expectation (PCF's own walk-forward one), 2016-2024. Wide receivers with 40+ targets in both seasons and at least one teammate with 40+ from the same quarterback.",
 "For receivers who change teams, the sibling difference forecasts next season's catches over expected better than the raw number (squared error, both shrunk by their own constants), 90% interval by player above zero. Second outcome: next-season receiving yards per target.",
 "19 copies taking the teammates' average from a random other team that season. Planted: a quarterback effect of 3 points of catch rate added to all his receivers; the difference must be unmoved and the raw number must get worse.",
 "30%. Middle +0.8% of squared error (80% -1.5% to +3.5%)", "D14"),
("I1076","e","Is target share his, or was it promised to him?",
 "We say target share belongs to the receiver because movers keep it (F1). But teams sign a receiver for a planned role. If the new contract explains the carry, the share was bought rather than his.",
 "Play-by-play, rosters and OverTheCap contracts (yearly pay as a share of the cap, position-ranked), 2016-2024. Receivers and tight ends with 40+ targets who changed teams.",
 "Regress new share on old share, then add the new contract's cap share. F1 breaks if the old share's weight falls by half or more, 90% interval by player for the fall above 25%. Second outcome: the same for target depth, which nobody pays for directly and so should not fall.",
 "19 copies shuffling contracts among movers of the same position and age. Planted: new share built from the contract alone in a copy of the data; the old share's weight must then fall by more than half.",
 "20% it breaks. Middle: the weight falls 20% (80% 5% to 45%)", "D14"),
("I1077","f","The opening script is the play-caller's signature",
 "Coaches script their first plays. How much better an offense does on its first two drives than on the rest of the game repeats, and it goes with the head coach rather than staying with the team.",
 "Play-by-play, 2010-2024. EPA per play on the first two drives minus the rest, over the situation expectation, by team-season; coaches from schedules.",
 "Season-to-season repeat with the coach kept is 0.15 or more, 90% interval above zero, and higher than with the coach changed. Second outcome: first-half points next season beside the team's rating.",
 "19 copies choosing two random drives a game as the opening ones. Planted: a coach effect of 0.05 EPA a play on opening drives, constant over his seasons; the repeat must rise clearly above the copies.",
 "12%. Middle r 0.04 (80% -0.05 to +0.14)", "D14"),
("I1078","g","Two sites price the same man",
 "DraftKings and FanDuel set salaries separately. Where they disagree on a player, after allowing for their different scoring, the gap says something neither price says alone: FanDuel's price adds to DraftKings' own when forecasting his points.",
 "RotoGuru salaries for both sites, 2014-2021 (0 or blank is missing), and nflverse player stats. Quarterbacks, backs, receivers and tight ends priced on both sites.",
 "Squared error of DraftKings points, FanDuel's salary added to DraftKings' salary by position, walk-forward 2016-2021: 90% interval by player above zero. Second outcome: the same beside our fantasy projection where it exists (2020-2021).",
 "19 copies swapping FanDuel salaries among players of the same position, week and DraftKings price band. Planted: +1 DraftKings point per $500 of the scaled gap; must come back within 0.3.",
 "50%. Middle +0.5% of squared error (80% 0% to +1.3%)", "outcome-distributions' build"),
]
# After the blind read (scores.md): the two closed, and the rewritten or fixed tests. opus.md and dreams_blind.md stay as read.
CLOSED = {"I1070": "the fix already exists (F492); the open job is putting it in the shipped code", "I1072": "too few games to see an effect, even if it is real"}
FIXED = {
"I1071": ("Participation (dropbacks on the field), PFR pressures, snap counts and contracts, 2018-2024. Defensive linemen and outside linebackers with 150+ dropbacks on the field last season; test seasons 2021-2024, walk-forward. No snaps next season counts as a share of 0.",
 "Squared error of next-season snap share, beside last season's share, sacks, age, draft pick, position, a team-change flag and guaranteed money from deals signed in an earlier year: 90% interval by player above zero and a gain of 0.5% or more. Second outcome: next-season sacks per game.",
 "19 copies with the pressure rate shuffled among players of the same position and last-season snap-share fifth. Planted: +3 points of next-season share per standard deviation of the rate; must come back within 1 point.",
 "40%. Middle +0.7% of squared error (80% -0.4% to +2.2%)"),
"I1073": ("Snap counts, weekly rosters' game-day inactives and play-by-play, 2019-2024 (inactives aren't marked before 2019). A starting cornerback is one with 70%+ of snaps in each of his last four games; injured reserve counts as out for his first two missed games.",
 "Opposing wide receivers' target share over expected (their own active receivers' last-8 shares and the defense's last-8 share allowed) is higher with a starting cornerback out, 90% interval by defense-season above zero. Second outcome: opposing wide receivers' yards on the yardstick.",
 "19 copies moving each absence to another game of the same defense and season. Planted: +1 point of wide receiver share in absence games; must come back within 0.5, or the test is closed as unable to see it.",
 "30%. Middle +0.5 points of share (80% -0.5 to +1.6)"),
"I1074": ("Play-by-play, schedules (coaches, closing lines), 2010-2024. Go rate over expected on fourth downs in field goal range only (opponent's 38 or closer), from earlier games, pulled toward the league.",
 "Poisson error of next-game field goal attempts, beside the closing team total, the spread and the kicker's last-8 attempts, walk-forward 2016-2024: 90% interval by game above zero and a gain of 0.1% or more. Second outcome: the kicker's fantasy points.",
 "19 copies giving each coach another coach's rate from the same season. Planted: -0.06 attempts a game per standard deviation of the rate; must come back within 0.03.",
 "40%. Middle +0.2% of Poisson error (80% -0.1% to +0.7%)"),
"I1075": ("PCF's walk-forward completion expectation, 2016-2024. Wide receivers with 40+ targets in both seasons whose main quarterback changed, whether or not they moved, with a teammate at 40+ from the same quarterback the first season. Movers are a subgroup, reported only.",
 "The sibling difference forecasts next season's catches over expected better than his raw number and his plain catch rate do, each shrunk by its own constant (squared error, 90% interval by player above zero). Second outcome: next-season yards per target.",
 "19 copies taking the teammates' average from a random other team that season. Planted in simulated catches on the real targets: a receiver skill of 3 points and a quarterback effect of 3 points; the sibling difference must win there, or the test is closed as unable to see it.",
 "25%. Middle +0.4% of squared error (80% -1.5% to +2.5%)"),
"I1076": ("Play-by-play, rosters and OverTheCap contracts, 2016-2024. Receivers and tight ends with 40+ targets who changed teams on a new contract signed that year with the new team (extensions and traded players on old deals are left out).",
 "Regress his new pay on his old share, age, position and old yards per target; the leftover is pay his past doesn't explain. F1 needs a second half if the leftover adds to old share in forecasting his new share: 90% interval by player above zero. Second outcome: target depth, which should not move.",
 "19 copies shuffling the leftover among movers of the same position. Planted: +2 points of new share per standard deviation of leftover pay; must come back within 1.",
 "45%. Middle +1.2 points of share per standard deviation (80% -0.3 to +3.0)"),
"I1077": ("Play-by-play, 1999-2024, over a situation expectation fit on earlier seasons. Coaches with 4+ seasons as head coach; each coach's seasons split into odd and even.",
 "Opening edge (first two drives minus the rest) in a coach's odd seasons forecasts his even seasons, 90% interval by coach above zero, beside the same split for his team's other coaches. Second outcome: the opening drives' own EPA next season beside the team's rating.",
 "19 copies choosing two random drives a game as the opening ones. Planted: a coach effect with a spread of 0.03 EPA a play on opening drives; the split halves must rise above every copy, or the test is closed as unable to see it.",
 "10%. Middle r 0.05 (80% -0.15 to +0.25)"),
"I1078": ("RotoGuru salaries for both sites, 2014-2021 (0 or blank is missing), nflverse player stats and closing lines. Quarterbacks, backs, receivers and tight ends priced on both sites.",
 "Squared error of DraftKings points, FanDuel's salary added to DraftKings' salary, his last-8 DraftKings points and the closing team total, by position, walk-forward 2016-2021: 90% interval by player above zero and a gain of 0.2% or more. Second outcome: the same beside our fantasy projection, 2020-2021.",
 "19 copies swapping FanDuel salaries among players of the same position, week and DraftKings price band. Planted: +0.4 DraftKings points per $500 of the scaled gap; must come back within 0.2.",
 "45%. Middle +0.3% of squared error (80% 0% to +0.9%)"),
}
CLAIM = {"I1076": "We say target share belongs to the receiver because movers keep it (F1). But a team signs a receiver for a planned role: pay his past doesn't explain says something more about the share he'll get."}
F = ["Claim","Data","Pass rule","Null and planted check"]
def body(d): return "\n".join(f"- **{k}:** {v}" for k, v in zip(F, d[3:7]))
with open(H/"opus.md","w",encoding="utf-8",newline="\n") as f:
    f.write("# Retro 14's dreams (Opus, the strategy chat, 2026-12-22)\n\nWritten before any test and before the blind read. Homes are proposed; W64's read decides which keep them. Made by `build.py`.\n")
    for d in D: f.write(f"\n## {d[0]} · lens {d[1]} · {d[2]}\n\n{body(d)}\n- **Odds:** {d[7]}\n- **Proposed home:** {d[8]}\n")
S = D[:]; random.Random(14).shuffle(S)
with open(H/"dreams_blind.md","w",encoding="utf-8",newline="\n") as f:
    f.write("# Ideas to score\n")
    for i, d in enumerate(S, 1): f.write(f"\n## Idea {i}: {d[2]}\n\n{body(d)}\n")
with open(H/"blind_key.csv","w",newline="") as f:
    csv.writer(f).writerows([("blind","id")]+[(i,d[0]) for i,d in enumerate(S,1)])
with open(H/"final.md","w",encoding="utf-8",newline="\n") as f:
    f.write("# Retro 14's dreams, as they will be tested\n\nRewritten after the blind read (`scores.md`), before any test. `opus.md` holds the first versions.\n")
    for d in D:
        if d[0] in CLOSED: f.write(f"\n## {d[0]} · {d[2]}: closed\n\n{CLOSED[d[0]][0].upper()+CLOSED[d[0]][1:]}.\n"); continue
        x = FIXED[d[0]]; e = (*d[:3], CLAIM.get(d[0], d[3]), *x[:3])
        f.write(f"\n## {d[0]} · lens {d[1]} · {d[2]}\n\n{body(e)}\n- **Odds:** {x[3]}\n- **Home:** {d[8]}\n")
