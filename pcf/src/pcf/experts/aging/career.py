"""The rest of the career (the brief's rungs 8-10; decision 0056, calls 13-18).

From each origin season s, for every player on a game-day roster that season:
- **Rung 8, the life table:** the chance he is on a roster each later season, chained from the
  position-by-years-in-the-league table fit on transitions up to s; snaps from the mean snap share
  of survivors at each later year in the league.
- **Rung 9, the chained forecast:** the yearly still-playing logistic and usage ridge (the shipped
  linear rungs, refit on rows with targets up to s) run forward a season at a time, each year's
  share if he plays feeding the next as his history, his years and age a year on, his mileage up
  by his own average season. Seasons left = the sum of the chances he is still playing; snaps left
  = the sum of each chance times the snaps he'd get (his share times the league's full-season team
  snaps on his side, the origin season's).
- **Rung 10, simulated careers:** the same models with draws (still playing, then his share from
  earlier seasons' residuals), 200 careers a player, for q10, q50 and q90. A player who leaves
  stays out (returns are not simulated; they are counted in the outcomes).

**Two chains** (call 13): touch share for QB, RB, WR and TE (origins 2005 on, so the long windows
of 2010-2015 can be scored); snap share for every position (origins 2015 on), which also gives
snaps left everywhere.

**Scored through 2024:** a forecast from s counts seasons s+1 to 2024 only, against outcomes cut
the same way. Careers still open in 2024 are scored on what's been seen.
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.experts.aging import common as K
from pcf.experts.aging import frame as F
from pcf.experts.aging import ladder as L

c = pl.col
H = 20  # seasons forecast ahead (outputs); scoring cuts at 2024
DRAWS = 200
SPEC_PARTS = ("plain", "years", "age", "mileage", "stars")


def _spec(n: str) -> tuple[str, ...]:
    return tuple(x for x in SPEC_PARTS if x in n.split("+"))


def outcomes(seasons: pl.DataFrame) -> pl.DataFrame:
    """Per player-season s: seasons after s with a roster week through 2024, and his snaps on his
    side in them (2013 on)."""
    s = seasons.select("gsis_id", "season", "s_num")
    a = s.join(s.rename({"season": "t", "s_num": "sn"}), on="gsis_id")
    a = a.filter(c("t") > c("season"))
    return a.group_by("gsis_id", "season").agg(
        seasons_seen=pl.len(), snaps_seen=c("sn").fill_null(0).sum()
    )


class Fitted:
    """The yearly models at one origin: fit on rows whose target season is s or earlier."""

    def __init__(self, P: pl.DataFrame, s: int, uspec, lspec, pool: pl.DataFrame):
        tr = P.filter((c("T") <= s) & c("y").is_not_null())
        A = F.design(tr, uspec)
        self.us = F.Scaler(A)
        self.ub = F.wls(self.us(A), tr["y"].to_numpy(), tr["w"].to_numpy())
        B = F.design(tr, lspec)
        self.ls = F.Scaler(B)
        self.lm = LogisticRegression(C=1.0, max_iter=2000).fit(
            self.ls(B), (~tr["gone"]).to_numpy().astype(int)
        )
        self.uspec, self.lspec = uspec, lspec
        self.pool_inm = pool["inm"].to_numpy()
        self.pool_r = (pool["yraw"] - pool["inm"]).to_numpy()
        # the life table up to s, and survivors' mean snap share by years
        b = c("yrs").clip(0, 15)
        base = 1 - tr["gone"].cast(pl.Float64).mean()
        lt = tr.group_by(yb=b).agg(n=pl.len(), st=(~c("gone")).cast(pl.Float64).sum())
        self.life = dict(zip(lt["yb"].to_list(), ((lt["st"] + 2 * base) / (lt["n"] + 2)).to_list(), strict=True))
        self.life_base = base
        sv = tr.filter(~c("gone")).group_by(yb=(c("yrs") + 1).clip(0, 15)).agg(m=c("yraw").mean())
        self.surv_share = dict(zip(sv["yb"].to_list(), sv["m"].to_list(), strict=True))
        self.surv_base = float(tr.filter(~c("gone"))["yraw"].mean())

    def step(self, d: dict[str, np.ndarray], mu: np.ndarray):
        p = self.lm.predict_proba(self.ls(F.design_np(d, self.lspec)))[:, 1]
        m = np.clip(mu + F.apply(self.ub, self.us(F.design_np(d, self.uspec))), 0, 1)
        p = np.clip(p, 1e-3, 1.0)
        return p, np.clip(m / p, 0, 1)

    def life_p(self, yrs: np.ndarray) -> np.ndarray:
        yb = np.clip(yrs, 0, 15).astype(int)
        return np.array([self.life.get(int(v), self.life_base) for v in yb])

    def life_share(self, yrs: np.ndarray) -> np.ndarray:
        yb = np.clip(yrs, 0, 15).astype(int)
        return np.array([self.surv_share.get(int(v), self.surv_base) for v in yb])


def _advance(d, share, mu, k, n, per_pass, per_rush):
    x = n / (n + k) * (share - mu)
    return {
        "x": x, "l1": d["x"], "l2": d["l1"], "yrs": d["yrs"] + 1, "age": d["age"] + 1,
        "cm_pass": d["cm_pass"] + per_pass, "cm_rush": d["cm_rush"] + per_rush,
        "pre_pbp": d["pre_pbp"], "star": d["star"],
    }  # fmt: skip


def chain(fit: Fitted, te: pl.DataFrame, k: float, n_full: float, team_snaps: float, seed: int):
    """Rungs 8-10 for the rows `te` (one origin, one position). Returns per row and season ahead
    h = 1..H: the chained chance he plays (`S`), expected snaps (`E`), the life table's (`LS`,
    `LE`), and the simulated seasons and snaps by the 2024 cut and in full."""
    d0 = F.arrays(te)
    d0["age"] = np.nan_to_num(d0["age"], nan=float(np.nanmedian(d0["age"])))
    d0["l1"] = d0["l1"]
    mu = te["mu"].to_numpy()
    yrs1 = np.maximum(d0["yrs"] + 1, 1)
    per_pass, per_rush = d0["cm_pass"] / yrs1, d0["cm_rush"] / yrs1
    nP = te.height
    # rung 9: the expectation chain
    S = np.ones(nP)
    d = {k_: v.copy() for k_, v in d0.items()}
    Sh, Eh, LSh, LEh = [], [], [], []
    LSc = np.ones(nP)
    ly = d0["yrs"].copy()
    for _h in range(H):
        p, inm = fit.step(d, mu)
        S = S * p
        Sh.append(S.copy())
        Eh.append(S * inm * team_snaps)
        LSc = LSc * fit.life_p(ly)
        ly = ly + 1
        LSh.append(LSc.copy())
        LEh.append(LSc * fit.life_share(ly) * team_snaps)
        d = _advance(d, inm, mu, k, n_full, per_pass, per_rush)
    # rung 10: simulated careers
    rng = np.random.default_rng(seed)
    rep = {k_: np.repeat(v, DRAWS) for k_, v in d0.items()}
    mur = np.repeat(mu, DRAWS)
    alive = np.ones(nP * DRAWS, dtype=bool)
    cnt = np.zeros((H, nP * DRAWS))
    snp = np.zeros((H, nP * DRAWS))
    pp, prr = np.repeat(per_pass, DRAWS), np.repeat(per_rush, DRAWS)
    for h in range(H):
        p, inm = fit.step(rep, mur)
        alive = alive & (rng.random(len(p)) < p)
        r = rng.choice(fit.pool_r, size=len(p)) if len(fit.pool_r) else np.zeros(len(p))
        share = np.where(alive, np.clip(inm + r * _scale(fit, inm), 0, 1), 0.0)
        cnt[h] = alive
        snp[h] = share * team_snaps
        rep = _advance(rep, np.where(alive, share, inm), mur, k, n_full, pp, prr)
        if not alive.any():
            break
    return np.array(Sh).T, np.array(Eh).T, np.array(LSh).T, np.array(LEh).T, cnt, snp


def _scale(fit: Fitted, inm: np.ndarray) -> np.ndarray:
    """Residuals grow with the share: scale a pooled draw by his conditional share over the pool's
    mean (bounded), so a backup's draws stay small and a starter's spread stays wide."""
    m = float(np.mean(fit.pool_inm)) if len(fit.pool_inm) else 1.0
    return np.clip((inm + 0.02) / (m + 0.02), 0.25, 4.0)


def _q(a: np.ndarray, nP: int, qs=(0.1, 0.5, 0.9)) -> np.ndarray:
    return np.quantile(a.reshape(nP, DRAWS), qs, axis=1).T


def roster_part(seasons: pl.DataFrame) -> pl.DataFrame:
    """Per position and season T: a survivor's snaps on his side against his share times the
    league's median full-season team snaps of T-1 (what the chain credits him), summed over the
    players with a row in T-1 (the spot-check, `SPOT_CHECK.md`; decision 0056, call 32). Their
    ratio, summed over T up to the origin, is the part of a season a survivor spends on a roster
    (cut, traded away, on a reserve list): the chain's snaps are scaled by it."""
    side = {q: K.SIDE[q] for q in K.ALL}
    S = seasons.filter(c("season") >= K.FIRST_SNAP).with_columns(side=c("pos").replace_strict(side, default=None))
    ts = S.filter(c("weeks") >= 15).group_by("season", "side").agg(TS=c("s_den").median())
    prev = S.select("gsis_id", season=c("season") + 1)
    x = S.join(prev, on=["gsis_id", "season"], how="semi").filter(c("s_den") > 0)
    x = x.join(ts.with_columns(season=c("season") + 1), on=["season", "side"], how="inner")
    return x.group_by("pos", T="season").agg(num=c("s_num").sum(), den=(c("s_num") / c("s_den") * c("TS")).sum())


