# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's fourth look (2026-12-14): distributional WAR (option A, the CEO's pick) with roles. The plan,
technical calls and expectations were committed before this ran (6e4de80, BRIEF.md). Scores H238-H242
and I803-I805. Absence, roster-sum and carry code copied from the earlier looks (exploration scripts).
Run from pcf/:  python projects/war/explore/fourth_look.py > projects/war/explore/fourth_look.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler

from common import FR, GROUPS, PPW, RAW, SIT, c, ci, get_config, load, out, team_seasons, war_v0

rng = np.random.default_rng(20261218)
pbp, plays, on = load()
ts, tg = team_seasons(plays)
W, _ = war_v0(plays, on)
names = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("gsis_id", "full_name").collect().unique("gsis_id")
ids = ["passer_player_id", "receiver_player_id", "rusher_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "interception_player_id", "forced_fumble_player_1_player_id"]
ex_cols = ["game_id", "play_id", "yards_gained", "shotgun", "air_yards", "qb_dropback", "pass_attempt", "sack", "interception", "fumble_lost"] + ids
X_ = pl.scan_parquet(RAW + "pbp/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("season_type") == "REG")).select(ex_cols).collect().with_columns(c("play_id").cast(pl.Int64))
P = plays.select("row", "game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "epa", *SIT).join(X_, on=["game_id", "play_id"], how="left")
P = P.with_columns([c(k).fill_null(0) for k in ("shotgun", "qb_dropback", "pass_attempt", "sack", "interception", "fumble_lost", "yards_gained")]).with_columns(
    db=c("qb_dropback") == 1, tgt=(c("pass_attempt") == 1) & c("receiver_player_id").is_not_null() & (c("sack") == 0), run=(c("play_type") == "run") & (c("qb_dropback") == 0),
    half=c("week") % 2, ay=c("air_yards").fill_null(0).clip(-10, 60))
LINES = {"epa": (c("epa") >= 2, c("epa") <= -2), "yards": ((c("yards_gained") >= 20) & (c("sack") == 0), (c("sack") == 1) | (c("interception") == 1) | (c("fumble_lost") == 1))}
out(f"plays {P.height:,}; dropbacks {P['db'].sum():,}, targets {P['tgt'].sum():,}, designed runs {P['run'].sum():,}")
for ln, (e1, e2) in LINES.items():
    q = P.with_columns(ex=e1, di=e2)
    mid = q.filter(~c("ex") & ~c("di"))["epa"].mean()
    out(f"  line {ln}: explosive {q['ex'].mean():.1%} of plays (mean EPA {q.filter(c('ex'))['epa'].mean():+.2f}), disaster {q['di'].mean():.1%} ({q.filter(c('di'))['epa'].mean():+.2f}), middle {mid:+.2f}")

FEAT = {"db": [*SIT, "shotgun"], "tgt": [*SIT, "shotgun", "ay"], "run": [*SIT, "shotgun"]}


def walk(job, ycol, kind="logit"):
    """Each season's prediction from a fit on the seasons before (2016 on itself, W27)."""
    d = P.filter(c(job)).select("row", "season", ycol, *FEAT[job])
    X = d.select([c(f).cast(pl.Float64).fill_null(0).fill_nan(0) for f in FEAT[job]]).to_numpy(); y = d[ycol].to_numpy().astype(float); s = d["season"].to_numpy()
    pr = np.zeros(len(y))
    for yr in range(2016, 2025):
        tr = s < yr if yr > 2016 else s == 2016
        sc = StandardScaler().fit(X[tr])
        if kind == "logit":
            pr[s == yr] = LogisticRegression(max_iter=500).fit(sc.transform(X[tr]), y[tr]).predict_proba(sc.transform(X[s == yr]))[:, 1]
        else:
            m = LinearRegression().fit(sc.transform(X[tr]), y[tr]); res = np.abs(y[tr] - m.predict(sc.transform(X[tr])))
            sp = LinearRegression().fit(sc.transform(X[tr]), res)
            pr[s == yr] = m.predict(sc.transform(X[s == yr])) if kind == "mean" else sp.predict(sc.transform(X[s == yr]))
    return pl.DataFrame({"row": d["row"], f"{job}_{ycol}_{kind}": pr})


def build_line(ln):
    e1, e2 = LINES[ln]
    Q = P.with_columns(ex=e1.cast(pl.Float64), di=e2.cast(pl.Float64))
    global P_tmp
    P_tmp = Q
    for job in ("db", "tgt", "run"):
        for y in ("ex", "di"):
            Q = Q.join(walk_q(Q, job, y), on="row", how="left")
    return Q


def walk_q(Q, job, ycol):
    global P
    keep = P
    P = Q
    try:
        return walk(job, ycol)
    finally:
        P = keep


# xEPA and the predicted spread (H240), the same for both lines
XS = P.select("row")
for job in ("db", "tgt", "run"):
    XS = XS.join(walk(job, "epa", "mean"), on="row", how="left").join(walk(job, "epa", "spread"), on="row", how="left")
P = P.join(XS, on="row")
for job in ("db", "tgt", "run"):
    med, top = P.filter(c(job))[f"{job}_epa_spread"].median(), P.filter(c(job))[f"{job}_epa_spread"].quantile(0.9)
    P = P.with_columns(**{f"{job}_calm": c(f"{job}_epa_spread") < med, f"{job}_vol": c(f"{job}_epa_spread") >= top})
P = P.with_columns(play_x=pl.when(c("db")).then(c("db_epa_mean")).otherwise(c("run_epa_mean")), play_calm=pl.when(c("db")).then(c("db_calm")).otherwise(c("run_calm")),
                   play_vol=pl.when(c("db")).then(c("db_vol")).otherwise(c("run_vol")))

# roles
R1 = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / "696a3f0b827f48549dfc9e3393655df1" / "history.parquet").sort("snaps", descending=True).unique(["gsis_id", "season"], keep="first").select("gsis_id", c("season").cast(pl.Int32), role1="role")
R2 = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes-v2" / "823d8d5969e24935b8f1e6c7d0af6458" / "history.parquet").unique(["gsis_id", "season"], keep="first").select("gsis_id", c("season").cast(pl.Int32), *[f"a{k}" for k in range(8)])
NON = on.group_by("pid", "side", "season").agg(n=pl.len(), team=c("team").mode().first(), grp=c("grp").drop_nulls().mode().first())


def cmean(F, cols, comp, w="n"):
    """Each player's comparison-group mean of cols (weighted by w): position group, roles v1's fixed role, or roles v2's soft mix."""
    if comp == "pos":
        return F.with_columns([((c(x) * c(w)).sum().over("season", "side", "grp") / c(w).sum().over("season", "side", "grp")).alias(x + "_m") for x in cols])
    if comp == "fixed":
        F = F.join(R1, left_on=["pid", "season"], right_on=["gsis_id", "season"], how="left").with_columns(key=pl.coalesce(c("role1"), c("grp")))
        return F.with_columns([((c(x) * c(w)).sum().over("season", "side", "key") / c(w).sum().over("season", "side", "key")).alias(x + "_m") for x in cols]).drop("role1", "key")
    F = F.join(R2, left_on=["pid", "season"], right_on=["gsis_id", "season"], how="left").with_row_index("_i")
    outm = {x: np.full(F.height, np.nan) for x in cols}
    for (s, sd), g in F.filter(c("a0").is_not_null()).group_by(["season", "side"]):
        A = g.select([f"a{k}" for k in range(8)]).to_numpy()
        d2 = ((A[:, None, :] - A[None, :, :]) ** 2).sum(-1)
        h = np.median(np.sqrt(d2[d2 > 0])) if (d2 > 0).any() else 1.0
        K = np.exp(-d2 / (2 * h * h)) * g[w].to_numpy()[None, :]
        for x in cols:
            outm[x][g["_i"].to_numpy()] = (K @ g[x].to_numpy()) / K.sum(1)
    F = F.with_columns([pl.Series(x + "_m", outm[x]) for x in cols])
    pos = cmean(F.select("_i", "season", "side", "grp", w, *cols), cols, "pos", w).select("_i", *[c(x + "_m").alias(x + "_p") for x in cols])
    F = F.join(pos, on="_i").with_columns([pl.when(c(x + "_m").is_nan() | c(x + "_m").is_null()).then(c(x + "_p")).otherwise(c(x + "_m")).alias(x + "_m") for x in cols])
    return F.drop("_i", *[f"a{k}" for k in range(8)], *[x + "_p" for x in cols])


def values(Q, comp="pos", halves=False):
    """Per player-season (or -half): upside and downside rates over expected, credited plays, volatility."""
    keys = ["pid", "season"] + (["half"] if halves else [])
    cr = pl.concat([Q.filter(c("db")).select(*keys[1:], "row", pid=pl.coalesce("passer_player_id", "rusher_player_id"), ex="ex", di="di", pe="db_ex_logit", pd="db_di_logit"),
                    Q.filter(c("tgt")).select(*keys[1:], "row", pid="receiver_player_id", ex="ex", di="di", pe="tgt_ex_logit", pd="tgt_di_logit"),
                    Q.filter(c("run")).select(*keys[1:], "row", pid="rusher_player_id", ex="ex", di="di", pe="run_ex_logit", pd="run_di_logit")]).filter(c("pid").is_not_null())
    off = cr.group_by(keys).agg(nc=pl.len(), up=(c("ex") - c("pe")).sum(), dn=-(c("di") - c("pd")).sum(), vol=((c("ex") - c("pe")) + (c("di") - c("pd"))).sum()).with_columns(side=pl.lit("o"))
    pq = Q.with_columns(pe=pl.when(c("db")).then(c("db_ex_logit")).otherwise(c("run_ex_logit")), pd=pl.when(c("db")).then(c("db_di_logit")).otherwise(c("run_di_logit"))).select("row", "half", "ex", "di", "pe", "pd")
    o = on.join(pq, on="row")
    tk = ["team", "season", "side"] + (["half"] if halves else [])
    o = o.with_columns(xe=c("ex") - c("pe"), xd=c("di") - c("pd")).with_columns(xe_t=c("xe").mean().over(tk), xd_t=c("xd").mean().over(tk))
    onf = o.group_by(keys + ["side"]).agg(n=pl.len(), xe=(c("xe") - c("xe_t")).sum(), xd=(c("xd") - c("xd_t")).sum())
    ev = pl.concat([Q.filter(f_).select(*keys[1:], pid=c(k), w=pl.lit(w_)).filter(c("pid").is_not_null()) for k, w_, f_ in
                    (("sack_player_id", 1.0, pl.lit(True)), ("half_sack_1_player_id", 0.5, pl.lit(True)), ("half_sack_2_player_id", 0.5, pl.lit(True)),
                     ("interception_player_id", 1.0, pl.lit(True)), ("forced_fumble_player_1_player_id", 1.0, c("fumble_lost") == 1))])
    ev = ev.group_by(keys).agg(evn=c("w").sum())
    base = onf.join(NON.select("pid", "side", "season", "team", "grp"), on=["pid", "side", "season"], how="left").join(off, on=keys + ["side"], how="left").join(ev.with_columns(side=pl.lit("d")), on=keys + ["side"], how="left")
    base = base.with_columns(c("nc").fill_null(0), c("up").fill_null(0), c("dn").fill_null(0), c("vol").fill_null(0), c("evn").fill_null(0)).filter(c("grp").is_not_null())
    base = base.with_columns(evr=c("evn") / c("n"))
    base = cmean(base, ["evr"], comp)
    cred = c("grp").is_in(["QB", "RB", "WR", "TE"]) & (c("side") == "o")
    ol = (c("grp") == "OL") & (c("side") == "o")
    dfn = c("side") == "d"
    base = base.with_columns(
        m=pl.when(cred).then(c("nc")).otherwise(c("n")),
        up_s=pl.when(cred).then(c("up")).when(ol).then(c("xe")).when(dfn).then(c("evn") - c("evr_m") * c("n")).otherwise(0.0),
        dn_s=pl.when(cred).then(c("dn")).when(ol).then(-c("xd")).when(dfn).then(-c("xe")).otherwise(0.0),
        vol_s=pl.when(cred).then(c("vol")).when(ol).then(c("xe") + c("xd")).when(dfn).then((c("evn") - c("evr_m") * c("n")) + c("xe")).otherwise(0.0))
    return base.filter(c("m") > 0).with_columns(up_r=c("up_s") / c("m"), dn_r=c("dn_s") / c("m"), vol_r=c("vol_s") / c("m"))


def stab(Q, comp):
    """K a group and tail from odd against even weeks (Spearman-Brown), players with 40+ credited plays a half."""
    H = values(Q, comp, halves=True)
    j = H.filter(c("half") == 1).join(H.filter(c("half") == 0), on=["pid", "season", "side"], suffix="_e").filter((c("m") >= 40) & (c("m_e") >= 40))
    K = {}
    for g in GROUPS:
        q = j.filter(c("grp") == g)
        for t in ("up", "dn", "vol"):
            r = np.corrcoef(q[t + "_r"], q[t + "_r_e"])[0, 1] if q.height > 20 else np.nan
            rf = 2 * r / (1 + r) if r > 0 else np.nan
            nf = (q["m"] + q["m_e"]).mean()
            K[(g, t)] = nf * (1 - rf) / rf if rf and rf > 0 else 1e7
    return K


WORTH = {}


def table(Q, ln, comp):
    V = values(Q, comp)
    K = stab(Q, comp)
    wu, wd = WORTH[ln]
    kf = lambda t: pl.struct("grp").map_elements(lambda s: K[(s["grp"], t)], return_dtype=pl.Float64)
    V = V.with_columns(Ku=kf("up"), Kd=kf("dn"), Kv=kf("vol"))
    V = V.with_columns(up_pts=c("up_r") * c("m") / (c("m") + c("Ku")) * c("m") * wu, dn_pts=c("dn_r") * c("m") / (c("m") + c("Kd")) * c("m") * wd, vol_sh=c("vol_r") * c("m") / (c("m") + c("Kv")))
    V = V.with_columns(up_pp=c("up_pts") / c("n"), dn_pp=c("dn_pts") / c("n")).with_columns(tot_pp=c("up_pp") + c("dn_pp"))
    V = cmean(V, ["up_pp", "dn_pp", "tot_pp"], comp)
    V = V.with_columns(vc=c("tot_pp") - c("tot_pp_m"), vc_up=c("up_pp") - c("up_pp_m"), vc_dn=c("dn_pp") - c("dn_pp_m"))
    rep = V.filter(c("n").is_between(100, 400)).group_by("season", "grp").agg(repl=c("tot_pp").quantile(0.25))
    V = V.join(rep, on=["season", "grp"], how="left").with_columns(pts=(c("tot_pp") - c("repl")) * c("n")).with_columns(wins=c("pts") / PPW)
    return V, K


# ---------------------------------------------------------------- shared test code
def carry(F, col="vc", gap=3, lab="", quiet=False):
    nx = F.select("pid", "side", season=c("season") - gap, v2=col, team2="team", n2="n")
    Pp = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = {}
    for g in GROUPS:
        q = Pp.filter(c("grp") == g)
        a, b, m = q[col].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        if len(a) < 20 or np.std(a) == 0 or np.std(b) == 0:
            res[g] = dict(r=np.nan, kept=np.nan, ok=False); continue
        rr = np.corrcoef(a, b)[0, 1]
        bs = [np.corrcoef(a[kk], b[kk])[0, 1] for kk in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy())[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
        kept = rm / rs if rs > 0 else np.nan
        res[g] = dict(r=rr, kept=kept, ok=bool(ci(bs)[0] > 0 and rr > max(cop) and kept >= 0.5))
    if not quiet:
        out(f"  {lab}: {sum(x['ok'] for x in res.values())} of 8 | " + "; ".join(f"{g} r {x['r']:+.2f} kept {x['kept']:.0%}{'*' if x['ok'] else ''}" for g, x in res.items()))
    return res, Pp


def pooled_diff(Pa, ca, Pb, cb, keys=("pid", "side", "season"), lab=""):
    """Pooled repeat r of two values on the same player-pairs, and the difference resampled by player."""
    J = Pa.select(*keys, "grp", a=ca, b="v2").join(Pb.select(*keys, a2=cb, b2="v2"), on=list(keys))
    a, b, a2, b2 = (J[x].to_numpy() for x in ("a", "b", "a2", "b2"))
    d0 = np.corrcoef(a, b)[0, 1] - np.corrcoef(a2, b2)[0, 1]
    pid = J["pid"].to_numpy(); up_, inv = np.unique(pid, return_inverse=True)
    ds = []
    for _ in range(1000):
        wts = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)
        wc = lambda x, y: np.cov(x, y, aweights=wts)[0, 1] / np.sqrt(np.cov(x, x, aweights=wts)[0, 1] * np.cov(y, y, aweights=wts)[0, 1])
        ds.append(wc(a, b) - wc(a2, b2))
    return np.corrcoef(a, b)[0, 1], np.corrcoef(a2, b2)[0, 1], d0, ci(ds), len(a)


ros = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("week") == 1) & (c("game_type") == "REG")).select("season", "team", "gsis_id").collect()
ros = ros.with_columns(c("team").replace(FR), c("season").cast(pl.Int32)).unique()
tplays = plays.group_by("posteam", "season").agg(tp=pl.len(), tgm=c("game_id").n_unique()).rename({"posteam": "team"})


