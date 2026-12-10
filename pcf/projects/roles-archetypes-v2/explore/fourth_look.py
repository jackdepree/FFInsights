"""roles-archetypes-v2's fourth look (2026-12-10): the CEO's vision, a position-less embedding with
whose-is-it inside, and the four directions. Ideas I723-I726, H213 (clarified) and I722: odds and pass
rules in IDEAS.md and HUNCHES.md (8f7ca7c), written before this ran. Calls: BRIEF.md, "The CEO's vision".

Run from pcf/ after second_look.py (it reuses the plays cache):
    python projects/roles-archetypes-v2/explore/fourth_look.py
"""

# ruff: noqa: E501, I001, E731

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
import torch  # noqa: E402
from scipy.sparse import coo_matrix, csr_matrix, hstack  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.sparse.linalg import lsqr  # noqa: E402
from sklearn.decomposition import NMF  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import frames as F  # noqa: E402
import second_look as SL  # noqa: E402
from pcf.experts.player_style import cells as C  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
LOG = []
K = 8
FIT = range(2016, 2021)
MIN_SNAPS = 200
COARSE = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
          "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "CB", "DB": "CB", "FS": "S", "SS": "S", "S": "S"}
POS_YDS = {"q_air", "r_air", "rec_yds", "rush_yds", "pass_tk_yds"}
RATES = {  # name: (numerator, denominator); per snap of the play type the event can happen on
    "pass-snap share": ("db_snaps", "snaps"), "third-down share": ("third_snaps", "snaps"), "heavy-set share": ("heavy_snaps", "snaps"), "nickel-or-more share": ("sub_snaps", "snaps"),
    "dropbacks": ("dropbacks", "db_snaps"), "scrambles": ("scrambles", "db_snaps"), "sacks taken": ("sacks", "db_snaps"), "air yards thrown": ("q_air", "db_snaps"),
    "deep throws": ("q_deep", "db_snaps"), "interceptions thrown": ("ints", "db_snaps"),
    "targets": ("targets", "db_snaps"), "air yards caught at": ("r_air", "db_snaps"), "receiving yards": ("rec_yds", "db_snaps"),
    "carries": ("carries", "run_snaps"), "short-yardage carries": ("short", "run_snaps"), "goal-line carries": ("goal", "run_snaps"), "rushing yards": ("rush_yds", "run_snaps"),
    "run tackles": ("run_tk", "run_snaps"), "run stops": ("run_stop", "run_snaps"), "pass tackles": ("pass_tk", "db_snaps"), "yards at a pass tackle": ("pass_tk_yds", "db_snaps"),
    "pressures": ("pressure", "db_snaps"), "passes defended": ("pds", "db_snaps"), "coverage targets": ("pfr_tgt", "db_snaps"), "interceptions": ("picks", "db_snaps"),
}
RN = list(RATES)


def out(s=""):
    print(s, flush=True)
    LOG.append(str(s))


