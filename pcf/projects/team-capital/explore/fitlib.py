"""Walk-forward helpers: fit on earlier signing years only, score the next one."""
import numpy as np, pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer


def make_ridge():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), RidgeCV(alphas=np.logspace(-1, 3, 17)))


def make_gbm(seed=0):
    return GradientBoostingRegressor(n_estimators=150, max_depth=3, learning_rate=0.05, subsample=0.8,
                                     min_samples_leaf=15, random_state=seed)


def walk(df, cols, target, year_col, test_years, kind="ridge", seed=0, min_train=2):
    """returns Series of out-of-sample predictions indexed like df (NaN where not a test row)"""
    pred = pd.Series(np.nan, index=df.index)
    for Y in test_years:
        tr = df[df[year_col] < Y]; te = df[df[year_col] == Y]
        if len(tr) < 100 or len(te) == 0:
            continue
        m = make_ridge() if kind == "ridge" else make_gbm(seed)
        if kind == "gbm":
            med = tr[cols].median()
            m.fit(tr[cols].fillna(med), tr[target]); pred[te.index] = m.predict(te[cols].fillna(med))
        else:
            m.fit(tr[cols], tr[target]); pred[te.index] = m.predict(te[cols])
    return pred


def gain(df, pa, pb, target, year_col, B=1000, seed=0, w=None):
    """percent of squared error removed by b relative to a (positive = b better), pooled and by year,
    90% interval from resampling rows (paired)."""
    ok = pa.notna() & pb.notna()
    y = df.loc[ok, target].values; ea = (y - pa[ok].values) ** 2; eb = (y - pb[ok].values) ** 2
    yrs = df.loc[ok, year_col].values
    pooled = 100 * (ea.sum() - eb.sum()) / ea.sum()
    r = np.random.default_rng(seed); n = len(y); out = []
    for _ in range(B):
        i = r.integers(0, n, n); out.append(100 * (ea[i].sum() - eb[i].sum()) / ea[i].sum())
    by = {int(Y): float(100 * (ea[yrs == Y].sum() - eb[yrs == Y].sum()) / ea[yrs == Y].sum()) for Y in np.unique(yrs)}
    return pooled, float(np.quantile(out, 0.05)), float(np.quantile(out, 0.95)), by, float(np.sqrt(ea.mean())), float(np.sqrt(eb.mean()))


def fmtg(g):
    p, lo, hi, by, ra, rb = g
    return f"{p:+.2f}% (90% {lo:+.2f} to {hi:+.2f}); RMSE {ra:.3f} -> {rb:.3f}; by year " + ", ".join(f"{k}:{v:+.1f}" for k, v in by.items())
