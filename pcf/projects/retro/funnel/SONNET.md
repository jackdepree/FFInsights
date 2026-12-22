# The deep dive: the brief

94 cheap ideas left nine survivors. **Your job: find out whether they're real, why they work, and what the smallest forecast is that keeps the gain.** You are the last stage before Opus reviews and 2023-2024 is read once.

## Read first
[`README.md`](README.md) sections 1-6 and "The strongest case that the scorer can still be fooled"; [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md); round two's results in [`../haiku_pilot.md`](../haiku_pilot.md) ("Step 2 is done"); [`winners_base.py`](winners_base.py) and [`round2/`](round2).

## The survivors
Round one's six, inside `winners_base.py` (`rank_share` and `per_snap` add nothing there), and from round two: **the play discount** (`rev2_play_discount.py`), **the room kernel** (`r2-3_chg_room_kernel.py`) and **the shrunk position mix** (`r2-4_posmix_shrunk.py`).

## Do this, in order
1. **Why does the play discount work?** Forecasts are scored on games played only, so a chance to play should matter little once he does. Test the explanations against each other: he plays fewer snaps when he was in doubt; the shipped forecast already misuses `p_active`; it only separates fringe players from regulars (try his usual snap share in its place); injury report status alone does as well. Do `p_active`, `p_snap` and `snap_hat` each do the job?
2. **The two leads.** Each is clear on 2021-2022 and not on 2019-2020. Take each apart: is the kernel only "forget games from before a change", does one position or season carry it, does a simpler version do as well?
3. **By player.** The interval resamples weeks only. Resample players too, and leave out the ten players who help most. Say which players, weeks and seasons carry each piece.
4. **The smallest set.** Drop pieces one at a time from everything together. A piece that ties is dropped (a tie goes to the simpler). A piece must help on **both** pairs of seasons in sign to stay.
5. **Make it better,** within reason: at most **12** changed versions in all, each with its reason written before its score. No grid over constants against the printed score.
6. **The case against,** and up to **three** frozen candidates for the final read, simplest first, each one file in `deep/` returning extra columns.

## Rules
- Stages `haiku` (2019-2020) and `sonnet` (2021-2022) only. **Never run `final`, and never open `final/`, `outcomes.parquet`, raw data, or anything from 2023 on.** Diagnostics by player may use the 2019-2022 frozen files.
- Set `FUNNEL_LOG` to `C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/funnel/tries_later_stages.jsonl` and score with `--by deep --level 0.98`. Beside the winners' base: `--beside winners_base.py`. For the smallest set, score whole stacks against the shipped forecast (no `--beside`).
- **Count every read of 2021-2022** and report it. Decide on 2019-2020 first where you can.
- A new check or null of your own gets a planted effect first: it must find a known fake, and find nothing when none is planted.
- At most four scores at once. Work in `funnel/deep/` only; don't edit the scorer or others' files. No downloads, no subagents, no merging, no pushing, no bare `git stash`. Stop only processes you started.
- Commit as you go, with a `Co-Authored-By:` line for your own model (noreply@anthropic.com).

## Done
`deep/DEEP.md`: the answer in five lines; why each piece works, with the test that shows it; the smallest set, with its gain on each pair of seasons, by season and by position; who carries it; what was dropped; the versions tried and reads used; the case against; the candidates. Your last message gives the same answer in plain words, and says what you couldn't settle.
