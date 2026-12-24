# Brief: the research site (`research-site`)

**Status:** draft, with the CEO's answers in (2026-12-23) · **ON HOLD: don't start until the CEO says so** · **Layer:** product · **Cadence:** retrospective

The CEO, 2026-12-23: "Don't start yet, just keep this in the brief." The registry stays at `idea` until then, so the build chat doesn't pick this up. The vision in the CEO's words is in [KICKOFF.md](KICKOFF.md); this file says what to build.

## The question

Can a visitor see, in ten seconds, where PCF reads football differently from the mainstream, and then find out how we got there?

## Why it matters

It's the first thing PCF can show another person. It explains **the theory of football**: how to get from basic logic and basic data to a conclusion. PFF, FantasyPros and 4for4 mostly show the conclusions.

## The CEO's answers (their words, 2026-12-23)

- **Positions:** "the first dashboard should show would be quarterback, but I think we could also show pass rushers and running backs. I think people like to see those positions a lot too."
- **Name:** "The site is going to be called Principal Component Football."
- **About:** "The about should say me. You can call me Jack D. And then you can all just follow the vision and the Claude.md and all of our other work to talk about the about us and our workflows, what we've tested, like we've looked at different kinds of workflows that work and some that don't."
- **Look:** "most other professional web data analytics websites, not even just looking at football websites, but I would prefer that it's on more of the darker or middle ground colors. I don't want it to stress eyeballs too much."
- **Type:** "I really like professional looking font, so I like Times New Roman. I like very clear font. I like the font that has every character is the same width."
- **Feel:** "the whole website looks academic, looks very technical and researched, but easy to follow and easy to read. I don't want it to be confusing."
- **Secrets:** "the secret stuff can be our most technical findings and our most, I wouldn't say important findings, but pivotal findings. So we can be nuanced on a lot of things, and we can be ambiguous on some things that kind of bridge gaps between our findings. Because I don't want to just give away all of our secrets."
- **Betting:** "the betting stuff should stay away until we figure out how to exactly handle that."
- **Quarto:** "you can install Quarto when we start."
- **Lists, not one player:** "I'm not really thinking of like having one singular person up there on any kind of dashboard. I'm thinking more of like a list of like the top players, maybe by box score or by wins or by our wins over replacement metrics or some of our internal metrics."
- **The repo:** "I think we don't have to hide the secrets, but ... I don't think we should keep them public facing. I don't want people flocking to the GitHub ... we don't need to direct them there. We just need to direct them to the website."

## Version 1: five pages

### 1. Home
Three preview sections, each with titles and a tiny chart: **Research**, **Dashboards**, **About**.

### 2. The first dashboard: the gap
Three tabs. **Quarterbacks open first**, then running backs and pass rushers.

| Tab | The mainstream number | Our number | The story it can tell |
|---|---|---|---|
| **Quarterbacks** | Passer rating and passing yards | `qb-talent`: his EPA per dropback, pulled toward average, and his points a game over a backup | Who the box score flatters, and what a starter is worth (about 4.6 points a game over a backup, F184) |
| **Running backs** | Rushing yards and yards per carry | `voe`'s value on his runs, beside yards before and after contact | Yards after contact are more the back's; yards before contact are more his line's (F11) |
| **Pass rushers** | Sacks | `voe`'s pass-rush value, beside pressures per dropback | Pressures repeat much better than sacks (F9) |

Each tab follows the CEO's 1-3-10 rule:
- **1 second:** two short top-10 lists side by side: **the box score's** and **ours**. Players on only one list are highlighted. No single player is featured.
- **3 seconds:** a small trend line of the last few seasons beside each name.
- **10 seconds:** a sortable table of every qualified player, with both ranks, the gap, and the clue columns. It doesn't state the reason; the visitor works it out.

**Our list is ranked by PCF's wins above replacement** (`war`'s season value, turned into wins), so all three tabs share one number. A visitor can re-rank it by the numbers in the table above, or by the team's wins with him playing. Team wins are labeled as the team's, not his.

Under each table: one line on how sure we are, and a link to the article behind the measure.

### 3. Article: roles and archetypes
### 4. Article: VOE
Both follow the article template in KICKOFF.md: a small research paper that a layman can follow, with a method box for technical readers.

### 5. About
By **Jack D.** What PCF is, who does what (Jack brings the football ideas, Claude does the engineering), and how we work: every bet states its odds first, failures are kept, and results are tested on seasons the model hasn't seen. It includes workflows we tried that worked and some that didn't, drawn from `projects/RETRO.md`. Jack reads and approves this page himself, since it speaks for him.

