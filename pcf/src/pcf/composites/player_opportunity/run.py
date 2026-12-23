# ruff: noqa: E501
"""player-opportunity's build runner (decision 0066): the ladder, its copies, ranges, the
earlier-seasons check, gains per season, and the saved walk-forward history.

    python -m pcf.composites.player_opportunity.run [--no-log]

Writes projects/player-opportunity/build/ladder.txt and gains_by_season.csv, and the history to
outputs/player-opportunity/<run_id>/history.parquet (rule e).
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import ranges as N
from pcf.config import get_config

c = pl.col
PROJECT = "player-opportunity"
COPIES = 19
SEED = get_config().seed
TARGETS = ("targets", "carries", "opps")


def out_dir() -> Path:
    d = Path(__file__).resolve().parents[4] / "projects" / PROJECT / "build"
    d.mkdir(parents=True, exist_ok=True)
    return d


class Report:
    def __init__(self):
        self.lines: list[str] = []
        self.seasons: list[dict] = []

    def __call__(self, s: str = "") -> None:
        print(s, flush=True)
        self.lines.append(s)


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def compare(a: pl.DataFrame, b: pl.DataFrame, y: pl.DataFrame, rows: pl.Expr, label: str, R: Report,
            targets=TARGETS, uncond: bool = False, tag: str = "") -> dict:  # fmt: skip
    """a against b on the rows: share of b's squared error removed, 90% interval from resampled
    team-seasons, and the gain per season (W13). `uncond` multiplies both by the chance of a snap."""
    j = a.join(b.select(*B.KEYS, *[c(f"{t}_pred").alias(f"{t}_b") for t in targets]), on=B.KEYS).join(y, on=B.KEYS).filter(rows)
    res = {}
    for t in targets:
        pa, pb = j[f"{t}_pred"].to_numpy(), j[f"{t}_b"].to_numpy()
        if uncond:
            p = j["p_use"].to_numpy()
            pa, pb = pa * p, pb * p
        yy = j[t].to_numpy().astype(float)
        ea, eb = (pa - yy) ** 2, (pb - yy) ** 2
        g = M.gain(ea, eb, j["team_season"].to_numpy(), SEED)
        per = M.by_season(ea, eb, j["season"].to_numpy())
        res[t] = (g, per)
        verdict = "counts" if g[1] > 0 else ("worse" if g[2] < 0 else "tie")
        R(f"  {label:58s} {t:8s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])}) {verdict:6s} [{' '.join(f'{s % 100:02d}:{100 * v:+.1f}' for s, v in per.items())}]  n={j.height:,}")
        for s, v in per.items():
            R.seasons.append({"comparison": f"{label}{tag}", "target": t, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})
    return res


def copies_gain(d, rung, alpha_picks, base, y, rows, R, label, make):
    """The rung against the rung below, then 19 copies of its new input; the rung must beat
    them all (on opportunities, given he plays)."""
    out = []
    for k in range(1, COPIES + 1):
        p = make(SEED + 100 * rung + k)
        j = p.join(base.select(*B.KEYS, opps_b="opps_pred"), on=B.KEYS).join(y, on=B.KEYS).filter(rows)
        ea, eb = (j["opps_pred"] - j["opps"]) ** 2, (j["opps_b"] - j["opps"]) ** 2
        out.append(float(1 - ea.sum() / eb.sum()))
    R(f"  {label}: the 19 copies' gains on opportunities: best {pct(max(out))}, median {pct(float(np.median(out)))}")
    return max(out)


def ranges(pred: pl.DataFrame, y: pl.DataFrame, R: Report, label: str, uncond: bool) -> dict:
    """NB ranges around each forecast (dispersion per position and target, fit on the walk's
    earlier seasons' games played); coverage of the 80% range and the range score, by position."""
    j = pred.join(y, on=B.KEYS)
    out = {}
    for t in TARGETS:
        cols = []
        for s in sorted(j["season"].unique().to_list()):
            for pos in ("RB", "WR", "TE"):
                tr = j.filter((c("season") < s) & (c("pos") == pos) & c("played"))
                te = j.filter((c("season") == s) & (c("pos") == pos))
                if te.height == 0:
                    continue
                phi = M.dispersion(tr[t].to_numpy().astype(float), tr[f"{t}_pred"].to_numpy()) if tr.height else 0.0
                cols.append(te.with_columns(phi=pl.lit(phi)))
        jj = pl.concat(cols)
        res = {}
        for pos in ("RB", "WR", "TE", "all"):
            e = jj if pos == "all" else jj.filter(c("pos") == pos)
            e = e.filter(c("season").is_in(B.TEST))
            if not uncond:
                e = e.filter(c("played"))
            yy = e[t].to_numpy().astype(float)
            # one CDF per row (phi varies by season and position)
            m = e[f"{t}_pred"].to_numpy()
            ph = e["phi"].to_numpy()
            p = e["p_use"].to_numpy() if uncond else None
            Fall = np.zeros((e.height, len(M.GRID)))
            for v in np.unique(ph):
                idx = ph == v
                Fall[idx] = M.cdf(m[idx], float(v), None if p is None else p[idx])
            inc, rnd = M.coverage(Fall, yy, SEED)
            q = M.quantiles(Fall)
            score = float(M.pinball(q, yy).mean())
            res[pos] = (inc, rnd, score, float(np.mean(q[:, 2] - q[:, 0])))
        out[t] = res
        R(f"  {label:34s} {t:8s}: " + "; ".join(f"{pos} cover {100 * v[0]:.1f}% (randomized {100 * v[1]:.1f}%), width {v[3]:.1f}, range score {v[2]:.3f}" for pos, v in res.items()))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args()
    R = Report()
    d, t = B.rows()
    R(f"player-opportunity build, {datetime.now(UTC):%Y-%m-%d %H:%M} UTC. Rostered rows 2013-2024: {d.height:,} (played {d['played'].mean():.3f}); the 2025 vault unread.")
    y = d.select(*B.KEYS, "season", "pos", "played", "targets", "carries", "opps", "team_season", "gw", "rest",
                 p_use=c("p_snap").fill_null(c("p_si")), p_si="p_si")  # fmt: skip
    played = c("played") & c("season").is_in(B.TEST)
    every = c("season").is_in(B.TEST)
    cov = d.filter(c("season").is_in(B.TEST)).select(c("p_snap").is_not_null().mean()).item()
    R(f"participation's forecast covers {100 * cov:.2f}% of the test seasons' rostered rows (the rest use the stand-ins)")

    # ---------------------------------------------------------------- the ladder
    R("\n== The ladder, given he plays (games he played, 2019-2024), each rung against the one below")
    r0 = B.rung_preds(d, 0, 0.0, B.TEST, 2016)
    # the obvious-input check: his last-8 counts beside participation's snap forecast (and his last-8 snap share)
    d = d.with_columns(snap_hat_f=c("snap_hat").fill_null(c("snap_r8")), cnt_x_ratio_t=c("targets_r8") * c("snap_hat").fill_null(c("snap_r8")) / c("snap_r8").clip(0.05), cnt_x_ratio_c=c("carries_r8") * c("snap_hat").fill_null(c("snap_r8")) / c("snap_r8").clip(0.05))
    parts = []
    for tgt, ratio in (("targets", "cnt_x_ratio_t"), ("carries", "cnt_x_ratio_c")):
        w = M.walk(d, tgt, [f"{tgt}_r8", "snap_hat_f", "snap_r8", ratio, "nohist"], B.TEST, 2016)
        parts.append(w.select(*B.KEYS, c("pred").alias(f"{tgt}_pred")))
    r0p = parts[0].join(parts[1], on=B.KEYS).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
    r1, picks1 = B.pick_alpha(d, 1)
    R(f"  rung 1's recency weight (alpha, picked per test season on the walk's earlier seasons): {json.dumps({s: v for s, v in picks1.items()})}")
    dh = B.with_team_hat(d, t, list(range(2014, 2025)))
    dh_sat = B.with_team_hat(d, t, list(range(2014, 2025)), line=False, suffix="_sat")
    dh = dh.join(dh_sat.select(*B.KEYS, "team_targets_sat", "team_carries_sat"), on=B.KEYS)
    r2, picks2 = B.pick_alpha(dh, 1, team="_hat")
    r2s, _ = B.pick_alpha(dh, 1, team="_sat")
    g1 = compare(r1, r0, y, played, "rung 1 against rung 0 (his last-8 counts)", R)
    compare(r0p, r0, y, played, "obvious input: counts + participation's snaps, against rung 0", R)
    g1p = compare(r1, r0p, y, played, "rung 1 against counts + participation's snaps", R)
    g2 = compare(r2, r1, y, played, "rung 2 (the line and the opponent) against rung 1", R)
    compare(r2s, r1, y, played, "rung 2 without the line (Saturday form) against rung 1", R)
    compare(r2, r2s, y, played, "the line, beside the opponent (rung 2 against its Saturday form)", R)

    R("\n== The same, every rostered row (unconditional: × participation's chance of a snap)")
    compare(r1, r0, y, every, "rung 1 against rung 0", R, uncond=True, tag=" (unconditional)")
    compare(r2, r1, y, every, "rung 2 against rung 1", R, uncond=True, tag=" (unconditional)")
    # B11: the unconditional forecast against the given-he-plays one, on every rostered row
    j = r2.join(y, on=B.KEYS).filter(every)
    for tt in TARGETS:
        a = (j[f"{tt}_pred"] * j["p_use"] - j[tt]) ** 2
        b = (j[f"{tt}_pred"] - j[tt]) ** 2
        g = M.gain(a.to_numpy(), b.to_numpy(), j["team_season"].to_numpy(), SEED)
        R(f"  B11: rung 2 × the chance of a snap against rung 2 given he plays, {tt}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])})")

    # ---------------------------------------------------------------- copies (B9)
    R("\n== The copies: each rung's new input moved among same-position players (or teams) of the same week, 19 times")
    a1 = {s: v["targets"] for s, v in picks1.items()}
    a_mode = max(set(a1.values()), key=list(a1.values()).count)

    def make1(seed):
        return B.rung_preds(d, 1, a_mode, B.TEST, 2016, shuffle_seed=seed)

    r1_fixed = B.rung_preds(d, 1, a_mode, B.TEST, 2016)
    best1 = copies_gain(d, 1, picks1, r0, y, played, R, f"rung 1 (alpha {a_mode:g} fixed) against rung 0", make1)
    jj = r1_fixed.join(r0.select(*B.KEYS, opps_b="opps_pred"), on=B.KEYS).join(y, on=B.KEYS).filter(played)
    real1 = float(1 - ((jj["opps_pred"] - jj["opps"]) ** 2).sum() / ((jj["opps_b"] - jj["opps"]) ** 2).sum())
    R(f"  rung 1 (alpha {a_mode:g} fixed) itself: {pct(real1)}; beats every copy: {real1 > best1}")

    def make2(seed):
        sh = M.shuffle_within(dh, ["team_targets_hat", "team_carries_hat"], ["gw"], seed)
        return B.rung_preds(sh, 1, a_mode, B.TEST, 2016, team="_hat")

    r2_fixed = B.rung_preds(dh, 1, a_mode, B.TEST, 2016, team="_hat")
    best2 = copies_gain(dh, 2, picks2, r1_fixed, y, played, R, f"rung 2 (alpha {a_mode:g} fixed) against rung 1", make2)
    jj = r2_fixed.join(r1_fixed.select(*B.KEYS, opps_b="opps_pred"), on=B.KEYS).join(y, on=B.KEYS).filter(played)
    real2 = float(1 - ((jj["opps_pred"] - jj["opps"]) ** 2).sum() / ((jj["opps_b"] - jj["opps"]) ** 2).sum())
    R(f"  rung 2 (alpha {a_mode:g} fixed) itself: {pct(real2)}; beats every copy: {real2 > best2}")

    # ---------------------------------------------------------------- rung 3 (2022 on, WR and TE targets)
    R("\n== Rung 3: designed and undesigned targets apart (receivers and tight ends; FTN 2022 on; tests 2023-2024)")
    f_lag, f_now = F.ftn_states(d, t, lag=True), F.ftn_states(d, t, lag=False)
    r3res = {}
    for name, fs in (("with FTN's two-week lag (shipped form)", f_lag), ("without the lag (a leak, only to price it)", f_now)):
        x = dh.filter(c("season") >= 2022).join(fs, on=B.KEYS, how="left").with_columns(
            nof=c("f_hist").is_null().cast(pl.Float64),
            dps=(c("d_sh_r8") / c("snap_f8").clip(0.05)).fill_null(0.0),
            ups=(c("u_sh_r8") / c("snap_f8").clip(0.05)).fill_null(0.0),
        )
        prep = B.prep_pull(a_mode)

        def prepare(part, s, prep=prep):
            p = prep(part, s)
            return p.with_columns(raw=c("snap_in") * c("tps") * c("team_targets_hat"),
                                  rd=c("snap_in") * c("dps") * c("team_targets_hat"),
                                  ru=c("snap_in") * c("ups") * c("team_targets_hat"))  # fmt: skip

        xr = x.filter(c("pos").is_in(["WR", "TE"]))
        base = M.walk(xr, "targets", ["raw", "nohist"], [2023, 2024], 2022, prepare=prepare).select(*B.KEYS, targets_pred="pred")
        new = M.walk(xr, "targets", ["raw", "nohist", "rd", "ru", "nof"], [2023, 2024], 2022, prepare=prepare).select(*B.KEYS, targets_pred="pred")
        r3res[name] = compare(new, base, y, c("played") & c("season").is_in([2023, 2024]), f"rung 3 {name}", R, targets=("targets",))
        if name.startswith("with"):
            r3_lag = new
            # the undesigned weight, as fit on 2022-2023 (the 2024 fold)
            fold = prepare(xr.filter(c("season").is_between(2022, 2024)), 2024).filter((c("season") < 2024) & c("played"))
            for pos in ("WR", "TE"):
                ff = fold.filter(c("pos") == pos)
                b = M.ols(ff.select("raw", "nohist", "rd", "ru", "nof").to_numpy(), ff["targets"].to_numpy().astype(float))
                R(f"    {pos} (fit on 2022-2023): coefficients raw {b[1]:+.3f}, designed {b[3]:+.3f}, undesigned {b[4]:+.3f}")
    # copies for rung 3: the designed/undesigned split moved within week and position
    best3 = []
    x = dh.filter(c("season") >= 2022).join(f_lag, on=B.KEYS, how="left").with_columns(
        nof=c("f_hist").is_null().cast(pl.Float64),
        dps=(c("d_sh_r8") / c("snap_f8").clip(0.05)).fill_null(0.0),
        ups=(c("u_sh_r8") / c("snap_f8").clip(0.05)).fill_null(0.0),
    ).filter(c("pos").is_in(["WR", "TE"]))
    prep = B.prep_pull(a_mode)

    def prepare3(part, s):
        p = prep(part, s)
        return p.with_columns(raw=c("snap_in") * c("tps") * c("team_targets_hat"),
                              rd=c("snap_in") * c("dps") * c("team_targets_hat"),
                              ru=c("snap_in") * c("ups") * c("team_targets_hat"))  # fmt: skip

    base3 = M.walk(x, "targets", ["raw", "nohist"], [2023, 2024], 2022, prepare=prepare3).select(*B.KEYS, targets_pred="pred")
    for k in range(1, COPIES + 1):
        xs = M.shuffle_within(x, ["dps", "ups", "nof"], ["gw", "pos"], SEED + 300 + k)
        p = M.walk(xs, "targets", ["raw", "nohist", "rd", "ru", "nof"], [2023, 2024], 2022, prepare=prepare3).select(*B.KEYS, targets_pred="pred")
        jj = p.join(base3.select(*B.KEYS, tb="targets_pred"), on=B.KEYS).join(y, on=B.KEYS).filter(c("played"))
        best3.append(float(1 - ((jj["targets_pred"] - jj["targets"]) ** 2).sum() / ((jj["tb"] - jj["targets"]) ** 2).sum()))
    R(f"  rung 3's 19 copies on targets: best {pct(max(best3))}, median {pct(float(np.median(best3)))}")

    # ---------------------------------------------------------------- ranges (B7)
    R("\n== Ranges: a negative binomial around each forecast (dispersion per position, fit on the walk's earlier seasons), 2019-2024")
    yr = d.select(*B.KEYS, "season", "pos", "played", "targets", "carries", "opps", p_use=c("p_snap").fill_null(c("p_si")))
    r2w, _ = B.pick_alpha(dh, 1, team="_hat")  # the same forecasts as r2
    r2walk = B.rung_preds(dh, 1, a_mode, B.WALK, 2016, team="_hat")
    rng_given = ranges(r2walk, yr, R, "rung 2, given he plays", uncond=False)
    rng_unc = ranges(r2walk, yr, R, "rung 2, unconditional", uncond=True)
    r2swalk = B.rung_preds(dh, 1, a_mode, B.WALK, 2016, team="_sat")  # the shipped form (no line)
    rng_ship = ranges(r2swalk, yr, R, "rung 2 Saturday (ships), given", uncond=False)
    ranges(r2swalk, yr, R, "rung 2 Saturday (ships), uncond.", uncond=True)
    r1walk = B.rung_preds(d, 1, a_mode, B.WALK, 2016)
    r0walk = B.rung_preds(d, 0, 0.0, B.WALK, 2016)
    ranges(r1walk, yr, R, "rung 1, given he plays", uncond=False)
    ranges(r0walk, yr, R, "rung 0, given he plays", uncond=False)

    # ---------------------------------------------------------------- the earlier seasons (W14)
    R("\n== The earlier-seasons check (W14): 2014-2015, with the stand-ins (his last-8 snap share for participation's forecast), trained from 2013")
    e0 = B.rung_preds(d, 0, 0.0, B.EARLIER, 2013)
    e1 = B.rung_preds(d, 1, a_mode, B.EARLIER, 2013, standin=True)
    e2 = B.rung_preds(dh, 1, a_mode, B.EARLIER, 2013, standin=True, team="_hat")
    ep = c("played") & c("season").is_in(B.EARLIER)
    ge1 = compare(e1, e0, y, ep, "earlier: rung 1 (stand-in) against rung 0", R)
    ge2 = compare(e2, e1, y, ep, "earlier: rung 2 (stand-in) against rung 1", R)
    R("  ... and the stand-in form on the test seasons, for comparison (trained from 2014)")
    s1 = B.rung_preds(d, 1, a_mode, B.TEST, 2014, standin=True)
    s0 = B.rung_preds(d, 0, 0.0, B.TEST, 2014)
    s2 = B.rung_preds(dh, 1, a_mode, B.TEST, 2014, standin=True, team="_hat")
    compare(s1, s0, y, played, "test seasons: rung 1 (stand-in) against rung 0", R)
    compare(s2, s1, y, played, "test seasons: rung 2 (stand-in) against rung 1 (stand-in)", R)

    # ---------------------------------------------------------------- save
    pl.DataFrame(R.seasons).write_csv(out_dir() / "gains_by_season.csv")
    (out_dir() / "ladder.txt").write_text("\n".join(R.lines) + "\n", encoding="utf-8")
    preds = {"r0": r0, "r1": r1, "r2": r2, "r2_saturday": r2s, "r0_obvious": r0p, "r3_lag": r3_lag}
    for k, v in preds.items():
        v.write_parquet(F.cache_dir() / f"pred_{k}.parquet")
    dh.write_parquet(F.cache_dir() / "rows_hat.parquet")
    (F.cache_dir() / "picks.json").write_text(json.dumps({"a_mode": a_mode, "rung1": picks1, "rung2": picks2}), encoding="utf-8")
    rates = B.per_snap(d, {str(k): v for k, v in picks1.items()}, B.TEST)
    save_history(d, dh, r1, r2, r2s, r2swalk, rates, yr, rng_ship, args.no_log, R)


def save_history(d, dh, r1, r2, r2s, r2swalk, rates, yr, rng, no_log, R) -> None:
    """The walk-forward history in the standard schema (rule e): per rostered player-game,
    2019-2024, targets, carries and opportunities from the shipped rung, rung 2's Saturday form
    (the opponent and the team's volume, no line: decision 0066), unconditional (x participation's
    chance of a snap) and given he plays (`_if_plays`), with q10-q90 from the negative binomial
    mixture. Beside it, not shipped: rung 2 with the line (`_kickoff`, as_of kickoff) and rung 1
    (`_rung1`), means only; opportunities per snap (`targets_per_snap`, `carries_per_snap`:
    his pulled share of the team's targets or carries over his snap share), means only; the team's volume (`team_*`, Saturday form; `team_*_kickoff`).
    Since N27: backs' carries and opportunities take a dispersion per third of the forecast, and
    rookies' unconditional forecast is lifted by their draft capital (`ranges`).
    as_of: participation's Saturday run (the day before kickoff where it has none)."""
    j = r2s.join(r2.select(*B.KEYS, *[c(f"{t}_pred").alias(f"{t}_kick") for t in TARGETS]), on=B.KEYS)
    j = j.join(r1.select(*B.KEYS, *[c(f"{t}_pred").alias(f"{t}_r1") for t in TARGETS]), on=B.KEYS)
    j = j.join(dh.select(*B.KEYS, "season", "pos", "kickoff", "part_as_of", "p_snap", "p_si", "team_targets_hat", "team_carries_hat", "team_targets_sat", "team_carries_sat"), on=B.KEYS)
    j = j.with_columns(p_use=c("p_snap").fill_null(c("p_si")), sat=c("part_as_of").fill_null(c("kickoff") - pl.duration(days=1)))
    long = []
    # N27: backs' ranges by usage third and rookies' draft-capital lift (`ranges`), fit on the
    # forecasts at the shipped recency weights; every other dispersion on `r2swalk`, as before
    r2s_full, picks_s = B.pick_alpha(dh, 1, team="_sat")
    who = N.draft_numbers(range(F.FIRST, F.LAST + 1))
    known = yr.join(dh.select(*B.KEYS, "years_exp"), on=B.KEYS).join(who, on="gsis_id", how="left")
    past = N.forecast_walk(dh, picks_s[B.TEST[0]], "_sat", B.WALK).join(known, on=B.KEYS)
    one_weight = r2swalk.join(known, on=B.KEYS)
    now = j.select(*B.KEYS, "sat", *[f"{t}_pred" for t in TARGETS]).join(known, on=B.KEYS)
    for t in TARGETS:
        rows = pl.concat(
            N.forecast(t, past.filter(c("season") < s), now.filter(c("season") == s),
                       by_position=one_weight.filter(c("season") < s))
            for s in B.TEST
        )
        for cond, end in (("", ""), ("_if_plays", "_if")):
            long.append(rows.select(
                *B.KEYS, as_of="sat", season="season", quantity=pl.lit(f"{t}{cond}"),
                mean=c(f"mean{end}"), q10=c(f"q10{end}"), q50=c(f"q50{end}"), q90=c(f"q90{end}"),
                model_version=pl.lit("rung2_saturday"),
            ))  # fmt: skip
    for t in TARGETS:
        long.append(j.select(*B.KEYS, as_of="kickoff", season="season", quantity=pl.lit(f"{t}_kickoff"), mean=c(f"{t}_kick") * c("p_use"), model_version=pl.lit("rung2_line")))
        long.append(j.select(*B.KEYS, as_of="sat", season="season", quantity=pl.lit(f"{t}_rung1"), mean=c(f"{t}_r1") * c("p_use"), model_version=pl.lit("rung1")))
    jr = j.select(*B.KEYS, "sat", "season").join(rates, on=B.KEYS)
    for side, k in (("targets", "tps"), ("carries", "cps")):
        long.append(jr.select(*B.KEYS, as_of="sat", season="season", quantity=pl.lit(f"{side}_per_snap"), mean=c(k), model_version=pl.lit("rung1")))
    for side in ("targets", "carries"):
        long.append(j.select(*B.KEYS, as_of="sat", season="season", quantity=pl.lit(f"team_{side}"), mean=c(f"team_{side}_sat"), model_version=pl.lit("rung2_saturday")))
        long.append(j.select(*B.KEYS, as_of="kickoff", season="season", quantity=pl.lit(f"team_{side}_kickoff"), mean=c(f"team_{side}_hat"), model_version=pl.lit("rung2_line")))
    h = pl.concat(long, how="diagonal_relaxed")
    h = h.with_columns(
        q10=c("q10").fill_null(c("mean")), q50=c("q50").fill_null(c("mean")), q90=c("q90").fill_null(c("mean")),
        model=pl.lit(PROJECT), cadence=pl.lit("in_season"),
    )
    # train_end: each season's fit used games of earlier seasons only, all over by 1 March of that year
    h = h.with_columns(train_end=pl.datetime(c("season"), 3, 1, time_zone="UTC"))
    assert (h["train_end"] <= h["as_of"]).all(), "a row was made by a model trained after it"
    if no_log:
        path = get_config().zone("outputs") / PROJECT / "no-log"
        path.mkdir(parents=True, exist_ok=True)
        h.with_columns(run_id=pl.lit("no-log")).drop("season").write_parquet(path / "history.parquet")
        R(f"history (no MLflow): {path} ({h.height:,} rows)")
        return
    from pcf.core import tracking

    with tracking.attempt(PROJECT, train_end=datetime(2024, 3, 1, tzinfo=UTC), name="player-opportunity v1",
                          params={"copies": COPIES, "test": "2019-2024", "rungs": "0-3", "ships": "rung2_saturday"}) as run:  # fmt: skip
        rid = run.info.run_id
        folder = get_config().zone("outputs") / PROJECT / rid
        folder.mkdir(parents=True, exist_ok=True)
        h.with_columns(run_id=pl.lit(rid)).drop("season").write_parquet(folder / "history.parquet")
        tracking.log_metrics({f"cover_{t}_{pos}": v[0] for t, r in rng.items() for pos, v in r.items()})
        tracking.log_text("\n".join(R.lines), "ladder.txt")
        R(f"history: {folder} (run {rid}; {h.height:,} rows)")


if __name__ == "__main__":
    main()
