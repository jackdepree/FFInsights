# ruff: noqa: E501
"""Night batch N5b, I115: Elo's rating over a rest-of-season window, regressed by who will be
missing or new.

(a) The yardstick's team rest board (crude-forecaster; scored 2019-2024), beside Elo, against the
crude forecast alone (the batch's own check, `check_beside_elo.py`: Elo alone -0.86%; starters'
games +2.01%, offense continuity +1.37%, both beside Elo). The variant's inputs are Elo's own
columns times the availability and new-starter terms (the rating regressed toward 0 by them):
elo_margin, elo_own, elo_own_off, elo_opp_def each x tav_skill (the starters' games-played
forecast, mean over QB, RB, WR, TE) and each x (1 - off_new_pre) (the offense's share of new
week-1 starters). Read three ways, all with 19 copies shuffled within weeks:
  V  = the interaction columns alone, beside Elo;
  P  = the plain additive reference (tav_skill + off_new_pre beside Elo), the earlier lead;
  V+P = both.
(b) Elo's wins over the rest of the season (`elo/wins_rest`, the saved forecast and its outcome):
wins ~ a + b x forecast, against the same plus forecast-minus-half-the-games-left times (the
availability term) and times (1 - the new-starter share); refit on earlier seasons, test 2017-2024,
weeks resampled. Per-season gains: n5b_i115_seasons.csv.

Odds (IDEAS.md, Claude 2026-11-23): 45% the variant adds 1%+ to team yards over the rest of the
season alone; 30% it improves Elo's season-long forecast beyond its interval; the availability half
carries most.
Pass rule, written before the run (N5b.md): (a) V (or V+P) gains 1% or more over the crude forecast
alone, interval above 0, beats all 19 copies, and is within or above P's interval; graduates then.
(b) interval above 0 graduates flagged small if (a) fails. The 2025 vault is never read.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n5b_i115.py | Out-File -Encoding utf8 projects/retro/batches/n5b_i115.txt
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402
from pcf.baselines.crude import inputs as I  # noqa: E402
from pcf.baselines.crude import yardstick as Y  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
ELO = ["elo_margin", "elo_own", "elo_own_off", "elo_opp_def"]


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def part_a(rows_out: list) -> None:
    b = Y.load_board("team", "rest")
    rows = b.features.select("game_id", "team", "season", "week", "as_of")
    cont = I.team_continuity(rows, I.continuity()).select(*b.keys, "off_new_pre")
    av = I.team_availability(rows)
    fr = b.features.select(*b.keys, *ELO).join(av, on=b.keys, how="left").join(cont, on=b.keys, how="left")
    med = {k: float(fr[k].median()) for k in ("tav_skill", "off_new_pre")}
    fr = fr.with_columns(c("tav_skill").fill_null(med["tav_skill"]), c("off_new_pre").fill_null(med["off_new_pre"]))
    var = fr.select(*b.keys, **{f"{k}_x_av": c(k) * c("tav_skill") for k in ELO}, **{f"{k}_x_old": c(k) * (1 - c("off_new_pre")) for k in ELO})
    plain = fr.select(*b.keys, "tav_skill", "off_new_pre")
    both = var.join(plain, on=b.keys)
    crude = b.forecast()
    g = Y.gain(b.forecast(("elo",)), crude, b.keys)
    print(f"team rest: Elo alone {pct(g.share)} ({pct(g.lo)} to {pct(g.hi)})")
    scored = {}
    for name, frame in (("V interaction", var), ("P plain additive", plain), ("V+P", both)):
        cols = [k for k in frame.columns if k not in b.keys]
        feats = b.features.join(frame, on=b.keys, how="left")
        new = b.forecast(("elo",), extra=cols, feats=feats)
        gn = Y.gain(new, crude, b.keys)
        null = []
        for k in range(1, 20):
            sh = Y.shuffle_within_weeks(feats, cols, seed=1000 + k)
            null.append(Y.gain(b.forecast(("elo",), extra=cols, feats=sh), crude, b.keys).share)
        counts = gn.lo > 0 and gn.share > max(null)
        scored[name] = gn
        print(f"  crude + Elo + {name} against crude: {pct(gn.share)} ({pct(gn.lo)} to {pct(gn.hi)}); range {pct(gn.range_share)} ({pct(gn.range_lo)} to {pct(gn.range_hi)}); copies' max {pct(max(null))}; counts {'yes' if counts else 'no'}", flush=True)
        # per season (W13) and the earlier-seasons check is not available: the board's test seasons are 2019-2024
        for s in range(2019, 2025):
            sub = b.features.filter(c("season") == s).select(*b.keys)
            gs = Y.gain(new, crude, b.keys, sub)
            rows_out.append({"part": "a", "input": name, "season": s, "gain_pct": 100 * gs.share, "pooled_pct": 100 * gn.share, "lo_pct": 100 * gn.lo, "hi_pct": 100 * gn.hi, "copies_max_pct": 100 * max(null), "counts": counts})
        print("      per season: " + " ".join(f"{s % 100}:{r['gain_pct']:+.1f}" for r in rows_out[-6:] for s in [r['season']]))
    # the earlier-seasons check (W14): the same fits with 2018 as the test season (the board starts in 2016)
    early = dataclasses.replace(b, test=[st.index for st in b.steps if st.season == 2018], preds={})
    ec = early.forecast()
    for name, frame in (("V interaction", var), ("P plain additive", plain)):
        cols = [k for k in frame.columns if k not in b.keys]
        ge = Y.gain(early.forecast(("elo",), extra=cols, feats=b.features.join(frame, on=b.keys, how="left")), ec, b.keys)
        print(f"  2018 (earlier season), {name} against crude: {pct(ge.share)} ({pct(ge.lo)} to {pct(ge.hi)})", flush=True)
        rows_out.append({"part": "a", "input": name, "season": 2018, "gain_pct": 100 * ge.share, "pooled_pct": None, "lo_pct": 100 * ge.lo, "hi_pct": 100 * ge.hi, "copies_max_pct": None, "counts": None})
    d = scored["V interaction"], scored["P plain additive"]
    print(f"  V against P: V {pct(d[0].share)}; P {pct(d[1].share)} ({pct(d[1].lo)} to {pct(d[1].hi)})")


def part_b(rows_out: list) -> None:
    gw = N.gateway()
    N.RUNS[("elo", "wins_rest")] = latest("wins_rest")
    h = N.history("elo", "wins_rest", gw)  # mean = Elo's expected wins over the window, y = wins
    games = h.select("game_id", "team", "season").join(gw.source.part("team_game", "schedule").select("game_id", "team", "week"), on=["game_id", "team"], how="left")
    # games left: the regular-season games from this one on
    sched = gw.source.part("team_game", "schedule").filter(c("game_type") == "REG").select("team", "season", "week")
    left = sched.join(sched.rename({"week": "w2"}), on=["team", "season"]).filter(c("w2") >= c("week")).group_by("team", "season", "week").agg(left=pl.len())
    h = h.join(left, on=["team", "season", "week"], how="left")
    rows = h.select("game_id", "team", "season", "week", "as_of").with_columns(c("as_of").cast(pl.Datetime("us", "UTC")))
    cont = I.team_continuity(rows, I.continuity()).select("game_id", "team", "off_new_pre")
    av = I.team_availability(rows)
    d = h.join(av, on=["game_id", "team"], how="left").join(cont, on=["game_id", "team"], how="left")
    d = d.with_columns(c("tav_skill").fill_null(c("tav_skill").median()), c("off_new_pre").fill_null(c("off_new_pre").median()))
    d = d.with_columns(dev=c("mean") - 0.5 * c("left")).with_columns(dev_av=c("dev") * c("tav_skill"), dev_old=c("dev") * (1 - c("off_new_pre")))
    d = d.drop_nulls("y")
    s = d["season"].to_numpy()
    y = d["y"].to_numpy().astype(float)

    def walk(xs):
        x = np.column_stack([np.ones(d.height)] + [d[v].to_numpy().astype(float) for v in xs])
        p = np.full(d.height, np.nan)
        for T in range(2017, 2025):
            tr, te = s < T, s == T
            p[te] = x[te] @ np.linalg.lstsq(x[tr], y[tr], rcond=None)[0]
        return p

    base = walk(["mean", "left"])
    new = walk(["mean", "left", "dev_av", "dev_old"])
    ok = np.isfinite(base)
    key = (d["season"] * 100 + d["week"]).to_numpy()[ok]
    g = N.gain((y - new)[ok] ** 2, (y - base)[ok] ** 2, key)
    print(f"(b) Elo's wins over the rest of the season: rows {int(ok.sum()):,}: {N.pct(g[0])} (90% {N.pct(g[1])} to {N.pct(g[2])})")
    per = {}
    for t in range(2017, 2025):
        m = ok & (s == t)
        per[t] = float(1 - np.sum((y[m] - new[m]) ** 2) / np.sum((y[m] - base[m]) ** 2))
        rows_out.append({"part": "b", "input": "wins_rest", "season": t, "gain_pct": 100 * per[t], "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2], "copies_max_pct": None, "counts": None})
    print("      per season:", N.seasons_txt(per))


def latest(variant: str) -> str:
    folder = N.get_config().zone("outputs") / "elo" / variant
    runs = sorted((p for p in folder.iterdir() if (p / "history.parquet").exists()), key=lambda p: p.stat().st_mtime)
    return runs[-1].name[:8]


def main() -> None:
    rows: list = []
    part_a(rows)
    part_b(rows)
    pl.DataFrame(rows).write_csv(HERE / "n5b_i115_seasons.csv")


if __name__ == "__main__":
    main()
