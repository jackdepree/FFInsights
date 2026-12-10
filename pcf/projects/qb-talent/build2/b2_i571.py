# ruff: noqa: E501, I001
"""Build 2, I571: qb-talent's rest-of-season drift sized by games left (BUILD2_BETS.md).
Forms (all walk-forward: a form's constants are fit on earlier seasons' rows only):
  shipped: the range as saved (rate_sd, sig2 / (nexp * left)).
  A (I244's added form, N6): one constant drift, matched so earlier seasons' rows would cover 80%.
  B1: a drift per third of games left (left >= 11, 6-10, <= 5), each matched to cover 80% on earlier seasons.
  B2: a drift proportional to games left (one constant times left / 17), matched the same way.
Scored on the test seasons 2016-2024 (QB games with 15+ dropbacks), coverage by thirds of games left and the
range score, 90% intervals resampling season-weeks. Run from pcf/:  python projects/qb-talent/build2/b2_i571.py"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
import b2_common as B  # noqa: E402
from n6_common import interval, range_score  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402

c = pl.col
out = []
rows_out = []


def say(s=""):
    print(s, flush=True)
    out.append(s)


g = D.qb_games()
s_ = D.qb_seasons(g)
o = I.run_all(g)
fr, xr = o["frame"], o["rest"]
co = V.coefs_r2(o, fr)
pull = K.Pull(g, s_, "epa_x", "db", K.FLOOR)
rt = V.rate_at(fr.select("season", "id", "kickoff"), V.qb_clock(g, s_), s_, co, pull)
rr = I.rating_range(fr, o["next"], o["sig2"])
tg = D.load("team_games").select("season", "game_id", c("team").alias("posteam"), "kickoff")
left = tg.with_columns(left=pl.int_range(pl.len(), 0, -1).over("season", "posteam", order_by="kickoff")).select("game_id", "posteam", "left")
fr = fr.join(left, on=["game_id", "posteam"], how="left").with_columns(c("left").fill_null(1))
lf = fr["left"].to_numpy().astype(float)
mean = xr["r2"]
sd = np.sqrt(rt["rate_sd"].to_numpy() ** 2 + o["sig2"] / (rr["nexp"] * lf))
y = np.where(xr["scored"], xr["y"], np.nan)
season = xr["season"]
week = fr["week"].to_numpy() if "week" in fr.columns else None
if week is None:
    week = g.select("game_id", "id", "week").join(fr.select("game_id", "id"), on=["game_id", "id"], how="right")["week"].to_numpy()
ok = np.isfinite(y) & np.isfinite(mean) & np.isfinite(sd)
y, mean, sd, season, week, lf = y[ok], mean[ok], sd[ok], season[ok], week[ok], lf[ok]
third = np.where(lf >= 11, 0, np.where(lf >= 6, 1, 2))
names = ("11+ games left", "6-10 games left", "1-5 games left")


def match(widths_fn, past):
    """The constant d in widths_fn(d) whose rows covered 80% on `past` (bisection)."""
    lo_, hi_ = 0.0, 0.3
    for _ in range(40):
        mid = (lo_ + hi_) / 2
        cov = np.mean(np.abs(y[past] - mean[past]) <= K.Z80 * widths_fn(mid, past))
        lo_, hi_ = (mid, hi_) if cov < 0.8 else (lo_, mid)
    return (lo_ + hi_) / 2


forms = {"shipped": np.array(sd), "A constant drift": np.full(len(y), np.nan), "B1 drift per third": np.full(len(y), np.nan), "B2 drift ~ games left": np.full(len(y), np.nan)}
picks = []
for T in range(2012, 2025):
    past, now = season < T, season == T
    dA = match(lambda d, m: np.sqrt(sd[m] ** 2 + d**2), past)
    forms["A constant drift"][now] = np.sqrt(sd[now] ** 2 + dA**2)
    dB = []
    for k in range(3):
        pk = past & (third == k)
        d = match(lambda d, m, k=k: np.sqrt(sd[m] ** 2 + d**2), pk)
        dB.append(d)
        forms["B1 drift per third"][now & (third == k)] = np.sqrt(sd[now & (third == k)] ** 2 + d**2)
    d2 = match(lambda d, m: np.sqrt(sd[m] ** 2 + (d * lf[m] / 17.0) ** 2), past)
    forms["B2 drift ~ games left"][now] = np.sqrt(sd[now] ** 2 + (d2 * lf[now] / 17.0) ** 2)
    picks.append((T, dA, dB, d2))
for T, dA, dB, d2 in picks:
    if T >= 2016:
        say(f"{T}: drift sd A {dA:.3f}; B1 {dB[0]:.3f}/{dB[1]:.3f}/{dB[2]:.3f} (early/mid/late); B2 {d2:.3f} x games left/17")
test = season >= 2016
earl = (season >= 2012) & (season < 2016)
blk = season * 100 + week


def loss(width):
    return range_score(y, mean - K.Z80 * width, mean, mean + K.Z80 * width)


L = {k: loss(w) for k, w in forms.items()}
cov = {k: (np.abs(y - mean) <= K.Z80 * w) for k, w in forms.items()}
say(f"\nrows: test {int(test.sum())} (2016-2024), earlier-seasons check {int(earl.sum())} (2012-2015, fits from 2007)")
say("\n== 80% coverage of the rest-of-season range, test seasons, by thirds of games left")
say(f"  {'form':24s} " + "  ".join(f"{n:>16s}" for n in names) + "  all")
for k in forms:
    cells = [f"{100 * cov[k][test & (third == t)].mean():15.1f}%" for t in range(3)]
    say(f"  {k:24s} " + "  ".join(cells) + f"  {100 * cov[k][test].mean():.1f}%")
say("  rows per third: " + ", ".join(f"{int((test & (third == t)).sum())}" for t in range(3)))


def cmp(new, base, label, m=test):
    d = L[new][m] - L[base][m]
    mm, lo, hi = interval(d, blk[m])
    b = L[base][m].mean()
    ms, los, his = interval(d, season[m])
    say(f"  {label}: range score {-100 * mm / b:+.2f}% (weeks {-100 * hi / b:+.2f} to {-100 * lo / b:+.2f}; seasons {-100 * his / b:+.2f} to {-100 * los / b:+.2f})")
    return -100 * mm / b


say("\n== range score, test seasons (positive = the new form's range is better)")
for new in ("A constant drift", "B1 drift per third", "B2 drift ~ games left"):
    cmp(new, "shipped", f"{new} over shipped")
for new in ("B1 drift per third", "B2 drift ~ games left"):
    cmp(new, "A constant drift", f"{new} over A (THE I571 PASS TEST)")
say("\n== earlier seasons 2012-2015")
for new, base in (("B1 drift per third", "A constant drift"), ("B2 drift ~ games left", "A constant drift")):
    cmp(new, base, f"{new} over A", earl)
say("\n== by season: range score gain of B1 / B2 over A (%), coverage of A / B1 / B2")
for T in range(2016, 2025):
    m = season == T
    bs = []
    for new in ("B1 drift per third", "B2 drift ~ games left"):
        bs.append(100 * (1 - L[new][m].sum() / L["A constant drift"][m].sum()))
    rows_out += [{"test": "B1 over A", "season": T, "value": bs[0]}, {"test": "B2 over A", "season": T, "value": bs[1]}]
    say(f"  {T}: B1 {bs[0]:+.2f}, B2 {bs[1]:+.2f}; coverage {100 * cov['A constant drift'][m].mean():.1f} / {100 * cov['B1 drift per third'][m].mean():.1f} / {100 * cov['B2 drift ~ games left'][m].mean():.1f}")
pl.DataFrame(rows_out).write_csv(HERE / "b2_i571_seasons.csv")
(HERE / "b2_i571.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
