# Charting guide: what happened on each throw, and who played well (rewritten 2026-12-28)

The CEO charts games by eye and talks; a note-taking session writes it down. Two goals:
1. **The facts no free source has:** was there deep help, and whose play was it?
2. **How well the pivotal players did,** in words that can become a grade later, the way PFF grades players.

## Which plays
**Every pass thrown to someone, by both teams, in one whole quarter.** About 16. Include the dull ones: a table of only big plays makes everyone look better or worse than he is. Charting one offense only is fine if you say so at the start. Skip runs, sacks, spikes and throwaways, unless one is worth a note.

## What to say on each throw
**1. Find the play.** Quarter, clock at the snap, offense, down, and the number thrown to.

**2. Three quick answers.** "Can't tell" is always fine.
- **Who had him?** The closest defender's number when the ball arrived, or "nobody".
- **Deep help?** Was a safety over the top and close enough to matter? Yes, no, or can't tell.
- **Whose play was it?** One answer.
  - Caught: **corner** (whoever had him), **safety**, **scheme** (left open by the call), or **offense** (good coverage, better play).
  - Not caught: **defender**, **bad throw**, **drop**, or **pressure**.

**3. The pivotal players.** The one to three who decided the play, on either side. For each: **his number, what he did, and one grade word.**

| Say | Meaning | Becomes |
|---|---|---|
| **Great** | Won the play; few players do that | +2 |
| **Good** | Better than his job asked | +1 |
| **Fine** | Did his job | 0 |
| **Poor** | Lost his part of the play | -1 |
| **Terrible** | His mistake decided the play | -2 |

**4. Then talk as long as you like.** Blocking, the read, what else was open.

## What your first 13 plays already do well
- **You name the man and what he did,** on both sides. "23 failed to follow Bowers" can be graded. "Bad defense" can't.
- **You see the players the stats miss:** 65 missing his block on 28, 2 picking up the blitz, 34 needing to be farther ahead to block.
- **You see what didn't happen:** who else was open, and when the ball should have come out.
- **You change your mind out loud.** On the 10:48 play the line looked beaten, then looked like it let the rushers through on purpose. Keep doing that.

## Four ways to make it better
1. **Say deep help and whose play it was every time.** The 13 plays answer who had him 9 times, deep help 4 times and whose play 4 times.
2. **What you saw first, then why.** "53 dropped deep" is what you saw. "He should have had 80" is a guess about his job, since TV doesn't show the call. Say "guess" for those.
3. **Grade the job, not the result.** A perfect throw that gets dropped is still a good throw.
4. **Give "fine" often.** Most players on most plays just do their job.

If you leave something open, keep moving. More plays beat complete ones.

## Your Bowers play in the full shape
The facts are yours. **The grade words, and the "whose" answer, are Claude's reading of your words, to show the shape. Change any of them.**

> Q1, 14:26, Raiders, 2nd down, to 89 (Bowers). Had him: nobody. Help: not said. Whose: safety (23), guess.
> - 23 (Titans): left Bowers and rushed, no chance to get there. Terrible. Why: chose to, or a called blitz (guess).
> - 57 (Titans): got pressure on Mendoza. Good.
> - 34 and 80 (Raiders): strong blocks after the catch. Good.
> Notes: Bowers had an easy run up the field.

## To keep it honest
- Don't look up stats or a PFF grade first. These are your grades, on our own scale.
- Judge the play, not the name on the jersey.
- Say so when TV didn't show enough. A missing answer is better than a made-up one.
- Later, chart one quarter again without looking at the first. If the two agree, the grades can be trusted.

## Note to the note-taker: the mission
You are helping the CEO build **our own data set**: things a person can see in a game that no free source records. It feeds two player-value models, VOE and WAR.

**It is an experiment.** It may grow to more games, more kinds of play and grades for many players. It may also be parked after a few quarters as a one-time trial. Both are fine outcomes. So write every play as if a stranger will read it in a year: complete, in the same shape, clear without the film.

- **The CEO's eye is the data.** Write what they said. Never add a grade, a reason or an answer of your own, and don't look anything up.
- **Only the CEO gives a grade word.** If they describe a player without one, write `grade not said` and keep their exact words about him ("slow to reach", "definite weak point"). Those words can be turned into a grade later, so don't soften them or swap in others.
- **Keep the seen apart from the guessed.** Reasons go after "Why:", marked `(guess)` if they sound unsure.
- **Ask at most one short question a play,** the most important thing missing: first the clock or receiver, then deep help, then whose play, then a grade word. Then move on.
- **Leave the plays the CEO typed as they are,** unless they ask you to change them.

