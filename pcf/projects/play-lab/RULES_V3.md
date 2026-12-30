# Play lab 1.2: rules (written 2026-12-29, before any version 1.2 sim run)

Brief: [`V1_2_BRIEF.md`](V1_2_BRIEF.md). Version 1.1 stays as scored (`explore/sim2.py`); version 1.2 is `explore/sim3.py`. Movement limits, sight and contact are 1.1's ([`RULES_V2.md`](RULES_V2.md)) except as below.

**Seen when written:** everything from 1 and 1.1, the review's speed test, the combine 40 medians. **Not seen:** any version 1.2 sim number, the Ravens 2023 sack times.

## Speeds, from the combine (never searched)
Median 40 by role, 2012-2024 (`explore/speeds.py`). No 10-yard split is free, so: a man speeds up at a steady burst for 1.4 s, then holds top speed. Top speed = 40 / (40 time − 0.7); burst = top / 1.4. The 10-yard times this gives (1.64 to 1.78 s) are close to the usual combine splits as I remember them; that was not checked against data.

| Role | 40 (s) | Top (yd/s) | Burst (yd/s²) |
|---|---|---|---|
| Edge | 4.73 | 9.9 | 7.1 |
| Interior rusher | 5.05 | 9.2 | 6.6 |
| Linebacker | 4.66 | 10.1 | 7.2 |
| Tackle | 5.20 | 8.9 | 6.4 |
| Guard, center | 5.24 | 8.8 | 6.3 |
| Back | 4.56 | 10.4 | 7.4 |

A blocker not chasing a free man is sliding or backpedalling: **0.65 of his running speed** (set by hand). The QB is as before. A rusher's speed trait still adds 4% a point.

## The two new knobs
**`bust`, an unblocked rusher.** With 3 or 4 rushers, one roll: with chance `bust`, one rusher, picked evenly, is taken by nobody at the snap. With 5 or 6, each man beyond four also has his own roll at chance `bust`. His assigned blocker and helper take him only once one has had him in view for **0.75 s** (the usual 0.25 s plus 0.5 s to realise; set by hand). Until then they drop to their spots, he cannot be latched, and bodies still cannot pass through him.

**`snap`, an interior quick win.** With chance `snap`, rolled for each interior rusher who was not left unblocked: he beats his man at first contact. He is never latched, does not slow for him, the blocker is the one who gives way, and from contact he is free. Edge rushers and linebackers never get it.

## Target
**Chosen now, before any number is compared with a sim: without throws aimed behind the line** (`air_yards` under 0). The lab has no screens, so this is the nearer kind of play. The same plays are left out of the hold clock. Both versions are reported.

## Fit
A setting fits if, at 10,000 plays:
1. the seven four-man numbers and the three Commanders sack times are each within two error bars (as 1.1), **and**
2. pressure on throws under 2.0 s is **above 2%**.

Knobs: the seven plus `bust` (0 to 0.4) and `snap` (0 to 0.5).

**The CEO's split** (65 to 75% of pressures under 2.0 s come from unblocked rushers) is reported on the real mix of 3 to 6 rushers, never tuned to. "Unblocked" means no blocker had touched him when he first got within pressure range.

**Each new knob:** the closest settings are re-run with it switched off.

## Only if something fits
Speed, step (under 1 point at 3 to 6 rushers), sight and no running through hold on the kept settings (a failing setting is dropped; more than 1 in 5 failing sinks it). Then kept settings committed, the Ravens file opened once by `explore/ravens.py` (scored as `V2_BRIEF.md`), 3/5/6 numbers reported (seen before), and 20 new plays.

**If nothing fits:** stop, say what is missing, leave the file sealed.

## Changed after the first property checks, before any tuning run
**A missed man cannot be blocked on that play.** This replaces "his assigned blocker and helper take him once one has had him in view for 0.75 s". As first written, the man who missed him still stood in his path and took him as he arrived: with a bust in every play, 99% of missed men were blocked at 0.8 to 1.0 s, and `bust` at 0.1 moved pressure under 2.0 s by 0.5 points. Sliding the lineman a width aside, then also keeping him shallow, fixed the interior and not the edge. So now: nobody gets hold of him; a lineman who has seen him for 0.75 s still turns and chases, and bodies still cannot pass through each other.

This goes further than the brief's "runs free until someone sees him and reacts": here the reaction cannot end his run, only the quarterback's throw or escape can. The strategy chat or CEO can veto it. Nothing was compared with a real number to choose it.

## Scoring the fresh defenses (written before either file was opened)
The CEO unsealed two sets on 2026-12-29 ("Can you please unseal the ravens sack times and the broncos sack times?", said to the strategy chat). This replaces "2025 stays closed" for that one file of Broncos times only. Nothing has compared either set with any version.

- **Which settings:** those that fit and pass the properties, committed as `explore/kept3.json`. If more than 1 in 5 fail, 1.2 is sunk; both are still opened and the scores labelled "failed version, for information".
- **Script:** `explore/ravens.py`. Ravens first, then the Broncos, one opening each, never pooled.
- **Plays used:** sacks over 1 second. Broncos: `sack_times/matched.csv`, 2025, DEN on defense, Weeks 1-16 only.
- **Score:** average gap between the 10/25/50/75/90th quantiles, in seconds, with each defense's own mix of rushers on those sacks (3 to 6). The lab's gap is the middle over the final settings.
- **Broncos rush mix:** their own 2025 charted rushers, only the game, play and rusher-count columns of those games. If more than 1 in 10 of the sacks have no count, the 2024 league mix.
- **Plain rule:** the Commanders' 2024 spread, unchanged. The lab beats it only if the 90% range of (lab gap minus plain gap), resampling games, is wholly below zero. A tie goes to the plain rule.
- **No retuning** on either set.

| Bet (Claude) | Confidence | Middle | 80% range |
|---|---|---|---|
| I1775 Ravens: the lab beats the plain rule (registered before; unchanged) | 25% | lab minus plain +0.1 s | -0.15 to +0.4 |
| I1777 Broncos: the lab beats the plain rule | 10% | lab minus plain +0.07 s | -0.1 to +0.3 |
| I1778 The settings on the CEO's 65-75% unblocked split score 0.05 s or more apart from the rest, on either defense | 20% | 0.02 s | 0 to 0.08 |