def _rho(rp: pl.DataFrame, pos: str, s: int) -> float:
    x = rp.filter((c("pos") == pos) & (c("T") <= s))
    return float(x["num"].sum() / x["den"].sum()) if x.height and x["den"].sum() > 0 else 1.0


def run_kind(inp: L.Inputs, kind: str, verdicts: dict, origins: range) -> pl.DataFrame:
    out = []
    rp = roster_part(inp.seasons)
    for pos in K.KINDS[kind]:
        v = verdicts[kind][pos]
        uspec, lspec = _spec(v["champ"]), _spec(v["lchamp"])
        R = inp.base[kind].filter(c("pos") == pos)
        for s in origins:
            T = s + 1
            k = inp.k(kind, pos, T)
            if not np.isfinite(k):
                continue
            P = F.pulled(R, {pos: k})
            tr = P.filter((c("T") <= s) & c("y").is_not_null())
            if tr.height < 100:
                continue
            te = P.filter(c("season") == s)
            # residual pool: survivors' in-sample residuals on the fit's own rows (the walk's
            # out-of-sample pool is the ranges'; here the chain needs one at every origin)
            fit0 = Fitted(P, s, uspec, lspec, tr.head(0).with_columns(inm=pl.lit(0.0)))
            p_tr, inm_tr = fit0.step(F.arrays(tr), tr["mu"].to_numpy())
            pool = tr.with_columns(inm=pl.Series(inm_tr)).filter(~c("gone"))
            fit = Fitted(P, s, uspec, lspec, pool)
            full = tr.filter(c("weeks") >= 15)
            n_full = float(full["n"].median()) if full.height else float(tr["n"].median())
            snaps_full = inp.seasons.filter((c("season") == s) & (c("weeks") >= 15) & c("pos").is_in(
                [q for q in K.ALL if K.SIDE[q] == K.SIDE[pos]]))["s_den"].median()
            team_snaps = float(snaps_full) if snaps_full is not None else float("nan")
            Sh, Eh, LSh, LEh, cnt, snp = chain(fit, te, k, n_full, team_snaps, seed=s * 31 + len(pos))
            cut = K.LAST - s
            nP = te.height
            rho = _rho(rp, pos, s) if kind == "snap" else 1.0
            raw_sn, raw_lt = (Eh[:, :cut].sum(1), LEh[:, :cut].sum(1)) if cut > 0 else (np.zeros(nP), np.zeros(nP))
            Eh, LEh, snp = Eh * rho, LEh * rho, snp * rho
            cc, cs = cnt[:cut].sum(0) if cut > 0 else np.zeros(nP * DRAWS), snp[:cut].sum(0) if cut > 0 else np.zeros(nP * DRAWS)
            qc, qs_ = _q(cc, nP), _q(cs, nP)
            qf, qfs = _q(cnt.sum(0), nP), _q(snp.sum(0), nP)
            cols = {
                "kind": [kind] * nP, "origin": te["season"].to_list(),
                "sl_cut": Sh[:, :cut].sum(1) if cut > 0 else np.zeros(nP),
                "sn_cut": Eh[:, :cut].sum(1) if cut > 0 else np.zeros(nP),
                "lt_cut": LSh[:, :cut].sum(1) if cut > 0 else np.zeros(nP),
                "ltn_cut": LEh[:, :cut].sum(1) if cut > 0 else np.zeros(nP),
                "sim_cut": cc.reshape(nP, DRAWS).mean(1),
                "sim_sn_cut": cs.reshape(nP, DRAWS).mean(1),
                "sl_q10c": qc[:, 0], "sl_q50c": qc[:, 1], "sl_q90c": qc[:, 2],
                "sn_q10c": qs_[:, 0], "sn_q50c": qs_[:, 1], "sn_q90c": qs_[:, 2],
                "sl_full": Sh.sum(1), "sn_full": Eh.sum(1), "lt_full": LSh.sum(1),
                "sim_full": cnt.sum(0).reshape(nP, DRAWS).mean(1),
                "sl_q10": qf[:, 0], "sl_q50": qf[:, 1], "sl_q90": qf[:, 2],
                "sn_q10": qfs[:, 0], "sn_q50": qfs[:, 1], "sn_q90": qfs[:, 2],
                "team_snaps": np.full(nP, team_snaps),
                "rho": np.full(nP, rho), "sn_cut0": raw_sn, "ltn_cut0": raw_lt,
            }
            cols["ltn_full"] = LEh.sum(1)
            for h in range(H):
                cols[f"lp_{h + 1}"] = LSh[:, h]
            for h in range(5):
                cols[f"p_play_{h + 1}"] = Sh[:, h]
            out.append(te.select("gsis_id", "season", "pos", "age", "yrs", "x", "u", "star", "known_at")
                       .with_columns(**{k_: pl.Series(v_) for k_, v_ in cols.items()}))
    return pl.concat(out, how="diagonal_relaxed")


