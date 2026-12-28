"""The product's ranges, which live in `outcome-distributions` (decision 0128): the composite
takes any point forecast and its past misses; this module only re-exports it."""

from pcf.composites.outcome_distributions.ranges import (  # noqa: F401
    HALF_LIFE,
    KEYS,
    LEVELS,
    MIN_CELL,
    MIN_PAST,
    TIERS,
    Q,
    choose,
    design,
    fit_q,
    loss_exprs,
    prepared,
    scored,
    smooth_ranges,
    tier_ranges,
    tiers,
    with_both,
)
