# What makes a quarterback fit his offense: the CEO's answer (2026-12-28)

Asked "Which skill matters most for a quarterback to fit his scheme?" (after H392). Nothing here has been tested. Counts are from [`qb_fit_counts.py`](qb_fit_counts.py) ([output](qb_fit_counts.txt)), 2016-2024; no results of plays were read.

## The three skills, in the CEO's order

| Skill | The CEO's words | What we can measure |
|---|---|---|
| **1. Throwing at the right time** | "a play that lasts a really long time that is thrown short means that the QB did not correctly read the play, or that something else went wrong. It could have been the receivers, but I would say part of the time that would be the QB's fault." Held long and thrown deep: "he was just waiting for the play to develop" | Seconds to the throw and throw depth, on 99%+ of throws. Held 3+ seconds: about 16,100 throws under 5 yards, 17,100 of 15+ yards. The charting changed in 2023 (the middle throw went from 2.64 to 2.40 seconds), so "long" is set inside each season. **Can't see:** whether anyone was open |
| **2. Throwing deep** | "How far can you throw? How good are you at throwing the ball deep? Because some offenses like to spread out the ball, and not every quarterback can do that." | Share of deep throws, and completions on them over what is expected. **Can't see:** arm strength |
| **3. Using his legs** | "How well can you scramble? How well can you take designed runs?" "some offenses want the quarterback to use their legs all the time, and other offenses will never ask"; "you can find the most variance in schemes for designed runs would be in the red zone or really close to the goal line" | Scrambles and designed runs, told apart. Designed runs by quarterbacks: 916 inside the 5, 1,085 from the 6 to the 20, 5,035 elsewhere. Of those inside the 5, 63% come with a yard or less to go, so sneaks are counted apart |

## The CEO's examples

| Did not fit | Did fit |
|---|---|
| Russell Wilson, Denver | Tua Tagovailoa, Miami under Mike McDaniel |
| Tua Tagovailoa, Miami under Brian Flores, 2020 | Jared Goff, Detroit under Ben Johnson, 2022-2024 |
| Justin Fields, Chicago | Geno Smith, Seattle, 2022-2023 |
| Baker Mayfield, Carolina | Sam Darnold, Minnesota |
| Nick Foles, Chicago | Baker Mayfield, Tampa Bay |
| | Ryan Tannehill, Tennessee |

- **How they are used:** a check at the end, never to build the fit score or decide the verdict. The names were picked knowing how those seasons went, so a score fitted to them would only learn who played well.
- **Eight of the eleven can be scored** on NFL throws from before the pairing. Tagovailoa in 2020 and Fields were new to the league, and Smith had about 100 throws in the three seasons before.
- **Best pair:** Tagovailoa and Mayfield are on both lists, the same quarterback in two offenses.

## The tests, when they run

- **H396:** is throwing short after holding the ball the quarterback's habit?
- **H397:** does a quarterback do better when the offense asks for what he does well, on these three skills? I1545 is its plain twin: the three skills alone, with no fit.
- **H398:** do offenses differ most in designed quarterback runs near the goal line?

What an offense asks for is read from its play caller's earlier seasons with other quarterbacks, so the quarterback's own play can't set it. H12 and H297 looked at fit before: H12 had 59 quarterback moves and H297 would have found a true effect 18% of the time. Each test therefore plants the expected size first, and stops if it is found less than 60% of the time.
