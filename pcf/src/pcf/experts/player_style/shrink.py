"""The shrunk rate (rung 2; decision 0093, call 2) and the table rows.

For one cell (a measure in a position group) and a row's season S, from seasons up to S only:
- **noise** sigma2 from the split halves (odd against even weeks: var(r1 - r2) = sigma2 (1/n1 + 1/n2));
- **spread** tau2 = the players' variance of season-centred rates minus sigma2 times the mean 1/n;
- **k** = sigma2 / tau2: the sample worth as much as the prior.

A player's estimate is the weighted mean of his centred rates over his last three seasons (weight
`decay`**age times that season's chances; `decay` 0 is one season), moved to S's scale and shrunk
toward the **position-and-role mean** (the group's season mean when his role has fewer than 8
players): shrunk = (n_eff x + k m) / (n_eff + k), with n_eff = 1 / sum(a_t^2 / n_t) the weighted
mean's effective sample. The 80% interval is shrunk +/- 1.2816 sqrt(sigma2 / (n_eff + k)).
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.player_style import cells as C
from pcf.experts.player_style.measures import CELLS, MEASURES

c = pl.col
Z80 = 1.2815515655446004
LAGS = 3
ROLE_MIN = 8
FLOOR_SCALE = 0.5  # the table keeps seasons with half the cell's floor of chances


def noise(a: pl.DataFrame, h: pl.DataFrame, m: str, upto: int) -> tuple[float, float]:
    """sigma2 (per unit of chances) and tau2 for one cell from seasons up to `upto`."""
    num, den = MEASURES[m][0], MEASURES[m][1]
    a = a.filter(c("season") <= upto)
    if a.height < 30:
        return float("nan"), float("nan")
    hh = h.join(a.select("gsis_id", "season"), on=["gsis_id", "season"]).filter(c(den) > 0).select(
        "gsis_id", "season", "half", n=c(den), r=c(num) / c(den))  # fmt: skip
    w = hh.filter(c("half") == 0).join(hh.filter(c("half") == 1), on=["gsis_id", "season"], suffix="_b")
    sigma2 = float("nan")
    if w.height >= 30:
        d = (w["r"] - w["r_b"]).to_numpy()
        inv = (1 / w["n"] + 1 / w["n_b"]).to_numpy()
        sigma2 = float(np.sum(d**2) / np.sum(inv))
    rc = a.with_columns(c("rate") - c("rate").mean().over("season"))["rate"].to_numpy()
    tau2 = float(np.var(rc) - sigma2 * np.mean(1 / a["den"].to_numpy())) if np.isfinite(sigma2) else float("nan")
    return sigma2, tau2


def cell_table(s: pl.DataFrame, h: pl.DataFrame, m: str, grp: str, decay: float, seasons: range) -> pl.DataFrame:
    """One cell's table rows for each season in `seasons` (every row built from seasons up to its own)."""
    a_all = C.cell_rows(s, m, grp, FLOOR_SCALE)
    a_full = C.cell_rows(s, m, grp, 1.0)
    mug = a_full.group_by("season").agg(mu=c("rate").mean())
    mur = a_full.group_by("season", "role").agg(mu_r=c("rate").mean(), n_r=pl.len())
    out = []
    for S in seasons:
        cur = a_all.filter(c("season") == S)
        if cur.is_empty():
            continue
        sig2, tau2 = noise(a_full, h, m, S)
        if not (np.isfinite(sig2) and np.isfinite(tau2)):
            continue
        k = sig2 / tau2 if tau2 > 1e-12 else 1e9
        mu_s = mug.filter(c("season") == S)["mu"][0]
        cur = cur.join(mur.filter(c("season") == S).drop("season"), on="role", how="left").with_columns(
            m_role=pl.when(c("n_r") >= ROLE_MIN).then(c("mu_r")).otherwise(mu_s))  # fmt: skip
        wide = cur.select("gsis_id", "season", "team", "role", "rate", "den", "m_role")
        den, xc = [cur["den"].to_numpy()], []
        wgt = [np.ones(cur.height)]
        xc.append(cur["rate"].to_numpy() - mu_s)
        for lag in range(1, LAGS):
            pr = a_all.filter(c("season") == S - lag).join(mug.filter(c("season") == S - lag).drop("season"), how="cross")
            j = cur.select("gsis_id").join(pr.select("gsis_id", d_="den", r_=c("rate") - c("mu")), on="gsis_id", how="left")
            den.append(j["d_"].fill_null(0.0).to_numpy())
            xc.append(j["r_"].fill_null(0.0).to_numpy())
            wgt.append(np.full(cur.height, decay**lag))
        D = np.vstack(den)
        X = np.vstack(xc)
        Wt = np.vstack(wgt) * D
        if decay == 0:
            Wt[1:] = 0
        tot = Wt.sum(0)
        A = Wt / tot
        xbar = (A * X).sum(0)
        n_eff = 1.0 / np.sum(np.where(D > 0, A**2 / np.where(D > 0, D, 1), 0.0), axis=0)
        m_off = wide["m_role"].to_numpy() - mu_s
        shr = (n_eff * xbar + k * m_off) / (n_eff + k) if k < 1e8 else m_off
        sd = np.sqrt(sig2 / (n_eff + k)) if k < 1e8 else np.full(cur.height, 0.0)
        out.append(cur.select("gsis_id", "season", "team", "role", measure=pl.lit(m), group=pl.lit(grp), chances="den", rate="rate").with_columns(
            mu=pl.lit(mu_s), rate_c=c("rate") - mu_s, k=pl.lit(k), n_eff=pl.Series(n_eff), reliability=pl.Series(n_eff / (n_eff + k) if k < 1e8 else np.zeros(cur.height)),
            shrunk_c=pl.Series(shr), shrunk=pl.Series(shr) + mu_s, shrunk_lo=pl.Series(shr - Z80 * sd) + mu_s, shrunk_hi=pl.Series(shr + Z80 * sd) + mu_s,
            role_c=pl.Series(m_off), sigma2=pl.lit(sig2), tau2=pl.lit(tau2)))  # fmt: skip
    return pl.concat(out) if out else pl.DataFrame()


def table(s: pl.DataFrame, h: pl.DataFrame, decay: float, seasons: range) -> pl.DataFrame:
    """Every candidate cell's rows (all cells, portable or not) for `seasons`."""
    return pl.concat([cell_table(s, h, m, g, decay, seasons) for m, g in CELLS if True]).with_columns(decay=pl.lit(decay))
