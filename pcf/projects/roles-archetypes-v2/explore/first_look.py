"""roles-archetypes-v2's exploration (2026-12-10): the CEO's hunches H203-H208 (and H209's tables),
by the pass rule in BRIEF.md ("The CEO's answers"), written and committed before this ran (fe00de5).

For each group: shrunk season profiles; three methods fit on the early seasons only (rules,
a Gaussian mixture with k by BIC, archetypal analysis with the same k); each hunch's named types
matched; then per type and method: consistent (halves, test seasons, 19 shuffled copies), resists a
team change, resists a coaching change; and pays (next season's rates beyond his own, walk-forward).

Run from pcf/:  python projects/roles-archetypes-v2/explore/first_look.py
"""

# ruff: noqa: E501, I001, E731

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from scipy.optimize import nnls  # noqa: E402
from sklearn.mixture import GaussianMixture  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import frames as F  # noqa: E402
from pcf.data.sources import wikipedia_staff as W  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
LOG = []


def out(s=""):
    print(s)
    LOG.append(str(s))


# group -> (floor column, floor, side, fit seasons, test seasons, features {name: (num, den)})
G = {
    "QB": ("dropbacks", 150, "off", range(2016, 2021), range(2021, 2025), {
        "adot": ("q_air", "q_air_n"), "ttt": ("q_ttt", "q_ttt_n"), "sack": ("sacks", "dropbacks"),
        "run": ("qbrun", "attempts"), "deep": ("q_deep", "attempts")}),
    "RB": ("snaps", 200, "off", range(2016, 2021), range(2021, 2025), {
        "tgt": ("targets", "db_snaps"), "pass_tilt": ("db_snaps", "snaps"), "third": ("third_snaps", "snaps"),
        "carry": ("carries", "run_snaps"), "short": ("short", "carries"), "goal": ("goal", "carries")}),
    "TE": ("snaps", 200, "off", range(2016, 2021), range(2021, 2025), {
        "run_tilt": ("run_snaps", "snaps"), "tgt": ("targets", "db_snaps"), "heavy": ("heavy_snaps", "snaps"), "adot": ("r_air", "r_air_n")}),
    "S": ("snaps", 200, "def", range(2016, 2021), range(2021, 2025), {
        "tdepth": ("pass_tk_yds", "pass_tk"), "run_tk": ("run_tk", "run_snaps"), "stop": ("run_stop", "run_snaps"),
        "ball": ("ballp", "db_snaps"), "sub": ("sub_snaps", "snaps")}),
    "IDL": ("snaps", 200, "def", range(2016, 2021), range(2021, 2025), {
        "run_tilt": ("run_snaps", "snaps"), "sub": ("sub_snaps", "snaps"), "rush": ("pressure", "db_snaps"),
        "run_tk": ("run_tk", "run_snaps"), "stop": ("run_stop", "run_snaps")}),
    "CB": ("snaps", 200, "def", range(2018, 2022), range(2022, 2025), {
        "tgt": ("pfr_tgt", "db_snaps"), "ballr": ("ballp", "pfr_tgt"), "ypc": ("pfr_yds", "pfr_cmp"), "cmp": ("pfr_cmp", "pfr_tgt")}),
}
# hunch types: group -> {type: {feature: +1 high / -1 low}}
TYPES = {
    "QB": {"H203 pocket short-quick": {"adot": -1, "ttt": -1, "sack": -1}, "H203 deep-risky": {"adot": 1, "ttt": 1, "sack": 1},
           "H203 scrambler": {"run": 1}},
    "RB": {"H204 catching": {"tgt": 1, "pass_tilt": 1}, "H204 short-yardage": {"short": 1, "goal": 1}},
    "TE": {"H206 run blocker": {"run_tilt": 1, "tgt": -1}, "H206 pass catcher": {"tgt": 1, "run_tilt": -1}},
    "S": {"H205 deep ball-hawk": {"tdepth": 1, "ball": 1}, "H205 box stopper": {"run_tk": 1, "stop": 1}},
    "IDL": {"H207 run stopper": {"run_tilt": 1, "sub": -1, "rush": -1}},
    "CB": {"H208 boom-or-bust": {"ballr": 1, "ypc": 1}, "H208 safe": {"ballr": -1, "ypc": -1, "cmp": 1}},
}
# pays: next season's rates (num, den, min den)
PAYS = {
    "QB": {"sack": ("sacks", "dropbacks", 150), "scramble": ("scrambles", "dropbacks", 150), "int": ("ints", "attempts", 120)},
    "RB": {"tgt": ("targets", "db_snaps", 80), "carry": ("carries", "run_snaps", 80), "short": ("short", "carries", 30)},
    "TE": {"tgt": ("targets", "db_snaps", 100), "run_tilt": ("run_snaps", "snaps", 200)},
    "S": {"ball": ("ballp", "db_snaps", 150), "run_tk": ("run_tk", "run_snaps", 80), "int": ("picks", "db_snaps", 150)},
    "IDL": {"rush": ("pressure", "db_snaps", 100), "run_tk": ("run_tk", "run_snaps", 80)},
    "CB": {"ballr": ("ballp", "pfr_tgt", 25), "ypc": ("pfr_yds", "pfr_cmp", 15), "pen": ("cov_pen", "db_snaps", 150)},
}
COPIES, DRAWS = 19, 300