## The look

- **Colors:** dark to middle tones: a soft slate or charcoal background, off-white text (not pure white on black), two muted accents. One accent always means "mainstream" and the other always means "ours", on every page.
- **Type:** two fonts, because Times New Roman's letters vary in width and same-width letters are a different kind of font:
  - **Times New Roman** (or a free match where a device lacks it) for headings and articles;
  - **a same-width font** for numbers, tables and labels, where it lines the digits up.
- **Size:** larger text and roomy lines, since thin serif letters are harder to read on dark.
- **Layout:** a plain top menu (Research, Dashboards, About), numbered figures with captions, and few boxes.

## What we hold back

| Level | What it is | What the site says |
|---|---|---|
| **Open** | The question, the logic, the mainstream view, what failed, the general result | Everything |
| **Outlined** | The step that connects two findings | That there is a step and why it's needed, not how it's done |
| **Held** | The most technical and pivotal findings; anything about betting | Nothing, or "we're not publishing this part" |

- **Vague is fine, misleading isn't.** When something is left out, the page says so. It never gives a wrong or softened number instead.
- **Before each article, Claude lists what it would hold back** and the CEO approves the list. First candidates, from VOE: comparing defenders with their own position group, and pooling three seasons (F443). Those two steps are what make it carry to next season.
- **Nothing held goes into the site's files.** A visitor can download anything a page loads, even if it isn't shown.

**The repo stays public** (the CEO, 2026-12-23: "Actually, can we make it public? Can we keep it public?", after first agreeing to make it private). What that means:
- `FINDINGS.md`, `IDEAS.md`, `RETRO.md` and the code can be read by anyone who looks. Holding a finding back on the site keeps it out of the spotlight; it doesn't keep it secret.
- The site doesn't link to the repo.
- Pivotal findings keep being written where they are now (the CEO, 2026-12-23). They just aren't featured on the site.

## Betting: parked, with the CEO's idea

> "we make our own predictions on what the salaries and what the bets will be, and then we don't even need to reference real bets because we'll have our own predictions on them, and then we can just say, if this is the bet, then you should take it, and if it's not the bet, then we can't tell you anything about it."

**Claude's note:** this is a fair-price page: "we make this 62.5 yards; over 58 or lower we like it". It never shows a sportsbook's line, which avoids republishing one. It still needs forecasts whose ranges hold and a live record behind them, so it waits for the roadmap's gates. Not in version 1.

## Builds on

| Project | What we use |
|---|---|
| `war` | Season value per player, 2017-2024, all three positions (run `a8774897`; one season's plays, shown with its stabilization grade) |
| `qb-talent` | `next_season` and `value` histories |
| `voe` | The `back` and `rush` job values |
| `skill-over-expected` | Yards after contact; pressures per dropback. Yards before contact are not in its saved output, so the display table computes them from the same charting data |
| `roles-archetypes`, `roles-archetypes-v2` | Results for article 1; role names as a clue column |

## Assumptions and limits

- **Seasons:** through 2024 until the vault rolls forward after the Super Bowl in February 2027, unless an expert has already opened 2025. Starting after that is better.
- **A value belongs to a situation.** QB and running-back values from `voe` don't follow a player to a new team (F442). The page says "value in his situation", never "talent".
- **For outside linebackers, much of the pressure number is role:** who rushes and who drops back (F49). Compare rushers with rushers.
- **Which run of each expert to show** is checked at the start, since several have been rerun.
- **Real numbers decide the story.** If a tab's gaps make no football sense, it's flagged and not shipped.

## Tests

**Success looks like:**
- Someone who hasn't seen the dashboard says the two lists disagree and names one player they disagree on after 1 second, a trend after 3, and one reason after 10.
- Every number on the site matches its saved output, checked by a script.
- A script finds no held finding and no betting line in the site's files.
- The text passes a standard contrast check, and the pages work on a phone.
- The CEO reads both articles and agrees with every claim.

**Failure looks like:** visitors can't say what the gap means, or the site needs hand-editing to refresh.

## Plan

1. Install Quarto (approved). Build the display tables, with tests.
2. Build the home page and the quarterback tab on real numbers. **Stop: the CEO reacts to the look.**
3. One round of changes, then the style is fixed.
4. Add the running back and pass rusher tabs, both articles and About.
5. The CEO reviews the site on their PC.

**Usage:** a guess of 25 to 45 million cached tokens, about one normal overnight build. **Money:** $0.

## Still open (nothing here blocks the start)

1. What goes on the held-back list? Claude drafts it for each article, and the CEO approves it.
