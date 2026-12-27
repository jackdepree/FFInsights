# N22 bets: a contract prior for thin histories (I833)

Written 2026-12-27, before any scored run. Only power checks have been run. Odds and range are the row's own:
**35%**; middle +0.5% lower error (80% -1% to +2%).

- **Rows.** WAR version 7's saved history (run pinned in `registry.yaml`), player-seasons with a grade under 0.5 (F746's
  "thin") and 100 or more plays the next season. 6,157 rows, seasons 2017-2023; 99% have a contract. Read only.
- **Baseline.** The group mean as WAR uses it: forecast of next season's centred rate = grade x this season's.
- **New.** The same, plus the contract: (1 - grade) x the group's spread x b x (contract percentile - the group's earlier
  average). The percentile is within group and signing year, of his latest contract signed by that season (war's own
  `contract_prior`). One slope b for every group, in units of each group's spread, fit on earlier seasons' thin rows.
  So it is the group mean tilted by the contract, with no other change.
- **Score.** Squared error divided by the group's earlier spread squared; players resampled.
- **Pass rule.** Lower than the group mean on forecast seasons 2020-2024 with a 90% interval above zero, and more than
  the best of 19 copies (contracts moved among players of the same group and season). Forecast season 2019 is shown as
  the earlier check. F746's form (a fitted shift as well as the slope) is reported, and can't pass the idea.
- **Power** (`n22_i833_power.txt`; the leftover error shuffled within season and group, then planted; 300 draws):
  nothing planted passes 1%; a true +0.5% passes **89%**; +2% passes 100%.
- **How the design was picked,** on power alone: a slope per group with a shift (F746's form, in spread units) passed
  0% at +0.5% (`n22_i833_power_per_group.txt`), and one slope with a shift 0% against the group mean
  (`n22_i833_power_shift.txt`), because estimating the shift costs more than the contract gains. No real score had
  been read.
- **Not for WAR either way:** WAR never sees money (decision 0098, the CEO). A pass is a question for the CEO.
