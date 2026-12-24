"""Writes questions.md (what readers see) and answers.csv (hidden from them) for retro 15's brain test.
Fixed and committed before any reader starts."""
import csv, pathlib

HERE = pathlib.Path(__file__).parent
# id, group of related questions, answer (1 = yes), source of the answer, question
Q = [
 ("pairing", 1, "F1019 H313", "Beyond what a blitz and a deep throw (15+ yards downfield) each do on their own, does a deep throw into five or more rushers cost the offense at least 0.05 expected points a throw more?"),
 ("size",    0, "H313 RESULTS", "Do the pairings of offensive and defensive play calls, taken all together, remove at least 1% of the error in points on a play beyond what the two sides' calls remove when simply added?"),
 ("single",  1, "I1117", "Holding down, distance and field position, do play-action dropbacks gain more expected points than other dropbacks, by more than shuffled data would give?"),
 ("single",  0, "I1117", "Holding down, distance and field position, does pre-snap motion change expected points per dropback by more than shuffled data would give?"),
 ("size",    0, "I1117", "Do all the pre-snap and play-design calls of both sides, added together, remove at least 0.5% of the error in points on a play?"),
 ("pairing", 1, "I1119", "Does the particular pair of offense and defense calls change whether the ball goes to the first read (or as designed), beyond what each side's call does on its own?"),
 ("read",    0, "F1021 H314", "Comparing throws by the same quarterback at similar depth and pressure, is a checkdown worth fewer expected points than a throw to the second read?"),
 ("read",    1, "F1021 H314", "Comparing the same way, is a throw made in a scramble drill worth fewer expected points than a throw to the second read?"),
 ("slump",   0, "F1023", "Take good offenses' worst four-game stretches. Are they worse, by at least 0.05 points a play, than the worst stretch the same games would give in random order?"),
 ("slump",   0, "F1023 H315", "Do matchups of scheme (man coverage, blitz, two-high safeties, heavy boxes) explain at least 10% of the points a good offense loses in its worst four games?"),
 ("slump",   1, "F1023", "In those worst four games, do turnover points beyond usual account for more of the loss than the strength of the opponents does?"),
 ("slump",   0, "I1118", "In those worst four games, do stronger opponents, injuries and turnover luck together account for at least half of the loss?"),
 ("trust",   0, "F1024 H316", "For the same quarterback and receiver, is a pair with 50 or more earlier throws together worth at least 0.02 more expected points a target than a new pair?"),
 ("trust",   0, "F1024 H316 REVIEW", "Holding the play caller fixed, does a receiver's extra share of targets carry to next season more when the quarterback stays than when the quarterback changes, by enough that a 90% interval on the difference stays above zero?"),
 ("yac",     0, "H318", "On completions past the first-down line, with receiver and accuracy held, does a quarterback's yards after the catch over expected repeat by more than shuffled data would?"),
 ("yac",     1, "I1123 H318", "On completions short of the first-down line, held the same way, does a quarterback's yards after the catch over expected repeat by more than shuffled data would?"),
 ("yac",     0, "I1123", "With equal numbers of catches on each side, does the quarterback's part in yards after the catch repeat differently past the first-down line than short of it, by enough that a 90% interval on the difference excludes zero?"),
 ("open",    1, "F1020 H319", "Against matched throws (down, distance, depth, box), are receivers on play-action throws uncontested at least 0.5 percentage points more often?"),
 ("open",    0, "F1020 H319", "Does that extra openness account for more than half of play action's gain in completion rate?"),
 ("time",    1, "H320", "Does a quarterback who takes longer to throw (measured on his other throws) have a higher pressure rate, beyond what chance would give?"),
 ("time",    0, "H320", "Does a quarterback's time to throw explain at least a quarter of the remaining differences in pressure rate, after sampling noise?"),
 ("time",    1, "H320", "Does a quarterback who takes longer to throw (measured the same way) also have a higher sack rate, beyond what chance would give?"),
 ("hold",    1, "F1022 H323", "On dropbacks held 3 seconds or more, does a quarterback's share of throwaways repeat for the same quarterback at 0.3 or higher?"),
 ("hold",    0, "H323", "After an interception on a long-held ball, do the offense's receivers get less separation in the next three games than after an interception on a quickly thrown one?"),
 ("hold",    0, "F1022", "Does a quarterback's throwaway share improve a forecast of his next season's sack rate?"),
 ("hold",    1, "F1022 I1121", "Does the share of dropbacks on which a quarterback goes off script repeat for the same quarterback at 0.5 or higher?"),
 ("trail",   1, "I1124", "In the fourth quarter, when a team trails by 9 or more instead of 1 to 8, is the share of its passes that gain nothing at least 2 points lower?"),
 ("trail",   0, "I1129", "In the fourth quarter, when a team trails by 9 or more instead of 1 to 8, are turnovers per pass attempt higher?"),
 ("field",   1, "F1017", "Snapping inside its own 5-yard line, does an offense pass at least 10 percentage points less often than from its own 16 to 30?"),
 ("addup",   1, "F1050 I1090", "A next-game forecast of each player's targets is changed so a team's players add up to the team (split by how the team throws to each position). Does this cut the squared error of the target forecast by at least 0.25%?"),
]
if __name__ == "__main__":
    head = ["Forecast each of these yes-or-no questions about NFL football (regular seasons, 2006-2024; 'points' means expected points added).",
            "For every question give the chance from 0 to 100 that the answer is yes.", ""]
    (HERE / "questions.md").write_text("\n".join(head + [f"Q{i}. {q[3]}" for i, q in enumerate(Q, 1)]) + "\n", encoding="utf-8")
    with open(HERE / "answers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["q", "group", "answer", "source"])
        for i, (g, a, s, _) in enumerate(Q, 1):
            w.writerow([f"Q{i}", g, a, s])
    print(len(Q), "questions,", sum(q[1] for q in Q), "yes,", len({q[0] for q in Q}), "groups")
