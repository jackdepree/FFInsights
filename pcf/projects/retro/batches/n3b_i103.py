"""N3b, I103: trees for opportunity-quality's other horizons and the yards variant.

Walked on the expert's saved features (nothing rebuilt), refit each season, as its ladder was.
The horizon trees keep the lasso rung's ranges (the latest 20%'s misses by position and size), so
only the mean's method changes; `eff_rec_yards` uses the two-part model with method "trees".
Test seasons 2016-2024; 2014-2015 as the earlier-seasons check.

Run from pcf/: python projects/retro/batches/n3b_i103.py > projects/retro/batches/n3b_i103.txt
"""

from pcf.core.seal import seal

seal()

import polars as pl
from n3b_common import HERE, boot_gain, fmt

from pcf.baselines.common import fit_offsets
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.opportunity_quality import downstream as D
from pcf.experts.opportunity_quality import features as F
from pcf.experts.opportunity_quality import horizons as H
from pcf.experts.opportunity_quality import model as M
from pcf.experts.opportunity_quality.common import known_games
from pcf.validation import backtest
from pcf.validation.scores import row_losses

c = pl.col
LAST = 2024
KEYS = D.KEYS
before = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST
gw = Gateway(TableSource(seasons=list(range(2012, LAST + 1))))


def trees_of(cls):
    def fit(self, train):
        x = train.select(self.columns).to_numpy().astype(float)
        y = train["y"].to_numpy().astype(float)
        w = train["weight"].to_numpy().astype(float)
        cut = int(len(y) * 0.8)
        early = M._fit_amount(x[:cut], y[:cut], w[:cut], "trees")
        late = self._sized(train[cut:], M._predict_amount(early, x[cut:]))
        resid = late.with_columns(resid=pl.Series(y[cut:]) - c("mean"), weight=pl.Series(w[cut:]))
        return {"amount": M._fit_amount(x, y, w, "trees"), "offsets": fit_offsets(resid, H.BY)}

    return type(cls.__name__ + "Trees", (cls,), {"fit": fit, "__module__": __name__})


def walk(expert, feats, outs, seasons):
    every = backtest.steps(gw.calendar, expert.cadence, range(2013, LAST + 1), expert.run)
    test = [s.index for s in every if s.season in set(seasons)]
    pred = backtest.walk(expert, feats, outs, every, test, "season", backtest.HALF_LIFE)
    season = {s.index: s.season for s in every}
    pred = pred.join(outs.select(*KEYS, "y"), on=KEYS, how="inner")
    return row_losses(pred, expert.kind).with_columns(season=c("step").replace_strict(season))


def saved(v, what):
    path = D.saved_dir(v) / f"{what}.parquet"
    return pl.scan_parquet(path).filter(before).collect()


rows = []
view = gw.view(END_OF_TIME, "in_season", F.INPUTS)
rec = known_games(view.table("player_game"), "ppr").select(*KEYS, y="xrec", known_at="known_at")
jobs = [
    ("eff_h3", H.HORIZONS["eff_h3"](), trees_of(H.HORIZONS["eff_h3"])(), saved("eff_h3", "features"), saved("eff_h3", "targets")),
    ("eff_rest", H.HORIZONS["eff_rest"](), trees_of(H.HORIZONS["eff_rest"])(), saved("eff_rest", "features"), saved("eff_rest", "targets")),
    ("eff_rec_yards", M.EffRecYards(), D.two_part("rec_trees", F.YARDS, "trees", "xrec"), saved("eff", "features"), rec),
]
for name, lasso, trees, feats, outs in jobs:
    for window, seasons in (("2016-2024", range(2016, LAST + 1)), ("earlier 2014-2015", (2014, 2015))):
        a = walk(lasso, feats, outs, seasons).select(*KEYS, "season", "step", "y", lm="mean", ll="loss", l10="q10", l90="q90")
        b = walk(trees, feats, outs, seasons).select(*KEYS, tm="mean", tl="loss", t10="q10", t90="q90")
        j = a.join(b, on=KEYS, how="inner")
        y = j["y"].to_numpy()
        step = j["step"].to_numpy()
        rs = boot_gain(j["tl"].to_numpy(), j["ll"].to_numpy(), step)
        se = boot_gain((y - j["tm"].to_numpy()) ** 2, (y - j["lm"].to_numpy()) ** 2, step)
        cov = lambda p: float(((y >= j[p + "10"].to_numpy()) & (y <= j[p + "90"].to_numpy())).mean())
        print(f"{name} [{window}] rows {j.height:,}: trees over lasso, range score {fmt(rs)}; squared error {fmt(se)}; 80% range covers lasso {cov('l'):.3f}, trees {cov('t'):.3f}", flush=True)
        for s in seasons:
            m = j.filter(c("season") == s)
            g = 100 * (1 - m["tl"].sum() / m["ll"].sum())
            rows.append({"variant": name, "season": s, "rows": m.height, "range_score_gain_pct": g})
        print("   by season: " + ", ".join(f"{r['season']}:{r['range_score_gain_pct']:+.2f}" for r in rows[-len(list(seasons)):]), flush=True)
pl.DataFrame(rows).write_csv(HERE / "n3b_i103_seasons.csv")