## What happens to it afterwards
- **Pilot:** one quarter from each of three games, about 45 throws.
- **Matching:** quarter, clock, offense, down and receiver found the exact play 99.7% of the time on 2024's throws, even with the clock 10 seconds off. No film is stored, only the notes.
- **Words to grades:** Claude turns the CEO's words into the -2 to +2 scale without seeing the play's result, and the CEO checks a sample.
- **Grow it or park it (I1624)?** Grow it if a second look gives the same deep-help and whose-play answers at least 80% of the time, and the same grade or one step away at least 80%, and fewer than a third of answers are "can't tell". Otherwise park it.
- **Limits:** 45 throws can't rate a player; most will be seen only a few times. The pilot tests the method. 2026 notes are saved now, and no test uses them until the season is over.
- **Who had him** isn't used to rate corners over a season, since free season totals already do that. It says whom the other answers are about.

## CEO Charting (below)

> Week 16, 2026, Tennessee titans at Las Vegas Raiders
> q1, 15:00, raiders, 1st down. mendoza throws early to 80. covered by 18, 18 was slow to reach ian thomas. mendoza had one more second before he could have thrown the ball deeper into the middle of the field. the offensive line held well. the defense read the play and and only left 80 [ian thomas] open.
> q1, 14:26, raiders 2nd down. mendoza pressured by 57, threw to bowers. bowers had an easy run up the field due to the strong blocking of 34 and 80. number 23 of the titans defense failed to follow bowers on the coverage and chose instead to follow 57 towards mendoza, this was the definite weak point in the defense because bowers was left uncovered and 23 had no chance to reach mendoza before 57.
> q1, 10:48, raiders, 3rd down.

### Spoken plays, written down by the note-taking session

Everything here is the Raiders on offense. The strategy chat checked it against what was said and fixed four slips. The exact words are in [`charting/2026_w16_TEN_LV_spoken.md`](charting/2026_w16_TEN_LV_spoken.md); if the two differ, those win.

