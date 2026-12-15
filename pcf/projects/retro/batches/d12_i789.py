# ruff: noqa: E501, I001
"""D12, I789: unreadable coaches win the close ones (D12_bets.md).

Odds: 8%; +1 point of win rate per sd (80% -2 to +4). Pass rule (written before the run): one-score regular-season
games 2006-2024 (final margin 8 or less, no ties). Card input: each head coach's forecast of readability from
coaching-choices' history (hc keyed, earlier seasons only, deviation from the league's value), home minus away.
Base: home win on the closing spread (logistic, walk-forward by season, held out 2019-2024). New: plus the card
difference. Passes if log loss falls with a 90% interval above 0 (games resampled) and the gain is above the best of
19 copies (card differences shuffled within season). Second outcome: all games' margin (squared error) the same way.
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

from d12_common import COPIES, D, Out, SEED, c, f_gain, gain_ci, logloss, plays_ext, shuffled, walk  # noqa: E402
from pcf.config import get_config  # noqa: E402

out = Out("d12_i789")
out(f"I789 start {time.strftime('%H:%M')}")
run = "2f4aaa9eb54740dbbf18842de6ef5631"
h = pl.scan_parquet(get_config().zone("outputs") / "coaching-choices" / run / "history.parquet").filter((c("key_kind") == "hc") & (c("measure") == "readability") & (c("season") <= 2024)).collect()
h = h.select("season", hc="hc", dev=c("mean") - c("league")).unique(["season", "hc"])
p = plays_ext()
g = (
    p.group_by("game_id", "season").agg(hm=c("home_coach").first(), aw=c("away_coach").first(), hs=c("home_score").max(), as_=c("away_score").max(), sl=c("spread_line").first(), week=c("week").first())
    .filter(c("sl").is_not_null() & c("hs").is_not_null() & c("season").is_between(2006, 2024))
    .with_columns(hm=c("hm").map_elements(D.person, return_dtype=pl.String), aw=c("aw").map_elements(D.person, return_dtype=pl.String))
    .join(h.rename({"hc": "hm", "dev": "dh"}), on=["season", "hm"], how="left").join(h.rename({"hc": "aw", "dev": "da"}), on=["season", "aw"], how="left")
    .with_columns(dh=c("dh").fill_null(0.0), da=c("da").fill_null(0.0), margin=(c("hs") - c("as_")).cast(pl.Float64))
    .with_columns(card=c("dh") - c("da"), win=(c("margin") > 0).cast(pl.Float64))
    .sort("game_id")
)
sd = float(g["card"].std())
out(f"games {g.height}; one-score non-tie games {g.filter((c('margin').abs() <= 8) & (c('margin') != 0)).height}; card difference sd {1000 * sd:.2f} thousandths")
one = g.filter((c("margin").abs() <= 8) & (c("margin") != 0)).with_columns(sl_=c("sl"))
tests = range(2019, 2025)


def wl(d: pl.DataFrame, cols: list[str]) -> np.ndarray:
    season = d["season"].to_numpy()
    X, y = d.select(cols).to_numpy().astype(float), d["win"].to_numpy()
    out_ = np.full(d.height, np.nan)
    for t in tests:
        tr, te = season < t, season == t
        m = LogisticRegression(C=1e6, max_iter=500).fit(X[tr], y[tr])
        out_[te] = m.predict_proba(X[te])[:, 1]
    return out_


def ll_test(d: pl.DataFrame, label: str, copies: bool = True, plant: np.ndarray | None = None) -> dict:
    d = d.sort("game_id")
    if plant is not None:
        d = d.with_columns(win=pl.Series(plant))
    pb, pn = wl(d, ["sl_"]), wl(d, ["sl_", "card"])
    ok = np.isfinite(pb)
    y = d["win"].to_numpy()[ok]
    sb, sn = logloss(y, pb[ok]), logloss(y, pn[ok])
    gg = gain_ci(sb, sn, d["game_id"].to_numpy()[ok])
    ps = {int(s): float(100 * (1 - sn[d["season"].to_numpy()[ok] == s].sum() / sb[d["season"].to_numpy()[ok] == s].sum())) for s in tests}
    best = None
    if copies:
        gs = []
        for k in range(COPIES):
            sh = shuffled(d, ["card"], SEED + k)
            q = wl(sh, ["sl_", "card"])
            gs.append(100 * (1 - logloss(y, q[ok]).sum() / sb.sum()))
        best = max(gs)
    out(f"  {label}: {ok.sum()} games, log-loss gain {f_gain(gg)}; best of 19 copies {best if best is None else round(best, 3)}; by season " + " ".join(f"{s % 100}:{v:+.1f}" for s, v in ps.items()))
    return {"gain": gg, "best": best, "ps": ps}


r = ll_test(one, "one-score games")
out.season("I789 one-score log-loss gain", r["ps"])
m = LogisticRegression(C=1e6, max_iter=500).fit(one.filter(c("season") < 2025)[["sl_", "card"]].to_numpy(), one["win"].to_numpy())
out(f"  slope of the win chance on the card difference (all one-score games, logit per sd {m.coef_[0][1] * sd:+.3f}; per sd of readability in win-rate points about {100 * m.coef_[0][1] * sd * 0.25:+.2f})")
# second outcome: all games' margin
gm = g.with_columns(sl_=c("sl"))
from d12_common import score  # noqa: E402
out("second outcome: all games' margin (squared error), fit walk-forward, held out 2019-2024")
r2 = score(out, "margin on spread + card", gm, "margin", ["sl_"], ["card"], tests, "game_id")
# planted-effect check (W37): outcomes drawn with a card effect of 0.3 logit per sd planted, then nothing
rng = np.random.default_rng(SEED + 9)
base = wl(one.sort("game_id"), ["sl_"])
base = np.where(np.isfinite(base), base, 0.5)
z = one.sort("game_id")["card"].to_numpy() / sd
lg = np.log(np.clip(base, 1e-3, 1 - 1e-3) / (1 - np.clip(base, 1e-3, 1 - 1e-3)))
for name, eff in (("planted 0.3 logit per sd", 0.3), ("nothing planted", 0.0)):
    yp = (rng.random(len(z)) < 1 / (1 + np.exp(-(lg + eff * z)))).astype(float)
    ll_test(one, name, plant=yp)
passed = r["gain"][1] > 0 and r["gain"][0] > r["best"]
out(f"\nPASS RULE (log loss falls, 90% interval above 0, above the best copy): {'YES' if passed else 'no'}")
out(f"I789 end {time.strftime('%H:%M')}")
out.save()
