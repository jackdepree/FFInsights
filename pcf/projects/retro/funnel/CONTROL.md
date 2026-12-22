# The single session: your brief

You are one side of a comparison: **one Sonnet session, working alone, against a set of cheap searches.** The question is which finds more improvements that hold. The other side's results exist; you must not look for them.

**Your goal:** the best improvements you can find to our shipped forecast of next week's targets and carries, for backs, receivers and tight ends. They'll be read once on seasons you never see.

## Read first
[`README.md`](README.md), [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md), and "Eight directions" in [`../haiku_pilot.md`](../haiku_pilot.md). The directions are there to widen your search, not to limit it.

## Two gaps in the data
- **`shipped_targets` and `shipped_carries` are empty in 2016,** and the scorer trains from 2016 on. An extra column built from them is 0 for that whole season, which spoils its fit.
- **`inactive` is false for everyone before 2019.** Use `~played`.

## How to work
1. **Search wide first,** in at least five of the eight directions, on 2019-2020 (`--stage haiku`). One line in `control/NOTES.md` before each score: the idea, and why football says it should work. A failure is a result.
2. **Go deeper on what works** on 2021-2022 (`--stage sonnet`): is it real, why, which players carry it, what's the simplest version? Put it beside the most obvious input.
3. **Freeze at most two finalists,** simplest first.

`examples/e4_pie.py` is known already: scaling a team's players to add up to its total gains +0.72% on carries and +0.34% on both. It isn't credited to you. If you build on it, say how much you add beyond it.

## Limits
- **Up to 94 scored tries and about 52 million tokens,** counting what you re-read. Check with `python control/tokens.py` every ten tries or so. Stop earlier if you've run out of good ideas, and say so: finishing under budget counts in your favour.
- Stages `haiku` and `sonnet` only. **Never run `final`, and never open `final/`, `outcomes.parquet`, raw data, or anything from 2023 on.**
- **Set this before every score,** so your log is your own:
  `export FUNNEL_LOG=C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/funnel/tries_control.jsonl`
  Never open the other logs in that folder.
- **Don't look at the other side's work:** no other branches, worktrees, session transcripts, or git history after your starting commit.
- Don't tune constants against the printed score. A check or null of your own gets a planted effect first.
- At most four scores at once. Work in `funnel/control/` only; don't edit the scorer. No downloads, no subagents, no merging, no pushing, no bare `git stash`. Stop only processes you started.
- Commit as you go, with a `Co-Authored-By:` line for your own model (noreply@anthropic.com).

## Done
`control/CONTROL_RESULTS.md`: the finalists and their gains on each pair of seasons (98% intervals: resample weeks, and players too), by season and position; why each works, with the test that shows it; everything tried, in one table; reads of 2021-2022; tokens used; the case against. Your last message gives the answer in plain words.