> Q1, 10:48, Raiders, 3rd down, to 2 (Jeanty). Had him: 26 (Harris). Help: not said. Whose: not said.
> Notes: Shotgun snap. The offensive line failed almost at once: the center and right guard blocked nobody, and the defensive tackle got to Mendoza right away. Mendoza made the right call and threw to 2, Jeanty, who was covered by 26 Harris in zone. 26 had to choose between Jeanty and 4, who moved to the other side. Good play design by the Raiders. The Titans seemed caught off guard by 4's switch: 53 should have been covering Jeanty, but 53 was covering what looks like Brock Bowers or the tight end. 23 was the safety, but was moving to midfield on the left and should have come up into the play earlier. The cornerback was backing up far. 23 should have committed to covering one of them. So this is less 23's fault than the coverage mix-up. The line did not really fail: the center and right guard appear to have been designed to let the runners through. Jeanty made a good catch, then slipped and did not make the cut wide right. He should have gained more yards.
> Fault labels (CEO's words, compacted): 26 and 23 (coverage: 26 had to choose between Jeanty and 4; 23 did not commit to either and was late to the play, moving left, cornerback too deep); 53 (wrong man: covered the tight end, not Jeanty); Jeanty (slipped, no cut wide right); offensive line not at fault (designed blocks). Offense design: good.

> Q1, 9:11, Raiders, 1st down, to 2 (Jeanty). Had him: 33 (about 5 yards away, supposed to be on him). Help: can't tell. Whose: not said.
> Notes: Bowers in the backfield. Mendoza dropped deep in the pocket and had plenty of time. Left tackle was not perfect in pass protection. Jeanty ran a good route. 80 was also open, completely wide open. 53 was supposed to have 80 and did not. 33 was supposed to have Jeanty but was about 5 yards off, in the middle of the field. Linebackers blew both coverages. Could not see the safeties or corners: they went deep, which seemed to confuse 53 and 33. Unsure whether 33 is a linebacker. Mendoza threw to Jeanty instead of the open 80. Jeanty got a few more yards than he should have; he could have been stopped earlier.
> Fault labels (CEO's words, compacted): 53 (blew coverage on 80, who was wide open); 33 (off Jeanty by about 5 yards, confused by deep safeties and corners); Mendoza (chose Jeanty over open 80); left tackle (not perfect in protection, minor); Jeanty (could have been stopped earlier, extra yards). Good route by Jeanty.

> Q1, 8:35, Raiders, 1st down, to 34 (screen). Had him: 28 (outside, moved around 65). Help: not said. Whose: defender (28).
> Notes: Offensive line collapsed, gave Mendoza almost no time. Screen to 34. 65 completely missed his block on 28; had he blocked 28, the play could have gained about 10 yards. Defensive line played very well: 4 pass rushers beat 4 blockers. Two linemen went left for the screen but did not reach 28 and did not block him. 74 had no one to block. 65 and 74 should have been able to block 28. Mendoza should have thrown about half a second earlier so 34 could cut inside away from 28, who was outside and had moved around 65. A dead play because of 28's good job.
> Fault labels (CEO's words, compacted): 65 (missed block on 28); 28 (good play, defender); 74 (no one to block, not at fault); Mendoza (throw about half a second late; 34 needed to be released sooner); 2 linemen going left (did not reach 28).

> Q1, 7:58, Raiders, 2nd down (13), to 4 (Washington). Had him: not said (26 and 53 both in the middle, reacted fast). Help: not said. Whose: not said.
> Notes: Showing pressure (Titans [?]), 2 linebackers dropped back. 4 picked up some coverage. 70 not blocking anyone. Mendoza faced pressure: the defensive line got close but did not get to him, and the offensive line did not block well. No one was open; everyone looked covered. Mendoza threw short to 4. 26 made a good tackle on 4 for 0 yards. 89 looked like he beat his coverage for some yards, a small gain; Mendoza could have thrown to 89. 26 and 53 were covering 18 in the middle and reacted very fast to 4. 4 should have moved farther right instead of staying in the middle, where 2 defenders already were. Basically no gain.
> Fault labels (CEO's words, compacted): Mendoza (could have thrown to 89 instead); 4 (stayed in the middle, should have moved right); 70 (not blocking anyone); offensive line (did not block well); defensive line (got close, did not get to Mendoza); 26 (good tackle); 53 (reacted quickly, in the middle).

> Q1, 7:26, Raiders, 3rd down, to 80 (Ian Thomas). Had him: 26 (53 next closest). Help: yes (deep safeties and corners all went deep). Whose: scheme (defense's fault for not staying short for the zone players).
> Notes: Short throw to 80, wide open; the defenders all went deep. Mendoza should have thrown sooner to 80 so he would have had more room to run. Thomas broke the first tackle and almost got the first down. Jeanty may have been the smarter throw: 2 had no one near him. On the right, the closest defender to Jeanty was 33 or 25. 33 was playing the middle of the field; 25 was playing man and went far deep. Lots of safety help for the receivers, all going deep. A vertical-looking play that left the underneath area completely open. Fault of the defense for not staying short with the zone players.
> Fault labels (CEO's words, compacted): defense (did not stay short for zone players); Mendoza (threw too late; could have thrown to Jeanty instead); 33 and 25 (went deep, away from Jeanty); 26 (closest to 80, nearby); Thomas (broke first tackle, good run).

> Q1, 6:48, Raiders, 4th down (1 yard), to 89 (number only, name not said). Had him: 11 and 26 (shared). Help: not said. Whose: not said.
> Notes: Play action, needed 1 yard. 57 beat his block and almost reached Mendoza, knocking him off his feet. Mendoza made a good throw to 89 for the first down. 11 and 26 both had responsibility for 89 and 80, who ran the same direction on the route. 80 was basically blocking so Mendoza could throw to 89. The whole play was designed for 89. 25 (guess) had tight coverage on 81. Barely got the first down; very close.
> Fault labels (CEO's words, compacted): 57 (beat block, almost got Mendoza, off his feet); Mendoza (good throw, made the first down); 11 and 26 (shared 89 and 80); 80 (blocking, not a route); 25 (guess: tight on 81).

> Q1, 4:18, Raiders, 2nd down, to 80 (Ian Thomas). Had him: 53 (on top of 80 at first, then let him go); 26 also did not follow. Help: yes (23 or 25; unsure). Whose: scheme (defense misaligned).
> Notes: Good pass protection, Mendoza had room and did not need to move. Threw decisively to 80, who got through the zone. 80 beat 53 and 26; neither followed him, so an easy catch. 80 took a huge hit from 21 and almost got hurt. 53 covered 80 briefly, then let him go past. 53 should have followed him; no one else was his to cover. Number 1 on the offense was covered by 2 people, a safety and a corner, for no reason. 33 was playing zone right next to 53. 53 got help from 23, the safety, or maybe 25. 25 misread the play and should have moved up to match 80. Mendoza read it, saw 53 in zone, and did not go to him. 9 was double covered. The defense was misaligned on who to cover. 80 could have scored, but 21 recovered fast and made a good tackle. 21 should not have been there; they were covering 9.
> Fault labels (CEO's words, compacted): 53 (should have followed 80); 26 (did not follow 80); 25 (misread, should have matched 80); 21 (good recovery, good tackle, but was out of position covering 9); 33 (zone next to 53); scheme (defense misaligned, gave up a big gain); 9 (double covered); Mendoza (read it correctly, decisive throw); pass protection (good).

> Q1, 2:10, Raiders, 3rd down, to 9 (Jalen Naylor). Had him: not said. Help: not said. Whose: bad throw (not caught).
> Notes: Mendoza missed 9 completely, Jalen Naylor in the back of the end zone. A huge miss by Mendoza; he did not have much pressure. Defensive line did okay. The offensive line stumbled in pass protection on this play. The defender who should have covered 9 was the safety. 53 (linebacker) dropped deep into the end zone and should have been able to cover 9. The same goes for 23.
> Fault labels (CEO's words, compacted): Mendoza (bad throw, huge miss); offensive line (stumbled in protection); defensive line (okay); safety (should have covered 9); 53 (dropped deep, should have covered 9); 23 (same as 53).

> Q2, 15:00, Raiders, 2nd down, to 2 (Jeanty). Had him: 53 (closest; also made the tackle). Help: yes (safeties deep, tracking the deep receivers). Whose: not said (CEO blamed 53, a linebacker).
> Notes: Offensive line held up at the start. Play action; Mendoza started facing away. A deep play pulled 23 and 53 away from the first-down marker, which let Mendoza throw to 2. He could also have thrown to 34, but 2 was the better throw because 34 can block. 34 should have run a bit farther ahead, closer to 2, to block for him. The offensive line held pretty well. Mendoza could have waited longer, but chose not to throw to the 3 deep receivers. If he had gone to the checkdown or read the wide receiver coverage sooner, he could have thrown to Jeanty even sooner, with 34 blocking. 53 was closest to Jeanty and made the tackle. 53 was responsible: he went too far back into coverage with the safeties tracking the deep receivers. He should have stayed much closer to the first-down marker and gave Jeanty a huge opening.
> Fault labels (CEO's words, compacted): 53 (responsible: too deep, gave Jeanty a huge opening); 23 (pulled deep by the play); 34 (should have run farther to block for 2); Mendoza (could have thrown to 34 or waited; picked the better throw to 2); offensive line (held pretty well).

> Q2, 14:22, Raiders, 1st down, to 89 (Bowers). Had him: not said (23 should have been on him). Help: not said. Whose: not said.
> Notes: Blitz. 65 completely let 33 through. 2 picked up the blitz well. Mendoza sat right behind the protection; very good. Very long pass to 89. 23 and 53 were in zone; it looked like man coverage on 89. 23 should have followed Bowers closer; he gave Bowers a big opening. 53 should have moved much closer to 89; he was covering no one in the middle, sitting there waiting for no one to come to him. 33 and 26 were on the other side covering 80, who was blocking the whole play; 33 and 26 did nothing that play.
> Fault labels (CEO's words, compacted): 65 (let 33 through on the blitz); 2 (good pass protection); Mendoza (very good, sat behind protection, long throw); 23 (zone, should have followed Bowers closer); 53 (too passive, covered no one, should have been close to 89); 33 and 26 (covering 80, who was blocking; did nothing); 80 (blocked the whole play).

> Q2, 13:13, Raiders, 2nd down, to 80 (Ian Thomas). Had him: not said (53 was nowhere near 80). Help: not said. Whose: not said.
> Notes: Play action. Offensive line crushed the 3 pass rushers. Only 3 rushers because 11 was supposed to rush but was assigned to cover 4 in the flat. Easy dump-off to 80; 80 got open well. 53 nowhere near 80. 89 was double covered by 26 and 21. 33 did an okay job on 9. 4 was also open. Mendoza could have thrown to 80 or 4. 80 had no room: 4 defenders were on top of him right after the catch, so no yards after catch.
> Fault labels (CEO's words, compacted): 53 (nowhere near 80); 11 (assigned to cover 4 in the flat, not rushing); 26 and 21 (double covered 89); 33 (okay on 9); 80 (good job getting open); Mendoza (dump-off to 80, option of 4 also there); 4 (open in the flat).
