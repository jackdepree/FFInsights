# H383 and H382: the rules, written before any answer (2026-12-26)

Binding rules: [`../RULES.md`](../RULES.md). Data opened so far: column names, status codes and base counts. No result.

Ranges are 90%. Seasons 2016-2024 at most. 2025 stays closed; 2026 isn't read.

## H383: a new man makes his neighbors look worse for a while

**Claim.** A regular is replaced; the regulars beside him who stay play worse, and the dip fades. **Compared with:** regulars at the same position whose unit had no change, in the same weeks, with the same earlier form. **What would fool us:** pull-back to normal; coaches benching after a bad spell; a replacement forced by an injury that also hurt the neighbor; QBs throwing at the new man instead (which moves the neighbor's targets).

**Two units, never pooled.**

| Unit | Men | Neighbor's number (credited to him) | Seasons |
|---|---|---|---|
| Secondary | CB, safety (snap counts) | yards allowed per throw at him (PFR weekly) | 2018-2024 |
| Line | T, G, C | his own penalties per 100 offensive snaps (play-by-play) | 2016-2024 |

Free data doesn't name who blocked whom. Run side or gap includes the new man's own block, so it isn't used. **The line's blocking can't be seen; penalties are a narrow stand-in.**

**Groups.**
- **Regular:** 70%+ of the unit's snaps in at least 3 of the team's previous 4 games.
- **Change (in season), game w:** a regular plays under 30% and a non-regular of that unit plays 70%+. First such game only for that pair of men.
- **Stayer (the neighbor):** another regular of the unit who plays 50%+ in game w.
- **Control:** a regular playing 50%+ in a team-game where every regular of his unit played 70%+, in game w and the game before.
- **Before:** the last up-to-4 games before w in which the replaced man played 70%+ (controls: last 4 games), at least 2 games; secondary also needs 8 targets.
- **After:** games w to w+2 (**early**) and w+3 to w+5 (**late**), counting only games the new man played 50%+ (controls: any game).
- **Matching:** same season, same position (T, G, C; CB, safety), game week within 1; the 10 controls closest on the before rate (and before volume as tie-break), another team.
- **Split, beside:** hurt (replaced man listed Out or Doubtful, or on a reserve list, that week) / benched (the rest); rookie new man / veteran new man; rookie replacing a veteran (the CEO's words).
- **Week 1, apart:** the new man starts week 1, was not a regular on the team in its last 4 games of the season before, and replaces a man who was. Neighbors are those regulars then and in week 1. Before = last season's last 4 games, after = weeks 1-3 and 4-6. Reported only, never deciding.

**Numbers.** For each stayer: after rate minus before rate, less the same for his matched controls, weighted by after targets (line: after snaps). Resampled by team-season.
- **Drop:** that difference over the early games (worse = positive).
- **Fade:** early minus late, among changes where the new man still played in both.

**Which group decides.** Rookie-for-veteran (the CEO's exact words) if its planted check finds the planted size 60%+ of the time; otherwise all new men, with the rookie split beside. **Secondary decides**; the line is reported apart and can't carry the claim alone.

**Planted size (Claude, before looking).** Secondary: +0.5 yards a throw early, nothing late. Line: a quarter more penalties (of the control base rate) early, nothing late.

**Verdict.**
- **Held:** drop's range above zero **and** fade's range above zero, the fake change finds nothing, and the rebuild agrees.
- **Failed:** the check could see it, the drop's range includes zero or is below it and doesn't reach the planted size; or the drop is real and the fade's range is wholly below zero.
- **Unclear:** anything else.
- **Can't see it:** drop found under 60%. The answer is not opened.

**Fake changes.** (a) Placebo men: draw as many "changes" from controls as there are real ones (200 draws); false alarms at most about 5%. (b) Made-up date: the same men, pretending the change came 3 games early, using only games with the replaced man playing. Its drop must include zero.

## H382: a deep threat creates the light box

**Claim.** With a top deep receiver on the field, defenses put fewer men in the box, and that is why the runs gain more. **Compared with:** the same man sitting in the same game, personnel and formation, less the same gap for ordinary receivers. **What would fool us:** he sits on purpose in run situations; he comes off in blowouts or hurt; his replacement blocks differently.

**Groups (WR only).** From the season before:
- **Deep threat:** top 32 WRs by receiving yards on throws 20+ yards downfield.
- **Ordinary:** WRs with 300+ offensive snaps (participation) outside the top 48.
- Seasons read: 2017-2024.

**Plays.** Runs called (no scrambles, kneels), box counted. A man's plays run from his first to his last snap of the game. A cell is one man, one game, one personnel (backs, tight ends, receivers), one formation; cells with him both on and off count. Held beside: down, yards to go, yard line, score, time left.

**Numbers.** (On minus off) for deep threats less (on minus off) for ordinary men. Resampled by team-season.
- **Deciding, part 1:** men in the box (claim: negative).
- **Deciding, part 2:** yards a run, clipped at -5 and 20 (claim: positive).

**Planted size (Claude, before looking).** Box -0.08 men; yards +0.10.

**Verdict.**
- **Held:** box range below zero **and** yards range above zero, fakes pass, rebuild agrees.
- **Failed:** a part the check could see (60%+) has a range that includes zero or goes the wrong way and doesn't reach the planted size.
- **Unclear:** anything else (including box held, yards unclear).
- A part found under 60% isn't opened; then the claim can't be held.

**Fake changes.** (a) Deep labels shuffled among the pooled men within a season, 200 times. (b) Same design on yards to go and expected pass rate, which a receiver can't change once the call is made: gaps should be near zero.

**Also said, not deciding.** The box gap with personnel and formation not held; with them held; box on all plays.

## Rebuild
[`rebuild.py`](rebuild.py) reads the raw files again with its own code: H383 by regression (dummy for a change, before rate, season-week-position effects); H382 by cell means. Agreeing means same sign and the same side of zero.
