# The freeze before the 2025 vault

Refrozen 2026-12-24 on `player-opportunity` version 3: pin and bets at commit `563d0be4` (the model code is unchanged since `e9ab2f8b`). **The vault is closed**: nothing was scored, fitted or
chosen on 2025. It opens once and can't be undone, so the build chat reviews first.

## Frozen choices
| | |
|---|---|
| ECR-free track | R1 (starter fix, opener from 2023), the lasso, the net: inputs `inputs.EXPERT`, per position, weekly refit from 2020 |
| Headline ECR-free | the lasso. The net is published and judged beside it, as the brief says; it only ties the lasso |
| ECR bar | ridge on rank, log rank, spread and band; range method by its own past loss |
| ECR track | the blend of the bar with the **lasso**, weight per position-week from earlier weeks |
| Ranges | tier steps or smooth lines, the lower past loss, per model per week |
| Box-score baselines | 4-week average, season so far, last season, lasso |
| Pass rules | the brief's test table, on 2025 alone and on 2022-2025 |

**One choice to confirm before opening** (decision 0110, call 1): the blend's base. The lasso is
frozen; the net-based blend scores better on 2022-2024 (+0.32%, +0.06 to +0.64, over the frozen one).

## Inputs
| History | Version | Run | sha256 (first 16) |
|---|---|---|---|
| `player-opportunity` | 3 | `4acff84698fc42cfa32b43f521be9534` | `3e72585fcfadcb07` |
| `participation/trees_week` | 1 | `2abc96bcab5047f5b7d505416f538b0f` | `5ec3d76a3602fc92` |
| `participation/active` | 1 | `1a5406548afa4be181c2e88b9fa3b987` | `167a5bd1e91af9d6` |
| `availability/next_logit` | 1 | `83fd8f3892ab42de844773a7cf3b924c` | `e2da5193d4ce4910` |
| `td-expert/skill_next_volume_trees` | 1 | `7b6321a205184bd99fa03e87c78b0a4d` | `2703f57685abba1f` |
| `td-expert/thrown_next_chances` | 1 | `63479e9abfa3484795ce80d7a31051d6` | `0327995f1d1b88eb` |
| `elo/margin` | 1 | `21082e26cec94ea1920081554197d201` | `e1df42846a570387` |
| `elo/total` | 1 | `417b504c3ce84c748d0b541e4de3fcc4` | `2a896467a55bfd77` |
| `team-efficiency/off_next3_change` | 1 | `0d6fc9fb783b4198aafb17dc3f730bf1` | `f9cd1ae2c31f8074` |
| `vacated-live/vacated-live` | 1 | `67156fc95db64f99b3880e5ed70a86cf` | `6b5c47bdfc4e2970` |
| `dline-play/in_season` | 2 | `e460feda30aa498c99791d5161e335b4` | `c6800873863baa54` |
| `crude-forecaster/receiving_next_lasso` | 1 | `1e66e90ae44746c6890ac143ffdf22d5` | `3fd6c366b8df1fb1` |
| `crude-forecaster/rushing_next_lasso` | 1 | `43a6d6b7b0354c438ad9a186a68213c9` | `4ed5dd1c87c2e093` |
| `crude-forecaster/passing_next_lasso` | 1 | `4f33e228c0eb4f5ab3c407e968333397` | `5e359060fe8e647c` |
| `crude-forecaster/qb_rushing_next_lasso` | 1 | `2cd4858ae70f4e31848551567d9f7142` | `94a7b18ae7badbfe` |

Tables (`player_game`, `team_game`, `game.schedule`) are the main checkout's `pcf/data/tables`,
which the weekly run rewrites.

## Build runs (worktree `data/outputs/fantasy-projections/<variant>/<run_id>/history.parquet`)
| Variant | Run |
|---|---|
| `r1` | `daaf7c92af8e47a8abf56cc14f946a95` |
| `lasso` | `6e342b343b1f4247b1a089db0e0a2d91` |
| `net` | `d24b87d44703485c88bf86466dbe79cc` |
| `ecr_blend` | `df5f72a895fd4813828e141f8d9956d0` |

## The command (from `pcf/`)

```powershell
$env:PCF_READ_DATA='C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data'; uv run python projects/fantasy-projections/build/13_vault.py --season 2025 --open
```

**As things stand it refuses and opens nothing.** Fourteen of the fifteen histories end at 2024
(only `team-efficiency` has 2025 rows). Before it can run:

1. Each of the other 14 needs its own walk-forward history through 2025, made by its own frozen
   code with its vault opened. That is each expert's vault decision, not this build's, and it makes
   new runs.
2. Check that each new run's rows before 2025 match the hashed run above.
3. Pass the new runs: `--runs participation/active=<run_id> ...` (one per history).

Without `--season` the script is a dry run on 2024. It reproduces the build: lasso against the bar
+0.27%, net +0.17%, R1 +0.11%, blend +0.88%.