def roster_sum(F, col):
    x = F.join(tplays, on=["team", "season"], how="left").with_columns(share=(c("n") / (c("tp") / c("tgm") * 17)).clip(0, 1), season=c("season") + 1)
    q = ros.join(x, left_on=["gsis_id", "season"], right_on=["pid", "season"]).with_columns(ct=c(col) * c("share"))
    return q.group_by("season", "team").agg(o=c("ct").filter(c("side") == "o").sum(), d=c("ct").filter(c("side") == "d").sum())


def walk_err(t, y, base_, extra, years=range(2019, 2025)):
    e0, e1 = [], []
    for yr in years:
        tr, te = t["season"].to_numpy() < yr, t["season"].to_numpy() == yr
        X0 = np.column_stack([np.ones(t.height)] + [t[b_].to_numpy() for b_ in base_]); X1 = np.column_stack([X0] + [t[x_].to_numpy() for x_ in extra])
        yy = t[y].to_numpy()
        e0 += list((yy[te] - X0[te] @ np.linalg.lstsq(X0[tr], yy[tr], rcond=None)[0]) ** 2); e1 += list((yy[te] - X1[te] @ np.linalg.lstsq(X1[tr], yy[tr], rcond=None)[0]) ** 2)
    return np.array(e0), np.array(e1)


