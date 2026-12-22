# Haiku sessions: the shared brief

You are one of eight cheap, wide searches. The goal is **different ways of approaching the problem**, not polish. Your direction and your name (`haiku-1` to `haiku-8`) are in your prompt.

## Do this
1. Read sections 1-3 of [`README.md`](README.md) and [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md). Skim your direction's example in `examples/`. That's all the reading you need.
2. Run `score.py --list` to see what everyone has tried. Don't repeat one.
3. Write **eight tries** (stop sooner only if you have truly run out of different ideas), one idea each, as `tries/<your name>_<short name>.py`. Make them differ in *approach*, not in a setting. Before scoring each, write one line in `tries/<your name>.md`: the idea, and why football says it should work.
4. Score each with `--stage haiku --by <your name>`. After it, add the result to that line and one sentence on what it suggests. **A failure is a result:** log it and move on.
5. At least four tries stay in your direction. After that you may follow anything interesting.
6. Commit `tries/` to your branch and stop.

## Rules
- **`--stage haiku` only.** Never run the `sonnet` or `final` stage, and never open their folders, `outcomes.parquet`, the raw data, or anything from 2021 on. The idea is ruined if you do.
- **Eight scored tries at most.** A crash you fix doesn't count. Changing a setting and scoring again does.
- **Don't tune to the score.** No constants chosen because the printed gain went up.
- Score one try at a time; other sessions share the computer. A try that takes over about two minutes is too heavy: simplify it.
- Edit nothing outside `tries/`. No downloads, no subagents, no merging, no pushing, no bare `git stash`. Don't stop processes you didn't start.
- **Also found:** `haiku-4_pie_active` in the log (re-splitting the team total among teammates likely to play) gains +2.61% on both. Look for something different; if a try builds on it, say how much it adds beyond that.
- **Already found:** `examples/e4_pie.py` (scaling a team's carries to add up to its total) gains +0.72% on carries. Don't resubmit it. If a try builds on it, include its two columns and say how much you add beyond +0.72% on carries and +0.34% on both.
- End commit messages with a `Co-Authored-By:` line for your own model, address noreply@anthropic.com.

## Your last message
A table of your tries: name, the idea in plain words, gain on targets, carries and both, the interval on both, copies beaten, low bar passed or not. Then two sentences: the most surprising result, and what you'd try next. Say plainly if you broke a rule.
