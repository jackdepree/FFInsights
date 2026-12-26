"""The columns each rung and test reads."""

from __future__ import annotations

from pcf.products.fantasy_projections.news import QB_ABSENT, TAKEOVER, VAC

# the lasso and net: the experts' forecasts and the composed line's own total (R1)
EXPERT = [
    "r1",
    "po_targets_if_plays",
    "po_carries_if_plays",
    "po_targets",
    "po_carries",
    "td_skill",
    "td_thrown",
    "cr_rec",
    "cr_rush",
    "cr_pass",
    "cr_qbr",
    "catch",
    "att",
    "qcar",
    "p_active",
    "p_absent",
    "part_share",
    "elo_pts",
    "elo_margin",
]
VACATED = [*EXPERT, *VAC]  # rung 4
WHO_TAKES_OVER = [*VACATED, *TAKEOVER]  # I1012
ECR = [
    "ecr_rank",
    "ecr_log",
    "ecr_inv",
    "ecr_sd",
    "ecr_best",
    "ecr_worst",
    "ecr_prev",
    "ecr_prev3",
    "ecr_move",
    "ecr_new",
    "sd_prev",
    "sd_sum",
    "sd_mean_past",
]
# H266: the opposing defense
DEFENSE = [
    "d_ypt_WR",
    "d_ypt_TE",
    "d_ypt_RB",
    "d_ypc_RB",
    "d_ypa_QB",
    "d_ptd_QB",
    "d_pts_own",
    "d_td_own",
    "te_def",
    "te_def_pass",
    "te_def_run",
    "elo_opp_def",
    "d_x_tgt",
    "d_x_car",
]
RUN_GAME = ["run_fcst", "pressure"]  # H276, QB rows
PRESSURE = ["pressure"]  # I1013
__all__ = [
    "DEFENSE",
    "ECR",
    "EXPERT",
    "PRESSURE",
    "QB_ABSENT",
    "RUN_GAME",
    "VACATED",
    "WHO_TAKES_OVER",
]
