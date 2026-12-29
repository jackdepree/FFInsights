# Play lab: the CEO's traits, and version 2's design

**Status:** the CEO's direction, 2026-12-29, with Claude's design notes. Nothing here is built. Version 1 (the pocket) had its rules locked before this came in, so it finishes as written and these traits are version 2.

## The CEO, word for word (2026-12-29)

> Okay, so what I'm thinking of is a couple traits for every person, and then 1 or 2 extra traits, like special abilities for each role or position. So I would think very generalized traits that apply to everyone would obviously be physical attributes like height, weight, muscle mass, and body fat percentage. Those are very easy to compute, and we can track momentum and inertia and force based on those, and obviously the speed and velocity. Another really important trait, which is pretty difficult to define, would be intelligence and decision making. So intelligence and decision making would be a single trait, and it would be how well a player can adjust to their immediate surroundings and their immediate information that they have. And given that immediate information, given the stimulus of information, do they make a good decision or a poor decision? And the way we can define a good decision and poor decision would be almost like another simulation. We could simulate perfect players and what would a perfect player do. But the general rule for intelligence is, can they decide decision on how best to follow their job and to do their job, to complete their job successfully. How do you get there? So it's kind of nuanced, and we can possibly leave it out for the first little bit. Another trait would be fast twitch muscles. So fast twitch muscles are generally related to agility, balance, speed, acceleration, that type of stuff. How well can you run a 3-cone drill? How fast can you turn on a dime? How well can you get hit by someone who's trying to tackle you and still bounce off of them and recover your footing? You know, that would be like fast twitch muscles. So it would be a very general trait like balance, agility, acceleration. How fast can you move from one position to another position? Another very important trait would be hand-eye coordination. So that's pretty self-explanatory. How well could you catch a ball? Can you catch a ball while running, or do you have to jump to catch it? Do you have a really good spin move as a pass rusher? Can you break down a defensive end as a tackle because you're perfectly placing your hands exactly where your hands need to be to block the pass rusher? And the same thing for the quarterback. How well can the quarterback place the ball where they need to place the ball? I would say another trait would be slow twitch muscles. So I would say, what's your top speed? Top speed might not be slow twitch, but what's your strength? How much force can you generate with your muscles? What's your strength? How strong are your tendons? You know, like if you're 300 pounds and you're really strong based on your muscle mass, like you're strong even for how much muscle mass you have, that matters, you know. Or maybe you're weak even though you have a lot of muscle mass. Some people are like that. Some people have weak muscles, but so they compensate by having a lot of muscles or really strong tendons. And then obviously each position would have a couple special traits. So running backs would have vision and juking ability, or forcing a missed tackle ability. So how well can they squeeze through a hole? How well can they find the opening? How well can they decide which side to push around a blocker that gives them the best leverage? And then also, how well can they juke? How well can they spin around a defender? How well can they stiff arm? So the same goes for wide receivers. How good are they at route running? Can they turn around really quickly? So it's really like we can base a lot of this off of video games. What do video games ask players to do? Like, oh, this player has a 90 overall rating and they have 99 overall for juking ability, you know? So this is like, it's or like, oh, this player has a really good spin move and they can get to the quarterback really well. So things like that are what we want to assign to players. And then essentially whatever your rating is, your rating can just be an average of the outcomes distribution for that trait. So the rating doesn't really matter. The way I would do it would be, we have 3 categories within each trait. So the 3 categories within each trait are, like I said, you would either have a poor outcome, a neutral outcome, or a good outcome. And most players would have a lot of neutral outcomes. But then the really good players would have obviously a larger chance of getting a good outcome and a smaller chance of getting a poor outcome. And you know, there's some players who have a different distribution. They have, maybe some players hardly ever get neutral outcomes. They only get good and bad outcomes. They're boom or bust, you know. So then once we have all these traits for all these players, we need to decide when 2 players are close enough to touch each other based on their height and weight and their arm length or whatever, you know. If they're close enough to touch, do they have a successful outcome or an unsuccessful outcome based on their traits? And we simulate within each trait, do they have a good roll, a good dice roll in that interaction? And I don't know the granularity we should do. Like, should we do every quarter of a second is 1 record and we map everyone and we give an interaction, or every half second? And I think some traits should have cooldowns, obviously. So like, you can't just spin every quarter of a second. You can only spin every 1 second. You can only juke every 1 second, you know. But some other things like the physical traits and the speed and the balance and the acceleration, that happens every single quarter of a second. So that's kind of my thoughts. I don't know what you are thinking, but I think if we build this, it would help us explore a lot of causal ideas, and it would also help us map the free data that we see onto this video game like simulation. So what are the strengths and weaknesses, and how can we push my idea further, and how can I help?

