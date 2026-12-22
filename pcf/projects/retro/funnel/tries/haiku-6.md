# haiku-6: different kinds of model

Direction: different kinds of model (trees, kernels, splines, count models, averages, a model of the shipped forecast's misses). Every try fits once a season, on the games before it, and keeps the fit. Scored with `--stage haiku --by haiku-6`. Gains are percent of the shipped forecast's squared error removed, targets / carries / both, 2019-2020.

One failed run is not counted: `haiku-6_average_three.py` first crashed (a season with no shipped forecast gave the kernel part no rows). I fixed it by fitting that part only when it has at least 500 rows and falling back to the shipped forecast otherwise, then scored it once. That is the eighth scored try.

1. **haiku-6_forest_share** (random forest of each player's share of team targets and carries, times the shipped team forecast). Football: a player's share of team volume is what the usage features say, and a forest can find nonlinear role shapes. Result: targets -3.33%, carries -6.28%, both -5.04% (interval -6.97 to -3.00), copies 0/19. Predicting share directly from usage hurts badly, so the shipped forecast's shape is already better than this forest's.

2. **haiku-6_kernel_miss** (kernel ridge on the shipped forecast's misses, Nystroem features). Football: the shipped forecast misses in a curved way, not only linearly. Result: targets -0.07%, carries -0.91%, both -0.27% (-0.67 to +0.14), copies 0/19. Curvature in the miss is not there at this level of smoothing.

3. **haiku-6_spline_miss** (spline ridge on the misses, four knots). Football: a usage correction should bend by level (a back who is already busy vs one who is not). Result: targets +0.01%, carries -0.30%, both +0.23% (-0.25 to +0.78), copies 16/19 on targets and 19/19 on both (0/19 on carries). Passes the low bar, but the interval includes zero and carries fall. This is the most interesting result in the set, and it is still a tie.

4. **haiku-6_poisson_count** (Poisson regression for targets and carries as counts, a whole forecast). Football: targets and carries are counts, so a count model is the natural form. Result: targets -9.91%, carries -56.24%, both -34.42%, copies 0/19. The count model is clearly wrong here (it ignores the shipped forecast, and the carry fit is far off).

5. **haiku-6_average_three** (equal average of forest share, kernel miss and Poisson counts). Football: averaging different kinds of model often helps a little (axiom 11). Result: targets -1.54%, carries -11.71%, both -6.64%, copies 0/19. Averaging a bad model with two others does not rescue it; the forest and Poisson parts drag it down.

6. **haiku-6_knn_miss** (nearest neighbours, 200 most similar past player-weeks, average of their misses). Football: similar usage states should miss the same way. Result: targets -0.52%, carries -0.68%, both -0.55% (-0.94 to -0.16), copies 0/19. Similar player-weeks do not share a miss, which fits axiom 2 (efficiency is hard to forecast).

7. **haiku-6_huber_miss** (Huber robust linear model on the misses). Football: a few huge one-week misses should not steer the correction. Result: targets -0.48%, carries -0.98%, both -0.78% (-1.24 to -0.32), copies 0/19. Robust loss does not help; the simple shipped forecast already handles outliers.

8. **haiku-6_mixture_miss** (Gaussian mixture of four usage types, each type's average miss shrunk to the overall miss). Football: usage types (lead back, change-of-pace, slot receiver, blocking tight end) might each miss in their own direction. Result: targets -0.13%, carries -0.09%, both -0.13% (-0.26 to +0.01), copies 0/19. The smallest loss of the set, but still a loss, and the interval sits just under zero.

## Reading

- Nothing here beats the shipped forecast with a clear interval. The only pass of the low bar is the spline (both +0.23%, 19/19 copies), and its interval includes zero, so it is at best a candidate for a later, stricter test.
- Every kind of model that predicts the whole forecast from usage (forest, Poisson, and the average that holds them) loses badly. Every correction to the shipped forecast loses a little or nothing. The shipped forecast is hard to beat with a different kind of model on these features.
- None of these tries builds on `haiku-4_pie_active` or `e4_pie`, so no comparison to those applies.
- Shuffled copies beaten is 0 of 19 on both for all but the spline (19 of 19 on both, 16 of 19 on targets) and the kernel (3 of 19 on targets only). A copy beaten 0 of 19 means the try's information is not about the right player, which is the normal result for a try that loses.
