# ruff: noqa: E501, I001
"""N24 g2, I553: a 50/50 blend of the lasso and trees for opportunity-quality's rest-of-season forecast (eff_rest).
Walked as n3b_i103.py did (saved features, refit each season); the blend's ranges are the lasso's offsets around the blend's mean.
Bets: N24_g2_bets.md. Run from pcf/ with PYTHONPATH=src PCF_DATA_DIR=<main checkout data>."""
from n24_g2_common import Out, boot_gain, fmt, c, pl, np, HERE

from pcf.baselines.common import fit_offsets  # noqa: F401
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource  # noqa: F401
from pcf.experts.opportunity_quality import downstream as D
from pcf.experts.opportunity_quality import horizons as H
from pcf.experts.opportunity_quality import model as M
from pcf.validation import backtest
from pcf.validation.scores import row_losses

out = Out("n24_g2_i553")
KEYS = D.KEYS
LAST = 2024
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
    return pred.with_columns(season=c("step").replace_strict(season))


def saved(v, what):
    return pl.scan_parquet(D.saved_dir(v) / f"{what}.parquet").filter(before).collect()


kind = H.HORIZONS["eff_rest"]().kind
lasso, trees = H.HORIZONS["eff_rest"](), trees_of(H.HORIZONS["eff_rest"])()
feats, outs = saved("eff_rest", "features"), saved("eff_rest", "targets")
rows = []
for window, seasons in (("2016-2024", range(2016, LAST + 1)), ("earlier 2014-2015", (2014, 2015))):
    a = walk(lasso, feats, outs, seasons).select(*KEYS, "season", "step", "y", lm="mean", l10="q10", l50="q50", l90="q90")
    b = walk(trees, feats, outs, seasons).select(*KEYS, tm="mean", t10="q10", t50="q50", t90="q90")
    j = a.join(b, on=KEYS, how="inner")
    out(f"\neff_rest [{window}] rows {j.height:,}")

    def scored(mean, lo, mid, hi, y=None):
        d = j.select(*KEYS, "step", "season").with_columns(mean=pl.Series(mean), q10=pl.Series(lo), q50=pl.Series(mid), q90=pl.Series(hi), y=pl.Series(j["y"].to_numpy() if y is None else y))
        return row_losses(d, kind)["loss"].to_numpy()

    lm, tm = j["lm"].to_numpy(), j["tm"].to_numpy()
    off = {q: j[f"l{q}"].to_numpy() - lm for q in (10, 50, 90)}
    bm = 0.5 * (lm + tm)
    L_l = scored(lm, lm + off[10], lm + off[50], lm + off[90])
    L_b = scored(bm, bm + off[10], bm + off[50], bm + off[90])
    L_t = scored(tm, j["t10"].to_numpy(), j["t50"].to_numpy(), j["t90"].to_numpy())
    step, y = j["step"].to_numpy(), j["y"].to_numpy()
    out(f"  range score, blend over lasso: {fmt(boot_gain(L_b, L_l, step))}")
    out(f"  range score, trees over lasso: {fmt(boot_gain(L_t, L_l, step))}")
    out(f"  range score, blend over trees: {fmt(boot_gain(L_b, L_t, step))}")
    out(f"  squared error of the mean, blend over lasso: {fmt(boot_gain((y - bm) ** 2, (y - lm) ** 2, step))}; trees over lasso: {fmt(boot_gain((y - tm) ** 2, (y - lm) ** 2, step))}")
    cov = lambda lo, hi: float(((y >= lo) & (y <= hi)).mean())  # noqa: E731
    out(f"  80% range coverage: lasso {cov(lm + off[10], lm + off[90]):.3f}, blend {cov(bm + off[10], bm + off[90]):.3f}, trees {cov(j['t10'].to_numpy(), j['t90'].to_numpy()):.3f}")
    season = j["season"].to_numpy()
    per = {int(s): 100 * (1 - L_b[season == s].sum() / L_l[season == s].sum()) for s in sorted(set(season.tolist()))}
    out("  by season, blend over lasso: " + ", ".join(f"{s}:{v:+.2f}" for s, v in per.items()))
    rows += [{"test": f"eff_rest blend over lasso {window}", "season": s, "gain": v} for s, v in per.items()]
    if window == "2016-2024":
        # W37: truth moved 0.5 of the way from the lasso's mean to the trees' mean
        rng = np.random.default_rng(20261218)
        for label, yp in (("planted: truth moved halfway toward the trees' mean", y + 0.5 * (tm - lm)), ("nothing planted: truth = lasso mean + shuffled misses", lm + rng.permutation(y - lm))):
            Ll = scored(lm, lm + off[10], lm + off[50], lm + off[90], yp)
            Lb = scored(bm, bm + off[10], bm + off[50], bm + off[90], yp)
            out(f"  W37 {label}: blend over lasso {fmt(boot_gain(Lb, Ll, step))}")
pl.DataFrame(rows).write_csv(HERE / "n24_g2_i553_seasons.csv")
out.save()
