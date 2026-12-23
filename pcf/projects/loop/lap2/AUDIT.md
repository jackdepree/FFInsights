# Lap 2: the audit (2026-12-23)

**The scoring was sound; the search was shallow, and the card missed a known gain.** From the scorer's log (43 entries) and the reruns in [`recheck/`](recheck/).

**What worked**
- Both gate passes reproduced exactly, and the noise was as expected: about three lucky passes in 36 tries. Five passed, one was solid.
- 2026 stayed sealed.

**What didn't**
1. **Wide, not deep.** 36 tries were scored between 11:06 and 11:12, each one column added to the same model. None used an earlier try's result.
2. **The best result was already ours** (I342). The card should have listed it.
3. **A tie passed the gate** (u07).
4. **Some "no gain" results say little.** H299, H301 and H303's columns never moved a forecast by more than about half a yard. The football checks carry those verdicts, not the forecast.
5. **Two beliefs weren't tested as the CEO meant them, or may not have been:** H300 (separation exists only on throws he got) and H301 (we picked a reading).
6. **The seasons are worn.** 2019-2024 has now been read by most of our projects, so a gate pass there is weaker proof than it looks.

Fixes: rows 19-25 of [`IMPROVEMENTS.md`](../IMPROVEMENTS.md), used in [lap 3's card](../lap3/CARD.md).