def path(kind: str):
    return K.cache_dir() / f"career_{kind}.parquet"


def report(inp: L.Inputs | None = None) -> dict:
    import json

    inp = inp or L.Inputs()
    verdicts = json.loads((K.report_dir() / "verdicts.json").read_text(encoding="utf-8"))
    out = K.Report("career")
    out("# Aging's build: the rest of the career (rungs 8-10)", "",
        "Scored through 2024: a forecast from origin s counts seasons s+1 to 2024 only, against outcomes cut the same way. "
        "Gains are the share of the life table's squared error removed; 90% intervals from resampling players.", "")
    oc = outcomes(inp.seasons)
    res = {}
    for kind, origins in (("touch", range(2005, K.LAST + 1)), ("snap", range(K.FIRST_SNAP + 2, K.LAST + 1))):
        cf = run_kind(inp, kind, verdicts, origins)
        cf = cf.join(oc, on=["gsis_id", "season"], how="left").with_columns(
            c("seasons_seen", "snaps_seen").fill_null(0))
        cf.write_parquet(path(kind))
        sc = cf.filter(c("origin") < K.LAST)
        res[kind] = {}
        out(f"## {kind} chain ({sc.height:,} scored player-seasons, origins {sc['origin'].min()}-{sc['origin'].max()})", "")
        out("| Position | Window | Rows | Seasons seen, mean | Chained, mean | Life table, mean | Chained against the life table | Simulated against chained | 80% range covers | Ends counted half |",
            "|---|---|---|---|---|---|---|---|---|---|")
        for pos in K.KINDS[kind]:
            for wname, lo, hi in (("2010-2015" if kind == "touch" else "2015", 2010, 2015), ("2016-2023", 2016, 2023)):
                x = sc.filter((c("pos") == pos) & c("origin").is_between(lo, hi))
                if x.height < 30:
                    continue
                y = x["seasons_seen"].to_numpy().astype(float)
                ids = x["gsis_id"].to_numpy()
                e_lt = (y - x["lt_cut"].to_numpy()) ** 2
                e_ch = (y - x["sl_cut"].to_numpy()) ** 2
                e_sim = (y - x["sim_cut"].to_numpy()) ** 2
                g = K.cluster_gain(e_lt, e_ch, ids)
                gs = K.cluster_gain(e_ch, e_sim, ids)
                q10, q90 = x["sl_q10c"].to_numpy(), x["sl_q90c"].to_numpy()
                cov = float(((y >= q10) & (y <= q90)).mean())
                # a count's range: an outcome on an end of the range counts half (decision 0056, call 17)
                mid = float((((y > q10) & (y < q90)) + 0.5 * ((y == q10) | (y == q90))).mean())
                res[kind][f"{pos}_{wname}"] = {"gain": g, "sim": gs, "coverage": cov, "coverage_mid": mid, "rows": x.height}
                out(f"| {pos} | {wname} | {x.height:,} | {y.mean():.2f} | {x['sl_cut'].mean():.2f} | {x['lt_cut'].mean():.2f} | "
                    f"{K.fmt(g)} | {K.fmt(gs)} | {100 * cov:.1f}% | {100 * mid:.1f}% |")
        out("")
        if kind == "snap":
            out("**Snaps left** (snap chain; outcomes from weekly snap counts):", "",
                "Snaps are scaled by the part of a season a survivor spends on a roster (`rho`, fit on seasons up to the origin; "
                "the spot-check, SPOT_CHECK.md). On the chain it ships at every position, as a units fix (the CEO, 2026-11-28: decision 0056, call 32's exception to rule k); on the life table only where it beats the unscaled forecast clearly.", "",
                "| Position | Rows | Snaps seen, mean | Chained, unscaled | Chained, scaled | Life table, scaled | Chained against the life table | Scale on the chain | Scale on the life table | 80% range covers | Covers, young starters |",
                "|---|---|---|---|---|---|---|---|---|---|---|")
            for pos in K.ALL:
                x = sc.filter((c("pos") == pos) & (c("origin") <= 2023))
                if x.height < 30:
                    continue
                y = x["snaps_seen"].to_numpy().astype(float)
                g = K.cluster_gain((y - x["ltn_cut"].to_numpy()) ** 2, (y - x["sn_cut"].to_numpy()) ** 2, x["gsis_id"].to_numpy())
                inside = (y >= x["sn_q10c"].to_numpy() - 1e-9) & (y <= x["sn_q90c"].to_numpy() + 1e-9)
                yst = x.with_columns(i=pl.Series(inside)).filter((c("age") < 26) & (c("u") >= c("u").quantile(0.6)))
                ids = x["gsis_id"].to_numpy()
                gr = K.cluster_gain((y - x["sn_cut0"].to_numpy()) ** 2, (y - x["sn_cut"].to_numpy()) ** 2, ids)
                grl = K.cluster_gain((y - x["ltn_cut0"].to_numpy()) ** 2, (y - x["ltn_cut"].to_numpy()) ** 2, ids)
                res[kind][f"{pos}_snaps"] = {"gain": g, "coverage": float(inside.mean()), "rho_chain": gr, "rho_life": grl,
                                             "coverage_young_starters": float(yst["i"].mean()) if yst.height else None}
                out(f"| {pos} | {x.height:,} | {y.mean():.0f} | {x['sn_cut0'].mean():.0f} | {x['sn_cut'].mean():.0f} | {x['ltn_cut'].mean():.0f} | {K.fmt(g)} | "
                    f"{K.fmt(gr)} | {K.fmt(grl)} | {100 * inside.mean():.1f}% | {100 * yst['i'].mean():.1f}% ({yst.height}) |")
            out("")
        # by years in the league, pooled positions, test window
        x = sc.filter(c("origin").is_between(2016, 2023))
        out(f"By years in the league ({kind}, origins 2016-2023, all positions):", "")
        for lo, hi in ((0, 0), (1, 2), (3, 5), (6, 25)):
            z = x.filter(c("yrs").is_between(lo, hi))
            if z.height < 30:
                continue
            y = z["seasons_seen"].to_numpy().astype(float)
            g = K.cluster_gain((y - z["lt_cut"].to_numpy()) ** 2, (y - z["sl_cut"].to_numpy()) ** 2, z["gsis_id"].to_numpy())
            out(f"- years {lo}-{hi}: {z.height:,} rows, chained against the life table {K.fmt(g)}")
        out("")
        # football sanity: full-horizon seasons left by position and age (the latest origin)
        last = cf.filter(c("origin") == K.LAST)
        out(f"Football sanity ({kind}, origin {K.LAST}, full horizon, chained mean seasons left by age):", "")
        out("| Position | 23-25 | 26-28 | 29-31 | 32+ |", "|---|---|---|---|---|")
        for pos in K.KINDS[kind]:
            z = last.filter(c("pos") == pos)
            cells = []
            for lo, hi in ((23, 26), (26, 29), (29, 32), (32, 50)):
                q = z.filter((c("age") >= lo) & (c("age") < hi))
                cells.append(f"{q['sl_full'].mean():.1f} ({q.height})" if q.height else "-")
            out(f"| {pos} | " + " | ".join(cells) + " |")
        out("")
    out.save()
    (K.report_dir() / "career.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return res
