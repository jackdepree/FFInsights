"""Batch C3, I690: a rookie receiver's early-season depth, pulled toward a combine-based guess.

D10 found that a rookie wide receiver's combine height, weight and forty, beside his draft round, predict his first-season depth of target (F655: +16% of squared error, beating 19 shuffled copies). This card asks whether the guess still helps during the season. After four games we have a few of his own targets; we blend them with a starting guess and forecast his depth for the rest of the season, weeks 5 on.

Odds: "Claude, 2026-12-09: 55% it beats the league mean as a week-4 prior; the player-style build: 45%, about +10% (80% +2% to +20%)"

Pass rule (written before the run): PASS if the pooled gain of the combine-based guess over the league-average guess has its 90% interval above 0 and is larger than all 19 shuffled copies. Otherwise FAIL.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import LAST, SEED, Out, by_season, c, gain_ci, plays, positions, raw, receivers, walk  # noqa: E402

HERE = Path(__file__).parent
KS = [5, 10, 20, 40, 80]


def shuffled_season(values: np.ndarray, season: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    new = values.copy()
    for s in np.unique(season):
        idx = np.flatnonzero(season == s)
        new[idx] = values[rng.permutation(idx)]
    return new


def score_frame(frame: pl.DataFrame, guess_col: str, tests: range) -> dict:
    """Pick k from earlier seasons for each guess, score this season, and keep both squared errors."""
    y = frame["y"].to_numpy()
    e_air, e_n = frame["e_air"].to_numpy(), frame["e_n"].to_numpy()
    mean_g, new_g = frame["prior_m"].to_numpy(), frame[guess_col].to_numpy()
    season, pid = frame["season"].to_numpy(), frame["pid"].to_numpy()
    se_m, se_c = np.full(len(frame), np.nan), np.full(len(frame), np.nan)
    k_m, k_c = {}, {}

    def pick(g: np.ndarray, train: np.ndarray) -> float:
        if train.sum() < 20:
            return 20.0
        errs = []
        for k in KS:
            pred = (e_air[train] + k * g[train]) / (e_n[train] + k)
            errs.append(float(np.sum((y[train] - pred) ** 2)))
        return float(KS[int(np.argmin(errs))])

    for t in tests:
        train, test = season < t, season == t
        if not test.any():
            continue
        k_m[int(t)], k_c[int(t)] = pick(mean_g, train), pick(new_g, train)
        p_m = (e_air[test] + k_m[int(t)] * mean_g[test]) / (e_n[test] + k_m[int(t)])
        p_c = (e_air[test] + k_c[int(t)] * new_g[test]) / (e_n[test] + k_c[int(t)])
        se_m[test], se_c[test] = (y[test] - p_m) ** 2, (y[test] - p_c) ** 2

    ok = np.isfinite(se_m) & np.isfinite(se_c)
    g = gain_ci(se_m[ok], se_c[ok], pid[ok])
    ps = by_season(se_m[ok], se_c[ok], season[ok])
    return {"se_m": se_m, "se_c": se_c, "ok": ok, "gain": g, "by_season": ps, "k_m": k_m, "k_c": k_c}


def main() -> None:
    out = Out("c3_i690_rookie_prior")
    cb = pl.scan_parquet(raw("combine") / "combine.parquet").filter(c("season") <= 2024).collect()
    cb = cb.with_columns(ht_in=c("ht").str.split("-").list.get(0).cast(pl.Float64, strict=False) * 12 + c("ht").str.split("-").list.get(1).cast(pl.Float64, strict=False))
    cb = cb.drop_nulls("pfr_id").sort("pfr_id", "season").unique("pfr_id", keep="last").select("pfr_id", csn="season", forty="forty", ht="ht_in", wt="wt")
    pl_ = pl.scan_parquet(raw("players") / "players.parquet").select("gsis_id", "pfr_id", "rookie_season", "draft_round", "draft_pick").filter(c("rookie_season") <= 2024).collect()
    pl_ = pl_.drop_nulls("gsis_id")

    r = receivers(plays(2009))
    s = r.group_by("pid", "season").agg(*[c(k).sum() for k in ["targets", "air", "air_n", "yac", "rec_yds"]])
    s = s.join(positions(), on=["pid", "season"], how="left").join(pl_, left_on="pid", right_on="gsis_id", how="left")
    rk = s.filter((c("season") == c("rookie_season")) & (c("targets") >= 30) & (c("air_n") > 0) & (c("rec_yds") > 0))
    rk = rk.join(cb, on="pfr_id", how="left").filter(c("csn").is_null() | (c("csn") <= c("season")))
    rk = rk.with_columns(
        adot=c("air") / c("air_n"), yac_share=c("yac") / c("rec_yds"),
        round=c("draft_round").fill_null(8).cast(pl.Float64), pick=c("draft_pick").fill_null(260).cast(pl.Float64),
        miss=c("forty").is_null().cast(pl.Float64), forty=c("forty").fill_null(4.55), ht=c("ht").fill_null(c("ht").median()), wt=c("wt").fill_null(c("wt").median()),
    )  # fmt: skip
    out(f"rookies with 30+ targets, 2009-2024: {rk.height} (WR {rk.filter(c('position') == 'WR').height}, TE {rk.filter(c('position') == 'TE').height}, RB {rk.filter(c('position') == 'RB').height}); with a combine row {rk.filter(c('miss') == 0).height} with a forty")
    pd = rk.rename({"yac_share": "yacs"})

    d = pd.filter(c("position") == "WR").sort("pid", "season")
    tests = range(2013, LAST + 1)
    prior_c = walk(d, "adot", ["round", "forty", "ht", "wt", "miss"], tests)
    n_finite = int(np.isfinite(prior_c).sum())
    out(f"finite combine priors: {n_finite}")
    if rk.height != 389 or n_finite != 180:
        out(f"BLOCKED: reproduce check {rk.height} rookies, {n_finite} finite priors")
        out.save()
        return

    prior_m = walk(d.with_columns(zero=pl.lit(0.0)), "adot", ["zero"], tests)
    d = d.with_columns(prior_c=pl.Series(prior_c), prior_m=pl.Series(prior_m))
    d = d.filter(c("prior_c").is_finite() & c("prior_m").is_finite())

    e = r.group_by("pid", "season").agg(
        e_air=pl.when(c("week") <= 4).then(c("air")).otherwise(0.0).sum(),
        e_n=pl.when(c("week") <= 4).then(c("air_n")).otherwise(0.0).sum(),
        l_air=pl.when(c("week") >= 5).then(c("air")).otherwise(0.0).sum(),
        l_n=pl.when(c("week") >= 5).then(c("air_n")).otherwise(0.0).sum(),
    )
    d = d.join(e, on=["pid", "season"], how="left")
    for col in ["e_air", "e_n", "l_air", "l_n"]:
        d = d.with_columns(c(col).fill_null(0.0))
    d = d.filter(c("l_n") >= 10).with_columns(y=c("l_air") / c("l_n")).sort("pid", "season")
    out(f"rows after weekly split: {d.height}")
    if d.height < 100:
        out("BLOCKED: fewer than 100 rows after step 4")
        out.save()
        return

    real = score_frame(d, "prior_c", tests)
    g = real["gain"]
    out("chosen k by season (mean/combine): " + " ".join(f"{s}:{real['k_m'][s]:.0f}/{real['k_c'][s]:.0f}" for s in sorted(real["k_m"])))
    out(f"pooled gain: {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f})")
    out("per-season gain: " + " ".join(f"{s}:{v:+.1f}" for s, v in sorted(real["by_season"].items())))
    pl.DataFrame({"season": sorted(real["by_season"]), "gain": [real["by_season"][s] for s in sorted(real["by_season"])]}).write_csv(HERE / "c3_i690_rookie_prior_seasons.csv")

    best = float("-inf")
    for i in range(19):
        sh = d.with_columns(prior_c=pl.Series(shuffled_season(d["prior_c"].to_numpy(), d["season"].to_numpy(), np.random.default_rng(SEED + i))))
        cg = score_frame(sh, "prior_c", tests)
        best = max(best, cg["gain"][0])
    out(f"19 shuffled copies: best {best:+.2f}%; observed beats all: {g[0] > best}")

    en = d["e_n"].to_numpy()
    pred0 = np.where(en > 0, d["e_air"].to_numpy() / np.where(en > 0, en, 1.0), d["prior_m"].to_numpy())
    ok = real["ok"]
    side = gain_ci(real["se_m"][ok], (d["y"].to_numpy()[ok] - pred0[ok]) ** 2, d["pid"].to_numpy()[ok])
    out(f"SIDE (league mean vs no guess): {side[0]:+.2f}% (90% {side[1]:+.2f} to {side[2]:+.2f})")

    clear = g[1] > 0 and g[0] > best
    out(f"PASS RULE (gain interval above 0 and beats the 19 copies): {'YES' if clear else 'no'} (gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}); bet +10% (80% +2% to +20%))")
    out.save()


if __name__ == "__main__":
    main()