def gain(e0, e1):
    bs = [1 - e1[kk].sum() / e0[kk].sum() for kk in rng.integers(0, len(e0), (2000, len(e0)))]
    return 1 - e1.sum() / e0.sum(), ci(bs)


VOE = W.select("pid", "side", "season", "team", "grp", n=c("plays"), vc=c("rate_own") - c("rate_own").mean().over("season", "grp"), voe=c("rate_own"))
VS = roster_sum(VOE, "vc").rename({"o": "voe_o", "d": "voe_d"})

# ---------------------------------------------------------------- run each line
RES = {}
for ln in ("epa", "yards"):
    out(f"\n################ the {ln} line ################")
    Q = build_line(ln)
    mid = Q.filter((c("ex") == 0) & (c("di") == 0))["epa"].mean()
    WORTH[ln] = (Q.filter(c("ex") == 1)["epa"].mean() - mid, mid - Q.filter(c("di") == 1)["epa"].mean())
    out(f"a tail's worth: explosive {WORTH[ln][0]:+.2f} EPA, disaster {WORTH[ln][1]:+.2f} (against a middle play)")
    T = {}
    for comp in ("pos", "fixed", "soft"):
        T[comp], K = table(Q, ln, comp)
        if comp == "pos":
            out("stabilization points (plays a value is half signal), by group: " + "; ".join(f"{g} up {K[(g, 'up')]:,.0f} / down {K[(g, 'dn')]:,.0f}" for g in GROUPS))
    V = T["pos"]
    if ln == "epa":
        out("\n== Distributional WAR, 2023 (tail points over replacement; upside / downside points; volatility a play) ==")
        for g in GROUPS:
            top = V.filter((c("season") == 2023) & (c("grp") == g) & (c("n") >= 200)).join(names, left_on="pid", right_on="gsis_id", how="left").sort("pts", descending=True).head(5)
            out(f"  {g}: " + "; ".join(f"{q['full_name']} ({q['team']}) {q['pts']:+.0f} ({q['up_pts']:+.0f}/{q['dn_pts']:+.0f}, vol {q['vol_sh']:+.3f})" for q in top.iter_rows(named=True)))
        sp_ = V.filter(c("n") >= 200).group_by("grp").agg(sd=c("pts").std(), su=c("up_pts").std(), sd_=c("dn_pts").std())
        out("  spread of points (200+ plays): " + "; ".join(f"{q['grp']} {q['sd']:.0f} (up {q['su']:.0f}, down {q['sd_']:.0f})" for q in sp_.sort("grp").iter_rows(named=True)))
    out("\n== Carry, s against s+3 (the first look's rule) ==")
    C = {}
    C["tot"], _ = carry(V, "vc", lab="tail value (up + down)")
    C["up"], Pu = carry(V, "vc_up", lab="upside")
    C["dn"], Pd = carry(V, "vc_dn", lab="downside")
    # H239: beyond the mean
    Vm = V.join(VOE.select("pid", "side", "season", "voe"), on=["pid", "side", "season"], how="left").with_columns(c("voe").fill_null(0))
    rs = []
    for g in GROUPS:
        q = Vm.filter(c("grp") == g)
        X = np.column_stack([np.ones(q.height), q["voe"].to_numpy()]); b = np.linalg.lstsq(X, q["vc"].to_numpy(), rcond=None)[0]
        rs.append(q.with_columns(beyond=pl.Series(q["vc"].to_numpy() - X @ b)))
    Vm = pl.concat(rs)
    C["beyond"], _ = carry(Vm, "beyond", lab="tail value beyond VOE's mean")
    nb = sum(x["ok"] for x in C["beyond"].values())
    # roster sums of next season's team tail rates
    tt = pl.concat([Q.group_by("posteam", "season").agg(oex=c("ex").mean(), odi=c("di").mean(), off=c("epa").mean()).rename({"posteam": "team"}),
                    Q.group_by("defteam", "season").agg(dex=c("ex").mean(), ddi=c("di").mean(), dfn=-c("epa").mean()).rename({"defteam": "team"})], how="align")
    tt = tt.join(tt.select("team", season=c("season") + 1, oex0="oex", odi0="odi", dex0="dex", ddi0="ddi", off0="off", dfn0="dfn"), on=["team", "season"])
    ERRS = {}
    for comp in ("pos", "fixed", "soft"):
        U = roster_sum(T[comp], "vc_up").rename({"o": "up_o", "d": "up_d"}); D_ = roster_sum(T[comp], "vc_dn").rename({"o": "dn_o", "d": "dn_d"}); A_ = roster_sum(T[comp], "vc").rename({"o": "all_o", "d": "all_d"})
        t = tt.join(VS, on=["team", "season"]).join(U, on=["team", "season"]).join(D_, on=["team", "season"]).join(A_, on=["team", "season"]).sort("season")
        for y, b_, ex_, lab in (("oex", ["oex0", "voe_o"], ["up_o"], "offense explosive rate"), ("odi", ["odi0", "voe_o"], ["dn_o"], "offense disaster rate"),
                                ("dex", ["dex0", "voe_d"], ["dn_d"], "explosives allowed"), ("ddi", ["ddi0", "voe_d"], ["up_d"], "disasters forced"),
                                ("off", ["off0", "voe_o"], ["all_o"], "offense EPA a play (W32)"), ("dfn", ["dfn0", "voe_d"], ["all_d"], "defense EPA a play (W32)")):
            e0, e1 = walk_err(t, y, b_, ex_)
            ERRS[(comp, y)] = (e0, e1)
            if comp == "pos":
                g_, (lo, hi) = gain(e0, e1)
                out(f"  roster tail sum beyond last season's rate and VOE's sum, {lab}: {g_:+.1%} ({lo:+.1%} to {hi:+.1%})")
    b_ok = all(gain(*ERRS[("pos", y)])[1][0] <= 0 for y in ("oex", "odi", "dex", "ddi"))
    out(f"  H239: (a) beyond-the-mean carries in {nb} of 8 (at most 2: {'yes' if nb <= 2 else 'no'}); (b) the tail sum adds nothing to the four tail rates ({'yes' if b_ok else 'no'}) -> {'holds' if nb <= 2 and b_ok else 'fails'}")
    # H242
    ru, rd, d0, (lo, hi), npair = pooled_diff(Pd, "vc_dn", Pu, "vc_up")
    out(f"  H242, pooled ({npair:,} pairs): downside r {ru:+.2f}, upside r {rd:+.2f}; difference {d0:+.2f} (90% {lo:+.2f} to {hi:+.2f}) -> {'holds' if lo > 0 else 'fails'}")
    # H241: volatility beyond the mean, s against s+1
    Vv = Vm.with_columns(vv=c("vol_r"))
    rs = []
    for g in GROUPS:
        q = Vv.filter(c("grp") == g)
        X = np.column_stack([np.ones(q.height), q["voe"].to_numpy()]); b = np.linalg.lstsq(X, q["vv"].to_numpy(), rcond=None)[0]
        rs.append(q.with_columns(vb=pl.Series(q["vv"].to_numpy() - X @ b)))
    Vv = pl.concat(rs)
    nx = Vv.select("pid", "side", season=c("season") - 1, v2="vb", n2="n")
    J = Vv.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200))
    rg = {g: J.filter(c("grp") == g) for g in GROUPS}
    rr = {g: np.corrcoef(rg[g]["vb"], rg[g]["v2"])[0, 1] for g in GROUPS}
    DG, OG = ["DL", "LB", "DB"], ["QB", "RB", "WR", "TE"]
    bs = []
    for _ in range(1000):
        r_ = {}
        for g in DG + OG:
            a, b = rg[g]["vb"].to_numpy(), rg[g]["v2"].to_numpy(); kk = rng.integers(0, len(a), len(a)); r_[g] = np.corrcoef(a[kk], b[kk])[0, 1]
        bs.append(np.mean([r_[g] for g in DG]) - np.mean([r_[g] for g in OG]))
    dd = np.mean([rr[g] for g in DG]) - np.mean([rr[g] for g in OG])
    out(f"  H241, volatility beyond the mean, s against s+1: " + "; ".join(f"{g} {rr[g]:+.2f}" for g in GROUPS) + f"; defense minus offense {dd:+.2f} (90% {ci(bs)[0]:+.2f} to {ci(bs)[1]:+.2f}) -> {'holds' if ci(bs)[0] > 0 else 'fails'}")
    # H238 / I803: roles
    out("  roles (carry of the tail value by position group, and the four tail-rate forecasts against the position version, pooled):")
    for comp in ("fixed", "soft"):
        Cr, _ = carry(T[comp], "vc", lab=f"    {comp} roles")
        e_pos = np.concatenate([ERRS[("pos", y)][1] / ERRS[("pos", y)][0].mean() for y in ("oex", "odi", "dex", "ddi")])
        e_r = np.concatenate([ERRS[(comp, y)][1] / ERRS[("pos", y)][0].mean() for y in ("oex", "odi", "dex", "ddi")])
        g_, (lo, hi) = gain(e_pos, e_r)
        more = sum(x["ok"] for x in Cr.values()) - sum(x["ok"] for x in C["tot"].values())
        out(f"    {comp}: {more:+d} groups against positions; forecasts {g_:+.1%} ({lo:+.1%} to {hi:+.1%}) -> {'holds' if more >= 1 and lo > 0 else 'fails'} ({'H238' if comp == 'soft' else 'I803'})")
    RES[ln] = dict(nb=nb, b_ok=b_ok)
    if ln != "epa":
        continue

    # ---------------- H240 and I805 (EPA line only: calm and volatile plays)
    out("\n== H240 and I805: calm plays against volatile plays ==")
    cr = pl.concat([Q.filter(c("db")).select("season", "row", pid=pl.coalesce("passer_player_id", "rusher_player_id"), res=c("epa") - c("db_epa_mean"), calm="db_calm", vol="db_vol", t=(c("ex") - c("db_ex_logit")) - (c("di") - c("db_di_logit"))),
                    Q.filter(c("tgt")).select("season", "row", pid="receiver_player_id", res=c("epa") - c("tgt_epa_mean"), calm="tgt_calm", vol="tgt_vol", t=(c("ex") - c("tgt_ex_logit")) - (c("di") - c("tgt_di_logit"))),
                    Q.filter(c("run")).select("season", "row", pid="rusher_player_id", res=c("epa") - c("run_epa_mean"), calm="run_calm", vol="run_vol", t=(c("ex") - c("run_ex_logit")) - (c("di") - c("run_di_logit")))]).filter(c("pid").is_not_null()).with_columns(side=pl.lit("o"))
    pq = Q.with_columns(res=c("epa") - c("play_x"), t=pl.when(c("db")).then((c("ex") - c("db_ex_logit")) - (c("di") - c("db_di_logit"))).otherwise((c("ex") - c("run_ex_logit")) - (c("di") - c("run_di_logit")))).select("row", "res", "t", calm="play_calm", vol="play_vol")
    of = on.join(pq, on="row").filter(((c("side") == "o") & (c("grp") == "OL")) | (c("side") == "d"))
    of = of.with_columns(res=(c("res") - c("res").mean().over("team", "season", "side", "calm")) * pl.when(c("side") == "d").then(-1).otherwise(1),
                         t=(c("t") - c("t").mean().over("team", "season", "side", "vol")) * pl.when(c("side") == "d").then(-1).otherwise(1))
    allp = pl.concat([cr.select("pid", "side", "season", "res", "calm", "vol", "t"), of.select("pid", "side", "season", "res", "calm", "vol", "t")])
    S = allp.group_by("pid", "side", "season").agg(calm_v=c("res").filter(c("calm")).mean(), n_calm=c("calm").sum(), vol_v=c("res").filter(c("vol")).mean(), n_vol=c("vol").sum(), vt=c("t").filter(c("vol")).mean())
    S = S.join(NON.select("pid", "side", "season", "grp"), on=["pid", "side", "season"]).filter((c("n_calm") >= 50) & (c("n_vol") >= 15))
    S = S.with_columns([(c(x) - c(x).mean().over("season", "grp")).alias(x) for x in ("calm_v", "vol_v", "vt")])
    J = S.join(S.select("pid", "side", season=c("season") - 1, vt1="vt"), on=["pid", "side", "season"])
    a, b, y = J["calm_v"].to_numpy(), J["vol_v"].to_numpy(), J["vt1"].to_numpy()
    pid = J["pid"].to_numpy(); up_, inv = np.unique(pid, return_inverse=True)
    rc, rv = np.corrcoef(a, y)[0, 1], np.corrcoef(b, y)[0, 1]
    ds = []
    for _ in range(1000):
        kk = np.concatenate([np.flatnonzero(inv == q) for q in rng.integers(0, len(up_), len(up_))]) if False else None
        wts = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)
        wc = lambda x, z: np.cov(x, z, aweights=wts)[0, 1] / np.sqrt(np.cov(x, x, aweights=wts)[0, 1] * np.cov(z, z, aweights=wts)[0, 1])
        ds.append(wc(a, y) - wc(b, y))
    cop = [np.corrcoef(J.with_columns(sh=c("calm_v").shuffle(seed=int(rng.integers(1e9))).over("season", "grp"))["sh"].to_numpy(), y)[0, 1] for _ in range(19)]
    out(f"  {J.height:,} player-seasons: next season's volatile-play tail rate against the calm-play value r {rc:+.3f}, the volatile-play value r {rv:+.3f}; difference {rc - rv:+.3f} (90% {ci(ds)[0]:+.3f} to {ci(ds)[1]:+.3f}); copies' best {max(cop):+.3f}")
    out(f"  H240 -> {'holds' if ci(ds)[0] > 0 and rc > max(cop) else 'fails'}")
    J2 = S.select("pid", "side", "season", "grp", "vt").join(S.select("pid", "side", season=c("season") - 1, vt1="vt"), on=["pid", "side", "season"])
    a, y = J2["vt"].to_numpy(), J2["vt1"].to_numpy(); r5 = np.corrcoef(a, y)[0, 1]
    bs = [np.corrcoef(a[kk], y[kk])[0, 1] for kk in rng.integers(0, len(a), (1000, len(a)))]
    cop = [np.corrcoef(J2.with_columns(sh=c("vt").shuffle(seed=int(rng.integers(1e9))).over("season", "grp"))["sh"].to_numpy(), y)[0, 1] for _ in range(19)]
    out(f"  I805: the volatile-play tail rate repeats s to s+1 at r {r5:+.3f} (90% {ci(bs)[0]:+.3f} to {ci(bs)[1]:+.3f}); copies' best {max(cop):+.3f} -> {'holds' if ci(bs)[0] > 0 and r5 > max(cop) else 'fails'}")

    # ---------------- I804: near-misses (deep targets, hits and pressures without a sack, fumbles the offense recovered)
    out("\n== I804: near-misses ==")
    part = pl.concat([pl.scan_parquet(x).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), pr=c("was_pressure").cast(pl.Float64)).collect() for s in range(2016, 2025) for x in glob.glob(RAW + f"participation/season={s}/*.parquet")])
    hit = pl.scan_parquet(RAW + "pbp/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("season_type") == "REG")).select("game_id", c("play_id").cast(pl.Int64), "qb_hit", "fumble").collect()
    Qn = Q.join(part, on=["game_id", "play_id"], how="left").join(hit, on=["game_id", "play_id"], how="left")
    Qn = Qn.with_columns(nm_dis=((c("db") & (c("sack") == 0) & ((c("qb_hit").fill_null(0) == 1) | (c("pr").fill_null(0) == 1))) | ((c("fumble").fill_null(0) == 1) & (c("fumble_lost") == 0))).cast(pl.Float64),
                         nm_ex=(c("tgt") & (c("ay") >= 20)).cast(pl.Float64))
    rows = pl.concat([Qn.filter(c("db")).select("season", "half", pid=pl.coalesce("passer_player_id", "rusher_player_id"), nm=c("nm_dis"), real=c("di")),
                      Qn.filter(c("tgt")).select("season", "half", pid="receiver_player_id", nm=c("nm_ex"), real=c("ex"))]).filter(c("pid").is_not_null())
    S4 = rows.group_by("pid", "season").agg(nm=c("nm").mean(), real=c("real").mean(), n=pl.len()).filter(c("n") >= 100)
    S4 = S4.join(NON.filter(c("side") == "o").select("pid", "season", "grp"), on=["pid", "season"]).with_columns([(c(x) - c(x).mean().over("season", "grp")).alias(x) for x in ("nm", "real")])
    J4 = S4.join(S4.select("pid", season=c("season") - 1, nm1="nm", real1="real"), on=["pid", "season"])
    a, b, a2, b2 = J4["nm"].to_numpy(), J4["nm1"].to_numpy(), J4["real"].to_numpy(), J4["real1"].to_numpy()
    pid = J4["pid"].to_numpy(); up_, inv = np.unique(pid, return_inverse=True); ds = []
    for _ in range(1000):
        wts = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)
        wc = lambda x, z: np.cov(x, z, aweights=wts)[0, 1] / np.sqrt(np.cov(x, x, aweights=wts)[0, 1] * np.cov(z, z, aweights=wts)[0, 1])
        ds.append(wc(a, b) - wc(a2, b2))
    out(f"  {J4.height:,} pairs (QBs' and receivers' credited plays): near-miss rate repeats r {np.corrcoef(a, b)[0, 1]:+.2f}, the real tail rate {np.corrcoef(a2, b2)[0, 1]:+.2f}; difference {np.corrcoef(a, b)[0, 1] - np.corrcoef(a2, b2)[0, 1]:+.2f} (90% {ci(ds)[0]:+.2f} to {ci(ds)[1]:+.2f})")
    X0 = np.column_stack([np.ones(len(a)), a2]); X1 = np.column_stack([X0, a])
    tr = J4["season"].to_numpy() <= 2020; te = ~tr
    e0 = (b2[te] - X0[te] @ np.linalg.lstsq(X0[tr], b2[tr], rcond=None)[0]) ** 2; e1 = (b2[te] - X1[te] @ np.linalg.lstsq(X1[tr], b2[tr], rcond=None)[0]) ** 2
    g4, (lo4, hi4) = gain(e0, e1)
    out(f"  adding the near-miss rate to the real one, next season's real tail rate (fit 2016-2020 pairs, test later): {g4:+.1%} ({lo4:+.1%} to {hi4:+.1%})")
    out(f"  I804 -> {'holds' if ci(ds)[0] > 0 and lo4 > 0 else 'fails'}")

    # ---------------- W37: planted receivers
    out("\n== W37: 40 receivers with 60+ targets in four or more seasons; 5% of their non-explosive targets made explosive, every season ==")
    tq = Q.filter(c("tgt")).group_by("receiver_player_id", "season").agg(n=pl.len()).filter(c("n") >= 60).group_by("receiver_player_id").agg(k=pl.len()).filter(c("k") >= 4)["receiver_player_id"].to_list()
    pick = list(rng.choice(tq, 40, replace=False))
    flip = Q.with_columns(u=pl.Series(rng.random(Q.height))).with_columns(f=c("tgt") & c("receiver_player_id").is_in(pick) & (c("ex") == 0) & (c("u") < 0.05))
    Qp = flip.with_columns(ex=pl.when(c("f")).then(1.0).otherwise(c("ex")), epa=pl.when(c("f")).then(3.0).otherwise(c("epa"))).drop("u", "f")
    Vp, _ = table(Qp, ln, "pos")
    d = Vp.filter(c("pid").is_in(pick) & (c("side") == "o")).select("pid", "season", up1="up_r", vu1="vc_up").join(V.select("pid", "side", "season", "up_r", "vc_up").filter(c("side") == "o"), on=["pid", "season"])
    out(f"  the raw upside rate moves {(d['up1'] - d['up_r']).mean():+.3f} (the plant 0.05 times the non-explosive share); {(d['up1'] - d['up_r']).mean() / 0.05:.0%} of it")
    Cp, _ = carry(Vp, "vc_up", lab="  upside carry with the plant", quiet=False)

    # ---------------- absences and check 4
    out("\n== Absences (tail value a play over replacement, the season before) and check 4 ==")
    gp = on.group_by("pid", "side", "season", "team", "game_id", "week").agg(n=pl.len())
    tgp = pl.concat([plays.group_by("posteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                     plays.group_by("defteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))])
    gp = gp.join(tgp, on=["team", "season", "game_id", "week", "side"]).with_columns(sh=c("n") / c("tp"))
    reg = gp.select("pid", "side", "season", "team").unique()
    grid = tgp.join(reg, on=["season", "team", "side"]).join(gp.select("pid", "side", "season", "team", "week", "sh"), on=["pid", "side", "season", "team", "week"], how="left").with_columns(c("sh").fill_null(0)).sort("pid", "side", "season", "team", "week")
    grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season", "team"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season", "team"),
                             prev_game=c("game_id").shift(1).over("pid", "side", "season", "team"), prev_sh=c("sh").shift(1).over("pid", "side", "season", "team"))
    ab = grid.filter((c("ng") >= 3) & (c("prior") >= 0.6) & (c("sh") == 0) & (c("week") > 3))
    gE = pl.concat([plays.group_by("posteam", "season", "game_id").agg(e=c("epa").mean()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                    plays.group_by("defteam", "season", "game_id").agg(e=-c("epa").mean()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))]).filter(c("season") >= 2017)

    def absence_slope(vals, lab, fake=False):
        a_ = ab.filter(c("prev_sh") > 0).with_columns(game_id=c("prev_game")) if fake else ab
        a_ = a_.join(vals.with_columns(season=c("season") + 1), on=["pid", "side", "season"])
        m = a_.with_columns(cost=c("v") * c("prior")).group_by("season", "team", "game_id", "side").agg(c("cost").sum())
        g = gE.join(m, on=["season", "team", "game_id", "side"], how="left").with_columns(c("cost").fill_null(0))
        g = g.with_columns(ed=c("e") - c("e").mean().over("season", "team", "side"), cd=c("cost") - c("cost").mean().over("season", "team", "side"))
        x, y = -g["cd"].to_numpy(), g["ed"].to_numpy(); gid = g["game_id"].to_numpy()
        s = np.polyfit(x, y, 1)[0]
        ug, inv = np.unique(gid, return_inverse=True); order = np.argsort(inv); bounds = np.searchsorted(inv[order], np.arange(len(ug) + 1))
        bs = []
        for _ in range(500):
            kk = np.concatenate([order[bounds[q]:bounds[q + 1]] for q in rng.integers(0, len(ug), len(ug))])
            bs.append(np.polyfit(x[kk], y[kk], 1)[0])
        out(f"  {lab}: slope {s:+.2f} (90% {ci(bs)[0]:+.2f} to {ci(bs)[1]:+.2f}); {a_.height:,} absences")
        return s, np.array(bs)

    lv = V.select("pid", "side", "season", v=c("tot_pp") - c("repl"))
    s1, b1 = absence_slope(lv, "tail value, real")
    s2, b2_ = absence_slope(lv, "tail value, fake dates", fake=True)
    out(f"  real minus fake {s1 - s2:+.2f} (90% {ci(b1 - b2_)[0]:+.2f} to {ci(b1 - b2_)[1]:+.2f})")
    A_ = roster_sum(V, "vc"); T0 = ts.join(ts.select("team", season=c("season") + 1, o0="off", d0="dfn"), on=["team", "season"]).join(A_, on=["team", "season"])
    for y, b_, wrong, lab in (("off", "o0", "d", "defense tail sum -> offense"), ("dfn", "d0", "o", "offense tail sum -> defense")):
        X = np.column_stack([np.ones(T0.height), T0[b_], T0[wrong]]); yy = T0[y].to_numpy()
        bb = [np.linalg.lstsq(X[kk], yy[kk], rcond=None)[0][2] for kk in rng.integers(0, T0.height, (2000, T0.height))]
        sdx = T0[wrong].std(); sdy = np.std(yy)
        out(f"  check 4, {lab}: {np.linalg.lstsq(X, yy, rcond=None)[0][2] * sdx / sdy:+.2f} sd per sd (90% {ci(bb)[0] * sdx / sdy:+.2f} to {ci(bb)[1] * sdx / sdy:+.2f})")
out("\nDone.")
