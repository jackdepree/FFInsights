# Kickoff: the research site (`research-site`)

**Date:** 2026-12-23 · **Status:** written down for later; nothing is built · **Layer:** 3 (a product) · **Branch:** `pcf/research-site`

**On hold.** The CEO, 2026-12-23: "I don't want you to start right now. I just want to know for the future ... so I can revisit this idea in the future because I still have some other projects".

**To pick it up:** read this file, get the CEO's answers to "What we still need", write `BRIEF.md`, then hand it to the build chat.

## What it is

A small website that shows **how PCF comes to understand football**: short research articles and dashboards that set the mainstream reading of the data beside ours. It runs on the CEO's PC first. Friends and the public come later, from the same files.

## The CEO's vision (their words, 2026-12-23)

**The home page**
> "the very first thing you should see is 2 or 3 sections that are giving previews, mostly like titles or maybe like super small plots and graphs about the content that can be accessed within the website ... it's almost like you're starting from the top of the tree, but you can see kind of where to go after that."

**The sections**
> "there would be like an about me or about us, probably about me because it's just me with you. And then there would also be a research article section, and then there would be like a dashboard section where you can click into different dashboards where it's mostly just numbers and plots and data and cool visuals."

**The first question a dashboard answers**
> "what is the mainstream understanding of the data against what is our understanding of the data?"

> "here's like what we expected to happen, and here's what actually happened. And this difference shows that this player overperformed. Or we could say, this is what everyone thought was going to happen, and this is what we thought was going to happen, and this is what actually happened."

**The 1-3-10 rule, on every page**
> "1 second you can see an instant target actual and a gap. For our metrics, it would be a little bit different. It would be like, oh, who's the absolute best? Oh, who is totally overperforming their situation? Who is totally underperforming their situation? ... super high level player names, like superstars and like people who have really good name recognition."

> "for the 3-second, would be some sort of trend, like saying, oh, okay, like this team has been trending upwards, or maybe the strength of schedule throughout the whole season"

> "the 10-second would be more like a table or something that's a little bit more complex, where you almost have to do some mental math because the answer is on the screen, but maybe not the reason is on the screen. So you can go a little bit backwards in your head and you can figure out, oh, okay, like based on these 2 numbers, they're saying that it should have been this finding, but then they actually found something else."

**Why a friend would come here and not to PFF, FantasyPros or 4for4** (the CEO really likes 4for4)
> "How did we come about this understanding of football? So it's less of a description of football and what's happening currently, and it's more of the theory of football and saying, like, very much from basic logic, how do you go from basic understanding of football and the basic understanding of data to come up with conclusions? How does that process work?"

**The articles**
> "the articles should be super small research papers is how I would want to format them. And I'd want to format them, obviously, for everyone, like for the layman. But I would still want them to be very technical and very impressive."

> "I really like our roles, our engine, our roles and archetypes expert. That's a really cool first article. We could talk about like where players sit, how did we figure this out, what doesn't work, what does work ... And then I think VOE would be really cool. Like, what did we try that failed? What did we try that works?"

## Version 1 (Claude's proposal)

Five pages. Small enough to judge the look before we add more.

| Page | What's on it |
|---|---|
| **Home** | Three preview sections: latest research (title, one line, a tiny chart), dashboards (a tiny live chart each), about |
| **Dashboard: the gap** | Players whose plain stats and our value disagree the most |
| **Article 1** | Roles and archetypes |
| **Article 2** | VOE |
| **About** | Who the CEO is, what PCF is, how we test ideas |

### The first dashboard, by the 1-3-10 rule

| Time | What the visitor sees |
|---|---|
| **1 second** | Three names: the best, the most above his plain stats, the most below. Well-known players only (a minimum playing time, then a name-recognition list the CEO can edit) |
| **3 seconds** | Those players' last few seasons, as small trend lines |
| **10 seconds** | A sortable table: the plain stat and its rank, our value and its rank, the gap, and the clue columns that explain the gap without saying it |

Below that, one line on how sure we are, and a link to the article that explains the measure.

**The test for each page:** show it to someone who hasn't seen it, for 1, 3 and 10 seconds, and ask what they learned.

### The article template