def derive(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns(qbrun=c("scrambles") + c("carries"), ballp=c("picks") + c("pds"))


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a.astype(float), b.astype(float)
    if len(a) < 5:
        return float("nan")
    po = np.mean(a == b)
    pa, pb = a.mean(), b.mean()
    pe = pa * pb + (1 - pa) * (1 - pb)
    return float((po - pe) / (1 - pe)) if pe < 1 else float("nan")


# ---------- shrinkage and profiles
def shrink_params(s, h, grp):
    """Per feature: split-half reliability on the fit seasons, and k so a median-denominator season
    is shrunk by that reliability toward the group-season mean."""
    fcol, floor, _, fit, _, feats = G[grp]
    sg = s.filter((c("group") == grp) & (c(fcol) >= floor) & c("season").is_in(list(fit)))
    out = {}
    for f, (n, d) in feats.items():
        hh = h.filter((c("group") == grp) & c("season").is_in(list(fit)) & (c(d) > 0)).with_columns(rate=c(n) / c(d))
        w = hh.pivot(on="half", index=["gsis_id", "season"], values="rate").drop_nulls()
        w = w.join(sg.select("gsis_id", "season"), on=["gsis_id", "season"])
        r = float(np.corrcoef(w["0"], w["1"])[0, 1]) if w.height > 10 else 0.3
        rsb = float(np.clip(2 * r / (1 + r), 0.05, 0.95)) if r > -0.9 else 0.05
        med = float(sg.filter(c(d) > 0)[d].median())
        out[f] = {"r_half": r, "rel": rsb, "k": med * (1 - rsb) / rsb}
    return out


def profiles(df, grp, sp, prior=None):
    """Shrunk rates toward the group-season mean (from `prior` rows if given, e.g. the seasons'
    full rows for halves)."""
    feats = G[grp][5]
    base = prior if prior is not None else df
    means = base.group_by("season").agg(*[(c(n).sum() / c(d).sum()).alias(f"m_{f}") for f, (n, d) in feats.items()])
    x = df.join(means, on="season")
    return x.with_columns(*[((c(n) + sp[f]["k"] * c(f"m_{f}")) / (c(d) + sp[f]["k"])).alias(f) for f, (n, d) in feats.items()])


# ---------- archetypal analysis (alternating NNLS with a sum-to-one row)
def _simplex_nnls(A, b, M=200.0):
    w, _ = nnls(np.vstack([A, M * np.ones(A.shape[1])]), np.append(b, M))
    return w


def aa_fit(X, k, iters=60, seed=0):
    rng = np.random.default_rng(seed)
    idx = [int(rng.integers(len(X)))]
    for _ in range(k - 1):  # furthest-sum start
        d = np.sum([np.linalg.norm(X - X[i], axis=1) for i in idx], axis=0)
        d[idx] = -1
        idx.append(int(np.argmax(d)))
    Z = X[idx].copy()
    for _ in range(iters):
        S = np.array([_simplex_nnls(Z.T, x) for x in X])
        Zls = np.linalg.lstsq(S, X, rcond=None)[0]
        C = np.array([_simplex_nnls(X.T, z) for z in Zls])
        Z = C @ X
    return Z


def aa_weights(Z, X):
    return np.array([_simplex_nnls(Z.T, x) for x in X])


# ---------- methods: fit on the fit seasons, return a labeller (X -> per-type membership)
def fit_methods(Xfit, raw_fit, feats, types, seed=0, k_force=None):
    """Returns {method: (labeller, info)}; a labeller maps (X standardized, raw shrunk rates) to
    {type: bool array}; info says which clusters matched which type."""
    names = list(feats)
    res = {}
    # rules: every named column beyond the fit seasons' 65th (or below the 35th) percentile
    q = {f: (np.quantile(raw_fit[:, i], 0.65), np.quantile(raw_fit[:, i], 0.35)) for i, f in enumerate(names)}

    def rules(X, raw):
        o = {}
        for t, dirs in types.items():
            m = np.ones(len(raw), bool)
            for f, sgn in dirs.items():
                i = names.index(f)
                m &= raw[:, i] >= q[f][0] if sgn > 0 else raw[:, i] <= q[f][1]
            o[t] = m
        return o
    res["rules"] = (rules, {"k": None})
    # mixture: k by BIC (2-6)
    fits = [GaussianMixture(k, covariance_type="full", n_init=20, random_state=seed).fit(Xfit) for k in range(2, 7)]
    gm = min(fits, key=lambda m: m.bic(Xfit)) if k_force is None else fits[k_force - 2]
    k = gm.n_components
    lab = gm.predict(Xfit)
    match = _match(Xfit, lab, k, names, types)
    res["mixture"] = (lambda X, raw, gm=gm, match=match: {t: np.isin(gm.predict(X), cl) for t, cl in match.items()}, {"k": k, "match": match, "gm": gm})
    # archetypal analysis: same k; a player belongs to an archetype when its weight is 0.5+
    Z = aa_fit(Xfit, k, seed=seed)
    wfit = aa_weights(Z, Xfit)
    alab = np.where(wfit.max(1) >= 0.5, wfit.argmax(1), -1)
    amatch = _match(Xfit, alab, k, names, types)

    def aa(X, raw, Z=Z, amatch=amatch):
        w = aa_weights(Z, X)
        lb = np.where(w.max(1) >= 0.5, w.argmax(1), -1)
        return {t: np.isin(lb, cl) for t, cl in amatch.items()}
    res["archetypes"] = (aa, {"k": k, "match": amatch, "corners": Z})
    return res


def _match(X, lab, k, names, types):
    """For each type, the clusters whose members sit >= 0.5 SD from the rest on every named column,
    in the stated direction (X is standardized on the fit seasons)."""
    m = {}
    for t, dirs in types.items():
        cl = []
        for j in range(k):
            mem = lab == j
            if mem.sum() < 3 or (~mem).sum() < 3:
                continue
            ok = all(sgn * (X[mem, names.index(f)].mean() - X[~mem, names.index(f)].mean()) >= 0.5 for f, sgn in dirs.items())
            if ok:
                cl.append(j)
        m[t] = cl
    return m


# ---------- the tests
def boot_kappa(pid, a, b, draws=DRAWS, seed=0):
    rng = np.random.default_rng(seed)
    u, inv = np.unique(pid, return_inverse=True)
    ks = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        idx = np.repeat(np.arange(len(pid)), w)
        ks.append(kappa(a[idx], b[idx]))
    return float(np.nanquantile(ks, 0.05)), float(np.nanquantile(ks, 0.95))


def follow_test(st, mv):
    """st, mv: (pid, a, b). Stayers' kappa >= 0.2, movers keep >= half, movers' 90% lower bound > 0."""
    ks, km = kappa(st[1], st[2]), kappa(mv[1], mv[2])
    lo, hi = boot_kappa(*mv) if len(mv[0]) >= 8 else (float("nan"), float("nan"))
    kept = km / ks if ks and np.isfinite(ks) and ks > 0 else float("nan")
    ok = bool(np.isfinite(kept) and ks >= 0.2 and kept >= 0.5 and lo > 0)
    return {"k_stay": ks, "k_move": km, "kept": kept, "lo": lo, "hi": hi, "n_stay": len(st[0]), "n_move": len(mv[0]), "pass": ok}


def staff_table():
    t = W.table().select("team", c("season").cast(pl.Int32), "hc_open", "oc_open", "dc_open")
    return t


def run_group(grp, s, h, staff, k_force=None):
    fcol, floor, side, fit, test, feats = G[grp]
    types = TYPES[grp]
    names = list(feats)
    sp = shrink_params(s, h, grp)
    out(f"\n## {grp}")
    out("noise ceiling, split-half reliability of each feature (fit seasons; r between odd and even weeks, and the season's reliability):")
    out("  " + "; ".join(f"{f} r={v['r_half']:.2f} rel={v['rel']:.2f}" for f, v in sp.items()))
    sg = s.filter((c("group") == grp) & (c(fcol) >= floor) & c("season").is_in(list(fit) + list(test)))
    for f, (n, d) in feats.items():
        sg = sg.filter(c(d) > 0)
    P = profiles(sg, grp, sp).sort(["gsis_id", "season"])  # a fixed row order: the mixture's k depended on it (RB, 2026-12-10)
    fitP = P.filter(c("season").is_in(list(fit)))
    raw_fit = fitP.select(names).to_numpy()
    mu, sd = raw_fit.mean(0), raw_fit.std(0)
    Z = lambda df: (df.select(names).to_numpy() - mu) / sd
    Xfit = Z(fitP)
    meth = fit_methods(Xfit, raw_fit, feats, types, k_force=k_force)
    if k_force:
        meth.pop("rules")
        out(f"(side check, not counted: k forced to {k_force})")
    out(f"player-seasons: fit {fitP.height} ({fit.start}-{fit.stop - 1}), test {P.height - fitP.height}; floor {fcol} >= {floor}")
    results = []
    for mname, (lab, info) in meth.items():
        out(f"\n### {grp} · {mname}" + (f" (k = {info['k']}{' forced' if k_force else ' by BIC'})" if info.get("k") else ""))
        if mname == "archetypes":
            out("  corners (standardized): " + " | ".join("[" + ", ".join(f"{f} {v:+.1f}" for f, v in zip(names, z, strict=True)) + "]" for z in info["corners"]))
        if mname == "mixture":
            gm_lab = None  # noqa: F841
        if "match" in info:
            out("  matched clusters: " + "; ".join(f"{t}: {cl or 'none'}" for t, cl in info["match"].items()))
        m_fit = lab(Xfit, raw_fit)
        tl = list(types)
        not_distinct = set()
        for ii in range(len(tl)):
            for jj in range(ii + 1, len(tl)):
                A, B = m_fit[tl[ii]], m_fit[tl[jj]]
                if A.sum() and B.sum() and (A & B).sum() / min(A.sum(), B.sum()) > 1 / 3:
                    not_distinct |= {tl[ii], tl[jj]}
                    out(f"  {tl[ii]} and {tl[jj]} share {(A & B).sum() / min(A.sum(), B.sum()):.0%} of the smaller type: not distinct, so neither is found")
        # halves (test seasons): shrink toward the season's full means
        ht = h.filter(c("group") == grp).join(P.filter(~c("season").is_in(list(fit))).select("gsis_id", "season"), on=["gsis_id", "season"])
        ht = derive(ht) if "qbrun" not in ht.columns else ht
        HP = profiles(ht, grp, sp, prior=sg)
        hw = {}
        for half in (0, 1):
            x = HP.filter(c("half") == half).sort(["gsis_id", "season"])
            hw[half] = x
        both = hw[0].select("gsis_id", "season").join(hw[1].select("gsis_id", "season"), on=["gsis_id", "season"])
        h0 = both.join(hw[0], on=["gsis_id", "season"], how="left")
        h1 = both.join(hw[1], on=["gsis_id", "season"], how="left")
        m0, m1 = lab(Z(h0), h0.select(names).to_numpy()), lab(Z(h1), h1.select(names).to_numpy())
        # season pairs (all seasons), with team and staff
        Pm = P.with_columns(memb=pl.lit(0))
        mAll = lab(Z(P), P.select(names).to_numpy())
        rng = np.random.default_rng(0)
        for t, dirs in types.items():
            share = float(m_fit[t].mean())
            mem, oth = Xfit[m_fit[t]], Xfit[~m_fit[t]]
            gap = {f: float(mem[:, names.index(f)].mean() - oth[:, names.index(f)].mean()) if len(mem) and len(oth) else float("nan") for f in dirs}
            found = t not in not_distinct and bool(share >= 0.05 and all(np.isfinite(g) and sgn * g >= 0.5 for (f, sgn), g in zip(dirs.items(), gap.values(), strict=True)))
            # consistent: halves kappa vs 19 copies (second halves shuffled within season)
            a, b = m0[t], m1[t]
            kh = kappa(a, b)
            seas = both["season"].to_numpy()
            cop = []
            for _ in range(COPIES):
                bb = b.copy()
                for ss in np.unique(seas):
                    ii = np.where(seas == ss)[0]
                    bb[ii] = b[rng.permutation(ii)]
                cop.append(kappa(a, bb))
            consistent = bool(np.isfinite(kh) and kh > np.nanmax(cop))
            # pairs
            Pt = P.select("gsis_id", "season", "team").with_columns(m=pl.Series(mAll[t]))
            nx = Pt.select("gsis_id", season=c("season") - 1, team_n=c("team"), m_n=c("m"))
            pr = Pt.join(nx, on=["gsis_id", "season"]).with_columns(moved=c("team") != c("team_n"))
            st_ = staff.rename({"hc_open": "hc", "oc_open": "oc", "dc_open": "dc"})
            pr = pr.join(st_, on=["team", "season"], how="left").join(
                st_.select("team", season=c("season") - 1, hc_n="hc", oc_n="oc", dc_n="dc"), on=["team", "season"], how="left")
            coord, coord_n = ("oc", "oc_n") if side == "off" else ("dc", "dc_n")
            known = c("hc").is_not_null() & c("hc_n").is_not_null() & c(coord).is_not_null() & c(coord_n).is_not_null()
            pr = pr.with_columns(new_staff=pl.when(known).then((c("hc") != c("hc_n")) | (c(coord) != c(coord_n))).otherwise(None))
            tri = lambda d: (d["gsis_id"].to_numpy(), d["m"].to_numpy(), d["m_n"].to_numpy())
            stay_all, movers = pr.filter(~c("moved")), pr.filter(c("moved"))
            same, newst = stay_all.filter(c("new_staff") == False), stay_all.filter(c("new_staff") == True)  # noqa: E712
            team_t = follow_test(tri(stay_all), tri(movers))
            coach_t = follow_test(tri(same), tri(newst))
            held = found and consistent and team_t["pass"] and coach_t["pass"]
            extra = ""
            if t == "H203 scrambler":
                rr = P.filter(pl.Series(mAll[t]))["run"]
                extra = f"; members' runs a pass attempt: mean {rr.mean():.3f} (median {rr.median():.3f})"
            out(f"  {t}: share {share:.1%}; gaps (SD) " + ", ".join(f"{f} {g:+.2f}" for f, g in gap.items()) + f" -> found {found}{extra}")
            out(f"      halves kappa {kh:.2f} vs copies max {np.nanmax(cop):.2f} (n {len(a)}) -> consistent {consistent}")
            out(f"      team change: stayers {team_t['k_stay']:.2f} (n {team_t['n_stay']}), movers {team_t['k_move']:.2f} (n {team_t['n_move']}), kept {team_t['kept']:.2f}, movers 90% {team_t['lo']:.2f} to {team_t['hi']:.2f} -> {team_t['pass']}")
            out(f"      coach change: same staff {coach_t['k_stay']:.2f} (n {coach_t['n_stay']}), new staff {coach_t['k_move']:.2f} (n {coach_t['n_move']}), kept {coach_t['kept']:.2f}, 90% {coach_t['lo']:.2f} to {coach_t['hi']:.2f} -> {coach_t['pass']}")
            out(f"      => {'HELD' if held else 'not held'} by {mname}")
            results.append({"group": grp, "method": mname, "type": t, "share": share, "found": found, "kh": kh, "cop_max": float(np.nanmax(cop)),
                            "consistent": consistent, "team_pass": team_t["pass"], "team_kept": team_t["kept"], "k_stay": team_t["k_stay"],
                            "k_move": team_t["k_move"], "coach_pass": coach_t["pass"], "coach_kept": coach_t["kept"], "k_same": coach_t["k_stay"],
                            "k_new": coach_t["k_move"], "held": held})
        _ = Pm
        if grp == "CB":
            pen = P["cov_pen"].to_numpy()
            dbs = P["db_snaps"].to_numpy()
            pid = P["gsis_id"].to_numpy()
            A, B = mAll["H208 boom-or-bust"], mAll["H208 safe"]
            if A.sum() and B.sum():
                rate = lambda m, w=None: (pen[m] * (1 if w is None else w[m])).sum() / (dbs[m] * (1 if w is None else w[m])).sum()
                d0 = rate(A) - rate(B)
                rng2 = np.random.default_rng(1)
                u, inv = np.unique(pid, return_inverse=True)
                bs = []
                for _ in range(DRAWS):
                    w = np.bincount(rng2.integers(0, len(u), len(u)), minlength=len(u))[inv].astype(float)
                    bs.append(rate(A, w) - rate(B, w))
                lo, hi = np.quantile(bs, [0.05, 0.95])
                out(f"  H208 flags ({mname}): coverage penalties (DPI, holding, illegal contact) per 100 pass snaps: boom-or-bust {100 * rate(A):.2f}, safe {100 * rate(B):.2f}; difference {100 * d0:+.2f} (90% {100 * lo:+.2f} to {100 * hi:+.2f}), 2018-2024")
        pays(grp, P, names, lab, Z, s, mname, fit)
    return results, P, meth, Z


def pays(grp, P, names, lab, Z, s, mname, fit):
    """Next season's rates: ridge on his shrunk profile vs plus the type dummies, walk-forward over
    target seasons 2018-2024 (train on pairs whose next season is earlier), 90% player bootstrap."""
    mAll = lab(Z(P), P.select(names).to_numpy())
    D = np.column_stack([mAll[t].astype(float) for t in TYPES[grp]])
    base = P.select("gsis_id", "season").with_row_index("i")
    nxt = derive(s.filter(c("group") == grp)) if "qbrun" not in s.columns else s.filter(c("group") == grp)
    line = []
    for tname, (n, d, mn) in PAYS[grp].items():
        y = nxt.filter(c(d) >= mn).select("gsis_id", season=c("season") - 1, y=c(n) / c(d))
        pr = base.join(y, on=["gsis_id", "season"])
        if pr.height < 60:
            continue
        i, yy, ss, pid = pr["i"].to_numpy(), pr["y"].to_numpy(), pr["season"].to_numpy() + 1, pr["gsis_id"].to_numpy()
        cur = (P[n] / P[d]).fill_nan(None).to_numpy().astype(float)  # his own current rate of the target
        cur = np.where(np.isfinite(cur), cur, np.nanmean(cur))
        X = np.column_stack([Z(P), cur])
        e0, e1, keep = [], [], []
        first = max(fit.start + 2, 2018)
        for S in range(first, 2025):
            tr, te = ss < S, ss == S
            if tr.sum() < 40 or te.sum() < 5:
                continue
            for cols, e in ((X[i], e0), (np.column_stack([X[i], D[i]]), e1)):
                A = np.column_stack([np.ones(len(i)), cols])
                lam = np.eye(A.shape[1]) * 1.0
                lam[0, 0] = 0
                b = np.linalg.solve(A[tr].T @ A[tr] + lam, A[tr].T @ yy[tr])
                e.append((yy[te] - A[te] @ b) ** 2)
            keep.append(pid[te])
        if not e0:
            continue
        e0, e1, kp = np.concatenate(e0), np.concatenate(e1), np.concatenate(keep)
        gain = 1 - e1.sum() / e0.sum()
        rng = np.random.default_rng(0)
        u, inv = np.unique(kp, return_inverse=True)
        bs = []
        for _ in range(DRAWS):
            w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
            bs.append(1 - (w * e1).sum() / (w * e0).sum())
        lo, hi = np.quantile(bs, [0.05, 0.95])
        line.append(f"{tname} {100 * gain:+.1f}% ({100 * lo:+.1f} to {100 * hi:+.1f}; n {len(e0)})")
    out(f"  pays ({mname}): next season's rates, the types beside his own shrunk profile: " + "; ".join(line))


def main():
    s, h = F.season_frames()
    s, h = derive(s), derive(h)
    staff = staff_table()
    allres = []
    for grp in G:
        r, *_ = run_group(grp, s, h, staff)
        allres += r
    out("\n# Side check (not counted): QB with three groups forced")
    side, *_ = run_group("QB", s, h, staff, k_force=3)
    R = pl.DataFrame(allres)
    pl.DataFrame(side).write_csv(HERE / "first_look_qb_k3.csv")
    R.write_csv(HERE / "first_look_types.csv")
    out("\n## Summary: held by method (found, consistent, team, coach)")
    for t in R["type"].unique(maintain_order=True):
        rr = R.filter(c("type") == t)
        out(f"  {t}: " + "; ".join(f"{x['method']} {'Y' if x['found'] else 'n'}{'Y' if x['consistent'] else 'n'}{'Y' if x['team_pass'] else 'n'}{'Y' if x['coach_pass'] else 'n'}{' HELD' if x['held'] else ''}" for x in rr.iter_rows(named=True)))
    (HERE / "first_look.txt").write_text("\n".join(LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
