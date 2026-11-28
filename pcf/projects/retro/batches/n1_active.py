# ruff: noqa: E501
"""Night batch N1, participation v2: I138, recalibrate participation's `active` by report status.

Participation's saved `active` history (run 1a540654, the 2026-11-06 rerun; walk-forward, so each
row was made by a model trained only on earlier seasons: rule e), QB/RB/WR/TE, 2016-2024. The
recalibration: for each report status (Questionable, Doubtful, Out, not listed), a logistic of
`active` on the history's log-odds, fit on every earlier season's rows of that status and applied
to the next season (walk-forward by season). The first season with a training season is 2017,
so 2017-2024 are scored; the history has no seasons before 2016, so there is no earlier-seasons
check here (W14). Gains per season (W13) go to `n1_active_seasons.csv`. The 2025 vault rows in
the history (its last weeks reach February 2025) are dropped before anything is read.

Odds are the row's own (IDEAS.md): Claude 2026-11-25, before the harness test: 70% that it passes
on Questionable rows, about 1.5% of their log loss; moved at retro 5 (2026-11-26) to 55%.
Pass rule, written before the run (2026-11-28), from the row's "how we'd know":
- on Questionable rows the recalibrated slope is within 0.85-1.15, and the log-loss gain over raw
  `active` is clear (90% interval from resampled weeks above 0);
- no loss elsewhere: on Doubtful, Out and unlisted rows, and on all rows together, the gain's
  interval doesn't sit wholly below 0.
The size is scored against 1.5% of the Questionable rows' log loss (the row gives no range).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n1_active.py > projects/retro/batches/n1_active.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.config import get_config
from pcf.data.tables.store import load
from pcf.experts.availability import checks as K
from pcf.experts.participation.common import known_shares

c = pl.col
HERE = Path(__file__).parent
KEYS = ["gsis_id", "game_id"]
RUN = "1a5406548afa4be181c2e88b9fa3b987"
SEASONS = list(range(2016, 2025))
STATUS = {"Questionable": "Questionable", "Doubtful": "Doubtful", "Out": "Out"}


def ll(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def paired(la, lb, steps, seed=0):
    """Share of b's loss that a removes (positive: a is better), 90% interval from resampled weeks."""
    u, g = np.unique(steps, return_inverse=True)
    da, db = np.bincount(g, lb - la), np.bincount(g, lb)
    draws = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=2000)
    boot = (draws @ da) / (draws @ db)
    return da.sum() / db.sum(), *np.quantile(boot, [0.05, 0.95])


