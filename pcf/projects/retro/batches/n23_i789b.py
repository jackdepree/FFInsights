# ruff: noqa: E501, I001
"""N23, I789b: a head coach's readability beside the closing spread, one-score games. N23_bets.md.

A score test: the base forecast (spread only, fit on earlier seasons) is fixed, and the card difference is set beside
what the base missed. Nothing is fit for the card. Positive = the less readable coach beats the spread.

Run from pcf/:  python projects/retro/batches/n23_i789b.py power|score
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

from d12_common import D, Out, c, get_config, plays_ext  # noqa: E402

SIMS, SEED, COPIES, DRAWS = 500, 20261227, 19, 4000
FIRST, LAST = 2006, 2024
mode = sys.argv[1]
out = Out(f"n23_i789b_{mode}")
rng = np.random.default_rng(SEED)

h = (
    pl.scan_parquet(
        get_config().zone("outputs")
        / "coaching-choices"
        / "2f4aaa9eb54740dbbf18842de6ef5631"
        / "history.parquet"
    )
    .filter((c("key_kind") == "hc") & (c("measure") == "readability") & (c("season") <= LAST))
    .collect()
)
h = (
    h.select("season", hc="hc", dev=c("mean") - c("league"))
    .unique(["season", "hc"], keep="first", maintain_order=True)
    .sort("season", "hc")
)
g = (
    plays_ext()
    .group_by("game_id", "season")
    .agg(
        hm=c("home_coach").first(),
        aw=c("away_coach").first(),
        hs=c("home_score").max(),
        as_=c("away_score").max(),
        sl=c("spread_line").first(),
    )
    .filter(c("sl").is_not_null() & c("hs").is_not_null() & (c("season") <= LAST))
    .with_columns(
        hm=c("hm").map_elements(D.person, return_dtype=pl.String),
        aw=c("aw").map_elements(D.person, return_dtype=pl.String),
        margin=(c("hs") - c("as_")).cast(pl.Float64),
    )
    .sort("game_id")
)
season, sl, margin = (
    g["season"].to_numpy(),
    g["sl"].to_numpy().astype(float),
    g["margin"].to_numpy(),
)
win = (margin > 0).astype(float)
one = (np.abs(margin) <= 8) & (margin != 0)
test = (season >= FIRST) & (season <= LAST)


def card(values: pl.DataFrame) -> np.ndarray:
    j = g.join(
        values.rename({"hc": "hm", "dev": "dh"}),
        on=["season", "hm"],
        how="left",
        maintain_order="left",
    ).join(
        values.rename({"hc": "aw", "dev": "da"}),
        on=["season", "aw"],
        how="left",
        maintain_order="left",
    )
    return (j["dh"].fill_null(0.0) - j["da"].fill_null(0.0)).to_numpy()


real = card(h)
sd = real[test].std()
z = real / sd


def copy_card() -> np.ndarray:
    """Coach values moved to other coaches of the same season."""
    dev = h["dev"].to_numpy().copy()
    s = h["season"].to_numpy()
    for k in np.unique(s):
        i = np.where(s == k)[0]
        dev[i] = dev[rng.permutation(i)]
    return card(h.with_columns(dev=pl.Series(dev))) / sd


copies = [copy_card() for _ in range(COPIES)]


def base_win(y: np.ndarray) -> np.ndarray:
    p = np.full(len(y), np.nan)
    for t in range(FIRST, LAST + 1):
        tr, te = (season < t) & one, season == t
        m = LogisticRegression(C=1e6, max_iter=500).fit(sl[tr, None], y[tr])
        p[te] = m.predict_proba(sl[te, None])[:, 1]
    return p


def base_margin(y: np.ndarray) -> np.ndarray:
    f = np.full(len(y), np.nan)
    for t in range(FIRST, LAST + 1):
        tr, te = season < t, season == t
        X = np.column_stack([np.ones(len(y)), sl])
        f[te] = X[te] @ np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    return f


def slope(
    x: np.ndarray, miss: np.ndarray, info: np.ndarray, m: np.ndarray, draws: int
) -> tuple[float, float, float]:
    """One step from zero: sum(x * miss) / sum(x^2 * info), 90% interval resampling games."""
    a, b = (x * miss)[m], (x * x * info)[m]
    i = rng.integers(0, len(a), (draws, len(a)))
    bs = a[i].sum(1) / b[i].sum(1)
    return float(a.sum() / b.sum()), float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))


def judge(y: np.ndarray, p: np.ndarray, m: np.ndarray, logit: bool, draws: int = DRAWS) -> dict:
    miss = y - p
    info = p * (1 - p) if logit else np.ones(len(y))
    s = slope(z, miss, info, m, draws)
    best = max((x * miss)[m].sum() / (x * x * info)[m].sum() for x in copies)
    return {"s": s, "best": float(best), "pass": s[1] > 0 and s[0] > best}


def show(r: dict, unit: str) -> str:
    s = r["s"]
    return f"{s[0]:+.3f} {unit} per sd (90% {s[1]:+.3f} to {s[2]:+.3f}); best of {COPIES} copies {r['best']:+.3f}"


om = one & test
out(
    f"games {test.sum()}; one-score non-tie {om.sum()}; card difference sd {1000 * sd:.2f} thousandths; higher = harder to read"
)
pw, pm = base_win(win), base_margin(margin)
if mode == "power":
    # outcomes drawn from the base forecast plus the planted effect, so no real link to the card survives
    lg = np.log(pw / (1 - pw))
    resid = (margin - pm)[test]
    for eff_w, eff_m in ((0.0, 0.0), (0.1, 0.8)):
        hw = hm = 0
        got = []
        for _ in range(SIMS):
            yw = win.copy()
            yw[test] = (
                rng.random(test.sum()) < 1 / (1 + np.exp(-(lg[test] + eff_w * z[test])))
            ).astype(float)
            r = judge(yw, pw, om, True, 1000)
            hw += r["pass"]
            got.append(r["s"][0])
            ym = margin.copy()
            ym[test] = pm[test] + eff_m * z[test] + resid[rng.permutation(len(resid))]
            hm += judge(ym, pm, test, False, 1000)["pass"]
        out(
            f"  planted {eff_w} logit on one-score wins (found {np.mean(got):+.3f}) and {eff_m} points on margin: win test passes {100 * hw / SIMS:.0f}%, margin test {100 * hm / SIMS:.0f}% of {SIMS} draws"
        )
else:
    for label, m in (
        ("all 2006-2024", test),
        ("2006-2018 (not read before)", test & (season <= 2018)),
        ("2019-2024 (read in D12)", test & (season >= 2019)),
    ):
        rw, rm = judge(win, pw, one & m, True), judge(margin, pm, m, False)
        out(
            f"{label}:\n  one-score wins ({(one & m).sum()}): {show(rw, 'logit')}  pass: {rw['pass']}\n  all games' margin ({m.sum()}): {show(rm, 'points')}  pass: {rm['pass']}"
        )
    miss, info = win - pw, pw * (1 - pw)
    per = {
        int(s): (z * miss)[om & (season == s)].sum() / (z * z * info)[om & (season == s)].sum()
        for s in range(FIRST, LAST + 1)
    }
    out(
        "  one-score slope by season: "
        + " ".join(f"{s % 100:02d}:{v:+.2f}" for s, v in per.items())
    )
    # does it pay: the card fit on earlier seasons only, log loss against the spread alone, 2011-2024
    X = np.column_stack([sl, z])
    pn = np.full(len(win), np.nan)
    for t in range(2011, LAST + 1):
        tr, te = (season >= FIRST) & (season < t) & one, season == t
        pn[te] = (
            LogisticRegression(C=1e6, max_iter=500).fit(X[tr], win[tr]).predict_proba(X[te])[:, 1]
        )
    m = one & (season >= 2011) & test
    ll = lambda p: -(win * np.log(p) + (1 - win) * np.log(1 - p))  # noqa: E731
    a, b = ll(pn)[m], ll(pw)[m]
    i = rng.integers(0, len(a), (DRAWS, len(a)))
    gs = 100 * (1 - a[i].sum(1) / b[i].sum(1))
    out(
        f"pays? walk-forward log loss on one-score games 2011-2024 ({m.sum()}): gain {100 * (1 - a.sum() / b.sum()):+.3f}% (90% {np.quantile(gs, 0.05):+.3f} to {np.quantile(gs, 0.95):+.3f})"
    )
out.save()