One page, about 800 to 1,200 words, in this order:
1. **The question**, in one plain sentence.
2. **What most people do**, and the basic logic behind it.
3. **What we tried**, including what failed.
4. **What we found:** one main chart, with its range.
5. **The case against it:** why we might be wrong.
6. **Method box** for technical readers: data, seasons, tests, sizes.

Every number comes from a saved output or a named project file, never from memory.

**Material we already have**
- **Roles and archetypes** ([v1](../roles-archetypes/RESULTS.md), [v2](../roles-archetypes-v2/RESULTS.md)). *Worked:* six plain numbers a player beat position labels by 34 to 63% on next season's per-snap rates. *Failed:* the fancier map lost to that simple table, and the autoencoder rebuilt the data better but forecast worse. A good story: the simple version won.
- **VOE** ([results](../voe/RESULTS.md)). *Worked:* players' job values, summed over a roster, cut next season's team error by 9.0% (range 4.4 to 13.5). *Failed:* four of the CEO's hunches on crediting coverage and linemen, because free data can't see who covered whom.

## How it's built

**The tool is Quarto:** articles in plain text, charts in Python, a plain website out. It needs no server.

| Part | Job | If we change tools |
|---|---|---|
| 1. Saved expert outputs | Already exist | Kept |
| 2. **Display tables** | Small, tidy tables made for the site, with tests | **Kept: this is the part that lasts** |
| 3. Pages | Charts and words that only read the display tables | Rebuilt |

**Steps**
1. Display tables for the gap dashboard, with tests.
2. The home page and the dashboard, on real numbers. **Stop: the CEO reacts to the look.**
3. One round of changes, then the style is fixed for every page.
4. The two articles and the about page.
5. The CEO reviews the whole site on their PC.

## What it costs

- **Money:** $0 on the PC. Later, free hosting; a domain name is optional, about $10 to $15 a year.
- **Usage (Claude's guess, not a measurement):** **25 to 45 million cached tokens** for version 1, about one normal overnight build. For scale, a whole expert, from exploration to build, was measured at 70 to 80 million (retro 6).
- **After that:** a guess of 5 to 10 million for a new dashboard and 3 to 8 million for an article.
- **Refreshing the numbers** is a script and uses no Claude at all.
- **What would push it up:** many rounds of small visual changes. Step 2's stop is there to prevent that.

## Rules and limits

- **Which seasons it shows.** 2025 is the vault, so expert numbers stop at 2024 unless that expert has already opened its vault. After the Super Bowl in February 2027 the vault rolls forward and 2025 can be shown. **Starting after that gives a fresher site.**
- **What VOE may claim.** A QB's, back's or receiver's value mostly doesn't follow him to a new team. The page says "value in his situation", never "talent".
- **A gap is not a forecast.** Some gaps are luck (touchdowns over expected barely repeat). Each measure says whether it repeats.
- **"What everyone thought"** needs a consensus source. We hold expert rankings (FantasyPros, from Dec 2019). Check their terms before showing them to anyone else. Version 1 uses plain stats as the mainstream view, which avoids this. The three-way view (everyone, us, what happened) waits for our own logged forecasts.
- **The repo is public.** Betting lines and the ledger stay in `pcf-data`. No team logos or player photos without checking the rights.
- **The roadmap.** Dashboards for friends are gate 2 and the public website is gate 4. This site shows research, not picks. Local use breaks no gate. Showing friends earlier is the CEO's call.

## What we still need from the CEO

Each has a default, so "use the defaults" is enough to start.

| # | Question | Default |
|---|---|---|
| 1 | **Which position should the first dashboard show?** The one where the mainstream is most wrong, in the CEO's view | Quarterbacks, receivers and pass rushers, one tab each |
| 2 | **What is the site called?** | Principal Component Football |
| 3 | **What goes in About?** The name to show and three or four sentences on the CEO and why PCF exists | First name only; Claude drafts it from `docs/VISION.md` |
| 4 | **What should it look like?** One or two sites or Power BI reports the CEO likes, light or dark | Light, plain, two accent colors |
| 5 | **What stays secret?** Findings that could be a betting edge | Nothing about betting on the site |
| 6 | **OK to install Quarto?** One free program on the PC | Ask again before installing |

## Not in version 1

Hosting, logins, payments, weekly updates, picks, betting content, comments, search.