def main() -> None:
    hist = pl.read_parquet(get_config().zone("outputs") / "participation" / "active" / RUN / "history.parquet")
    hist = hist.with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32)).filter(c("season").is_in(SEASONS))
    hist = hist.sort("as_of").unique(KEYS, keep="last").select(*KEYS, "season", "as_of", p="mean")
    pg = load("player_game", parts=["roster", "game_status", "snaps", "injury"], seasons=list(range(2013, 2025)))
    y = known_shares(pg, ["report_status", "position"]).select(*KEYS, "report_status", "position", y=c("active").cast(pl.Float64))
    d = hist.join(y, on=KEYS, how="inner").with_columns(
        status=c("report_status").replace_strict(STATUS, default="not listed"),
        step=c("game_id").str.slice(0, 7),
    )
    p = np.clip(d["p"].to_numpy(), 1e-4, 1 - 1e-4)
    d = d.with_columns(lp=pl.Series(np.log(p / (1 - p))))
    print(f"rows {d.height:,} (history {hist.height:,}); seasons {d['season'].min()}-{d['season'].max()}")
    print(d.group_by("status").agg(n=pl.len(), active=c("y").mean(), said=c("p").mean()).sort("status"))

    rec = np.full(d.height, np.nan)
    s, st = d["season"].to_numpy(), d["status"].to_numpy()
    x, yy = d.select("lp").to_numpy(), d["y"].to_numpy().astype(int)
    for season in range(2017, 2025):
        for k in np.unique(st):
            tr, te = (s < season) & (st == k), (s == season) & (st == k)
            if te.sum() == 0:
                continue
            if tr.sum() < 50 or len(np.unique(yy[tr])) < 2:
                rec[te] = d["p"].to_numpy()[te]
                continue
            rec[te] = LogisticRegression(C=1e4, max_iter=2000).fit(x[tr], yy[tr]).predict_proba(x[te])[:, 1]
    d = d.with_columns(rec=pl.Series(rec)).filter(c("season") >= 2017)
    raw, new, yv, steps = d["p"].to_numpy(), d["rec"].to_numpy(), d["y"].to_numpy(), d["step"].to_numpy()

    print("\nScored 2017-2024. Gain: share of raw `active`'s log loss removed (positive is better), 90% interval by weeks")
    out = []
    for name, m in [("all", np.ones(d.height, bool)), *[(k, d["status"].to_numpy() == k) for k in ("Questionable", "Doubtful", "Out", "not listed")]]:
        g, lo, hi = paired(ll(new[m], yv[m]), ll(raw[m], yv[m]), steps[m])
        print(f"  {name:<13} {m.sum():>6,} rows: log loss raw {ll(raw[m], yv[m]).mean():.4f}, recalibrated {ll(new[m], yv[m]).mean():.4f}; "
              f"gain {100 * g:+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}); slope raw {K.calibration_slope(raw[m], yv[m]):.3f}, "
              f"recalibrated {K.calibration_slope(new[m], yv[m]):.3f}; error raw {K.calibration_error(raw[m], yv[m]):.2f}, "
              f"recalibrated {K.calibration_error(new[m], yv[m]):.2f} pts")  # fmt: skip
        for season in range(2017, 2025):
            mm = m & (d["season"].to_numpy() == season)
            if mm.sum() == 0:
                continue
            g2, lo2, hi2 = paired(ll(new[mm], yv[mm]), ll(raw[mm], yv[mm]), steps[mm])
            out.append({"rows_in": name, "season": season, "gain_pct": 100 * g2, "lo": 100 * lo2, "hi": 100 * hi2, "rows": int(mm.sum())})
    pl.DataFrame(out).write_csv(HERE / "n1_active_seasons.csv")
    q = pl.DataFrame(out).filter(c("rows_in") == "Questionable")
    print("\nQuestionable rows by season, gain %: " + "; ".join(f"{r['season']}: {r['gain_pct']:+.2f} ({r['rows']})" for r in q.iter_rows(named=True)))
    for name, lo_s in (("2017-2018 (no game statuses)", [2017, 2018]), ("2019-2024 (game statuses)", list(range(2019, 2025)))):
        m = (d["status"].to_numpy() == "Questionable") & np.isin(d["season"].to_numpy(), lo_s)
        g, lo, hi = paired(ll(new[m], yv[m]), ll(raw[m], yv[m]), steps[m])
        print(f"  Questionable, {name}: gain {100 * g:+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}); slope {K.calibration_slope(new[m], yv[m]):.3f}; {m.sum():,} rows")
    for pos in ("QB", "RB", "WR", "TE"):
        m = (d["status"].to_numpy() == "Questionable") & (d["position"].to_numpy() == pos)
        g, lo, hi = paired(ll(new[m], yv[m]), ll(raw[m], yv[m]), steps[m])
        print(f"  Questionable {pos}: gain {100 * g:+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}); {m.sum():,} rows")

    # After the result (written once the unlisted rows lost, so not a pre-registered test): the
    # listed rows recalibrated and the unlisted rows left raw, the shape availability's R15 named.
    listed = d["status"].to_numpy() != "not listed"
    mix = np.where(listed, new, raw)
    print("\nAfter the result, not pre-registered: listed rows recalibrated, unlisted left raw")
    for name, m in (("all", np.ones(d.height, bool)), ("listed", listed)):
        g, lo, hi = paired(ll(mix[m], yv[m]), ll(raw[m], yv[m]), steps[m])
        print(f"  {name:<7} {m.sum():>6,} rows: gain {100 * g:+.2f}% ({100 * lo:+.2f} to {100 * hi:+.2f}); slope {K.calibration_slope(mix[m], yv[m]):.3f}, error {K.calibration_error(mix[m], yv[m]):.2f} pts")
    print("  by season, all rows: " + "; ".join(
        f"{s}: {100 * paired(ll(mix[mm], yv[mm]), ll(raw[mm], yv[mm]), steps[mm])[0]:+.2f}"
        for s in range(2017, 2025) for mm in [d["season"].to_numpy() == s]))  # fmt: skip
    # Why the unlisted rows lose: the 2019 data break (before 2019, active is "has a snap row")
    um = (~listed) & (d["season"].to_numpy() >= 2019)
    print(f"  unlisted, 2019-2024: raw said {raw[um].mean():.3f}, recalibrated said {new[um].mean():.3f}, were {yv[um].mean():.3f}")
    um = (~listed) & (d["season"].to_numpy() < 2019)
    print(f"  unlisted, 2017-2018: raw said {raw[um].mean():.3f}, recalibrated said {new[um].mean():.3f}, were {yv[um].mean():.3f}")


if __name__ == "__main__":
    main()
