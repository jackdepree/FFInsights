"""The next-season ladder (the brief's rungs 1-7; decision 0056, calls 5-12).

For one kind of share and one position, `walk` refits every spec on rows whose target season is
before T and forecasts the rows whose target is T, for each T. The specs are the plain baseline
and every set of add-ons on it (years, age, mileage, stars), so the climb can be read from one
walk: an add-on is kept only where it beats the rung it sits on clearly (a 90% interval from
resampling players clear of 0), and the next add-on is tried on what was kept.

- **Usage share:** weighted least squares (a small ridge on standardized inputs) on `y`, next
  season's share less this season's mean, with departures as 0.
- **Trees (rung 5):** gradient-boosted trees on the shipped rung's inputs, once, as the check.
- **Still playing (rung 6):** the life table (position by years in the league), then logistics on
  the plain inputs with career stage and mileage, climbed the same way on log loss.
- **The shuffled-stage null:** the shipped rung refit with years and age shuffled within the
  season, 19 copies; the real forecast must beat every copy.
- **Ranges (rung 7):** a spike at 0 of one minus the still-playing chance, and if he plays, the
  share around `mean / p` from earlier seasons' residuals (`ranges`).
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression

from pcf.experts.aging import common as K
from pcf.experts.aging import frame as F

c = pl.col


def name(spec: Sequence[str]) -> str:
    return "+".join(spec)


def addons_for(kind: str, pos: str) -> tuple[str, ...]:
    a = ["years", "age"]
    if pos in K.SKILL:
        a.append("mileage")
    if pos in K.STAR_POS:
        a.append("stars")
    return tuple(a)


def all_specs(kind: str, pos: str) -> list[tuple[str, ...]]:
    adds = addons_for(kind, pos)
    out = []
    for r in range(len(adds) + 1):
        for combo in itertools.combinations(adds, r):
            out.append(("plain", *combo))
    return out


def logit_specs(pos: str) -> list[tuple[str, ...]]:
    adds = ["years", "age"] + (["mileage"] if pos in K.SKILL else [])
    out = []
    for r in range(len(adds) + 1):
        for combo in itertools.combinations(adds, r):
            out.append(("plain", *combo))
    return out


def first_T(kind: str) -> int:
    return 2005 if kind == "touch" else K.FIRST_SNAP + 2


class Inputs:
    """The season table, the game table and each kind's base rows, read once."""

    def __init__(self) -> None:
        from pcf.experts.aging import data as D

        self.seasons = D.seasons()
        self.games = D.games()
        self.base = {k: F.base_rows(self.seasons, k) for k in K.KINDS}
        self._k: dict[tuple[str, str, int], float] = {}

    def k(self, kind: str, pos: str, T: int) -> float:
        key = (kind, pos, T)
        if key not in self._k:
            # k from seasons before T (the origin season T-1 included: it is known at the forecast)
            self._k[key] = F.k_fit(self.games, self.seasons, kind, pos, T)
        return self._k[key]


def _life(tr: pl.DataFrame, te: pl.DataFrame) -> np.ndarray:
    """The life table: the share of players at his years in the league (15+ pooled) who were on a
    roster the next season, shrunk toward the position's share by 2 rows."""
    b = c("yrs").clip(0, 15)
    base = 1 - tr["gone"].cast(pl.Float64).mean()
    t = tr.group_by(yb=b).agg(n=pl.len(), s=(~c("gone")).cast(pl.Float64).sum())
    t = t.with_columns(p=(c("s") + 2 * base) / (c("n") + 2))
    j = te.with_columns(yb=b).join(t.select("yb", "p"), on="yb", how="left")
    return j["p"].fill_null(base).to_numpy()


