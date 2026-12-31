# The CEO's review of pocket 1.0-first (2026-12-30)

The page was [`viewer_pocket10-first.html`](viewer_pocket10-first.html), the middle version of the first frozen set. Word for word:

> Play lab pocket, build pocket 1.0
> Play 1 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: yes | Edge rushers' depth: right | Inside push: too little
> Play 2 (4 rushers, THROWN CLEAN): wrong | tackle ground: - | QB moves: - | Edge rushers' depth: too deep | Inside push: too little
> Play 3 (4 rushers, BALL GONE): wrong | tackle ground: - | QB moves: - | This should have triggered a sack for the left end
> Play 4 (4 rushers, SACK): believable | tackle ground: - | QB moves: - | Inside push: right
> Play 5 (4 rushers, BALL GONE): unsure | tackle ground: - | QB moves: yes | When the QB moves: too early | Should the QB have left the pocket: leave right | Probably should have triggered a sack as well, but it ended up being a broken tackle by the qb
> Play 6 (4 rushers, SACK): believable | tackle ground: - | QB moves: -

## What it says
- **3 of 6 believable** (plays 1, 4, 6), 2 wrong (2, 3), 1 unsure (5). I1973 (5 or more): failed.
- **A free end who gets to him should sack him** (play 3; play 5 "probably", or a broken tackle). Play 2 of the 1.8 review said the same of a tackle. What the model did ([`trace_miss.txt`](trace_miss.txt)): play 3, one try, missed on the die; play 5, three tries, all missed. The first try of an unblocked man succeeds with `psf`, which is 0.405 in this version, the bottom of the searched 0.4 to 0.95; later tries with `ps` 0.395.
- **Inside push too little** (plays 1, 2); **edge rushers too deep** on the clean play (2).
- **Play 5:** the quarterback moved too early, and should have left to the right.

Nothing in the model was changed on this review.

# The CEO's review of pocket 1.0b (2026-12-30)

The page was [`viewer_pocket10.html`](viewer_pocket10.html), the middle version of the second frozen set. Word for word:

> Play lab pocket, build pocket 1.0b
> Play 1 (4 rushers, THROWN CLEAN): unsure | tackle ground: - | QB moves: - | Inside push: too little
> Play 2 (4 rushers, BALL GONE): believable | tackle ground: - | QB moves: - | Inside push: too little
> Play 3 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: yes
> Play 4 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: yes | Edge rushers' depth: right | Inside push: right
> Play 5 (4 rushers, SACK): unsure | tackle ground: - | QB moves: - | At 3.25 seconds the qb should be getting rapped up by the defensive tackle, this means that the play might still be live but the qb has much less likely odds to throw the ball anywhere or at all.
> Play 6 (4 rushers, SACK): believable | tackle ground: - | QB moves: - | Sometimes the qb should not run as far backwards as this play because he will want to avoid the extra lost yards if he thinks the sack is inevitable.

## What it says
- **4 of 6 believable** (plays 2, 3, 4, 6), 2 unsure (1, 5), none wrong. The first page had 3, with 2 wrong. Six plays from another setting, so this is not a measured gain.
- **Missing rule 1, wrapped up** (play 5). A rusher who reaches him can have hold of him without the play ending: he is then much less likely to throw, or cannot. In the model a try is a sack or a miss, and a miss leaves the planned release as it was. The tackle reaches him at 3.4 s, misses until 5.1 s, and sacks at 5.6 s.
- **Missing rule 2, going down** (play 6). When the sack looks certain, a quarterback should sometimes give up rather than lose more ground. The model has no such choice.
- **Inside push too little** (plays 1, 2), as on the first page.

Both rules are written down only. This was the lab's last building round, so nothing in the model was changed.
