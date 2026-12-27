# The causal tests: shared rules (2026-12-26)

The CEO: "Can we start some sessions to test the causal options?" The debate's first three tests weren't causal ([`../backs/CREDIT_NEXT.md`](../backs/CREDIT_NEXT.md)). Three sessions, one part each. Each writes only its own folder, its findings and its own rows.

| Part | Folder | Tests | Findings |
|---|---|---|---|
| **Backs** | `backs/` | I1540: a back against his own team's other backs | F1540-F1549 |
| **Neighbors** | `neighbors/` | H383: a new man makes his neighbors look worse for a while; H382: a deep threat creates the light box | F1550-F1559 |
| **Search** | `search/` | I1541: double machine learning for one player's credit; I1520: causal forest on absences; I1526: the wide search | F1560-F1569 |

## Every test
1. **Say the causal claim first:** what changes, what it changes, who it is compared with, and what would fool us. Name the reasons a coach makes the swap that we can't see.
2. **Write and commit the rules before opening any answer:** groups, seasons, the one deciding number, held / failed / unclear.
3. **Can we see it?** Plant the size we expect (Claude's middle) in the real data's shape. Found under 60% of the time: write "can't see it", and don't open the answer. Also plant nothing: false alarms at most about 5%.
4. **Fake change:** run the same design where nothing changed (a made-up date, a man who didn't leave, shuffled labels). It must find nothing.
5. **Hold position:** never pool ends with tackles, or backs with receivers. This has fooled us twice (F1192, I1522).
6. **Labels from earlier seasons only.** Who is a star, a regular or a deep threat is set before the games being read.
7. **Resample whole teams or games**, not plays. Show each season. If earlier seasons reverse with their range below zero, say so at the top.
8. **Three results, kept apart:** is the effect real, does it repeat for a man, does it make VOE or WAR forecast better. Only the third changes a model, and the CEO decides.
9. **A tie goes to the simpler model.** A second, separate rebuild of every deciding number.
10. 2016-2024. **2025 stays closed; 2026 isn't read, row counts included.** Free data we hold; no tracking files, no downloads.
11. A hunch gets a **proposed** verdict only; the CEO closes it. Ideas are closed by the session.
12. No change to `src/`. Commit to the session's own branch; don't push or merge.