# ---------- the position-less frame
def frames():
    g, p = F.build()
    pos = (p.with_columns(pos=c("pos").replace_strict(COARSE, default=None)).drop_nulls("pos").group_by("gsis_id", "season", "pos").len()
           .sort(["gsis_id", "season", "len", "pos"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
           .select("gsis_id", "season", "pos"))
    g = g.with_columns(half=c("week") % 2, *[c(k).clip(0, None) for k in POS_YDS])
    sums = [k for k, t in g.schema.items() if t == pl.Float64]
    team = (g.filter(c("team").is_not_null()).group_by("gsis_id", "season", "team").agg(n=c("snaps").sum())
            .sort(["gsis_id", "season", "n", "team"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
            .select("gsis_id", "season", "team"))
    rate = lambda df: df.with_columns(*[pl.when(c(d) > 0).then(c(n) / c(d)).otherwise(0.0).alias(k) for k, (n, d) in RATES.items()])
    s = g.group_by("gsis_id", "season").agg(*[c(k).sum() for k in sums]).filter(c("snaps") >= MIN_SNAPS)
    s = rate(s.join(pos, on=["gsis_id", "season"]).join(team, on=["gsis_id", "season"])).sort(["gsis_id", "season"])
    h = rate(g.group_by("gsis_id", "season", "half").agg(*[c(k).sum() for k in sums]).join(s.select("gsis_id", "season", "pos"), on=["gsis_id", "season"]))
    return s, h.sort(["gsis_id", "season", "half"])


class Scale:
    def __init__(self, s):
        x = s.filter(c("season").is_in(list(FIT))).select(RN).to_numpy()
        self.sd = x.std(0) + 1e-9
        self.cap = np.quantile(x / self.sd, 0.999, axis=0)
        self.mu = (np.clip(x / self.sd, 0, self.cap)).mean(0)

    def __call__(self, df):
        return np.clip(df.select(RN).to_numpy() / self.sd, 0, self.cap)


# ---------- the three embeddings
def fit_ae(X, seed=0, l1=0.02, epochs=3000):
    torch.manual_seed(seed)
    p = X.shape[1]
    enc = torch.nn.Sequential(torch.nn.Linear(p, 32), torch.nn.ReLU(), torch.nn.Linear(32, K), torch.nn.ReLU())
    dec = torch.nn.Sequential(torch.nn.Linear(K, 32), torch.nn.ReLU(), torch.nn.Linear(32, p))
    opt = torch.optim.Adam([*enc.parameters(), *dec.parameters()], lr=0.005, weight_decay=1e-5)
    xt = torch.tensor(X, dtype=torch.float32)
    for _ in range(epochs):
        opt.zero_grad()
        z = enc(xt)
        loss = ((dec(z) - xt) ** 2).mean() + l1 * z.abs().mean()
        loss.backward()
        opt.step()
    enc.eval()
    with torch.no_grad():
        rec = ((dec(enc(xt)) - xt) ** 2).mean().item()
    f = lambda A: enc(torch.tensor(A, dtype=torch.float32)).detach().numpy().astype(float)
    return f, 1 - rec / X.var(0).mean()


def fit_methods(Xfit):
    m = {}
    ae, r2 = fit_ae(Xfit)
    m["autoencoder"] = (ae, r2)
    nmf = NMF(n_components=K, init="nndsvda", max_iter=2000, random_state=0).fit(Xfit)
    m["NMF"] = (lambda A: nmf.transform(A), 1 - ((nmf.inverse_transform(nmf.transform(Xfit)) - Xfit) ** 2).mean() / Xfit.var(0).mean())
    mu, sd = Xfit.mean(0), Xfit.std(0) + 1e-9
    _, S_, Vt = np.linalg.svd((Xfit - mu) / sd, full_matrices=False)
    V = Vt[:K].T
    m["PCA"] = (lambda A: ((A - mu) / sd) @ V, float((S_[:K] ** 2).sum() / (S_ ** 2).sum()))
    return m


# ---------- per-code checks
def centred(df, col):
    return df.with_columns((c(col) - c(col).mean().over("season", "pos")).alias(col))


def movers(df, col, positions):
    a = centred(df.filter(c("pos").is_in(positions)), col).select("gsis_id", "season", "team", role=pl.lit("x"), rate=c(col))
    return C.follows(C.pairs(a), draws=300)


def halves_r(hz, col, positions, active):
    """r between odd and even weeks, centred by position-season, among player-seasons where the code applies."""
    d = hz.filter(c("pos").is_in(positions)).join(active, on=["gsis_id", "season"])
    d = d.with_columns((c(col) - c(col).mean().over("season", "pos", "half")).alias(col))
    w = d.pivot(on="half", index=["gsis_id", "season"], values=col).drop_nulls()
    return float(np.corrcoef(w["0"], w["1"])[0, 1]) if w.height > 30 else float("nan")


def describe(sz, col, active_mask):
    byp = sz.with_columns(a=pl.Series(active_mask)).group_by("pos").agg(share=c("a").mean(), m=c(col).mean()).sort("m", descending=True)
    positions = byp.filter(c("share") >= 0.2)["pos"].to_list()
    x = sz.select(RN).to_numpy()
    v = sz[col].to_numpy()
    r = np.array([np.corrcoef(x[active_mask, i], v[active_mask])[0, 1] if x[active_mask, i].std() > 0 else 0 for i in range(len(RN))])
    top = np.argsort(-np.nan_to_num(r))[:3]
    return positions, ", ".join(f"{p} {sh:.0%}" for p, sh in byp.select("pos", "share").iter_rows() if sh >= 0.05), ", ".join(f"{RN[i]} {r[i]:+.2f}" for i in top)


def check_method(name, f, s, h, scale, r2):
    out(f"\n### {name} (fit share of variance kept {r2:.2f})")
    Z, Zh = f(scale(s)), f(scale(h))
    cols = [f"{name[:2]}{i}" for i in range(K)]
    sz = s.select("gsis_id", "season", "team", "pos", *RN).with_columns(*[pl.Series(cols[i], Z[:, i]) for i in range(K)])
    hz = h.select("gsis_id", "season", "half", "pos").with_columns(*[pl.Series(cols[i], Zh[:, i]) for i in range(K)])
    rows = []
    for i, col in enumerate(cols):
        v = Z[:, i]
        if name == "PCA":
            act = np.ones(len(v), bool)
        else:
            act = v > 0.05 * np.quantile(v, 0.99)
        share = act.mean()
        if share < 0.05 or not np.isfinite(v).all() or v.std() == 0:
            out(f"  {col}: active {share:.1%} -> inactive code")
            continue
        positions, pos_txt, feat_txt = describe(sz, col, act)
        active = sz.filter(pl.Series(act)).select("gsis_id", "season")
        hr = halves_r(hz, col, positions, active)
        fm = movers(sz, col, positions)
        rows.append({"code": col, "active": share, "halves_r": hr, **{k: fm[k] for k in ("stayers", "movers_r", "kept", "mv_lo", "follows", "movers")}})
        out(f"  {col}: active {share:.0%} ({pos_txt}); reads as {feat_txt}; halves r {hr:.2f}; movers: stayers {fm['stayers']:.2f}, movers {fm['movers_r']:.2f} (n {fm['movers']}), kept {fm['kept']:.2f}, lower {fm['mv_lo']:.2f} -> {'follows' if fm['follows'] else 'does not follow'}")
    R = pl.DataFrame(rows)
    nrep = int((R["halves_r"] >= 0.5).sum())
    nfol = int(R["follows"].sum())
    # position recovery (reported, not a pass)
    tr, te = s["season"].is_in(list(FIT)).to_numpy(), (s["season"] >= 2021).to_numpy()
    lr = LogisticRegression(max_iter=3000).fit(Z[tr], s["pos"].to_numpy()[tr])
    acc = float((lr.predict(Z[te]) == s["pos"].to_numpy()[te]).mean())
    out(f"  => {R.height} active codes: {nrep} repeat (halves r >= 0.5), {nfol} follow movers; the depth-chart position recovered from the codes on 2021-2024: {acc:.0%}")
    return R, sz, hz, cols


# ---------- whose-is-it (AKM), bias-corrected by halves
def akm(df, ycols):
    """df: gsis_id, season, team, and ycols; returns player and team-season effects per ycol (largest connected set)."""
    pid = df["gsis_id"].to_numpy()
    ts = (df["team"] + "_" + df["season"].cast(pl.Utf8)).to_numpy()
    up, ip = np.unique(pid, return_inverse=True)
    ut, it = np.unique(ts, return_inverse=True)
    n = len(pid)
    G = coo_matrix((np.ones(n), (ip, it)), shape=(len(up), len(ut))).tocsr()
    A = hstack([csr_matrix((len(up), len(up))), G]).tocsr()
    from scipy.sparse import vstack
    A = vstack([A, hstack([G.T, csr_matrix((len(ut), len(ut)))])]).tocsr()
    _, lab = connected_components(A, directed=False)
    big = np.bincount(lab).argmax()
    keep = lab[ip] == big
    D = hstack([coo_matrix((np.ones(n), (np.arange(n), ip)), shape=(n, len(up))), coo_matrix((np.ones(n), (np.arange(n), it)), shape=(n, len(ut)))]).tocsr()[keep]
    res = {}
    for y in ycols:
        v = df[y].to_numpy()[keep]
        b = lsqr(D, v - v.mean(), atol=1e-10, btol=1e-10, iter_lim=20000)[0]
        a_row = b[: len(up)][ip[keep]]
        t_row = b[len(up):][it[keep]]
        res[y] = (a_row, t_row, v)
    return res, keep


def whose(sz, hz, cols, R):
    out("\n## I725: whose is it? Each autoencoder code split into player + team-season (AKM, movers identify it; shares bias-corrected by odd- and even-week fits)")
    out("| code | rows | movers' share of rows | player share | team-season share | sorting (2 cov) | noise and the rest |")
    out("|---|---|---|---|---|---|---|")
    shares = []
    for col in R.filter(c("active") >= 0.05)["code"].to_list():
        positions = describe(sz, col, sz[col].to_numpy() > 0.05 * np.quantile(sz[col].to_numpy(), 0.99))[0]
        base = centred(sz.filter(c("pos").is_in(positions)), col).select("gsis_id", "season", "team", "pos", col)
        hh = hz.filter(c("pos").is_in(positions)).with_columns((c(col) - c(col).mean().over("season", "pos", "half")).alias(col))
        w = hh.pivot(on="half", index=["gsis_id", "season"], values=col).rename({"0": "yA", "1": "yB"}).drop_nulls()
        d = base.join(w, on=["gsis_id", "season"]).sort(["gsis_id", "season"])
        mv = d.with_columns(nt=c("team").shift(-1).over("gsis_id")).filter(c("nt").is_not_null())
        mshare = float((mv["team"] != mv["nt"]).mean())
        r, keep = akm(d, [col, "yA", "yB"])
        aA, tA, _ = r["yA"]
        aB, tB, _ = r["yB"]
        _, _, y = r[col]
        vy = y.var()
        ps, ts_ = np.cov(aA, aB)[0, 1] / vy, np.cov(tA, tB)[0, 1] / vy
        so = (np.cov(aA, tB)[0, 1] + np.cov(aB, tA)[0, 1]) / vy
        shares.append((col, ps, ts_))
        out(f"| {col} | {int(keep.sum())} | {mshare:.0%} | {ps:.2f} | {ts_:.2f} | {so:+.2f} | {1 - ps - ts_ - so:.2f} |")
    ok = any(p >= 0.5 for _, p, _ in shares) and any(t >= 0.2 for _, _, t in shares)
    out(f"=> I725 {'HOLDS' if ok else 'fails'}: median player share {np.median([p for _, p, _ in shares]):.2f}, median team-season share {np.median([t for _, _, t in shares]):.2f}")


# ---------- matchups (I726, H213, I722)
def gain_ci98(e1, e2, g, seed=0):
    rng = np.random.default_rng(seed)
    u, inv = np.unique(g, return_inverse=True)
    bs = []
    for _ in range(300):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        bs.append(1 - (w * e2).sum() / (w * e1).sum())
    return 1 - e2.sum() / e1.sum(), *np.quantile(bs, [0.05, 0.95, 0.01, 0.99])


def matchups(sz, cols):
    out("\n## I726 and H213: matchups on the position-less codes (previous season's codes summed on the field), test 2021-2024")
    x = SL.plays_with_xpass().filter(c("season") >= 2017)
    on = SL.onfield(x)
    offp, defp, recp, rec_m = SL.priors(x)
    code_tab = sz.select("gsis_id", "season", "pos", *cols)
    xb = (x.join(offp, on=["posteam", "season"], how="left").join(defp, on=["defteam", "season"], how="left").with_columns(*[c(k).fill_null(c(k).mean()) for k in ("o_pass", "o_run", "d_pass", "d_run")]))
    OC, DC = [f"o_{k}" for k in cols], [f"d_{k}" for k in cols]

    def sums(tab):
        prev = tab.with_columns(season=c("season") + 1)
        j = on.join(prev, on=["gsis_id", "season"], how="inner")
        agg = lambda side, pre: j.filter(c("side") == side).group_by("game_id", "play_id").agg(pl.len().cast(pl.Float64).alias(f"{pre}n"), *[c(k).sum().alias(f"{pre}{k}") for k in cols])
        return agg("off", "o_"), agg("def", "d_")

    def build(tab):
        so, sd_ = sums(tab)
        d = xb.join(so, on=["game_id", "play_id"], how="left").join(sd_, on=["game_id", "play_id"], how="left")
        return d.with_columns(*[c(k).fill_null(0.0) for k in [*OC, *DC, "o_n", "d_n"]]).filter(c("epa").is_not_null())

    def shuffle(tab, seed):
        rng = np.random.default_rng(seed)
        parts = []
        for _, g in tab.sort(["season", "pos", "gsis_id"]).group_by(["season", "pos"], maintain_order=True):
            idx = rng.permutation(g.height)
            parts.append(g.with_columns(*[pl.Series(k, g[k].to_numpy()[idx]) for k in cols]))
        return pl.concat(parts)

    def inter(df):
        O, D = df.select(OC).to_numpy(), df.select(DC).to_numpy()
        allp = np.einsum("ni,nj->nij", O, D).reshape(len(df), -1)
        return {"every pair, shrunk": (allp, None), "matchup matrix (rank 2)": (allp, SL.rank2_rect(K, K))}

    base = ["d1", "d2", "d3", "ytg", "yl", "sd", "wp", "gsr", "xpass", "o_n", "d_n"]
    T = range(2021, 2025)
    full = build(code_tab)
    results = {}
    nulls = {}
    for kind, filt, pri in (("dropback", c("db"), ["o_pass", "d_pass"]), ("run", ~c("db"), ["o_run", "d_run"])):
        df = full.filter(filt)
        e1, e2, g = SL.stage(df, "epa", base + pri, OC + DC, inter, T)
        results[kind] = (e1, e2, g)
    for sdd in range(SL.COPIES):
        fb = build(shuffle(code_tab, sdd + 1))
        for kind, filt, pri in (("dropback", c("db"), ["o_pass", "d_pass"]), ("run", ~c("db"), ["o_run", "d_run"])):
            df = fb.filter(filt)
            e1, e2, _ = SL.stage(df, "epa", base + pri, OC + DC, inter, T)
            for k, v in e2.items():
                nulls.setdefault((kind, k), []).append(1 - v.sum() / e1.sum())
    fam = []
    for kind, (e1, e2, g) in results.items():
        for k in e2:
            gn, lo, hi, lo98, hi98 = gain_ci98(e1, e2[k], g)
            best = max(nulls[(kind, k)])
            fam.append((f"EPA a {kind} · {k}", gn, lo, hi, lo98, best))
            out(f"  EPA a {kind} · {k}: {100 * gn:+.4f}% of squared error (90% {100 * lo:+.4f} to {100 * hi:+.4f}; 98% {100 * lo98:+.4f} to {100 * hi98:+.4f}); copies' best {100 * best:+.4f}% (n {len(e1)})")
    i726 = any(gn > best and lo > 0 for _, gn, lo, _, _, best in fam)
    out(f"=> I726 {'HOLDS' if i726 else 'fails'}")

    te_pair(sz, on, xb, recp, rec_m, fam, T)


def te_pair(sz, on, xb, recp, rec_m, fam, T):
    # the named pair (H213 a) and its plain twin (I722): EPA a TE target
    out("\n  the named pair: pass-catching TEs against run-and-rush linebackers (EPA a TE target)")
    lb = sz.filter(c("pos") == "LB").with_columns(*[((c(k) - c(k).mean().over("season")) / c(k).std().over("season")).alias(f"z_{k}") for k in ("pressures", "run tackles", "coverage targets")])
    lb = lb.filter(c("season") >= 2018).select("gsis_id", "season", "pos", lbs=c("z_pressures") + c("z_run tackles") - c("z_coverage targets"))  # PFR coverage starts 2018 (fixed after the first run: 2016-2017 were 0/0)
    te = sz.filter(c("pos") == "TE").select(receiver_player_id="gsis_id", season=c("season") + 1, tes=(c("targets") - c("targets").mean().over("season")) / c("targets").std().over("season"))

    def build_te(lbtab):
        prev = lbtab.with_columns(season=c("season") + 1)
        lbp = on.filter(c("side") == "def").join(prev, on=["gsis_id", "season"], how="inner").group_by("game_id", "play_id").agg(n_lb=pl.len().cast(pl.Float64), lb_mean=c("lbs").mean())
        d = (xb.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("epa").is_not_null() & (c("season") >= 2019)).join(te, on=["receiver_player_id", "season"], how="inner")
             .join(recp, on=["receiver_player_id", "season"], how="left").join(lbp, on=["game_id", "play_id"], how="left"))
        return d.with_columns(c("r_epa").fill_null(rec_m), c("n_lb").fill_null(0.0), c("lb_mean").fill_null(0.0))

    def lb_shuffle(seed):
        rng = np.random.default_rng(seed)
        parts = []
        for _, g in lb.sort(["season", "gsis_id"]).group_by("season", maintain_order=True):
            parts.append(g.with_columns(lbs=pl.Series(g["lbs"].to_numpy()[rng.permutation(g.height)])))
        return pl.concat(parts)

    bte = ["d1", "d2", "d3", "ytg", "yl", "sd", "wp", "gsr", "xpass", "o_pass", "d_pass", "r_epa", "tes", "n_lb"]
    twin = lambda df: {"I722 linebackers' run-and-rush score alone": (df.select("lb_mean").to_numpy(), None)}
    pair = lambda df: {"H213 (a) TE pass-catching x linebackers' run-and-rush": ((df["tes"] * df["lb_mean"]).to_numpy()[:, None], None)}
    dte = build_te(lb)
    out(f"  TE targets with a prior-season TE rate: {dte.height}")
    e1, e2, g = SL.stage(dte, "epa", bte, [], twin, T)
    e1p, e2p, gp = SL.stage(dte, "epa", bte, ["lb_mean"], pair, T)
    nt, npair = [], []
    for sdd in range(SL.COPIES):
        db_ = build_te(lb_shuffle(sdd + 1))
        a1, a2, _ = SL.stage(db_, "epa", bte, [], twin, T)
        nt.append(1 - list(a2.values())[0].sum() / a1.sum())
        b1, b2, _ = SL.stage(db_, "epa", bte, ["lb_mean"], pair, T)
        npair.append(1 - list(b2.values())[0].sum() / b1.sum())
    gn, lo, hi, lo98, hi98 = gain_ci98(e1, list(e2.values())[0], g)
    i722 = gn > max(nt) and lo > 0
    out(f"  I722 linebackers' run-and-rush score alone: {100 * gn:+.4f}% (90% {100 * lo:+.4f} to {100 * hi:+.4f}); copies' best {100 * max(nt):+.4f}% -> {'HOLDS' if i722 else 'fails'}")
    gp_, lop, hip, lo98p, hi98p = gain_ci98(e1p, list(e2p.values())[0], gp)
    fam.append(("H213 (a) named pair", gp_, lop, hip, lo98p, max(npair)))
    out(f"  H213 (a) named pair: {100 * gp_:+.4f}% (90% {100 * lop:+.4f} to {100 * hip:+.4f}; 98% {100 * lo98p:+.4f} to {100 * hi98p:+.4f}); copies' best {100 * max(npair):+.4f}%")
    tab = dte.with_columns(tb=pl.when(c("tes") > 0.5).then(pl.lit("pass-catching TE")).otherwise(pl.lit("other TE")),
                           lbb=pl.when(c("n_lb") == 0).then(pl.lit("no known LB")).when(c("lb_mean") > 0.5).then(pl.lit("run-and-rush LBs")).when(c("lb_mean") < -0.5).then(pl.lit("coverage LBs")).otherwise(pl.lit("middle LBs")))
    t2 = tab.group_by("tb", "lbb").agg(epa=c("epa").mean(), n=pl.len()).sort(["tb", "lbb"])
    out("  read (raw means): " + "; ".join(f"{r['tb']} vs {r['lbb']}: {r['epa']:+.3f} (n {r['n']})" for r in t2.iter_rows(named=True)))
    h213 = any(gn_ > best and lo98_ > 0 for _, gn_, _, _, lo98_, best in fam)
    out(f"=> H213 (clarified, five members) {'HOLDS' if h213 else 'fails'}: " + "; ".join(f"{n} {100 * gn_:+.4f}% (98% lower {100 * lo98_:+.4f}, copies' best {100 * b:+.4f})" for n, gn_, _, _, lo98_, b in fam))


def main():
    out("# roles-archetypes-v2 fourth look: the CEO's vision")
    s, h = frames()
    out(f"player-seasons with {MIN_SNAPS}+ snaps, 2016-2024: {s.height} ({', '.join(f'{p} {n}' for p, n in s.group_by('pos').len().sort('pos').iter_rows())}); {len(RN)} position-less rates")
    scale = Scale(s)
    Xfit = scale(s.filter(c("season").is_in(list(FIT))))
    M = fit_methods(Xfit)
    out("\n## I723 and I724: the embeddings' codes, and the raw rates as the bar")
    res = {}
    for name in ("autoencoder", "NMF", "PCA"):
        f, r2 = M[name]
        res[name] = check_method(name, f, s, h, scale, r2)
    # seed noise of the autoencoder: best-match correlation of codes across two seeds
    ae1, _ = fit_ae(Xfit, seed=1)
    Z0, Z1 = M["autoencoder"][0](scale(s)), ae1(scale(s))
    cc = np.nan_to_num(np.corrcoef(Z0.T, Z1.T)[:K, K:])
    out(f"\nautoencoder seed noise: each code's best match in a second seed, r = {', '.join(f'{v:.2f}' for v in cc.max(1))}")
    # raw rates (I724)
    out("\n### the 25 raw rates (I724's bar)")
    sz = res["autoencoder"][1]
    rows = []
    for k in RN:
        v = sz[k].to_numpy()
        act = v > 0
        positions = sz.with_columns(a=pl.Series(act)).group_by("pos").agg(sh=c("a").mean()).filter(c("sh") >= 0.2)["pos"].to_list()
        fm = movers(sz, k, positions)
        rows.append({"rate": k, "follows": fm["follows"]})
        out(f"  {k} ({', '.join(sorted(positions))}): stayers {fm['stayers']:.2f}, movers {fm['movers_r']:.2f} (n {fm['movers']}), kept {fm['kept']:.2f}, lower {fm['mv_lo']:.2f} -> {'follows' if fm['follows'] else 'does not follow'}")
    raw_share = float(np.mean([r["follows"] for r in rows]))
    shares = {n: (float(res[n][0]["follows"].mean()), int(res[n][0]["follows"].sum()), int((res[n][0]["halves_r"] >= 0.5).sum()), res[n][0].height) for n in res}
    for n, (sh, nf, nr, na) in shares.items():
        out(f"  {n}: {nf} of {na} active codes follow ({sh:.0%}); {nr} repeat")
    out(f"  raw rates: {raw_share:.0%} follow")
    ae_sh, ae_f, ae_r, ae_n = shares["autoencoder"]
    i723 = ae_r >= 2 / 3 * ae_n and ae_f >= ae_n / 2
    out(f"=> I723 {'HOLDS' if i723 else 'fails'} (autoencoder: {ae_r} of {ae_n} repeat, {ae_f} follow); side bet, the autoencoder beats NMF by 2+ codes that follow: {'yes' if ae_f - shares['NMF'][1] >= 2 else 'no (a tie goes to NMF)'}")
    out(f"=> I724 (the embedding at least matches the raw rates' share) {'HOLDS' if ae_sh >= raw_share else 'fails'}")
    R, sz, hz, cols = res["autoencoder"]
    whose(sz, hz, cols, R)
    (HERE / "fourth_look.txt").write_text("\n".join(LOG), encoding="utf-8")
    matchups(sz, cols)
    (HERE / "fourth_look.txt").write_text("\n".join(LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
