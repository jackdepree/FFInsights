# Whose run is it? The CEO's backs, and what to inspect next (2026-12-26)

## The CEO's take
On James Conner at 2nd among backs, 2021-2024: "Conner looks to be too high for those years." Who should be above him: "Derrick henry, saquon Barkley, Josh Jacobs, Alvin kamara, Austin ekeler to name a few that should go above James Conner." (Not logged as a hunch: no claim about why.)

## A first look, not a test
[`teammates.py`](teammates.py): each back's points a run (EPA, regular season, 2021-2024) against the other backs on his team that season. 85 backs with 600+ plays.

| Back | WAR 7 rank (forward) | His runs less his teammates' | Rank by that gap |
|---|---|---|---|
| Derrick Henry | 1 | +0.092 | 12 |
| James Conner | 2 | +0.012 | 40 |
| Saquon Barkley | 12 | +0.100 | 9 |
| Austin Ekeler | 14 | +0.097 | 10 |
| Josh Jacobs | 22 | +0.006 | 42 |
| Alvin Kamara | 47 | +0.072 | 17 |

Arizona's other backs ran almost as well as Conner; four of the CEO's five beat their teammates by far more than he did. **Limits:** no ranges, teammates have few runs, and a good backup drags a back down. Situation isn't held. It says WAR may be paying him for the team's running game; it doesn't prove it.

## Was the debate's causal side tested? No.
The three tests run (backs' catches, one payment, hurries) were about bookkeeping and measurement. Not one was a causal test.

| Causal idea | State |
|---|---|
| A back against his own team's other backs, same season | Not run: I1540 |
| Lineup changes for a player's credit (a new man's neighbors, H383) | Not run; the method has worked elsewhere (F633, F1190) |
| Causal forests (I1520), the wide search for conditions (I1526) | Not run, long shots |
| Double machine learning for one player's credit | Not run for players; small, then a tie, for teams (H42) |
| Splitting a play at the pressure (mediation) | Dropped in the debate; earlier stage splits didn't pay (I99, I500, I1108) |
| Tracking "ghosts" | Needs tracking files: experiments only |

## Positions to inspect, in order
1. **Running back:** the whole run is his today. I1540.
2. **Receiver:** WAR's sizing step keeps only about 14% of his value (2021-2024), the least of any position, so his rating says little about his next team. H381, H382, H385, H388.
3. **Corner and safety:** the smallest spread of any position, and nothing for throws that never come (I1521).
4. **Offensive line:** also a small spread; free data doesn't name who blocked whom (I485), so a lineman resting or hurt is the way in.

## What the CEO sees on film (2026-12-27, their table)
Asked what puts Barkley or Jacobs ahead of Conner. Not logged as a hunch: no confidence given.

| Back | Signature film trait | Typical outcome against an unblocked safety |
|---|---|---|
| Saquon Barkley | Elite breakaway burst | Runs past pursuit angles for 20+ yard explosives |
| Josh Jacobs | High-speed lateral jump-cut | Forces a clean whiff in space to extend the run |
| James Conner | Contact balance & forward lean | Trucks or drags the defender for +4 hard yards |

**Against free counts, 2021-2024** ([`traits.py`](traits.py), [`traits.txt`](traits.txt); ranks among 40 backs with 400+ runs; a look, not a test):

| Back | Runs of 20+ | Runs of 4+ | Yards before contact | Yards after contact | Tackles broken per 100 runs |
|---|---|---|---|---|---|
| Barkley | 3.4% (4th) | 25th | 2.74 (6th) | 1.91 (25th) | 4.5 (36th) |
| Jacobs | 1.7% (29th) | 14th | 2.11 (32nd) | 2.16 (10th) | 8.8 (7th) |
| Conner | 2.8% (12th) | 15th | 2.27 (25th) | 2.15 (11th) | 9.0 (6th) |

The traits match the counts. But Conner equals Jacobs at breaking tackles and gaining after contact, and has more long runs, so the traits put Barkley above him, not Jacobs. Jacobs ran with less room before contact (32nd), which may hide him.
