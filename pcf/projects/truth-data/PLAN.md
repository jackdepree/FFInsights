# Truth seasons: learn from data we can't use live

**The CEO agreed to download the 2020 file, 2026-12-26** ("Yes I can download the file when I get back to my computer"). H370 is at 30%, H371 at 40%. The tests' rules are written before the file is opened. Nothing downloaded yet.

## The CEO's idea (2026-12-26, word for word)
> "Yes we should look into both big data bowl and pff data. I can download old pff data to use as training data but we will not use it in production models. Same thing for the big data bowl, we will use these two data types as basis for experiments - almost like we are given the truth of real data for a select few seasons but we will never be able to use the data live, we can only discover patterns or tricks in our live data to use in our experts."

## In short
- **Use the Big Data Bowl, for the run game first.** It shows the blocks our free data can't.
- **Leave PFF out.** Its terms bar giving its data to AI tools, and that is how this project works.
- **Only a rule about our own live data may leave an experiment,** and only after it works on seasons with no truth data.

## What the terms say (read 2026-12-26; a plain reading, not legal advice)
| | Big Data Bowl (2020 and 2025 rules read) | PFF consumer terms |
|---|---|---|
| Use | "non-commercial purposes only", with academic research and education named | Personal and non-commercial, exports included |
| AI tools | Not mentioned | **Barred as input to generative AI** (1.6). Own models on one's own machine are allowed. An exception lets AI write code for tiers with API access, without giving it the data |
| What we learn from it | Not addressed for non-winners | Models and results made from its API or exported data are PFF's (14.2, 14.6) |
| Building a product | Not a commercial use | No similar or competing product (1.5g, 14.4) |
| Passing it on | Not to anyone who hasn't agreed to the rules | Not to anyone |

- **PFF: not used,** unless they agree in writing. It would also be paid data, against rule b.
- **Big Data Bowl: experiments only.** If PCF is ever sold, whether a rule learned here may be in it is an open question for a lawyer or the NFL. Every such rule is tagged so it can be taken out.
- Some bowl files carry a few PFF columns. They come under the bowl's rules, and we leave them out unless a test needs them.

## What each edition shows
| Edition | Plays | What it adds | Known gaps |
|---|---|---|---|
| **2020** | Runs only | All 22 players' place, speed and direction **at the handoff**; one 249 MB file | One frame a run. Seasons not on the page: 2017 to 2019 from memory, check on opening |
| **2025** | Runs and passes | Every frame from before the snap; run concept; who blocked whom | 2022, weeks 1 to 9 per a search summary. Whether block pairs are filled on runs is unchecked |
| 2024 | Ball carriers, runs included | Tackles and missed tackles | 2022, weeks 1 to 9 per a search summary |
| 2023 | Passes | Who each lineman blocked, pressures allowed | 2021, weeks 1 to 8 per a search summary |
| 2026 | Passes | Movement while the ball is in the air | Seasons unchecked; 864 MB |

## How an experiment runs
1. **See it:** measure the hidden thing in the truth seasons (a lineman already beaten).
2. **Ceiling:** would knowing it exactly improve one of our forecasts? If not, stop.
3. **Find the stand-in:** which of our live columns point to it? Learn on some seasons, check on another.
4. **Prove it without the truth:** the stand-in must improve an expert on seasons with no truth data. Only this can graduate it.

**Traps:** few seasons, so a trick may be that season's; tracked weeks 1 to 9 miss late-season injuries; "beaten" is our own rule on positions, not a coach's word. Each measure gets planted checks first.

## Order
| # | Test | Data |
|---|---|---|
| 1 | What gives a stuffed run away at the handoff (H370) | 2020 |
| 2 | Does a bad cut cost yards or cause the stuff (H371) | 2020, then 2025 for the path |
| 3 | The run hunches our data couldn't see (H328 to H332, H338), those that positions can answer | 2020 |
| 4 | A live stand-in for a beaten lineman (I1253), then line credit with it (I1254) | 2020, then seasons without tracking |
| 5 | Coverage pull and cushion | 2025 |

## Handling
- The CEO signs in to Kaggle, accepts the contest rules and downloads. Claude does none of the three.
- Files go in `pcf/data/truth/`, never in git. No play-level rows or extracts in reports.
- Scripts run on this machine and print totals, so the raw rows aren't pasted into a chat.
- No expert, product or weekly run may read `pcf/data/truth/`.
