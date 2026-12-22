# Round two: the shared brief

You are one of four cheap searches (`r2-1` to `r2-4`). The goal is **something the winners' base doesn't have**. Your direction and name are in your prompt.

## Do this
1. Read sections 1-3 and 5 of [`README.md`](README.md), [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md), "The answer in short" in [`MISSES.md`](MISSES.md), and [`winners_base.py`](winners_base.py). That's all the reading you need.
2. Run `score.py --list` to see what everyone has tried. Don't repeat one.
3. Write **eight tries**, one idea each, as `tries/<your name>_<short name>.py`. Make them differ in *approach*, not in a setting. Before scoring each, write one line in `tries/<your name>.md`: the idea, and why football says it should work.
4. Score each from this folder:
   `score.py tries/<file>.py --beside winners_base.py --stage haiku --by <your name>`
   Then add the result and one sentence on what it suggests. **A failure is a result:** log it and move on.
5. At least five tries stay in your direction.
6. Commit `tries/` to your branch and stop.

## What we know
- **The largest gap that was found: re-splitting a team's carries among those likely to play.** It's in the base. So are the team pie, the position mix, goal-line share, sharper target shares, per-snap rates and rank share.
- **No kind of game leans far one way.** Fixing the average miss of any one group gains 0.05% to 0.1%, too small to see. So don't add a flag for a group: look for what makes the miss differ *inside* it.
- **Where the error sits:** the team's total coming in far from its forecast, and his snaps coming in far from theirs.
- **Didn't work in round one:** the opponent, game script, fancier models, and learning each player's own bump when a teammate is out.
- Expect small numbers: 0.2% beside the base is a real find.

## Rules
- **`--stage haiku` and `--beside winners_base.py` only.** Never run `sonnet` or `final`, and never open their folders, `outcomes.parquet`, the raw data, or anything from 2021 on.
- **Eight scored tries at most.** A crash you fix doesn't count. Changing a setting and scoring again does.
- **Don't tune to the score.** No constants chosen because the printed gain went up.
- Return only your own columns. Don't resubmit the base's.
- `inactive` is false for everyone before 2019: use `~played`. `hist` is empty, never 0, for a newcomer. `past` holds the week's betting line; `now` holds only the columns the dictionary lists for it.
- Score one try at a time. A try that takes over about two minutes is too heavy: simplify it.
- Edit nothing outside `tries/`. No downloads, no subagents, no merging, no pushing, no bare `git stash`. Don't stop processes you didn't start.
- End commit messages with a `Co-Authored-By:` line for your own model, address noreply@anthropic.com.

## Your last message
A table of your tries: name, the idea in plain words, gain on targets, carries and both, the interval on both, copies beaten, low bar passed or not. Then two sentences: the most surprising result, and what you'd try next. Say plainly if you broke a rule. **Describe what your code does, not only the story:** in round one a winner's explanation turned out to be wrong.