def _shuffle_stage(df: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Years and age moved together to another row of the same season (the shuffled-stage null)."""
    rng = np.random.default_rng(seed)
    s = df["season"].to_numpy()
    order = np.arange(df.height)
    for v in np.unique(s):
        idx = np.flatnonzero(s == v)
        order[idx] = idx[rng.permutation(len(idx))]
    moved = df.select("yrs", "age")[order]
    return df.with_columns(yrs=moved["yrs"], age=moved["age"])


def walk(
    inp: Inputs,
    kind: str,
    pos: str,
    specs: Sequence[tuple[str, ...]],
    lspecs: Sequence[tuple[str, ...]] = (),
    trees: tuple[str, ...] | None = None,
    nulls: int = 0,
    null_spec: tuple[str, ...] | None = None,
    null_lspec: tuple[str, ...] | None = None,
    Ts: Sequence[int] | None = None,
    rows: pl.DataFrame | None = None,
    seed: int = 0,
) -> pl.DataFrame:
    """Forecasts for every row whose target season is in `Ts` (default: the first walkable season
    to 2025), from fits on rows with earlier targets only. Columns `f:<spec>` (centred share),
    `p:<lspec>` and `p:life` (the still-playing chance), `f:trees`, `f:null<i>`, `p:null<i>`."""
    R = (inp.base[kind] if rows is None else rows).filter(c("pos") == pos)
    Ts = list(Ts or range(first_T(kind), K.LAST + 2))
    out = []
    for T in Ts:
        k = inp.k(kind, pos, T)
        if not np.isfinite(k):
            continue
        P = F.pulled(R, {pos: k})
        tr = P.filter((c("T") < T) & c("y").is_not_null())
        te = P.filter(c("T") == T)
        if tr.height < 100 or te.height == 0:
            continue
        cols: dict[str, np.ndarray] = {"k": np.full(te.height, k)}
        y, w = tr["y"].to_numpy(), tr["w"].to_numpy()
        stay = (~tr["gone"]).to_numpy().astype(int)
        for spec in specs:
            A, B = F.design(tr, spec), F.design(te, spec)
            sc = F.Scaler(A)
            cols[f"f:{name(spec)}"] = F.apply(F.wls(sc(A), y, w), sc(B))
        for spec in lspecs:
            A, B = F.design(tr, spec), F.design(te, spec)
            sc = F.Scaler(A)
            m = LogisticRegression(C=1.0, max_iter=2000).fit(sc(A), stay)
            cols[f"p:{name(spec)}"] = m.predict_proba(sc(B))[:, 1]
        if lspecs:
            cols["p:life"] = _life(tr, te)
        if trees is not None:
            A, B = F.design(tr, trees), F.design(te, trees)
            gb = HistGradientBoostingRegressor(
                max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40,
                random_state=seed,
            ).fit(A, y, sample_weight=w)  # fmt: skip
            cols["f:trees"] = gb.predict(B)
        for i in range(nulls):
            Ps = _shuffle_stage(P, seed + 7919 * (i + 1) + T)
            trs = Ps.filter((c("T") < T) & c("y").is_not_null())
            tes = Ps.filter(c("T") == T)
            if null_spec is not None:
                A, B = F.design(trs, null_spec), F.design(tes, null_spec)
                sc = F.Scaler(A)
                cols[f"f:null{i}"] = F.apply(F.wls(sc(A), y, w), sc(B))
            if null_lspec is not None:
                A, B = F.design(trs, null_lspec), F.design(tes, null_lspec)
                sc = F.Scaler(A)
                m = LogisticRegression(C=1.0, max_iter=2000).fit(sc(A), stay)
                cols[f"p:null{i}"] = m.predict_proba(sc(B))[:, 1]
        out.append(te.with_columns(**{k_: pl.Series(v) for k_, v in cols.items()}))
    return pl.concat(out, how="diagonal_relaxed")


# ---------------------------------------------------------------- scores
def scored(f: pl.DataFrame, Ts: Sequence[int] = K.TEST) -> pl.DataFrame:
    return f.filter(c("T").is_in(list(Ts)) & c("y").is_not_null())


def sq_err(f: pl.DataFrame, col: str) -> np.ndarray:
    return (f["w"] * (f["y"] - f[col]) ** 2).to_numpy()


def log_loss(f: pl.DataFrame, col: str) -> np.ndarray:
    p = f[col].clip(1e-4, 1 - 1e-4).to_numpy()
    s = (~f["gone"]).to_numpy().astype(float)
    return -(s * np.log(p) + (1 - s) * np.log(1 - p))


def gain(f: pl.DataFrame, new: str, old: str, logit: bool = False, seed: int = 0):
    e = log_loss if logit else sq_err
    return K.cluster_gain(e(f, old), e(f, new), f["gsis_id"].to_numpy(), seed=seed)


def per_season(f: pl.DataFrame, new: str, old: str, logit: bool = False) -> dict[int, float]:
    e = log_loss if logit else sq_err
    out = {}
    for T in sorted(f["T"].unique().to_list()):
        x = f.filter(c("T") == T)
        a, b = e(x, new).sum(), e(x, old).sum()
        out[int(T)] = float(1 - a / b) if b > 0 else float("nan")
    return out


def climb(f: pl.DataFrame, kind: str, pos: str, logit: bool = False) -> tuple[tuple, list]:
    """The climb on the scored rows: (the shipped spec, the steps), each step (add-on, the rung it
    sat on, the gain, kept)."""
    champ: tuple[str, ...] = ("plain",)
    adds = (["years", "age"] + (["mileage"] if pos in K.SKILL else [])) if logit else addons_for(
        kind, pos
    )
    pre = "p:" if logit else "f:"
    steps = []
    for a in adds:
        cand = tuple(x for x in ("plain", "years", "age", "mileage", "stars") if x in (*champ, a))
        g = gain(f, pre + name(cand), pre + name(champ), logit)
        kept = K.clear(g)
        steps.append((a, name(champ), g, kept))
        if kept:
            champ = cand
    return champ, steps


def calibration(f: pl.DataFrame, col: str) -> pl.DataFrame:
    """The still-playing chance by tenths: mean chance against the share still playing."""
    x = f.with_columns(p=c(col), s=(~c("gone")).cast(pl.Float64))
    x = x.with_columns(b=(c("p") * 10).floor().clip(0, 9))
    return x.group_by("b").agg(n=pl.len(), p=c("p").mean(), s=c("s").mean()).sort("b")


# ---------------------------------------------------------------- ranges (rung 7)
LEVELS = (0.1, 0.5, 0.9)
BINS = 5


def _cond_q(inm: np.ndarray, lev: np.ndarray, pool_inm: np.ndarray, pool_r: np.ndarray):
    """The share if he plays at level `lev`: inm plus the residual quantile within his bin of the
    pool's conditional means, clipped to [0, 1]."""
    edges = np.quantile(pool_inm, np.linspace(0, 1, BINS + 1)[1:-1]) if len(pool_inm) else []
    bi = np.searchsorted(edges, inm)
    pb = np.searchsorted(edges, pool_inm)
    out = np.empty(len(inm))
    for b in range(BINS):
        m = bi == b
        if not m.any():
            continue
        r = np.sort(pool_r[pb == b]) if (pb == b).sum() >= 20 else np.sort(pool_r)
        idx = np.clip((lev[m] * (len(r) - 1)).round().astype(int), 0, len(r) - 1)
        out[m] = r[idx]
    return np.clip(inm + out, 0.0, 1.0)


def _cover(inm, p, y, pool_inm, pool_r, lam):
    lo_l = (0.1 - (1 - p)) / p
    hi_l = (0.9 - (1 - p)) / p
    q10 = np.where(lo_l <= 0, 0.0, _cond_q(inm, np.clip(lo_l, 0, 1), pool_inm, pool_r * lam))
    q90 = np.where(hi_l <= 0, 0.0, _cond_q(inm, np.clip(hi_l, 0, 1), pool_inm, pool_r * lam))
    return ((y >= q10 - 1e-12) & (y <= q90 + 1e-12)).mean()


def ranges(f: pl.DataFrame, fcol: str, pcol: str, min_pool: int = 50) -> pl.DataFrame:
    """The spike form: `p_nonzero` = the still-playing chance; `if_nonzero_mean` = the forecast
    share over it (so `mean` is the ladder's forecast, clipped to [0, 1]); the if-playing range
    from survivors' residuals in earlier target seasons, scaled by `range_scale`: the factor that
    gives 80% coverage on those earlier seasons' rows (a conformal scale, decision 0056, call 11);
    `q10`-`q90` the mixture's quantiles."""
    f = f.with_columns(
        p_nonzero=c(pcol).clip(1e-3, 1.0),
        _m=(c("mu") + c(fcol)).clip(0.0, 1.0),
    ).with_columns(if_nonzero_mean=(c("_m") / c("p_nonzero")).clip(0.0, 1.0))
    f = f.with_columns(mean=c("p_nonzero") * c("if_nonzero_mean"))
    out = []
    for T in sorted(f["T"].unique().to_list()):
        te = f.filter(c("T") == T)
        early = f.filter((c("T") < T) & c("gone").is_not_null())
        pool = early.filter(~c("gone"))
        if pool.height < min_pool:
            continue
        pi = pool["if_nonzero_mean"].to_numpy()
        pr = (pool["yraw"] - pool["if_nonzero_mean"]).to_numpy()
        ei, ep, ey = (early[x].to_numpy() for x in ("if_nonzero_mean", "p_nonzero", "yraw"))
        lam = 1.0
        for cand in np.arange(1.5, 0.09, -0.05):
            lam = float(cand)
            if _cover(ei, ep, ey, pi, pr, lam) <= 0.80:
                break
        inm = te["if_nonzero_mean"].to_numpy()
        p = te["p_nonzero"].to_numpy()
        cols = {"range_scale": np.full(te.height, lam)}
        for lv in LEVELS:
            cols[f"if_nonzero_q{int(lv * 100)}"] = _cond_q(inm, np.full(len(inm), lv), pi, pr * lam)
            lev = (lv - (1 - p)) / p
            q = _cond_q(inm, np.clip(lev, 0, 1), pi, pr * lam)
            cols[f"q{int(lv * 100)}"] = np.where(lev <= 0, 0.0, q)
        out.append(te.with_columns(**{k: pl.Series(v) for k, v in cols.items()}))
    return pl.concat(out, how="diagonal_relaxed")


def range_scores(f: pl.DataFrame) -> dict:
    """Coverage of the 80% range and the range score (the mean pinball loss over q10, q50 and q90,
    in points of share), on rows with a target."""
    x = f.filter(c("yraw").is_not_null() & c("q10").is_not_null())
    y = x["yraw"].to_numpy()
    w = x["w"].to_numpy()
    pin = np.zeros(len(y))
    for lv in LEVELS:
        q = x[f"q{int(lv * 100)}"].to_numpy()
        d = y - q
        pin += np.maximum(lv * d, (lv - 1) * d)
    inside = ((y >= x["q10"].to_numpy() - 1e-12) & (y <= x["q90"].to_numpy() + 1e-12)).astype(float)
    return {
        "rows": len(y),
        "coverage": float(inside.mean()) if len(y) else float("nan"),
        "range_score": float(100 * np.sum(w * pin / 3) / np.sum(w)) if len(y) else float("nan"),
        "_inside": inside,
    }