## The traits
Everyone has the general ones. Each role adds one or two special ones.

| Trait | What it does in the lab | Free data that can set it |
|---|---|---|
| **Body:** height, weight | Mass, so momentum and force. Physics, no dice | The combine: 99-100% of tested players |
| Muscle mass, body fat | Splits weight into push and drag | None. Start from weight, and add only if it fixes a miss |
| **Quickness** (the CEO's "fast twitch"): burst, turning, balance after a hit | Limits on speeding up and turning; odds of staying up when hit | 40 time 74-88%; three-cone 42-63%; vertical 72-85%. Balance has none |
| **Strength** (the CEO's "slow twitch"): force for his size | Push in a contact, beside weight | Bench 55-66% (quarterbacks 2%), and bench barely follows weight (0.10 for linemen, 0.16 for tackles) |
| **Hands** (hand-eye) | Catching, hand placement in a block or rush, ball placement | Drops and completion over expected, partly. None for linemen |
| **Decisions** | How fast he reacts, and how often he picks the best move open to him | None directly |
| **Special:** pass-rush move, route running, juke, vision | A move he can try, with a rest before the next | Little; from the CEO's eye |

(Percentages: share of combine players since 2012 with that number, by position group. Players who skip a drill aren't a random set.)

## How a contact works
1. Two men are in contact when their bodies and arm length allow it.
2. Each side's traits, their weights and the angle set the odds.
3. The result is **good, neutral or poor**, as the CEO describes.
4. **Two numbers, not one, describe a man in a trait:** how often he wins, and how rarely he's neutral. That holds the boom-or-bust player. Everyone starts with the same neutral share; it gets its own number only if one is needed (axiom 12: real boom-or-bust labels haven't held up).
5. The odds belong to the **match-up**, not to one man. A great move against great feet can be neutral.

## Time: two clocks
- **Movement: every twentieth of a second.** At a quarter of a second, a man at 8 yards a second jumps 2 yards and can pass through a blocker.
- **Choices and moves: about every quarter second,** as the CEO suggests, with rests: about a second between spins or jukes, longer if it fails.
- Contact odds are set per second, so changing the clock doesn't change who wins.

## Decisions: the CEO's "perfect player" idea
At a choice, the lab plays each open move forward a few dozen times and sees which works best. That is the perfect player. A real one sees it late (reaction time) and picks a worse move some of the time; the trait sets both. **He may only use what he could see.** It costs the most computer time, so it comes after the general traits.

## Strengths
- The causes are written down, so "what if he were stronger?" has an exact answer.
- One body and one set of traits serve every play type, so the run game can reuse them.
- Weight and speed are real numbers, so part of the lab isn't invented.

## Weaknesses
- **Too many dials for the evidence.** Six general traits for ten men is 60 numbers against about seven real ones for the pocket. Many wrong settings will fit.
- **Double counting.** Weight, strength and speed go together (weight against 40 time: 0.30 for linemen, 0.55 for tackles). Strength has to mean "for his size", and invented players must be drawn with those links.
- **Combine drills aren't football.** They are measured once, at about 22.
- **Hands and decisions rest on opinion** until something real checks them.
- **What comes out is partly what we put in.** Only numbers we didn't tune are evidence.

## Pushing it further
1. **Real bodies first.** Give the pocket real weights and combine speeds, tune on four-man rushes, and ask whether it knows which *lines and fronts* allow pressure. That uses no opinion at all.
2. **Traits earn their way in.** Add one at a time; keep it only if a number we didn't tune gets closer.
3. **The CEO as a second instrument.** They rate players good, neutral or poor on a few traits before seeing any numbers. The lab turns ratings into a pressure forecast, scored against real games and against a rating with the names shuffled.
4. **The hidden-truth exam.** Hide the traits, hand VOE, WAR and our causal methods the box score, and see who recovers the true credit.
5. **Which facts would pay most?** Two settings that fit equally but disagree show which play, charted by eye, would settle it. That tells the CEO what to watch.

## Order
| Version | Adds | Kept if |
|---|---|---|
| 1 (running) | Rusher speed and power, blocker feet and strength, all invented | It forecasts three, five and six rushers |
| 2 | Real weights and combine speeds; quickness, strength for his size; moves with rests | Untuned numbers get closer than version 1's |
| 3 | Hands and one special move a role, from the CEO's ratings | Their ratings beat shuffled ones |
| 4 | Decisions, the perfect-player way | Same rule |

## How the CEO can help
1. Judge version 1's plays when its page is ready.
2. Rank what matters most for each role (two or three traits, not all of them).
3. Rate about ten tackles and ten edge rushers, good, neutral or poor, before seeing numbers.
